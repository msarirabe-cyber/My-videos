import bpy, addon_utils, math, sys, time
sys.path.insert(0,"/home/user/franz_work"); addon_utils.enable("cycles")
import lib_char as C, lib_people as P
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; coll=sc.collection
fn=P.make_franz(coll,"normal","FranzN"); C.place_on(fn,-1.6,0,0)
fs=P.make_franz(coll,"suit","FranzS"); C.place_on(fs,-0.55,0,0)
po=P.make_mrman(coll,"Police",(0.012,0.016,0.04),(0.012,0.016,0.04),1.78,"kepi",(0.008,0.011,0.03),solid=True); P.add_buttons_and_belt(po,coll,P.find_mesh(po,"Topmat")); P.make_collar(po,coll,(0.012,0.016,0.04),P.find_mesh(po,"Topmat")); C.place_on(po,0.55,0,0)
cm=P.make_mrman(coll,"Cameraman",(0.07,0.05,0.032),(0.035,0.032,0.03),1.70,"flatcap",(0.045,0.04,0.032),beard=False,solid=True); P.add_buttons_and_belt(cm,coll,P.find_mesh(cm,"Topmat"),n=4,brass=False,belt=False); C.place_on(cm,1.6,0,0)
dr,dp=P.make_dummy(coll); dr.location=(2.6,0.2,0)
sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=True
sc.render.resolution_x=1400; sc.render.resolution_y=700
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.6,0.65,0.7,1)
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); coll.objects.link(cam); sc.camera=cam
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun","SUN")); sun.data.energy=3; sun.rotation_euler=(0.8,0.2,0.5); coll.objects.link(sun)
def shot(loc,tgt,lens,fn,rx=1400,ry=700):
    sc.render.resolution_x=rx; sc.render.resolution_y=ry
    cam.location=loc; cam.data.lens=lens; cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=fn; bpy.ops.render.render(write_still=True)
shot((0.5,-7.5,1.0),(0.5,0,0.9),40,"/home/user/franz_work/t_line.png")
shot((-0.4,-1.0,1.7),(-0.55,0,1.62),60,"/home/user/franz_work/t_head_s.png",600,600)
shot((-0.1,0.9,1.5),(-0.55,0,1.3),35,"/home/user/franz_work/t_back_s.png",600,600)
shot((-1.4,-1.0,1.7),(-1.6,0,1.62),60,"/home/user/franz_work/t_head_n.png",600,600)
shot((0.75,-1.1,1.7),(0.55,0,1.64),55,"/home/user/franz_work/t_head_p.png",600,600)
shot((1.8,-1.1,1.65),(1.6,0,1.58),55,"/home/user/franz_work/t_head_c.png",600,600)
shot((-1.0,-0.8,1.45),(-0.55,0,1.35),35,"/home/user/franz_work/t_side_s.png",600,600)
bpy.ops.wm.save_as_mainfile(filepath="/home/user/franz_work/line.blend")
