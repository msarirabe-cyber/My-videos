import bpy, sys, numpy as np
from mathutils import Vector
p=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
if p.endswith('.usdz'): bpy.ops.wm.usd_import(filepath=p)
else: bpy.ops.import_scene.fbx(filepath=p)
ms=[o for o in bpy.data.objects if o.type=='MESH']
bpy.context.view_layer.update()
lo=np.array([1e9]*3); hi=-lo
tot=0
for o in ms:
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]; a=np.array(bb); lo=np.minimum(lo,a.min(0)); hi=np.maximum(hi,a.max(0)); tot+=len(o.data.polygons)
print('OBJS',len(bpy.data.objects),'MESHES',len(ms),'POLYS',tot)
print('BBOX',lo.round(2),hi.round(2),'SIZE',(hi-lo).round(2))
print('MATS',len(bpy.data.materials),[m.name for m in bpy.data.materials][:40])
print('IMGS',len(bpy.data.images))
big=sorted(ms,key=lambda o:-len(o.data.polygons))[:25]
for o in big:
    a=np.array([o.matrix_world@Vector(c) for c in o.bound_box]); print('  ',o.name,len(o.data.polygons),a.min(0).round(2),a.max(0).round(2),[s.material.name if s.material else None for s in o.material_slots][:4])
