import bpy, numpy as np, math
bpy.ops.wm.open_mainfile(filepath='/home/user/My-videos/assets/characters/makehuman_man/makehuman_man.blend')
rig = bpy.data.objects['Human.rig']; body = bpy.data.objects['Human']
dg = bpy.context.evaluated_depsgraph_get()
def verts(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh()
    a = np.array([o.matrix_world @ v.co for v in m.vertices]); e.to_mesh_clear(); return a
base = verts(body)
face = [b.name for b in rig.data.bones if any(b.name.startswith(p) for p in ('jaw','eye','orbic','oculi','oris','levator','risorius','temporalis','special','tongue'))]
for n in face:
    pb = rig.pose.bones[n]; pb.rotation_mode='XYZ'
    res=[]
    for ax in range(3):
        r=[0,0,0]; r[ax]=math.radians(15); pb.rotation_euler=r; bpy.context.view_layer.update()
        d = verts(body)-base; L=np.linalg.norm(d,axis=1); i=L.argmax()
        res.append((round(L.max()*1000,1), [round(x*1000,1) for x in d[i]]))
    pb.rotation_euler=(0,0,0)
    h = rig.matrix_world @ rig.data.bones[n].head_local
    print('BONE', n, [round(x,3) for x in h], res, 'nverts>1mm', int((L>0.001).sum()))
bpy.context.view_layer.update()
