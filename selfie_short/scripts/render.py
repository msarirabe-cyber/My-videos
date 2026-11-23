"""render.py <scene> <f0> <f1> <w> <h> <samples> <outdir> [max_seconds]  - skips frames already rendered"""
import sys, os, time; sys.path.insert(0,'/home/user/My-videos/selfie_short/scripts')
import bpy
a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
scene,f0,f1,w,h,spp,out=a[0],int(a[1]),int(a[2]),int(a[3]),int(a[4]),int(a[5]),a[6]
maxs=float(a[7]) if len(a)>7 else 1e9
step=int(a[8]) if len(a)>8 else 1
bpy.ops.wm.open_mainfile(filepath=f'/home/user/My-videos/selfie_short/blend/{scene.split("_")[0]}.blend')
import cams
s=bpy.context.scene
cam=cams.get_cam(); getattr(cams,scene)(cam)
s.render.resolution_x,s.render.resolution_y=w,h; s.cycles.samples=spp; s.render.use_motion_blur=False
s.cycles.use_denoising=True
os.makedirs(out,exist_ok=True)
t0=time.time(); n=0
for f in range(f0,f1+1,step):
    p=f'{out}/{scene}_{f:04d}.png'
    if os.path.exists(p): continue
    if time.time()-t0>maxs: print('STOPPED at',f); break
    s.frame_set(f); s.render.filepath=p; bpy.ops.render.render(write_still=True); n+=1
print('RENDERED',n,'frames in',round(time.time()-t0),'s')
