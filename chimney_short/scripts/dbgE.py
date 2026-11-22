import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from film import *
W = build(["s11","s16"]); shot16(W)
P = W["P"]
for name in ("J_stuck11", "J_stuck16"):
    c = W[name]; a_, b_ = (fr("s11")[0], fr("s14")[1]) if name == "J_stuck11" else fr("s16")
    for f in range(a_, b_ + 1, 12):
        bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        q = mocap._eval_points(mocap.body_meshes(c.arm), dg, 4)
        print(name, f, "x", q[:,0].min().round(2), q[:,0].max().round(2), "y", q[:,1].min().round(2), q[:,1].max().round(2), "z", q[:,2].min().round(2), "root", tuple(round(v,2) for v in c.root.location))
print("bend floor", P["bend"].z - CH["a"], "shaft", P["top"])
