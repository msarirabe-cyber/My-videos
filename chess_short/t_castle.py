import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath='/home/user/My-videos/assets/buildings/bellver_castle/Bellver_castle.usdz')
ms=[o for o in bpy.data.objects if o.type=='MESH']
vs=[];fs=[]
for o in ms:
    m=o.data; off=len(vs); vs+=[o.matrix_world@v.co for v in m.vertices]; fs+=[tuple(i+off for i in p.vertices) for p in m.polygons]
B=BVHTree.FromPolygons(vs,fs)
print('PARENTS',[ (o.name,o.parent.name if o.parent else None, tuple(round(x,3) for x in o.matrix_world.to_scale())) for o in ms][:3])
for y in np.arange(-24,26,2.0):
    row=[]
    for x in np.arange(-22,24,2.0):
        h=B.ray_cast(Vector((x,y,60)),Vector((0,0,-1))); row.append('%3d'%round(h[0].z) if h[0] else ' - ')
    print('ROW %4d'%y,''.join(row))
