import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; from chars import *; from rig import *
import film as FM
from mathutils import Vector
reset(); al = make_alice(); upd(); r = Rig(al); r.setup_ik(); al.rig = r
import scene as SC; SC.make_purse_and_strap(al, r)
FM.place(al, 0, 0, 0); upd()
r.set_influence("arms",1,1)
FM.hand_on_hip(al, "Left", 1); FM.hand_on_hip(al, "Right", 1)
bpy.context.scene.frame_set(1); upd()
for s in ("Left","Right"):
    print(s, "target", tuple(round(v,3) for v in r.tg[s]["hand"].matrix_world.translation), "bone", tuple(round(v,3) for v in r.wpos(s+"Hand")), "hip", tuple(round(v,3) for v in r.wpos(s+"UpLeg")))
w=bpy.data.worlds.new("w"); bpy.context.scene.world=w; w.node_tree.nodes["Background"].inputs[0].default_value=(0.85,0.85,0.85,1)
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); link(sun); sun.rotation_euler=(0.7,0.2,0.5); sun.data.energy=3
setup_render(600,600,8)
cam=add_camera((0,-2.6,1.0),(0,0,0.95),40); render(sys.argv[-1]+"_f.png")
cam.location=(1.6,2.2,1.2); look_at(cam,(0,0,1.0)); render(sys.argv[-1]+"_s.png")
for s in ("Left","Right"):
    print(s,"elbow",tuple(round(v,3) for v in r.wpos(s+"ForeArm")),"pole",tuple(round(v,3) for v in r.tg[s]["elbow"].matrix_world.translation),"shoulder",tuple(round(v,3) for v in r.wpos(s+"Arm")), "poleangle", round(math.degrees(r.b[s+"ForeArm"].constraints["IK"].pole_angle)))
