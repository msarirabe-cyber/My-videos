"""ROOM block (frames 1-110 and 253-273): his living room at night.
S1 [his grin, then the weed in the open duffel], S2 [thumb typing, green bubble], fly INTO the screen (join J1);
S5 tail: come OUT of his screen (join J2), the reply bubble is there, small fist pump."""
import bpy, sys, math
import numpy as np
sys.path.insert(0, '/home/user/My-videos/wrongnumber_short/scripts')
from mathutils import Vector, Matrix
import lib, sets, chars, props, act, cam, rig, mocap
from timing import *

AT = (2.45, -3.30); HEAD = 180          # the open duffel is on the table at his left-front          # faces +Y (towards the sofa)
TABLE_TOP = 0.365
FLOOR_Z = 0.062            # he stands on the rug (rug top), not the floor under it
BAG_AT = (2.02, -2.36)
GREEN_XY = (0.010, -0.002); GREY_XY = (-0.013, 0.014)
WHITE_IN = (-0.014, 0.036)      # empty white chat area the camera flies into
WHITE_OUT = (0.016, 0.036)


def build(f0=1, f1=273):
    sc = lib.reset()
    sc.frame_start, sc.frame_end = f0, f1
    S = sets.build_room()
    # props: open duffel on the coffee table with the herb bag inside
    bag = props.duffel('Duffel', open_amt=1.0)
    bag.location = (BAG_AT[0], BAG_AT[1], TABLE_TOP); bag.rotation_euler.z = math.radians(8)
    herb = props.herb_bag('Herb', L=0.30, W=0.20, H=0.07)
    herb.parent = bag; herb.location = (0.0, 0.0, 0.05); herb.scale = (1.0, 0.95, 1.0)
    # the idiot + phone
    c = chars.idiot('Idiot')
    n = f1 - f0 + 1
    seq = act.loop_seq('idle_standing', 0.5, 12.0, n / 30.0, speed=1.0)
    res = act.apply_at(c, seq, f0, AT, HEAD, floor_z=FLOOR_Z)
    res.M = res.M[:n]; res.hips = res.hips[:n]
    F = n
    pc, pR = act.phone_frames(res, dist=0.42, drop=0.04, side_off=-0.02, tilt_deg=35.0)      # centred, well in front of his chest: hands clear of his shirt
    act.hold_phone(res, pc, pR, np.ones(F))
    # head: look at the bag in S1, at the phone from S2 on
    bagc = np.array([BAG_AT[0], BAG_AT[1], TABLE_TOP + 0.2])
    w_bag = rig.ramp(F, 0, 1, WEED + 14 - f0, WEED + 26 - f0) * 0.45
    act.look_at(res, np.tile(bagc, (F, 1)), w_bag)
    w_ph = rig.ramp(F, WEED + 14 - f0, WEED + 26 - f0)
    act.look_at(res, pc + pR[:, :, 2] * 0.0, w_ph * 0.6)
    # small fist pump with the free right hand after the reply arrives (CMU 'cheer' right arm, damped)
    act.upright(res, max_down=np.where(np.arange(F) + f0 > WEED + 10, 17.0, 12.0))      # chin stays off the collar
    act.smooth_all(res, 1.0)
    print('POSTURE idiot room roll/tilt', act.head_roll_report(res))
    act.commit(res)
    mocap.nod(c.arm, res, J2 + 4, count=2, deg=5.0, cycle=0.35)     # 'yes!' - a quick double nod with a grin
    act.elbow_out(c, res, 'Left', max_deg=45.0)                                  # phone arm: forearm just clear of his shirt
    # phone: build, attach to the left hand with the grip offset
    ph = props.phone('PhoneIdiot', [('green', 'bubble_green.png', GREEN_XY[0], GREEN_XY[1], 0.040),
                                    ('grey', 'bubble_grey.png', GREY_XY[0], GREY_XY[1], 0.032)])
    k0 = TEXTS - f0
    act.attach_at(ph, res, 'LeftHand', TEXTS, act.mat4(pc[k0], pR[k0]))
    props.key_bubble(bpy.data.objects['PhoneIdiot_green'], BUYER - 2)
    props.key_bubble(bpy.data.objects['PhoneIdiot_grey'], J2 - 6)
    hp_ = act.P(res)[:, res.T.map['Head']]
    act.fit_phone6(ph, c.arm, c.meshes, 'Left', list(range(f0, f1 + 1, 10)), lambda f: hp_[f - f0] + np.array([0, 0, 0.07]))
    act.phone_clear(ph, c, list(range(f0, f1 + 1, 6)))                   # no skin edge-sliced by the phone
    pc, pR = act.phone_world(ph, f0, f1)
    act.thumb_clear(c, res, ph, 'Left', f0, f1)                                  # thumb rests on the edge, never in it
    # thumb: rests on the glass by the left edge; taps the keys and send during S2 (pad touches, never through)
    # thumb: taps during S2, one tap on the reply? (no) - rest on the left edge otherwise
    pts = np.tile([-0.030, -0.03], (F, 1)).astype(float); wt = np.zeros(F)
    taps = [(TEXTS - 12 + 6 * k) for k in range(5)]
    keyspots = [(-0.018, -0.040), (0.004, -0.048), (-0.010, -0.032), (0.012, -0.040), (0.026, -0.010)]   # last = send
    for (tf, xy) in zip(taps, keyspots):
        for d in range(-3, 4):
            i = tf + d - f0
            if 0 <= i < F:
                pts[i] = xy; wt[i] = max(wt[i], math.cos(d / 3.0 * math.pi / 2) ** 2)
    # ease the thumb out to the keys and back
    on = rig.ramp(F, taps[0] - 8 - f0, taps[0] - 3 - f0, taps[-1] + 3 - f0, taps[-1] + 9 - f0)
    rest = np.array([-0.030, -0.03])
    pts = rest + (pts - rest) * on[:, None]
    for i in range(F):
        if on[i] > 0.99 and wt[i] == 0:
            # between taps: hover over the last/next key
            pass
    on_pose = rig.ramp(F, taps[0] - 8 - f0, taps[0] - 3 - f0, taps[-1] + 12 - f0, taps[-1] + 20 - f0)
    M0 = res.M.copy()
    for it in range(4):
        res.M = M0.copy()
        act.index_taps(res, pc, pR, on, wt, pts, 'Right', w_pose=on_pose)
        act.commit(res)
        g = [act.tip_gap(c, res, ph, 'Right', t_) for t_ in taps]
        g = [x for x in g if x is not None]
        print('TAP it', it, 'lift mm', round(act.TAP_LIFT * 1000, 1), 'gaps mm', [round(x * 1000, 2) for x in g])
        if g and min(g) >= -0.0005 and max(g) <= 0.0015: break
        if g: act.TAP_LIFT += -(min(g) - 0.0005)
    act.freeze_arms(res, taps[-1] + 22 - f0, ('Right',), blend=10)        # after typing the free hand rests still (no idle swing into the phone)
    act.commit(res)
    act.arm_clear(c, res, 'Right', [i for i in range(F) if wt[i] == 0], protect=[i for i in range(F) if wt[i] > 0])
    act.elbow_out(c, res, 'Right', max_deg=40.0)                              # tapping arm: elbow off his side, fingertip stays on its key     # approach frames only (taps stay on the glass)
    act.hand_off_body(c, res, 'Right', [i for i in range(F) if i > taps[-1] + 8 - f0], max_off=0.06)   # resting hand lies ON his shirt
    act.lift_off_phone(c, res, ph, 'Right', f0, f1)                         # tapping finger never dips into the glass
    act.hide_poke_through(c, list(range(f0, f1 + 1)))
    # face acts: sly grin at the weed, focused while typing, joy when the reply comes
    act.face_track(c, [(f0, 'smug', 0.6), (8, 'sly', 1.0), (WEED + 16, 'sly', 0.8), (TEXTS - 14, 'focus', 1.0),
                       (BUYER + 4, 'smug', 0.7), (J2 - 2, 'smug', 0.6), (J2 + 6, 'joy', 1.0), (f1, 'joy', 1.0)],
                   blinks=(30, 76, 100, 262))
    return dict(c=c, res=res, pc=pc, pR=pR, phone=ph, bag=bag, f0=f0)


def fold_handles(bag):
    pass


def fist_pump(c, res, f_start, f0):
    """right arm: CMU 'cheer' (79_69) arm throw, damped to a chest-high fist pump"""
    T = res.T
    F = len(res.M)
    i0 = f_start - f0
    if i0 >= F:
        return
    seq = mocap.Sequence(); seq.add('cheer', 3.45, 4.6, speed=1.0)
    # retarget on the same armature into a temp result (no write): use apply then restore
    save = c.arm.animation_data.action if c.arm.animation_data else None
    r2 = mocap.apply(c.arm, seq, start_frame=1, at=AT, heading=HEAD, plant_feet=False)
    n2 = len(r2.M)
    w = np.zeros(F)
    for i in range(F):
        k = i - i0
        if 0 <= k < n2:
            w[i] = math.sin(min(1.0, k / (n2 * 0.5)) * math.pi / 2) if k < n2 * 0.5 else 1.0
        elif k >= n2:
            w[i] = 1.0
    w *= 0.5
    bones = [b for b in ('RightShoulder', 'RightArm', 'RightForeArm', 'RightHand') if T.j(b) is not None]
    from mocap import slerp_mats
    for b in bones:
        ib = T.map[b]
        src = np.array([r2.M[min(max(i - i0, 0), n2 - 1), ib] for i in range(F)])
        # express the source arm relative to its own chest, then put it on our chest
        ich = T.map['Spine2'] if T.j('Spine2') is not None else T.map['Spine1']
        src_rel = np.array([r2.M[min(max(i - i0, 0), n2 - 1), ich].T for i in range(F)]) @ src
        tgt = res.M[:, ich] @ src_rel
        new = slerp_mats(res.M[:, ib], tgt, w)
        D = new @ np.swapaxes(res.M[:, ib], -1, -2)
        res.M = rig.rotate_subtree(T, res.M, ib, D) if False else _rot_only(T, res.M, ib, D)
    rig.curl(res, 'Right', {'Index': (85, 95, 60), 'Middle': (85, 95, 60), 'Ring': (85, 95, 60), 'Pinky': (85, 95, 60), 'Thumb': (30, 40, 30)}, w / 0.75)
    if save is not None:
        c.arm.animation_data.action = save


def _rot_only(T, M, ib, D):
    """rotate bone ib only (children keep their own world rotation relative change applied too)"""
    return rig.rotate_subtree(T, M, ib, D)


def camera_keys(B):
    pc, pR, f0 = B['pc'], B['pR'], B['f0']
    head = np.array(B['res'].T.head('Head'))
    hp = act.P(B['res'])[:, B['res'].T.map['Head']]
    Dh = B['res'].M[:, B['res'].T.map['Head']] @ B['res'].T.R[B['res'].T.map['Head']].T
    def face(f):
        i = f - f0
        return Vector(hp[i] + Dh[i] @ np.array([0, -0.085, 0.075]) @ np.diag([1, 1, 1]) * 0 + Dh[i] @ np.array([0, -0.085, 0.075]) * 0) if False else \
            Vector(hp[i]) + Vector(tuple(Dh[i] @ np.array([0.0, -0.09, 0.07])))
    def ph(f, d, up=0.0, side=0.0, xy=(0, 0)):
        i = f - f0; c = Vector(pc[i]); R = pR[i]
        x, a, s = Vector(R[:, 0]), Vector(R[:, 1]), Vector(R[:, 2])
        tgt = c + x * xy[0] + a * xy[1]
        return tgt + s * d + a * up + x * side, tgt
    K = []
    # S1: wide-lens close on his face, creeping in, already moving
    f_ = face(1)
    K.append((1, f_ + Vector((0.20, 0.50, -0.02)), f_ + Vector((0, 0, -0.10)), 20, 'lin'))
    f_ = face(WEED)
    bag = Vector((BAG_AT[0], BAG_AT[1], TABLE_TOP + 0.16))
    K.append((WEED, f_ + Vector((0.17, 0.42, -0.03)), f_ + Vector((0, 0, -0.10)), 20, 'io'))
    # follow his look down to the open duffel: arc out in front of him (never through him), land by WEED+14
    K.append((WEED + 11, bag + Vector((0.30, -0.30, 0.55)), bag, 26, 'lin'))      # short eased travel: no frames of empty rug
    K.append((62, bag + Vector((0.26, -0.26, 0.48)), bag, 26, 'io'))
    # S2: rise over his LEFT shoulder and look down onto the phone (screen + thumb fully visible, nothing in front)
    hd = lambda f: Vector(hp[f - f0])
    def ots(f, k):
        # above his LEFT shoulder, always >= 22 cm from the head centre (never inside his head/hair)
        i = f - f0; c = Vector(pc[i]); hpos = hd(f) + Vector((-0.24, -0.06, 0.26))
        p = hpos.lerp(c, k)
        hc = hd(f) + Vector((0, 0, 0.08))
        if (p - hc).length < 0.22: p = hc + (p - hc).normalized() * 0.22
        return p, c + Vector(pR[i][:, 1]) * -0.008
    def ots2(f, dd):
        # along the screen's view line, beside his LEFT cheek (14 cm out, so never inside his head)
        i = f - f0; c = Vector(pc[i]); sv = Vector(pR[i][:, 2])
        return c + sv * dd + Vector((-0.14, 0.0, 0.04)), c + Vector(pR[i][:, 1]) * 0.005
    def up_of(f):
        return Vector(pR[f - f0][:, 1])        # frame 'up' = the phone's top edge: the screen reads upright
    p, t = ots2(72, 0.26); K.append((72, p, t, 40, 'lin', up_of(72)))
    p, t = ots2(98, 0.20); K.append((98, p, t, 40, 'io', up_of(98)))
    # fly into the white chat area of the screen (fills the frame at J1-1), straight down the screen normal
    p, t = ph(104, 0.07, xy=WHITE_IN); K.append((104, p, t, 36, 'io', up_of(104)))
    p, t = ph(J1 - 1, 0.012, xy=WHITE_IN)
    K.append((J1 - 1, p, t, 32, 'lin', up_of(J1 - 1)))
    # ---- S5 tail: out of his screen, the reply bubble is there; pull back round his left side to his joy
    p, t = ph(J2, 0.012, xy=WHITE_OUT)
    K.append((J2, p, t, 32, 'out', up_of(J2)))      # leaves the glass fast: only 2-3 white frames
    p, t = ph(J2 + 5, 0.08, xy=(0, 0.01)); K.append((J2 + 5, p, t, 34, 'io', up_of(J2 + 5)))
    p, t = ots2(J2 + 10, 0.24); K.append((J2 + 10, p, t, 40, 'lin', up_of(J2 + 10)))
    K.append((J2 + 14, hd(J2 + 14) + Vector((-0.75, -0.05, 0.12)), hd(J2 + 14) + Vector((0, 0, -0.2)), 32, 'lin'))
    K.append((J2 + 17, hd(J2 + 17) + Vector((-0.70, 0.40, 0.08)), hd(J2 + 17) + Vector((0, 0, -0.25)), 30, 'io'))
    f_ = face(CUT1 - 1)
    K.append((CUT1 - 1, f_ + Vector((-0.55, 1.05, -0.12)), f_ + Vector((0.0, 0, -0.32)), 24, 'lin'))
    return K


if __name__ == '__main__':
    pass
