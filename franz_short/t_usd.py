import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath="/home/user/franz_work/assets/Eiffel_Tower.usdz")
bpy.context.view_layer.update()
ms=[o for o in bpy.data.objects if o.type=='MESH']
pts=[o.matrix_world@Vector(c) for o in ms for c in o.bound_box]
print("N",len(ms), "min",[round(min(p[i] for p in pts),3) for i in range(3)],"max",[round(max(p[i] for p in pts),3) for i in range(3)])
for o in bpy.data.objects: 
    if o.parent is None: print("root",o.name,o.type,tuple(o.scale),tuple(o.rotation_euler))
