import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from film import *
W = build(["s17", "s18", "s21"])
shot17(W); shot21(W)
j = [o for o in bpy.data.objects if o.name == "J_car"]
f0, f1 = fr("s21")
for c_name in ("J_car", "J_rescue"):
    pass
jr = W["J_rescue"]
for f in (fr("s17")[0], fr("s17")[1]):
    print("rescue hips", f, world_hips(jr, f), "head", jr.arm.matrix_world @ jr.bones["Head"].head)
print("roof", W["roof_z"], "P top", W["P"]["top"])
pc = W["pcar"]; print("pcar", pc.location, pc.rotation_euler)
j = W["J_car"]
for f in (f0 + 2, f1):
    print("J_car", f, "head", j.arm.matrix_world @ j.bones["Head"].head if (bpy.context.scene.frame_set(f) or True) else 0, "hips", world_hips(j, f))
