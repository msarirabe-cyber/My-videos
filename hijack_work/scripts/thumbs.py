import bpy,sys,os,math
from mathutils import Vector
sys.path.insert(0,'/home/user/My-videos/mocap/examples'); import scene_utils as su
out='/tmp/claude-0/-home-user-My-videos/717fa1f8-9a83-51f2-adb9-788ae5b3ed10/scratchpad/thumbs'; os.makedirs(out,exist_ok=True)
for p in sys.argv[sys.argv.index('--')+1:]:
    su.clear(); cam=su.stage(res=(400,400),samples=8)
    before=set(bpy.data.objects)
    if p.endswith('usdz'): bpy.ops.wm.usd_import(filepath=p)
    else: bpy.ops.import_scene.gltf(filepath=p)
    new=[o for o in bpy.data.objects if o not in before and o.type=='MESH']
    bpy.context.view_layer.update()
    import numpy as np
    pts=np.array([o.matrix_world@Vector(c) for o in new for c in o.bound_box])
    lo,hi=pts.min(0),pts.max(0); c=(lo+hi)/2; r=np.linalg.norm(hi-lo)/2
    print(os.path.basename(p),'size',hi-lo, 'nmesh',len(new))
    su.aim(cam,c,r*2.6,30,20,40); cam.data.clip_end=r*20
    bpy.data.objects['Floor'].location.z=lo[2]
    bpy.context.scene.render.filepath=f'{out}/{os.path.basename(p)}.png'
    bpy.ops.render.render(write_still=True)
