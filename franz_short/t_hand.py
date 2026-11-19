import bpy, addon_utils, math, sys
sys.path.insert(0,"/home/user/franz_work"); addon_utils.enable("cycles")
import lib_char as C, lib_people as P
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; coll=sc.collection
po=P.make_mrman(coll,"Police",(0.012,0.016,0.04),(0.012,0.016,0.04),1.78,None,solid=True)
C.place_on(po,0,0,0)
arm=po["arm"]
P.fist(arm,"Left",1.0,sign=1); P.fist(arm,"Right",1.0,sign=-1)
fr=P.make_franz(coll,"normal","Fr"); C.place_on(fr,1.2,0,0)
P.fist(fr["arm"],"Left",1.0,sign=1); P.fist(fr["arm"],"Right",1.0,sign=-1)
sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.use_denoising=True
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.6,0.65,0.7,1)
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); coll.objects.link(cam); sc.camera=cam
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun","SUN")); sun.data.energy=3; sun.rotation_euler=(0.8,0.2,0.5); coll.objects.link(sun)
from PIL import Image
ims=[]
for i,(ch,side) in enumerate([(po,"Left"),(po,"Right"),(fr,"Left"),(fr,"Right")]):
    h=P.wpos(ch["arm"],C.pb(ch["arm"],side+"Hand"))
    out=Vector((1 if side=="Left" else -1,0,0))
    loc=h+out*0.35+Vector((0,-0.25,0.05)); cam.location=loc; cam.data.lens=50
    cam.rotation_euler=(h+Vector((0,0,-0.07))-loc).to_track_quat('-Z','Y').to_euler()
    sc.render.resolution_x=400; sc.render.resolution_y=400; sc.render.filepath=f"/home/user/franz_work/t_hand{i}.png"; bpy.ops.render.render(write_still=True)
    ims.append(Image.open(sc.render.filepath))
c=Image.new('RGB',(1600,400)); [c.paste(im,(i*400,0)) for i,im in enumerate(ims)]; c.save("/home/user/franz_work/t_hands.png")
