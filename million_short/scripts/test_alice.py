import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; from chars import *; from rig import *
from mathutils import Vector
reset(); al = make_alice(); upd(); r = Rig(al); r.setup_ik()
for s_,sg in (("Left",1),("Right",-1)):
    sh=r.wpos(s_+"Arm"); hip=r.wpos(s_+"UpLeg")
    r.key_hand(s_,1,Vector((sh.x+sg*0.07,sh.y+0.02,hip.z-0.05)),fwd=(sg*0.05,0,-1),palm=(-sg,0,0),elbow=r.wpos(s_+"ForeArm")+Vector((sg*0.1,0.5,-0.3)))
    r.key_fingers(s_,1,curl=0.25)
w=bpy.data.worlds.new("w"); bpy.context.scene.world=w; w.node_tree.nodes["Background"].inputs[0].default_value=(0.85,0.85,0.85,1)
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); link(sun); sun.rotation_euler=(0.7,0.2,0.5); sun.data.energy=3
setup_render(800,800,16); bpy.context.scene.frame_set(1)
add_camera((0.4,-2.4,1.1),(0,0,0.95),45); render(sys.argv[-1])
