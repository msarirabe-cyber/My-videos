import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from film import *
from mathutils.bvhtree import BVHTree
want = ["s18","s19","s20"]
W = build(want)
for n in want: SHOTS[n](W)
j, c1, c2 = W["J_arrest"], W["Cop1"], W["Cop2"]
def overlap(a, b, f):
    bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    worst = {}
    for o in mocap.body_meshes(b.arm):
        tree = BVHTree.FromObject(o, dg); mwi = o.matrix_world.inverted()
        ms = mocap.body_meshes(a.arm); pts = mocap._eval_points(ms, dg, 2); lab = mocap.vertex_parts(ms, 2)
        for p, l in zip(pts, lab):
            lp = mwi @ Vector(p); loc, nrm, _, d = tree.find_nearest(lp)
            if loc is not None and (lp - loc).dot(nrm) < 0 and d > 0.01:
                g = mocap._part_group(l); worst[g] = max(worst.get(g, 0), round(d * 100, 1))
    return worst
for f in range(fr("s18")[0], fr("s20")[1] + 1, 10):
    print("F", f, "cop1->J", overlap(c1, j, f), "cop2->J", overlap(c2, j, f))
