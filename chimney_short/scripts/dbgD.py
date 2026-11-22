import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from film import *
from mathutils.bvhtree import BVHTree
W = build(["s01","s11","s15","s16"])
for n in ("s01","s15","s16"): SHOTS[n](W)
ccut = bpy.data.objects["ChimneyCut"]
for name, f in (("J_stuck1", 60), ("J_stuck11", 800), ("J_stuck15", 950), ("J_stuck16", 1050)):
    c = W.get(name) or [v for v in W.values() if hasattr(v, "root") and v.root.name.startswith(name)][0]
    bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    ms = mocap.body_meshes(c.arm); pts = mocap._eval_points(ms, dg, 2); lab = mocap.vertex_parts(ms, 2)
    tree = BVHTree.FromObject(ccut, dg); mwi = ccut.matrix_world.inverted(); worst = {}
    for p, l in zip(pts, lab):
        lp = mwi @ Vector(p); loc, nrm, _, d = tree.find_nearest(lp)
        if loc is not None and (lp - loc).dot(nrm) < 0 and d > 0.02:
            g = mocap._part_group(l); worst[g] = max(worst.get(g, 0), round(d * 100, 1))
    lo, hi = bounds(ms)
    print(name, f, worst, "bbox xy", (hi - lo)[:2].round(2), "center", ((hi + lo) / 2)[:2].round(2), "shaft", W["P"]["top"].xy[:])
