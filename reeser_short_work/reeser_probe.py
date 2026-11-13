import bpy, sys, os
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
f=sys.argv[-1]; bpy.ops.wm.usd_import(filepath=f)
bpy.context.view_layer.update()
lo=Vector((1e9,)*3); hi=-lo
for o in bpy.data.objects:
    if o.type!='MESH': continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    l=Vector((min(p.x for p in bb),min(p.y for p in bb),min(p.z for p in bb))); h=Vector((max(p.x for p in bb),max(p.y for p in bb),max(p.z for p in bb)))
    lo=Vector(map(min,lo,l)); hi=Vector(map(max,hi,h))
    print('M',o.name,len(o.data.vertices),[m.name for m in o.data.materials][:4],tuple(round(c,2) for c in l),tuple(round(c,2) for c in h))
print('ALL',tuple(round(c,2) for c in lo),tuple(round(c,2) for c in hi), 'nmesh', sum(o.type=='MESH' for o in bpy.data.objects))
