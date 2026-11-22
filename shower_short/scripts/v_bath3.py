import sys; sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
from set_view import *
import numpy as np
fresh()
root=sets.load_bathroom()
t=bpy.data.objects['bath_misc_vb_kerami1']; me=t.data
print("TOILET verts",len(me.vertices),"polys",len(me.polygons),[a.name for a in me.attributes],[m.name for m in me.materials], [u.name for u in me.uv_layers], [c.name for c in me.color_attributes])
co=np.array([v.co for v in me.vertices]); print("unique verts",len(np.unique(np.round(co,4),axis=0)))
cent=np.array([p.center for p in me.polygons]); print("unique poly centers",len(np.unique(np.round(cent,4),axis=0)))
c=bpy.data.objects[root['ceiling']]; me=c.data
print("CEIL verts",len(me.vertices),"polys",len(me.polygons),[a.name for a in me.attributes],[m.name for m in me.materials])
cent=np.array([p.center for p in me.polygons]); print("unique poly centers",len(np.unique(np.round(cent,4),axis=0)))
for p in list(me.polygons)[:12]: print(p.material_index, np.round(p.center,2), np.round(p.normal,2), round(p.area,3))
bpy.context.scene.render.resolution_x=640;bpy.context.scene.render.resolution_y=480
L=[light((0,y,2.2),25) for y in (-0.8,0.9)]
shot("bt_a",(0.3,-0.9,1.3),(-0.8,-0.1,0.4),20)
ov=bpy.data.materials.new("ov"); ov.use_nodes=True
bpy.context.view_layer.material_override=ov
shot("bt_b",(0.3,-0.9,1.3),(-0.8,-0.1,0.4),20)
