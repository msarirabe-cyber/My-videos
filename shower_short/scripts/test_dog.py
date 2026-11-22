import bpy, sys, math, numpy as np
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
import rutil, dog
from PIL import Image
SCR="/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/"
mode=sys.argv[1]
bpy.ops.wm.open_mainfile(filepath="/home/user/My-videos/assets/animals/german_shepherd/german_shepherd_rigged.blend")
arm=bpy.data.objects['DogRig']; meshes=[o for o in bpy.data.objects if o.type=='MESH']
d=dog.Dog(arm,seed=1)
if mode=='walk':
    n=120; tr=dog.Track(n); tr.path([(0,0,0),(15,0,-0.1),(100,0,-3.2),(119,0,-3.9)]); tr.key('pant',[(0,1),(119,1)])
elif mode=='trot':
    n=90; tr=dog.Track(n); tr.path([(0,0,0),(89,0,-7.2)],sigma=1)
elif mode=='sit':
    n=150; tr=dog.Track(n); tr.path([(0,0,0),(50,0,-1.6),(60,0,-1.7),(149,0,-1.7)]); tr.key('sit',[(65,0),(95,1),(149,1)]); tr.key('pant',[(90,0),(110,1)]); tr.key('sniff',[(0,1),(30,1),(50,0)])
d.animate(tr,1)
rep=dog.check(arm,meshes,1,n,contact=d.contact); print("DOGCHECK",mode,rep, "speed max",d.info['speed'].max().round(2),"dropf",d.info['drop_f'].max().round(3),"droph",d.info['drop_h'].max().round(3))
rutil.setup((360,300),8); rutil.sun(); rutil.ground()
cam=rutil.cam((3,0,0.5),(0,0,0.4),50); ims=[]
fr=[int(1+(n-1)*i/11) for i in range(12)] if mode!='walk' else list(range(40,64,2))
for i,f in enumerate(fr):
    bpy.context.scene.frame_set(f); p=arm.matrix_world@arm.pose.bones['spine2'].head
    rutil.look(cam,(p.x+2.3,p.y-0.9,0.55),(p.x,p.y,0.38))
    rutil.render(SCR+f"d_{i}.png",f); ims.append(Image.open(SCR+f"d_{i}.png").copy())
W=Image.new('RGB',(360*4,300*3))
for i,im in enumerate(ims): W.paste(im,((i%4)*360,(i//4)*300))
W.save(SCR+f"dog_{mode}.png")
