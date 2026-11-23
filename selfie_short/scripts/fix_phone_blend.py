"""post-pass on a saved blend: any frame where hand skin is inside the phone -> move the phone along its
normal by the smallest amount that clears it (exact same test as check_phone.py); save."""
import sys; sys.path.insert(0,'/home/user/My-videos/selfie_short/scripts')
import bpy, numpy as np
from mathutils import Vector
from sets import hand_verts_idx
blend=sys.argv[-3]; f0,f1=int(sys.argv[-2]),int(sys.argv[-1])
bpy.ops.wm.open_mainfile(filepath=blend)
s=bpy.context.scene; ph=bpy.data.objects['Phone']
body=[o for o in bpy.data.objects if o.type=='MESH' and o.data.materials and o.data.materials[0].name.startswith('Bodymat_1')][0]
arm=[m.object for m in body.modifiers if m.type=='ARMATURE'][0]
idx=[hand_verts_idx(body,arm,sd,0.2) for sd in ('Left','Right')]
hx,hy,hz=0.0375,0.0785,0.0045
dg=bpy.context.evaluated_depsgraph_get(); fixed=[]
for f in range(f0,f1+1):
    s.frame_set(f); e=body.evaluated_get(dg); me=e.to_mesh()
    co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); mw=np.array(e.matrix_world); e.to_mesh_clear()
    Pi=np.array(ph.matrix_world.inverted())
    q=np.concatenate([(co[ix]@mw[:3,:3].T+mw[:3,3])@Pi[:3,:3].T+Pi[:3,3] for ix in idx])
    q=q[(np.abs(q[:,0])<hx)&(np.abs(q[:,1])<hy)]
    if not (np.abs(q[:,2])<hz).any(): continue
    for d in sorted(np.arange(-0.08,0.0801,0.0005),key=abs):
        if not (np.abs(q[:,2]-d)<hz).any(): break
    ph.location=ph.matrix_world@Vector((0,0,float(d))); ph.keyframe_insert('location',frame=f); fixed.append((f,round(d*100,2)))
print('FIXED',fixed)
bpy.ops.wm.save_mainfile()
