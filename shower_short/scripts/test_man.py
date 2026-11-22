import bpy, sys, math, numpy as np
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts"); sys.path.insert(0,"/home/user/My-videos/mocap")
import rutil, mocap
SCR="/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/"
src=sys.argv[1]; tag=sys.argv[2]; clips=sys.argv[3].split(',')
from PIL import Image
for clip in clips:
    bpy.ops.wm.open_mainfile(filepath=src)
    arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    seq=mocap.Sequence(fps=30)
    c,a,b=(clip.split(':')+[None,None])[:3]
    seq.add(c,start=float(a or 0.2),end=float(b) if b else None)
    res=mocap.apply(arm,seq,start_frame=1,at=(0,0),heading=0)
    obs=[]
    if c.startswith('sit'):
        ch=mocap.fit_chair(arm,res,None); obs=ch; mocap.fix_hands(arm,res,ch)
    rep=mocap.check(arm,res,obstacles=obs,every=3,verbose=False)
    print("CHECK",clip,{k:(v if not isinstance(v,(list,dict)) or len(str(v))<300 else str(v)[:300]) for k,v in rep.items()})
    rutil.setup((300,400),8); rutil.sun(); rutil.ground()
    f0,f1=res.frames; n=8; ims=[]
    cam=rutil.cam((0,-5,1),(0,0,1),50)
    for i in range(n):
        f=int(f0+(f1-f0)*i/(n-1)); bpy.context.scene.frame_set(f)
        hp=arm.matrix_world@arm.pose.bones['mixamorig:Hips'].head
        ang=math.radians(-60 if i%2==0 else 60)
        rutil.look(cam,(hp.x+3.6*math.sin(ang),hp.y-3.6*math.cos(ang),1.3),(hp.x,hp.y,0.95))
        p=SCR+f"t_{tag}_{c}_{i}.png"; rutil.render(p,f); ims.append(Image.open(p))
    W=Image.new('RGB',(300*4,400*2))
    for i,im in enumerate(ims): W.paste(im,((i%4)*300,(i//4)*400))
    W.save(SCR+f"sheet_{tag}_{c}.png")
