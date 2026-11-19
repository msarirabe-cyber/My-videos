import bpy, addon_utils, math, sys, time
sys.path.insert(0,"/home/user/franz_work"); addon_utils.enable("cycles")
from mathutils import Vector
import lib_set as L
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; t=time.time(); d=L.build_all(sc); print("BUILD s",round(time.time()-t,1))
sc.render.engine='CYCLES'; sc.cycles.samples=32; sc.cycles.use_denoising=True
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=0.15
sc.render.resolution_x=540; sc.render.resolution_y=960
cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_end=9000
from PIL import Image
ims=[]
for i,(loc,tgt,lens) in enumerate([((0,-36.5,59),(0,-600,0),24),((-3,-39,59.5),(700,-1100,10),30),((0,-60,95),(0,700,0),26),((200,-700,140),(0,0,120),24)]):
    cam.location=loc; cam.data.lens=lens; cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f"/home/user/franz_work/t_paris{i}.png"; t=time.time(); bpy.ops.render.render(write_still=True); print("render",i,round(time.time()-t,1)); ims.append(Image.open(sc.render.filepath))
c=Image.new('RGB',(4*360,640)); [c.paste(im.resize((360,640)),(i*360,0)) for i,im in enumerate(ims)]; c.save("/home/user/franz_work/t_paris.png")
