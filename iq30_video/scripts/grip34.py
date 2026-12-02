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

def autogrip(arm, side, objs, frames, axis=(1, 0, 0), sign=1.0, step=4.0, rad=0.008, gap=0.003):
    tree = tree_of(objs); res = {}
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
