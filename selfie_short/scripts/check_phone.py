"""count hand vertices inside the phone body on every frame (both hands)"""
import sys; sys.path.insert(0,'/home/user/My-videos/selfie_short/scripts')
import bpy, numpy as np
from sets import hand_verts_idx
blend=sys.argv[-3]; f0,f1=int(sys.argv[-2]),int(sys.argv[-1])
bpy.ops.wm.open_mainfile(filepath=blend)
s=bpy.context.scene; ph=bpy.data.objects['Phone']
body=[o for o in bpy.data.objects if o.type=='MESH' and o.data.materials and o.data.materials[0].name.startswith('Bodymat_1')][0]
arm=[m.object for m in body.modifiers if m.type=='ARMATURE'][0]
idx={sd:hand_verts_idx(body,arm,sd,0.2) for sd in ('Left','Right')}
hx,hy,hz=0.037,0.078,0.0042
dg=bpy.context.evaluated_depsgraph_get(); bad=[]
for f in range(f0,f1+1):
    s.frame_set(f); e=body.evaluated_get(dg); me=e.to_mesh()
    co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); mw=np.array(e.matrix_world); e.to_mesh_clear()
    Pi=np.array(ph.matrix_world.inverted())
    for sd,ix in idx.items():
        q=(co[ix]@mw[:3,:3].T+mw[:3,3])@Pi[:3,:3].T+Pi[:3,3]
        ins=(np.abs(q[:,0])<hx)&(np.abs(q[:,1])<hy)&(np.abs(q[:,2])<hz)
        if ins.any():
            depth=np.minimum.reduce([hx-np.abs(q[ins,0]),hy-np.abs(q[ins,1]),hz-np.abs(q[ins,2])]).max()
            bad.append((f,sd,int(ins.sum()),round(depth*1000,1), 'front' if q[ins,2].mean()>0 else 'back'))
print('PHONE HITS',len(bad)); [print('H',b) for b in bad[:40]]
