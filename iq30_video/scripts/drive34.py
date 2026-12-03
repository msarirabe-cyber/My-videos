"""Seat 'You' in his car and put both hands ON the steering wheel (UPDATES 2026-11-29 rules 1/6):
body = CMU get_up_from_chair seated section (slowed), pelvis fitted onto the cushion, feet pinned to the floor
(leg IK on the clip arrays), wrists pinned beside the rim at 10 and 2 (arm IK), hand turned so the palm lies
on the rim, then the two finger bones of this PSX rig curl until they touch the rim (auto-grip).
The car root must be at the origin, un-animated, while seating; parent the rig afterwards."""
import bpy, math, sys, os
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'mocap'))
import mocap
from car34 import DRIVER_X, rim_point
from build34 import eval_bbox

def body_points(meshes, frame):
    bpy.context.scene.frame_set(frame); dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a)
        M = np.array(o.matrix_world); pts.append(a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); e.to_mesh_clear()
    return np.concatenate(pts)

def _rot_desc(T, M, i, R):
    """apply world rotation R[F,3,3] to bone i and everything below it (about each bone's own head is implicit:
    M are orientations; positions follow from FK)."""
    desc = {i}
    for j in T.order:
        if T.parent[j] in desc: desc.add(j)
    for j in desc: M[:, j] = R @ M[:, j]
    return M

def seat_driver(arm, meshes, car, start_frame, n_frames, fps=24, clip=('get_up_from_chair', 0.2, 3.0), sit_up=16, wrist_out=0.075, wrist_n=0.026):
    root = car['root']; floor = root['floor']; seat_top = root['seat_top']
    name, c0, c1 = clip
    speed = (c1 - c0) * fps / n_frames
    seq = mocap.Sequence(fps=fps); seq.add(name, start=c0, end=c1, speed=speed)
    res = mocap.apply(arm, seq, start_frame=start_frame, at=(DRIVER_X, 0.24), heading=0, floor_z=floor, plant_feet=False)
    T = res.T
    # smooth the clip (no jitter): gaussian over 7 frames on rotations and hips
    res.M = mocap.smooth(res.M, 2.0)
    res.hips = mocap.smooth(res.hips, 2.0)
    for k in range(len(res.M)):            # re-orthonormalise after smoothing
        u, _, vt = np.linalg.svd(res.M[k]); res.M[k] = u @ vt
    # 1) buttocks ON the cushion (0-3 mm), back against the backrest
    for it in range(3):
        mocap.write_action(T, res.M, res.hips, start_frame, res.action.name)
        P = mocap.target_fk(T, res.M, res.hips); hp = P[0, T.map['Hips']]
        pts = body_points(meshes, start_frame)
        near = pts[(np.abs(pts[:, 0] - hp[0]) < 0.2) & (np.abs(pts[:, 1] - hp[1]) < 0.18) & (pts[:, 2] < hp[2] + 0.05)]
        dz = (seat_top + 0.002) - near[:, 2].min()
        back_y = 0.56 - 0.07 + (pts[:, 2] - seat_top - 0.26) * math.tan(math.radians(18))   # backrest front face
        sel = (np.abs(pts[:, 0] - hp[0]) < 0.2) & (pts[:, 2] > seat_top + 0.15) & (pts[:, 2] < seat_top + 0.55)
        dy = (back_y[sel] - 0.004 - pts[sel, 1]).min()
        res.hips = res.hips + np.array([0, dy, dz]); print('SEAT fit', it, round(dz, 4), round(dy, 4))
        if abs(dz) < 0.002 and abs(dy) < 0.003: break
    # 1b) sit up: drivers sit fairly upright - lean the chest (and everything above it) forward by `sit_up` deg
    ic = T.map.get('Spine1', T.map.get('Spine2'))
    if sit_up:
        res.M = _rot_desc(T, res.M, ic, mocap.rot_axis('X', math.radians(sit_up))[None])
    # 2) feet flat on the floor in front (ankle ~8 cm above it), knees under the dash
    P = mocap.target_fk(T, res.M, res.hips)
    for s, dx in (('Left', -0.03), ('Right', 0.05)):
        hp = P[:, T.map[s + 'UpLeg']]; tgt = hp.copy(); tgt[:, 1] -= 0.50; tgt[:, 0] += dx; tgt[:, 2] = floor + 0.085
        res.M = mocap.leg_ik(T, res.M, res.hips, s, tgt, P); P = mocap.target_fk(T, res.M, res.hips)
    # 3) wrists on the driver side of the rim at 10 and 2 o'clock: back of the hand toward the driver,
    #    palm against the rim, fingers across the rim (they curl around it afterwards, autogrip)
    Rw = root.matrix_world.to_3x3() @ Matrix.Rotation(-math.pi / 2 + root['tilt'], 3, 'X')
    nrm = np.array(Rw @ Vector((0, 0, 1)))             # wheel normal, toward the driver
    hub = np.array(root.matrix_world @ Vector(root['hub']))
    for s, clock in (('Left', -72), ('Right', 72)):
        rp = np.array(rim_point(root, clock)); r = rp - hub; r -= nrm * r.dot(nrm); r /= np.linalg.norm(r)
        wrist = rp + r * wrist_out + nrm * wrist_n
        res.M = mocap.arm_ik(T, res.M, res.hips, s, np.repeat(wrist[None], len(res.M), 0), P)
        P = mocap.target_fk(T, res.M, res.hips)
        ih = T.map[s + 'Hand']
        Y = -r; X = -nrm if s == 'Left' else nrm; X = X - Y * X.dot(Y); X /= np.linalg.norm(X); Z = np.cross(X, Y)
        Mh = np.stack([X, Y, Z], 1)
        for f in range(len(res.M)):
            R = Mh @ res.M[f, ih].T
            res.M[f:f + 1] = _rot_desc(T, res.M[f:f + 1], ih, R[None])
    from shot34 import clamp_wrists
    clamp_wrists(res, 62.0)
    mocap.write_action(T, res.M, res.hips, start_frame, res.action.name)
    return res

def finger_bones(arm, side):
    s = 'L' if side == 'Left' else 'R'
    return [f'Lower_Fingers_{s}', f'Upper_Fingers_{s}']

def autogrip(arm, side, objs, frames, step=3.0, gap=0.004, axis='Z', sign=None):
    sign = sign if sign is not None else (-1 if side == 'Left' else 1)
    """curl the two finger bones about their local `axis` until each touches the rim (<= gap); key every frame."""
    dg = bpy.context.evaluated_depsgraph_get()
    verts, polys = [], []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world; b = len(verts)
        verts += [M @ v.co for v in me.vertices]; polys += [[b + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
    tree = BVHTree.FromPolygons(verts, polys)
    out = {}
    for f in frames:
        bpy.context.scene.frame_set(f)
        for bn in finger_bones(arm, side):
            pb = arm.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'
            def dist(a):
                pb.rotation_quaternion = Quaternion(Vector((1, 0, 0)) if axis == 'X' else Vector((0, 0, 1)), math.radians(a * sign))
                bpy.context.view_layer.update()
                h, t = arm.matrix_world @ pb.head, arm.matrix_world @ pb.tail
                return min(tree.find_nearest(h.lerp(t, k / 4))[3] for k in range(5))
            a = 0.0
            while a < 100 and dist(a + step) > 0.011 + gap: a += step
            dist(a); pb.keyframe_insert('rotation_quaternion', frame=f, group='grip'); out[(f, bn)] = a
    return out
