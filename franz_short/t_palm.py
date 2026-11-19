import bpy, sys, math
sys.path.insert(0,"/home/user/franz_work")
import lib_char as C, lib_people as P
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="/home/user/franz_work/out_test/stills.blend")
arm=bpy.data.objects["Cameraman_rig"]
right=Vector((1,0,0)); cam=bpy.data.objects["FilmCamera"]; R=cam.matrix_world.to_3x3()
right=(R@Vector((1,0,0))).normalized(); fwd=(R@Vector((0,-1,0))).normalized()
print("palm normal now", P.palm_normal(arm,"Left"), "want", -right, "dot", P.palm_normal(arm,"Left").dot(-right))
lo=C.pb(arm,"LeftForeArm"); hd=C.pb(arm,"LeftHand")
base=lo.matrix.copy(); ax=(P.wpos(arm,lo,True)-P.wpos(arm,lo)).normalized()
fd=(fwd+Vector((0,0,0.35))).normalized()
for k in range(-12,12,2):
    a=2*math.pi*k/24
    lo.matrix=base; bpy.context.view_layer.update(); P._roll(arm,lo,base,ax,a*0.5); P.aim(arm,hd,fd); P._roll(arm,hd,hd.matrix.copy(),fd,a*0.5); P.fist(arm,"Left",1.0,1)
    print("k",k,"dot %.2f"%P.palm_normal(arm,"Left").dot(-right), "pn",tuple(round(x,2) for x in P.palm_normal(arm,"Left")))
side_pt=P.wpos(arm,C.pb(arm,"LeftHand"))
a=P.orient_hand(arm,"Left",fd,-right,1)
print("after orient a=",round(math.degrees(a)),"pn dot (no curl):", P.palm_normal(arm,"Left").dot(-right))
P.fist(arm,"Left",1.0,1); print("after fist dot", P.palm_normal(arm,"Left").dot(-right))
