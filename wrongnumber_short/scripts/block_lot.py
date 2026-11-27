"""LOT block (frames 274-429, CUT in at 274): coffee-shop parking lot at dusk.
S6 [the idiot arriving, then the bag]: side tracking as he walks in carrying the duffel by its handles, smug;
   he sets it on the trunk of a parked grey sedan and unzips it; push in at 'pound': the weed (glow 0.5 s).
S7 [the detectives]: pull back and rise - two plain-clothes detectives already standing on both sides of him,
   badges on their belts, the unmarked car behind; his face drops."""
import bpy, sys, math
import numpy as np
sys.path.insert(0, '/home/user/My-videos/wrongnumber_short/scripts')
from mathutils import Vector, Matrix, Euler
import lib, sets, chars, props, act, cam, rig, mocap
from timing import *

FLOOR_Z = 0.0
Y = -13.0            # his walking line
X0 = -3.2            # start of the walk (hips)


def build(f0=CUT1, f1=CUT2 - 1):
    sc = lib.reset()
    sc.frame_start, sc.frame_end = f0, f1
    S = sets.build_lot()
    n = f1 - f0 + 1
    # ---- idiot walks in (+X) and stops, then stands
    c = chars.idiot('Idiot')
    seq = mocap.Sequence()
    seq.add('walk', 0.9, 2.2)
    seq.add('idle_standing', 0.5, 6.0, blend=0.5)
    res = act.apply_at(c, seq, f0, (X0, Y), 90)
    res.M = res.M[:n]; res.hips = res.hips[:n]
    F = n
    stop_x = res.hips[50:, 0].mean()
    print('STOP spread', res.hips[45:, 0].min(), res.hips[45:, 0].max())
    # the grey unmarked sedan: trunk just in front of where he stops (car front = +X)
    car = S['car']
    L = 5.45
    lib.move_group(car, (stop_x + 0.12 + L / 2, Y, 0), rot_z_deg=90)
    bpy.context.view_layer.update()
    hit = sets.raycast_down(S['car_meshes'], stop_x + 0.47, Y - 0.22, 3.0)
    trunk_z = hit[0].z if hit else 0.98
    print('TRUNK', stop_x, trunk_z)
    # ---- the duffel: carried in the right hand by the two handles, then set on the trunk and unzipped
    bag = props.duffel('Duffel', open_amt=0.0)
    herb = props.herb_bag('Herb', L=0.30, W=0.20, H=0.07); herb.parent = bag; herb.location = (0, 0, 0.05)
    R = bag['R']; grip_l = Vector((0, 0, 2 * R + 0.125))
    w_carry = np.ones(F)
    t_lift0 = POUND - 20 - f0; t_lift1 = POUND - 5 - f0          # lift onto the trunk
    t_zip0 = POUND - 1 - f0; t_zip1 = POUND + 14 - f0           # unzip
    grip_pt = act.carry_bag(res, 'Right', w_carry)
    fwd, left, up = act.body_axes(res)
    rest_loc = np.array([stop_x + 0.47, Y - 0.22, trunk_z])
    # bag world transform per frame
    locs, rots = [], []
    for i in range(F):
        u = rig.ease((i - t_lift0) / max(t_lift1 - t_lift0, 1)) if i >= t_lift0 else 0.0
        u = float(np.clip(u, 0, 1))
        # long axis along his walk while carried; turned across the trunk as he sets it down
        hang_rot = Euler((0, 0, math.atan2(fwd[i, 1], fwd[i, 0]) + u * math.pi / 2), 'XYZ').to_matrix()
        hang_loc = Vector(grip_pt[i]) - hang_rot @ grip_l
        rest = Vector(rest_loc)
        loc = hang_loc.lerp(rest, u) + Vector((0, 0, 0.18 * math.sin(math.pi * u)))
        locs.append(loc); rots.append(hang_rot)
    # hand follows the bag grip while lifting, then goes to the zip pull and slides it along
    hand_t = np.array([list(locs[i] + rots[i] @ grip_l) for i in range(F)])
    zip_a = Vector((0.84 * 0.28, 0, 2 * R * 0.95 + 0.012)); zip_b = Vector((-0.84 * 0.28, 0, 2 * R * 0.95 + 0.012))
    zp = np.zeros((F, 3)); wz = np.zeros(F)
    for i in range(F):
        v = float(np.clip((i - t_zip0) / max(t_zip1 - t_zip0, 1), 0, 1))
        p = rots[i] @ zip_a.lerp(zip_b, rig.ease(v)) + locs[i]
        zp[i] = p
        wz[i] = rig.ease((i - (t_lift1 - 2)) / 6.0) * (1 - rig.ease((i - (t_zip1 + 6)) / 8.0))
    w_lift = rig.ramp(F, t_lift0 - 4, t_lift0, t_lift1 + 2, t_lift1 + 8)
    Pp = act.P(res)
    cur = Pp[:, res.T.map['RightHand']]
    tgt = hand_t + np.array([0, 0, 0.075])
    res.M = act.arm_ik(res.T, res.M, res.hips, 'Right', cur * (1 - w_lift[:, None]) + tgt * w_lift[:, None], Pp)
    err = np.linalg.norm(act.P(res)[:, res.T.map['RightHand']] - tgt, axis=1)[w_lift > 0.99]
    print('LIFT hand error max', err.max() if len(err) else None)
    k = t_lift1 + 3; Pq = act.P(res)
    print('DBG shoulder', Pq[k, res.T.map['RightArm']], 'hand', Pq[k, res.T.map['RightHand']], 'tgt', tgt[k], 'hips', res.hips[k], 'fwd', fwd[k])
    rig.grip(res, 'Right', zp + np.array([0, 0, 0.012]), np.tile([0, 0, -1.0], (F, 1)), np.tile(list(rots[0] @ Vector((0, 1, 0))), (F, 1)) * 0 + fwd, wz)
    # after the unzip the arm settles back to his side (idle)
    # head: eyes ahead while walking, down to the bag while unzipping, up when he sees the detectives
    look_bag = rig.ramp(F, t_lift0 - 6, t_lift0 + 4, POUND + 20 - f0, POUND + 30 - f0)
    act.look_at(res, np.tile(rest_loc + np.array([0, 0, 0.2]), (F, 1)), look_bag * 0.7)
    act.upright(res, max_down=22.0)
    act.smooth_all(res, 1.0)
    print('POSTURE idiot lot', act.head_roll_report(res))
    act.commit(res)
    # bag keys
    for i in range(F):
        f = f0 + i
        bag.matrix_world = Matrix.Translation(locs[i]) @ rots[i].to_4x4()
        bag.keyframe_insert('location', frame=f); bag.keyframe_insert('rotation_euler', frame=f)
    pull = bpy.data.objects[bag['pull']]
    pull_a = pull.location.copy()
    pull.keyframe_insert('location', frame=f0 + t_zip0)
    pull.location.x = -pull_a.x; pull.keyframe_insert('location', frame=f0 + t_zip1)
    props.set_open(bag, 0.0, f0 + t_zip0); props.set_open(bag, 1.0, f0 + t_zip1)
    props.flop_handles(bag, f0 + t_zip0 - 2, f0 + t_zip0 + 8)
    props.glow(herb, f0 + t_zip1 + 1, 15)
    # face: smug on the walk, focused at the bag, shock -> busted when he sees the detectives
    act.face_track(c, [(f0, 'smug', 0.8), (POUND - 10, 'smug', 0.9), (DETECTIVES + 2, 'smug', 0.6),
                       (DETECTIVES + 7, 'shock', 1.0), (DETECTIVES + 22, 'busted', 1.0), (f1, 'busted', 1.0)],
                   blinks=(f0 + 20, POUND - 14, DETECTIVES + 30))
    # ---- the detectives: already standing at the car on both sides of him, facing him (badges on belts)
    dets = []
    for kind, at, hd in (('det1', (stop_x + 0.95, Y - 1.45), 140), ('det2', (stop_x + 0.95, Y + 1.45), 40)):
        d = chars.fool(kind, kind.capitalize())
        act.fool_fingers(d)
        r = act.apply_at(d, act.loop_seq('idle_standing', 0.5, 12.0, n / 30.0), f0, at, hd)
        r.M = r.M[:n]; r.hips = r.hips[:n]
        head = act.P(res)[:, res.T.map['Head']]
        act.look_at(r, head, rig.ramp(n, 0, 1) * 0.8)
        act.upright(r, max_down=12.0)
        act.smooth_all(r, 1.0)
        act.commit(r); act.fit_along_normal(d.badge, act.skinned(d), f0)
        print('POSTURE', kind, act.head_roll_report(r))
        act.commit(r)
        dets.append((d, r))
    return dict(c=c, res=res, bag=bag, rest=rest_loc, f0=f0, stop_x=stop_x, dets=dets, trunk_z=trunk_z)


def camera_keys(B):
    res, f0 = B['res'], B['f0']
    hp = act.P(res)[:, res.T.map['Hips']]
    hd = act.P(res)[:, res.T.map['Head']]
    def hip(f): return Vector(hp[min(f - f0, len(hp) - 1)])
    def head(f): return Vector(hd[min(f - f0, len(hd) - 1)])
    bag = Vector(B['rest']) + Vector((0, 0, 0.18))
    K = []
    # S6: side tracking from his right side (-Y), at his walking speed, medium shot (head to knees)
    for f in (CUT1, CUT1 + 20, CUT1 + 40):
        h = hip(f)
        K.append((f, h + Vector((0.55, -2.35, 0.45)), h + Vector((0.15, 0, 0.32)), 30, 'lin'))
    # he stops; the camera eases to front-three-quarter on him + the trunk
    h = hip(POUND - 14)
    K.append((POUND - 14, h + Vector((1.15, -2.0, 0.55)), h + Vector((0.55, 0, 0.25)), 30, 'io'))
    # push in to the duffel on 'pound' (lands by POUND+10), creep while it is unzipped and glows
    K.append((POUND + 10, bag + Vector((-0.28, -0.34, 0.80)), bag, 32, 'lin'))
    K.append((DETECTIVES - 10, bag + Vector((-0.24, -0.29, 0.70)), bag, 32, 'io'))
    # S7: pull back and rise - him in the middle, a detective on each side, the car behind
    h = hip(DETECTIVES + 6)
    K.append((DETECTIVES + 6, h + Vector((1.9, -3.1, 1.35)), h + Vector((0.55, 0, 0.30)), 24, 'lin'))
    K.append((CUT2 - 1, h + Vector((1.75, -2.85, 1.25)), h + Vector((0.55, 0, 0.35)), 24, 'lin'))
    return K
