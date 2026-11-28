"""ARREST block (frames 512-588): outside his house at night, police lights flashing.
S9 [the arrest]: out of the dark (the black lower door of the police car) the camera pulls back and round:
   he stands facing the police car, hands behind his back, head down; a detective stands at his shoulder;
   then a slow push in on his face from the side that keeps moving to the last frame."""
import bpy, sys, math
import numpy as np
sys.path.insert(0, '/home/user/My-videos/wrongnumber_short/scripts')
from mathutils import Vector, Matrix
import lib, sets, chars, props, act, cam, rig, mocap
from timing import *

FLOOR_Z = 0.15
AT = (0.6, 1.05)      # on the sidewalk next to the police car (car along X at the curb, y ~ -1.6)


def build(f0=WIPE, f1=NF):
    sc = lib.reset()
    sc.frame_start, sc.frame_end = f0, f1
    S = sets.build_arrest()
    lib.move_group(S['pc'], (0.0, -1.55, 0.0))
    police_lights(S, f0, f1)
    n = f1 - f0 + 1
    c = chars.idiot('Idiot')
    res = act.apply_at(c, act.loop_seq('idle_standing', 0.5, 12.0, n / 30.0), f0, AT, 0, floor_z=0.15)
    res.M = res.M[:n]; res.hips = res.hips[:n]
    F = n
    # hands behind his back (wrists crossed at the small of the back), palms facing back
    fwd, left, up = act.body_axes(res)
    hip = act.P(res)[:, res.T.map['Hips']]
    for side, sg in (('Left', 1), ('Right', -1)):
        wt = hip - fwd * 0.17 + up * 0.04 + left * sg * 0.035
        rig.grip(res, side, wt - fwd * 0.03, -fwd * 0 + fwd, -left * sg * 0.6 - up * 0.8, np.ones(F))
        rig.curl(res, side, act.RELAX, np.ones(F))
    # head bowed (he is caught): a real reason, chin down ~20 deg, no side tilt
    act.upright(res, max_down=24.0)
    from core_lite import bone_rot, side_axis
    bone_rot(res, 'Head', side_axis(res.T), np.full(F, math.radians(8)))
    act.upright(res, max_down=26.0)
    act.smooth_all(res, 1.0)
    print('POSTURE idiot arrest', act.head_roll_report(res))
    act.commit(res)
    act.hide_poke_through(c, list(range(f0, f0 + F)))
    act.face_track(c, [(f0, 'busted', 1.0), (f1, 'busted', 1.0)], blinks=(f0 + 25, f0 + 62))
    # detective at his shoulder, looking at him
    d = chars.fool('det2', 'Det2'); act.fool_fingers(d)
    r = act.apply_at(d, act.loop_seq('idle_standing', 2.0, 12.0, n / 30.0), f0, (AT[0] - 0.85, AT[1] + 0.55), -60, floor_z=0.15)
    r.M = r.M[:n]; r.hips = r.hips[:n]
    act.look_at(r, act.P(res)[:, res.T.map['Head']], np.full(F, 0.8))
    act.upright(r, max_down=12.0)
    act.smooth_all(r, 1.0)
    act.commit(r); act.no_subsurf(d); act.clear_along([d.badge] + list(d.badge.children), act.skinned(d), list(range(f0, f0 + n, 2)))
    print('POSTURE det2 arrest', act.head_roll_report(r))
    act.commit(r)
    return dict(c=c, res=res, f0=f0, pc=S['pc'])


def police_lights(S, f0, f1):
    """roof light bar: red / blue flashing (a slow, clean alternation, no strobe), lighting the scene"""
    pc = S['pc']
    bpy.context.view_layer.update()
    lo, hi = lib.bb_bounds(S['pc_meshes'])
    top = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2] + 0.05))
    red = lib.area('PolRed', top + Vector((-0.3, 0, 0.1)), top + Vector((-0.3, 3, -1.0)), 0, (1.0, 0.08, 0.06), 0.4, 'POINT')
    blue = lib.area('PolBlue', top + Vector((0.3, 0, 0.1)), top + Vector((0.3, 3, -1.0)), 0, (0.1, 0.25, 1.0), 0.4, 'POINT')
    for f in range(f0, f1 + 1):
        ph = (f - f0) / 12.0 * 2 * math.pi            # 2.5 alternations per second
        r = max(0.0, math.sin(ph)) ** 2; b = max(0.0, -math.sin(ph)) ** 2
        red.data.energy = 900 * r; blue.data.energy = 1100 * b
        red.data.keyframe_insert('energy', frame=f); blue.data.keyframe_insert('energy', frame=f)


def camera_keys(B):
    res, f0 = B['res'], B['f0']
    hd = act.P(res)[:, res.T.map['Head']]
    def head(f): return Vector(hd[min(f - f0, len(hd) - 1)])
    K = []
    h = head(WIPE)
    # out of the dark: close on the black lower door of the police car, pulling back and up
    # foreground wipe: the white front door of the police car fills the lens, then the camera pulls away
    K.append((WIPE - 6, Vector((h.x + 0.9, -0.40, 0.95)), Vector((h.x + 0.9, -2.0, 0.85)), 26, 'out'))   # move began before the cut: frame 1 already shows the lit car
    K.append((WIPE + 16, h + Vector((2.0, 0.2, -0.35)), h + Vector((0.0, -0.3, -0.45)), 24, 'io'))
    # 'arrested the idiot': him facing the car, hands behind his back, slow push in on his face from the side
    K.append((ARREST + 22, h + Vector((1.45, 0.35, -0.15)), h + Vector((0.0, 0, -0.18)), 28, 'lin'))
    K.append((NF, h + Vector((0.62, 0.26, 0.0)), h + Vector((0.0, 0, -0.03)), 40, 'lin'))      # tight on his face
    return K
