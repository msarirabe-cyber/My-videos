"""LOT block (frames 274-429, CUT in at 274): coffee-shop parking lot at dusk.
S6 [the idiot arriving, then the bag]: side tracking as he walks in carrying the duffel by its handles, smug;
   the zip already open; he stops in front of the detectives' grey sedan; push in at 'pound': the weed in the bag (glow 0.5 s).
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
    lib.move_group(car, (stop_x + 1.10 + L / 2, Y + 0.35, 0), rot_z_deg=90)
    bpy.context.view_layer.update()
    hit = sets.raycast_down(S['car_meshes'], stop_x + 0.56, Y - 0.22, 3.0)
    trunk_z = hit[0].z if hit else 0.98
    print('TRUNK', stop_x, trunk_z)
    # ---- the duffel: carried in the right hand by the two handles, then set on the trunk and unzipped
    bag = props.duffel('Duffel', L=0.46, D=0.28, open_amt=1.0, carried=True)     # zip already open: the weed shows
    herb = props.herb_bag('Herb', L=0.30, W=0.20, H=0.07); herb.parent = bag; herb.location = (0, 0, 0.05)
    R = bag['R']; grip_l = Vector((0, 0, 2 * R + 0.125))
    w_carry = np.ones(F)
    t_lift0 = POUND - 20 - f0; t_lift1 = POUND - 5 - f0          # lift onto the trunk
    t_zip0 = POUND - 1 - f0; t_zip1 = POUND + 14 - f0           # unzip
    grip_pt = act.carry_bag(res, 'Right', w_carry)
    fwd, left, up = act.body_axes(res)
    T = res.T
    rest_loc = np.array([stop_x + 0.56, Y - 0.22, trunk_z])
    bag_parts = [o for o in bpy.data.objects if o.name.startswith(('Duffel', 'Herb')) and o.type in ('MESH', 'CURVE') and not o.hide_render]
    car_parts = [o for o in S['car_meshes'] if o.type == 'MESH']
    apex_l = Vector((0, 0, 2 * R + 0.13 + 0.0042))          # top of the two straps (bag local)
    def yaw(i, u):
        return math.atan2(fwd[i, 1], fwd[i, 0]) + u * math.pi / 2
    def rot_at(i, u):
        return Euler((0, 0, yaw(i, u)), 'XYZ').to_matrix()
    # (b) carried: the strap tops lie in the hook of the curled fingers (Middle2 joint, toward the palm)
    act.commit(res)
    hand_objs = act.skinned(c); act.no_subsurf(c)
    Pp = act.P(res)
    hook = Pp[:, T.map['RightHandMiddle2']] + left * 0.012          # inside the hook: palm side (the right palm faces his leg = +left)
    carry_frames = list(range(0, F, 8))
    # ONE fixed offset of the bag in the hand (like a held object parented to the hand bone): solved at a
    # reference frame so the straps lie inside the hooked fingers with nothing going through them
    strap_parts = [o for o in bag_parts if 'handle' in o.name]
    ih = T.map['RightHand']
    Pp = act.P(res)
    def Hm(i):
        M4 = np.eye(4); M4[:3, :3] = res.M[i, ih]; M4[:3, 3] = Pp[i, ih]; return Matrix(M4.tolist())
    k = 20
    bpy.context.scene.frame_set(f0 + k); tk = act.body_trees(hand_objs)
    best = None
    for dz in np.arange(-0.03, 0.0301, 0.002):
        for dy in np.arange(-0.03, 0.0301, 0.003):
            for dx in np.arange(-0.02, 0.021, 0.005):
                cost = abs(dz) + 0.5 * (abs(dx) + abs(dy))
                if best is not None and cost >= best[0]: continue
                rt = rot_at(k, 0.0)
                off = Vector(fwd[k] * dx + left[k] * dy + up[k] * dz)
                bag.matrix_world = Matrix.Translation(Vector(hook[k]) + off - rt @ apex_l) @ rt.to_4x4()
                bpy.context.view_layer.update()
                if not act.overlaps_trees(strap_parts, tk):
                    best = (cost, dx, dy, dz)
    if best is None:
        print('BAG carry: NO CLEAR OFFSET'); best = (0, 0.0, 0.0, 0.0)
    _, dx, dy, dz = best
    rt = rot_at(k, 0.0)
    off = Vector(fwd[k] * dx + left[k] * dy + up[k] * dz)
    Bk = Matrix.Translation(Vector(hook[k]) + off - rt @ apex_l) @ rt.to_4x4()
    OFF = Hm(k).inverted() @ Bk
    print('BAG carry offset mm', round(dx * 1000), round(dy * 1000), round(dz * 1000))
    def bag_mats():
        Pq = act.P(res)
        out = []
        for i in range(F):
            M4 = np.eye(4); M4[:3, :3] = res.M[i, ih]; M4[:3, 3] = Pq[i, ih]
            out.append(Matrix(M4.tolist()) @ OFF)
        return out
    mats = bag_mats(); locs = [m.translation.copy() for m in mats]; rots = [m.to_3x3().normalized() for m in mats]
    # after the unzip the arm settles back to his side (idle)
    # head: eyes ahead while walking, down to the bag while unzipping, up when he sees the detectives
    look_bag = rig.ramp(F, POUND - 18 - f0, POUND - 8 - f0, POUND + 14 - f0, POUND + 24 - f0)
    act.look_at(res, np.array([list(locs[i] + rots[i] @ Vector((0, 0, 0.2))) for i in range(F)]), look_bag * 0.6)
    act.freeze_arms(res, DETECTIVES - 30 - f0, ('Right',), blend=10)   # bag arm stays still while he stands (no idle gesture)
    act.upright(res, max_down=22.0)
    act.smooth_all(res, 1.0)
    print('POSTURE idiot lot', act.head_roll_report(res))
    act.commit(res)
    act.arm_clear(c, res, 'Left')                       # free arm swings beside his shirt, never into it
    act.hand_off_body(c, res, 'Left')                   # hand on the hip rests ON the shirt
    # bag keys (from the FINAL hand motion: the bag never slides in the hand)
    mats = bag_mats()
    for i in range(F):
        f = f0 + i
        bag.matrix_world = mats[i]
        bag.keyframe_insert('location', frame=f); bag.keyframe_insert('rotation_euler', frame=f)
    props.glow(herb, POUND, 15)

    act.hide_poke_through(c, list(range(f0, f0 + F)))
    # face: smug on the walk, focused at the bag, shock -> busted when he sees the detectives
    act.face_track(c, [(f0, 'smug', 0.8), (POUND - 10, 'smug', 0.9), (DETECTIVES + 2, 'smug', 0.6),
                       (DETECTIVES + 7, 'shock', 1.0), (DETECTIVES + 22, 'busted', 1.0), (f1, 'busted', 1.0)],
                   blinks=(f0 + 20, POUND - 14, DETECTIVES + 30))
    # ---- the detectives: already standing at the car on both sides of him, facing him (badges on belts)
    dets = []
    for kind, at, hd, t0 in (('det1', (stop_x - 0.35, Y - 1.15), 120, 4.5), ('det2', (stop_x - 0.20, Y + 1.15), 60, 2.5)):
        d = chars.fool(kind, kind.capitalize())
        act.fool_fingers(d)
        r = act.apply_at(d, act.loop_seq('idle_standing', t0, 12.0, n / 30.0), f0, at, hd)
        r.M = r.M[:n]; r.hips = r.hips[:n]
        act.freeze_arms(r, 0, blend=1)              # detectives stand still: hands relaxed at their sides, no gestures
        head = act.P(res)[:, res.T.map['Head']]
        act.look_at(r, head, rig.ramp(n, 0, 1) * 0.8)
        act.upright(r, max_down=12.0)
        act.smooth_all(r, 1.0)
        act.commit(r); act.arm_clear(d, r, 'Left'); act.arm_clear(d, r, 'Right'); act.no_subsurf(d); act.clear_along([d.badge] + list(d.badge.children), act.skinned(d), list(range(f0, f0 + n, 2)))
        print('POSTURE', kind, act.head_roll_report(r))
        act.commit(r)
        dets.append((d, r))
    bagpos = np.array(locs[POUND - f0] + rots[POUND - f0] @ Vector((0, 0, 0.16)))
    return dict(c=c, res=res, bag=bag, rest=bagpos, f0=f0, stop_x=stop_x, dets=dets, trunk_z=trunk_z)


def camera_keys(B):
    res, f0 = B['res'], B['f0']
    hp = act.P(res)[:, res.T.map['Hips']]
    hd = act.P(res)[:, res.T.map['Head']]
    def hip(f): return Vector(hp[min(f - f0, len(hp) - 1)])
    def head(f): return Vector(hd[min(f - f0, len(hd) - 1)])
    bag = Vector(B['rest'])
    K = []
    # S6: side tracking from his right side (-Y), at his walking speed, medium shot (head to knees)
    for f in (CUT1, CUT1 + 20, CUT1 + 40):
        h = hip(f)
        K.append((f, h + Vector((0.55, -2.35, 0.45)), h + Vector((0.15, 0, 0.32)), 30, 'lin'))
    # he stops; the camera eases to front-three-quarter on him + the trunk
    h = hip(POUND - 14)
    K.append((POUND - 14, h + Vector((1.15, -2.0, 0.55)), h + Vector((0.55, 0, 0.25)), 30, 'io'))
    # push in to the duffel on 'pound' (lands by POUND+10), creep while it is unzipped and glows
    K.append((POUND + 10, bag + Vector((0.18, -0.42, 0.55)), bag, 32, 'lin'))      # above-front: down into the open bag
    K.append((DETECTIVES - 10, bag + Vector((0.15, -0.36, 0.48)), bag, 32, 'io'))
    # S7: pull back and rise - him in the middle, a detective on each side, the car behind
    h = hip(DETECTIVES + 6)
    # front-high: his face drops, a detective at each side of him, the grey unmarked car beside them
    K.append((DETECTIVES + 6, h + Vector((2.6, -1.0, 1.05)), h + Vector((-0.1, 0, 0.15)), 24, 'lin'))
    K.append((CUT2 - 1, h + Vector((2.35, -0.9, 0.98)), h + Vector((-0.1, 0, 0.18)), 24, 'lin'))
    return K
