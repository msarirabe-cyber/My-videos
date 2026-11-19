import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; from chars import *; from rig import *
reset()
out = sys.argv[-1]
al = make_alice(); ca = make_mr("cashier","cashier"); c1 = make_mr("cop1","cop1"); c2 = make_mr("cop2","cop2"); mg = make_manager()
cs=[al,ca,mg,c1,c2]
for i,c in enumerate(cs): c.root.location.x += (i-2)*0.85
upd()
for c in cs:
    r = Rig(c); r.setup_ik(); c.rig=r
    for s,sg in (("Left",1),("Right",-1)):
        sh = r.wpos(s+"Arm"); hip = r.wpos(s+"UpLeg")
        hpos = Vector((sh.x + sg*0.07, sh.y+0.02, hip.z-0.05))
        r.key_hand(s,1,hpos,fwd=(sg*0.05,0,-1),palm=(-sg,0,0), elbow=r.wpos(s+"ForeArm")+Vector((sg*0.1,0.5,-0.3)))
        r.key_fingers(s,1,curl=0.25)
    print(c.name, {k:v for k,v in list(r.curl.items())[:3]})
w = bpy.data.worlds.new("w"); bpy.context.scene.world=w
w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.8,0.8,0.8,1)
fl=box("floor",(20,20,0.02),(0,0,-0.01),principled("fl",(0.5,0.5,0.5)))
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun",'SUN')); link(sun); sun.rotation_euler=(0.6,0.2,0.4); sun.data.energy=3
setup_render(1200, 700, 24)
add_camera((0,-6,1.0),(0,0,0.9),40)
bpy.context.scene.frame_set(1)
render(out+"_front.png")
cam=bpy.context.scene.camera; cam.location=(3,4,1.2); look_at(cam,(0,0,0.9)); render(out+"_back.png")
