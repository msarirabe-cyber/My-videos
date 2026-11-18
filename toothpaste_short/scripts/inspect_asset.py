import bpy, sys, os
from mathutils import Vector
path = sys.argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
ext = os.path.splitext(path)[1].lower()
if ext == '.fbx': bpy.ops.import_scene.fbx(filepath=path)
elif ext in ('.gltf','.glb'): bpy.ops.import_scene.gltf(filepath=path)
elif ext in ('.usdc','.usdz','.usd'): bpy.ops.wm.usd_import(filepath=path)
elif ext == '.obj': bpy.ops.wm.obj_import(filepath=path)
print("=== ", path)
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
bpy.context.view_layer.update()
for o in bpy.data.objects:
    extra = ''
    if o.type == 'MESH':
        dg = bpy.context.evaluated_depsgraph_get()
        for c in o.evaluated_get(dg).bound_box:
            w = o.matrix_world @ Vector(c); mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
        extra = f"verts={len(o.data.vertices)} mats={[m.name for m in o.data.materials if m]} mods={[m.type for m in o.modifiers]}"
    if o.type == 'ARMATURE':
        extra = f"bones={len(o.data.bones)} " + ",".join(b.name for b in o.data.bones)[:1500]
    print(o.type, repr(o.name), 'parent=', o.parent.name if o.parent else None, extra)
print("BBOX", tuple(round(v,3) for v in mn), tuple(round(v,3) for v in mx))
for a in bpy.data.actions: print("ACTION", a.name, tuple(a.frame_range))
