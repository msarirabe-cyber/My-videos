import bpy, sys
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
from lib import *
bpy.ops.wm.open_mainfile(filepath="/home/user/My-videos/lemon_short/work/film.blend")
sc = bpy.context.scene; cam = sc.camera
W = bpy.data.objects["CHAR_wheeler"]; arm = [o for o in bpy.data.collections["C_" + (sys.argv[-2] if len(sys.argv) > 2 and not sys.argv[-2].endswith(".py") else "wheeler") + ""].objects if o.type == "ARMATURE"][0]
for f in map(int, sys.argv[-1].split(",")):
    sc.frame_set(f)
    hb = [b for b in arm.pose.bones if canon(b.name) == "Head"][0]; hp = arm.matrix_world @ hb.head
    print(f, "cam", [round(x, 2) for x in cam.matrix_world.translation], "dir", [round(x, 2) for x in (cam.matrix_world.to_3x3() @ Vector((0, 0, -1)))], "root", [round(x, 2) for x in W.location], "head", [round(x, 2) for x in hp], "lens", round(cam.data.lens,1))
