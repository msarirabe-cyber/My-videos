import bpy, sys, os
import numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
d=sys.argv[-1]; fbx=[os.path.join(d,'source',f) for f in os.listdir(os.path.join(d,'source'))][0]
bpy.ops.import_scene.fbx(filepath=fbx)
body=[o for o in bpy.data.objects if o.type=='MESH'][0]; me=body.data; uv=me.uv_layers.active.data
gi={g.name:g.index for g in body.vertex_groups}
for gname in ('LeftArm','LeftShoulder','LeftForeArm','LeftFoot','LeftToeBase','Spine2'):
    idx=gi[gname]; vs={v.index for v in me.vertices if any(g.group==idx and g.weight>0.5 for g in v.groups)}
    U=np.array([uv[l.index].uv[:] for l in me.loops if l.vertex_index in vs])
    if len(U)==0: continue
    U[:,1]=1-U[:,1]
    # cluster into islands by coarse grid
    H,_=np.histogramdd(U,bins=(20,20),range=((0,1),(0,1)))
    cells=np.argwhere(H>3)
    print(gname,len(U),'cells(x,y):',[(round(c[0]/20,2),round(c[1]/20,2)) for c in cells][:30])
