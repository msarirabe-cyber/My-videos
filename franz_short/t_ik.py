import bpy, sys, math
sys.path.insert(0,"/home/user/franz_work")
import lib_char as C, lib_people as P
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="/home/user/franz_work/out_test/stills.blend")
arm=bpy.data.objects["Cameraman_rig"]
h=bpy.data.objects["CamCrankHandle"].matrix_world.translation
for b in ["RightArm","RightForeArm","RightHand","RightShoulder"]:
    print(b, P.wpos(arm,C.pb(arm,b)))
print("handle",h, "dist shoulder-handle",(P.wpos(arm,C.pb(arm,"RightArm"))-h).length)
print("upper len",(P.wpos(arm,C.pb(arm,"RightForeArm"))-P.wpos(arm,C.pb(arm,"RightArm"))).length,"fore len",(P.wpos(arm,C.pb(arm,"RightHand"))-P.wpos(arm,C.pb(arm,"RightForeArm"))).length)
print("grip center", P.grip_center(arm,"Right"))
print("root", bpy.data.objects["Cameraman_root"].matrix_world.translation, "cam", bpy.data.objects["FilmCamera"].matrix_world.translation)
