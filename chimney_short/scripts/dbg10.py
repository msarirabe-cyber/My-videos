import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from film import *
W = build(["s07", "s10"])
j = W["J_dive"]; P = W["P"]
print("bend z", P["bend"].z, "top", P["top"].z, "k_inv", j.k_inv, "s10", fr("s10"))
for f in [fr("s07")[0], j.k_inv, fr("s08")[0], fr("s09")[0], fr("s10")[0], fr("s10")[0] + 20, fr("s10")[0] + 40, fr("s10")[1]]:
    bpy.context.scene.frame_set(f); lo, hi = bounds([o for o in j.meshes if not o.hide_render])
    print(f, "root z", round(j.root.location.z, 2), "low", round(lo[2], 2), "high", round(hi[2], 2), "head", round((j.arm.matrix_world @ j.bones["Head"].head).z, 2))
