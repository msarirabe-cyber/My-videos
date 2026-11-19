import bpy, sys, addon_utils
sys.path.insert(0,"/home/user/franz_work"); addon_utils.enable("cycles")
import lib_char as C, lib_people as P
from mathutils import Vector
from PIL import Image
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--")+1])
sc=bpy.context.scene; frames=[int(x) for x in sys.argv[sys.argv.index("--")+2].split(",")]
off=Vector([float(x) for x in sys.argv[sys.argv.index("--")+3].split(",")]); tgt_name=sys.argv[sys.argv.index("--")+4]
cam=sc.camera; cam.constraints.clear(); cam.animation_data_clear(); cam.data.animation_data_clear(); cam.data.lens=35
sc.render.resolution_x=300; sc.render.resolution_y=400; sc.cycles.samples=6; sc.render.use_motion_blur=False
arm=bpy.data.objects[tgt_name]; ims=[]
for f in frames:
    sc.frame_set(f); c=P.wpos(arm,C.pb(arm,"Hips")); cam.location=c+off
    cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f"/tmp/claude-0/-home-user-My-videos/fce87d7e-0233-5ba1-a332-c9a0352b5bca/scratchpad/v{f}.png"; bpy.ops.render.render(write_still=True); ims.append(Image.open(sc.render.filepath))
c=Image.new("RGB",(300*len(ims),400)); [c.paste(im,(i*300,0)) for i,im in enumerate(ims)]; c.save("/tmp/claude-0/-home-user-My-videos/fce87d7e-0233-5ba1-a332-c9a0352b5bca/scratchpad/view.png")
