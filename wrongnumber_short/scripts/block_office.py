"""OFFICE block (frames 111-252): the police office.
S3 [the officer]: come OUT of the officer's phone screen and pull back - he sits at his desk reading the text.
S4 [his face]: creep in on his face, head tilts, a slow knowing nod; a second officer leans in behind to look.
S5 [the reply]: quick push to his thumb tapping send ('Sure'), green bubble, fly INTO the screen (join J2)."""
import bpy, sys, math
import numpy as np
sys.path.insert(0, '/home/user/My-videos/wrongnumber_short/scripts')
from mathutils import Vector, Matrix
import lib, sets, chars, props, act, cam, rig, mocap
from timing import *

FLOOR_Z = 0.0
STAND = (2.42, 0.08); HEAD = -90                         # behind the desk, facing -X (towards the desk)
O2_AT = (3.05, 1.20)          # behind-left of him, clear of his silhouette
GREY_XY = (-0.013, 0.000); GREEN_XY = (0.010, -0.014)
WHITE_IN = (-0.014, 0.036); WHITE_OUT = (0.016, 0.036)
SEND_XY = (0.0266, -0.0099)


def build(f0=J1, f1=J2 - 1):
    sc = lib.reset()
    sc.frame_start, sc.frame_end = f0, f1
    S = sets.build_office()
    lap = lib.import_any(lib.TEX + 'models/classic_laptop/classic_laptop.gltf')
    g = lib.group(lap, 'Computer'); g.location = (1.22, 0.55, 0.871); g.rotation_euler.z = math.radians(-90 + 15)
    n = f1 - f0 + 1
    # the desk chair is pushed back out of the way: he stands behind his desk reading the text
    ch = bpy.data.objects['chair_chair_0']
    ch.matrix_world = Matrix.Translation((0.55, -1.15, 0.0)) @ ch.matrix_world      # pushed to the side, away from both officers
    # ---- officer, standing behind the desk
    c = chars.fool('officer', 'Officer')
    act.fool_fingers(c)
    res = act.apply_at(c, act.loop_seq('idle_standing', 0.5, 12.0, n / 30.0), f0, STAND, HEAD, floor_z=FLOOR_Z)
    res.M = res.M[:n]; res.hips = res.hips[:n]
    F = n
    pc, pR = act.phone_frames(res, dist=0.27, drop=-0.06, side_off=-0.03)      # in front of his chest, screen towards his eyes
    act.hold_phone(res, pc, pR, np.ones(F), side='Right')
    # thumb: rests on the left edge, one firm tap on send at 'Sure'
    pts = np.tile([0.031, -0.014], (F, 1)).astype(float); wt = np.zeros(F)
    on = rig.ramp(F, SURE - 9 - f0, SURE - 3 - f0, SURE + 4 - f0, SURE + 10 - f0)
    pts = pts + (np.array(SEND_XY) - pts) * on[:, None]
    for d in range(-3, 4):
        i = SURE + d - f0
        if 0 <= i < F: wt[i] = math.cos(d / 3.0 * math.pi / 2) ** 2
    # (The Fool's low-poly thumb tears when bent, so it stays resting on the phone edge)
    # head: reads the phone; a slow knowing nod after reading ('the officer texts back')
    act.look_at(res, pc, np.full(F, 0.6))
    act.upright(res, max_down=22.0)
    act.commit(res)
    mocap.nod(c.arm, res, OFFICER2 - 6, count=1, deg=8.0, cycle=0.9)
    act.smooth_all(res, 1.0)
    print('POSTURE officer roll/tilt', act.head_roll_report(res))
    act.commit(res)
    ph = props.phone('PhoneCop', [('grey', 'bubble_grey.png', GREY_XY[0], GREY_XY[1], 0.032),
                                  ('green', 'bubble_green.png', GREEN_XY[0], GREEN_XY[1], 0.030)])
    k0 = 10
    act.attach_at(ph, res, 'RightHand', f0 + k0, act.mat4(pc[k0], pR[k0]))
    props.key_bubble(bpy.data.objects['PhoneCop_green'], SURE + 3)
    # ---- second officer leans in behind him to look (from 'the officer' on)
    c2 = chars.fool('officer2', 'Officer2')
    act.fool_fingers(c2)
    seq = act.loop_seq('idle_standing', 0.5, 12.0, n / 30.0)
    r2 = act.apply_at(c2, seq, f0, O2_AT, -120)
    r2.M = r2.M[:n]; r2.hips = r2.hips[:n]
    T2 = r2.T
    lean = rig.ramp(n, OFFICER2 - 30 - f0, OFFICER2 - 8 - f0) * math.radians(18)
    from core_lite import bone_rot, side_axis
    bone_rot(r2, 'Spine1', side_axis(T2), lean)
    act.look_at(r2, pc, rig.ramp(n, OFFICER2 - 30 - f0, OFFICER2 - 12 - f0))
    act.upright(r2, max_down=25.0)
    act.smooth_all(r2, 1.0)
    act.no_subsurf(c); act.clear_along([c.badge] + list(c.badge.children), act.skinned(c), list(range(f0, f0 + n, 3)))
    act.no_subsurf(c2); act.clear_along([c2.badge] + list(c2.badge.children), act.skinned(c2), list(range(f0, f0 + n, 3)))
    print('POSTURE officer2 roll/tilt', act.head_roll_report(r2))
    act.commit(r2)
    hp_ = act.P(res)[:, res.T.map['Head']]
    act.fit_phone6(ph, c.arm, c.meshes, 'Right', list(range(f0, f1 + 1, 10)), lambda f: hp_[f - f0] + np.array([0, 0, 0.07]))
    pc, pR = act.phone_world(ph, f0, f1)
    return dict(c=c, res=res, pc=pc, pR=pR, phone=ph, f0=f0, c2=c2, r2=r2)


def camera_keys(B):
    pc, pR, f0 = B['pc'], B['pR'], B['f0']
    res = B['res']
    hp = act.P(res)[:, res.T.map['Head']]
    Dh = res.M[:, res.T.map['Head']] @ res.T.R[res.T.map['Head']].T
    def face(f):
        i = f - f0
        return Vector(hp[i]) + Vector(tuple(Dh[i] @ np.array([0.0, -0.09, 0.08])))
    def ph(f, d, up=0.0, side=0.0, xy=(0, 0)):
        i = f - f0; c = Vector(pc[i]); R = pR[i]
        x, a, s = Vector(R[:, 0]), Vector(R[:, 1]), Vector(R[:, 2])
        tgt = c + x * xy[0] + a * xy[1]
        return tgt + s * d + a * up + x * side, tgt
    K = []
    p, t = ph(J1, 0.012, xy=WHITE_IN); K.append((J1, p, t, 32, 'out'))
    # pull back out of the screen (the incoming grey bubble), then keep pulling back + rise to reveal him at the desk
    p, t = ph(J1 + 10, 0.13, xy=(0, 0.0)); K.append((J1 + 10, p, t, 32, 'io'))
    fc = face(POLICE)
    # wide-ish reveal from in front of the desk (he faces -X): camera at lower x, looking +X
    K.append((POLICE - 2, fc + Vector((-1.55, -0.55, -0.05)), fc + Vector((0, 0, -0.32)), 24, 'lin'))
    K.append((OFFICER2 - 30, fc + Vector((-1.35, -0.45, -0.07)), fc + Vector((0, 0, -0.28)), 24, 'io'))
    # S4: wide lens close on his face, slow creep; the second officer leans into frame behind him
    fc = face(OFFICER2)
    K.append((OFFICER2 - 16, fc + Vector((-0.85, -0.30, -0.06)), fc + Vector((0.10, 0.18, -0.10)), 26, 'lin'))
    K.append((SURE - 16, fc + Vector((-0.72, -0.26, -0.06)), fc + Vector((0.10, 0.18, -0.10)), 26, 'io'))
    # S5: rise over his right shoulder and look down onto the phone (his reply)
    K.append((SURE - 8, fc + Vector((-0.10, -0.32, 0.22)), Vector(pc[SURE - 8 - B['f0']]), 30, 'io'))
    p, t = ph(SURE - 3, 0.17, up=0.0, side=-0.01, xy=(0.0, 0.005)); K.append((SURE - 3, p, t, 32, 'lin'))
    p, t = ph(J2 - 12, 0.13, up=0.0, xy=(0.0, 0.008)); K.append((J2 - 12, p, t, 32, 'in'))      # accelerates into the glass: only 3-4 white frames
    p, t = ph(J2 - 1, 0.012, xy=WHITE_OUT); K.append((J2 - 1, p, t, 32, 'lin'))
    return K
