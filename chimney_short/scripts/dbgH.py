import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from film import *
from mathutils.bvhtree import BVHTree
W = build(["s07","s10","s11","s16","s17"]); shot16(W); shot17(W)
P = W["P"]
def probe(c, obj, f):
    bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    ms = mocap.body_meshes(c.arm); pts = mocap._eval_points(ms, dg, 2); lab = mocap.vertex_parts(ms, 2)
    tree = BVHTree.FromObject(obj, dg); mwi = obj.matrix_world.inverted(); bb = np.array(obj.bound_box); blo, bhi = bb.min(0)-0.01, bb.max(0)+0.01
    worst = {}
    for p, l in zip(pts, lab):
        lp = mwi @ Vector(p)
        if not (blo < np.array(lp)).all() or not (np.array(lp) < bhi).all(): continue
        loc, nrm, _, d = tree.find_nearest(lp)
        if loc is not None and (lp - loc).dot(nrm) < 0 and d > 0.02:
            g = mocap._part_group(l)
            if d > worst.get(g, (0,))[0]: worst[g] = (round(d*100,1), tuple(round(v,2) for v in p))
    print(c.root.name, obj.name, f, worst)
ccut = bpy.data.objects["ChimneyCut"]
probe(W["J_stuck11"], ccut, 727); probe(W["J_stuck11"], ccut, 859)
probe(W["J_stuck16"], ccut, 1007); probe(W["J_dive"], W["chimney"], 540); probe(W["J_rescue"], bpy.data.objects["ChimneyStump"], 1098)
print("shaft x", P["top"].x - CH["a"], P["top"].x + CH["a"], "y", P["top"].y - CH["a"], P["top"].y + CH["a"], "bend floor", P["bend"].z - CH["a"], "top", P["top"].z)
