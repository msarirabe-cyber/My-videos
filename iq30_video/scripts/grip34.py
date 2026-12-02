"""finger auto-grip for mixamo-rigged PSX extras (psx_male_02 / psx_high_school / psx_man): each finger joint curls
toward the palm step by step (CLAUDE.md 10.2 limits) and stops the moment its segment touches the held object."""
import bpy, math
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree

FINGERS = ('Index', 'Middle', 'Ring', 'Pinky')

def tree_of(objs):
    dg = bpy.context.evaluated_depsgraph_get(); verts, polys = [], []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world; b = len(verts)
        verts += [M @ v.co for v in me.vertices]; polys += [[b + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)

def bones(arm, side):
    out = []
    for F in FINGERS + ('Thumb',):
        ch = []
        for k in (1, 2, 3):
            n = [b.name for b in arm.pose.bones if b.name.endswith('%sHand%s%d' % (side, F, k))]
            if n: ch.append(n[0])
        if ch: out.append((F, ch))
    return out

def autogrip(arm, side, objs, frames, axis=(1, 0, 0), sign=None, step=4.0, rad=0.008, gap=0.003):
    tree = tree_of(objs); res = {}
    sign = sign if sign is not None else 1.0
    for f in frames:
        bpy.context.scene.frame_set(f)
        for F, ch in bones(arm, side):
            lim = (90, 100, 80) if F != 'Thumb' else (30, 45, 50)
            for k, bn in enumerate(ch):
                pb = arm.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'
                def d(a):
                    pb.rotation_quaternion = Quaternion(Vector(axis), math.radians(a * sign)); bpy.context.view_layer.update()
                    best = 9.0
                    for bb in ch[k:]:
                        q = arm.pose.bones[bb]; h, t = arm.matrix_world @ q.head, arm.matrix_world @ q.tail
                        for i in range(5):
                            loc = tree.find_nearest(h.lerp(t, i / 4))[0]
                            if loc is not None: best = min(best, (h.lerp(t, i / 4) - loc).length)
                    return best
                a = 0.0
                while a < lim[k] and d(a + step) > rad + gap: a += step
                d(a); pb.keyframe_insert('rotation_quaternion', frame=f, group='grip'); res[(f, bn)] = a
    return res

def orient_hand(T, M, side, Yw, Pw, weight):
    """set the hand's world orientation in the mocap arrays: fingers along Yw, palm facing Pw (both [F,3] or [3]),
    blended by weight[F]; fingers follow. Palm axis from the rig's T-pose rest (palms down)."""
    import numpy as np, mocap
    ih = T.map[side + 'Hand']
    yl = np.array([0, 1.0, 0]); pl = T.R[ih].T @ np.array([0, 0, -1.0]); pl -= yl * (pl @ yl); pl /= np.linalg.norm(pl)
    L = np.stack([yl, pl, np.cross(yl, pl)], 1)
    desc = {ih}
    for j in T.order:
        if T.parent[j] in desc: desc.add(j)
    F = len(M); Yw = np.broadcast_to(Yw, (F, 3)); Pw = np.broadcast_to(Pw, (F, 3))
    for f in range(F):
        w = float(weight[f])
        if w <= 0: continue
        y = Yw[f] / np.linalg.norm(Yw[f]); p = Pw[f] - y * (Pw[f] @ y); p /= np.linalg.norm(p)
        Q = np.stack([y, p, np.cross(y, p)], 1) @ L.T
        R = Q @ M[f, ih].T
        if w < 1:
            R = mocap.slerp_mats(np.eye(3)[None], R[None], np.array([w]))[0]
        for j in desc: M[f, j] = R @ M[f, j]
    return M
