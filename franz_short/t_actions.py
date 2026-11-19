import bpy, addon_utils, sys, math
sys.path.insert(0,"/home/user/franz_work"); addon_utils.enable("cycles")
import lib_char as C
from mathutils import Vector
from PIL import Image, ImageDraw
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
ch=C.import_char("assets/cool_man/scene.gltf",1.75,"F")
sc.render.engine='CYCLES'; sc.cycles.samples=6; sc.cycles.use_denoising=True; sc.render.resolution_x=200; sc.render.resolution_y=300
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.7,0.7,0.7,1)
cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera=cam
ims=[]
for act, frames in (("shakehand",[2,15,30,45,60,75,90,104]),("walking",[1,5,9,13,17,21,25,28])):
    C.set_action(ch["arm"], act, 1)
    for f in frames:
        sc.frame_set(f); bpy.context.view_layer.update()
        hips=ch["arm"].matrix_world @ [p for p in ch["arm"].pose.bones if "Hips" in p.name][0].head
        cam.location=hips+Vector((2.2,-2.6,0.3)); cam.data.lens=35
        cam.rotation_euler=(hips-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=f"/home/user/franz_work/t_act_{act}_{f}.png"; bpy.ops.render.render(write_still=True)
        im=Image.open(sc.render.filepath).convert("RGB"); ImageDraw.Draw(im).text((4,4),f"{act} {f} hips {hips.x:.2f},{hips.y:.2f}",fill=(0,0,0)); ims.append(im)
c=Image.new("RGB",(8*200,2*300)); [c.paste(im,((i%8)*200,(i//8)*300)) for i,im in enumerate(ims)]; c.save("/tmp/claude-0/-home-user-My-videos/fce87d7e-0233-5ba1-a332-c9a0352b5bca/scratchpad/actions.png")
