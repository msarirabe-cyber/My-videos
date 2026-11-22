import bpy, sys, math, numpy as np
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts"); sys.path.insert(0,"/home/user/My-videos/mocap")
import rutil, mocap
from PIL import Image, ImageDraw
SCR="/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/"
for spec in sys.argv[1:]:
    c,a,b,n=spec.split(':'); a=float(a); b=float(b); n=int(n)
    bpy.ops.wm.open_mainfile(filepath="/home/user/My-videos/assets/characters/muscular_man/muscular_man_rigged.blend")
    arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    seq=mocap.Sequence(fps=30); seq.add(c,start=a,end=b); res=mocap.apply(arm,seq,start_frame=1,at=(0,0),heading=0)
    rutil.setup((200,280),6); rutil.sun(); rutil.ground()
    cam=rutil.cam((0,-5,1),(0,0,1),50); f0,f1=res.frames; ims=[]
    for i in range(n):
        f=int(f0+(f1-f0)*i/(n-1)); bpy.context.scene.frame_set(f); hp=arm.matrix_world@arm.pose.bones['mixamorig:Hips'].head
        rutil.look(cam,(hp.x+1.6,hp.y-3.2,1.3),(hp.x,hp.y,1.0)); p=SCR+"cs_tmp.png"; rutil.render(p,f)
        im=Image.open(p).convert('RGB'); ImageDraw.Draw(im).text((4,4),f"{a+(b-a)*i/(n-1):.1f}s",fill=(255,0,0)); ims.append(im)
    W=Image.new('RGB',(200*8,280*((n+7)//8)))
    for i,im in enumerate(ims): W.paste(im,((i%8)*200,(i//8)*280))
    W.save(SCR+f"clip_{c}.png")
