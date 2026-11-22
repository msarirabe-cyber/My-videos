import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from film import *
W = build(["s18","s20"]); shot20(W)
j = W["J_arrest"]
for f in (fr("s18")[0]+5, fr("s20")[0], 1240, 1257):
    bpy.context.scene.frame_set(f); mw = j.arm.matrix_world
    sp = (mw @ j.bones["Spine2"].head - mw @ j.bones["Hips"].head).normalized()
    nk = (mw @ j.bones["HeadTop_End"].head - mw @ j.bones["Neck"].head).normalized()
    print(f, "spine-up", round(math.degrees(sp.angle(Vector((0,0,1)))),1), "head vs spine", round(math.degrees(nk.angle(sp)),1))
for f in (1130, 1200, 1257):
    bpy.context.scene.frame_set(f); print("HIPS", f, (j.arm.matrix_world @ j.bones["Hips"].head).to_tuple(2))
