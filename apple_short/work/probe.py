import bpy, sys, mathutils
bpy.ops.wm.read_factory_settings(use_empty=True)
p = sys.argv[1]
if p.endswith('.usdc') or p.endswith('.usdz'): bpy.ops.wm.usd_import(filepath=p)
else: bpy.ops.import_scene.gltf(filepath=p)
dg = bpy.context.evaluated_depsgraph_get()
mn = mathutils.Vector((1e9,)*3); mx = -mn
nm = 0; nf = 0
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        nm += 1; nf += len(o.data.polygons)
        for c in o.bound_box:
            w = o.matrix_world @ mathutils.Vector(c); mn = mathutils.Vector(map(min, mn, w)); mx = mathutils.Vector(map(max, mx, w))
print('meshes', nm, 'faces', nf, 'bbox', tuple(round(x,2) for x in mn), tuple(round(x,2) for x in mx))
if nm < 40:
    for o in bpy.context.scene.objects: print(o.type, o.name, o.parent.name if o.parent else '-', len(o.data.polygons) if o.type=='MESH' else '', [m.name for m in o.data.materials] if o.type=='MESH' else '')
for a in bpy.data.actions: print('ACTION', a.name, tuple(a.frame_range))
for o in bpy.context.scene.objects:
    if o.type == 'ARMATURE': print('BONES', len(o.data.bones), [b.name for b in o.data.bones][:80])
print('mats', len(bpy.data.materials), [m.name for m in bpy.data.materials][:30])
