import bpy, addon_utils, math, sys
sys.path.insert(0,"/home/user/franz_work"); addon_utils.enable("cycles")
import lib_char as C, lib_people as P
from mathutils import Vector, Quaternion
from PIL import Image
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; coll=sc.collection
po=P.make_mrman(coll,"P",(0.3,0.3,0.3),(0.1,0.1,0.1),1.78,None,solid=True); C.place_on(po,0,0,0); arm=po["arm"]
sc.render.engine='CYCLES'; sc.cycles.samples=8; sc.cycles.use_denoising=True; sc.render.resolution_x=300; sc.render.resolution_y=300
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.7,0.7,0.7,1)
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); coll.objects.link(cam); sc.camera=cam
ims=[]
variants=[("X",1),("X",-1),("Y",1),("Y",-1),("Z",1),("Z",-1)]
for i,(ax,sg) in enumerate(variants):
    P.fist(arm,"Right",1.0,sign=-1,thumb=(0,0,0))
    v={"X":(1,0,0),"Y":(0,1,0),"Z":(0,0,1)}[ax]
    for k,a in enumerate((30,35,30)):
        b=C.pb(arm,f"RightHandThumb{k+1}"); b.rotation_quaternion=b.rotation_quaternion@Quaternion(v,math.radians(sg*a))
    bpy.context.view_layer.update()
    h=P.wpos(arm,C.pb(arm,"RightHand")); loc=h+Vector((-0.25,-0.3,0.0)); cam.location=loc; cam.data.lens=50
    cam.rotation_euler=(h+Vector((0,0,-0.08))-loc).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f"/home/user/franz_work/t_th{i}.png"; bpy.ops.render.render(write_still=True); ims.append(Image.open(sc.render.filepath))
c=Image.new('RGB',(1800,300)); [c.paste(im,(i*300,0)) for i,im in enumerate(ims)]; c.save("/home/user/franz_work/t_thumbs.png")
