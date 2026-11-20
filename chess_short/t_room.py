import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath='/home/user/My-videos/assets/buildings/throne_room/Throne_room.usdz')
dg=bpy.context.evaluated_depsgraph_get()
ms=[o for o in bpy.data.objects if o.type=='MESH']
def bvh(objs):
    vs=[];fs=[]
    for o in objs:
        m=o.data; off=len(vs); vs+=[o.matrix_world@v.co for v in m.vertices]; fs+=[tuple(i+off for i in p.vertices) for p in m.polygons]
    return BVHTree.FromPolygons(vs,fs)
arch=[o for o in ms if o.name in ('Object_13','Object_14','Object_15','Object_16','Object_17','Object_18','Object_19','Object_20')]
B=bvh(arch)
# floor heights along the centre line
for y in np.arange(-18,16,1.0):
    h=B.ray_cast(Vector((0,y,20)),Vector((0,0,-1)))
    print('Y',y, None if h[0] is None else round(h[0].z,3))
for x in np.arange(-3,3.1,0.5):
    h=B.ray_cast(Vector((x,12.2,20)),Vector((0,0,-1))); print('X',x,None if h[0] is None else round(h[0].z,3))
for o in ms:
    m=o.data; a=np.array([list(o.matrix_world@v.co) for v in m.vertices]); print(o.name,len(m.polygons),a.min(0).round(2),a.max(0).round(2))
print('----below balcony')
B2=bvh([o for o in ms if o.name in ('Object_13','Object_14','Object_15','Object_16','Object_17','Object_18','Object_19','Object_20')])
for y in np.arange(11.0,15.6,0.25):
    row=[]
    for x in np.arange(-3,3.01,0.5):
        h=B2.ray_cast(Vector((x,y,6.0)),Vector((0,0,-1))); row.append('%5.2f'%h[0].z if h[0] else '  -  ')
    print('ROW y=%5.2f'%y,' '.join(row))
for o in ms:
    if o.name in ('Object_19','Object_20','Object_13'):
        m=o.data; a=np.array([list(o.matrix_world@v.co) for v in m.vertices]); sel=a[a[:,1]>11]; print('PART',o.name,len(sel),sel.min(0).round(2) if len(sel) else '', sel.max(0).round(2) if len(sel) else '')
