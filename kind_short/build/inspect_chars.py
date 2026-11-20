import bpy, sys
for p in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if p.endswith('.usdz'): bpy.ops.wm.usd_import(filepath=p)
    else: bpy.ops.import_scene.gltf(filepath=p)
    print('=====', p)
    for o in bpy.data.objects:
        d = o.dimensions
        extra = ''
        if o.type == 'MESH':
            extra = f"v={len(o.data.vertices)} mats={[m.name if m else None for m in o.data.materials]} sk={[k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else None} vg={len(o.vertex_groups)}"
        if o.type == 'ARMATURE':
            extra = f"bones={len(o.data.bones)}"
        print(o.type, repr(o.name), 'parent=', o.parent.name if o.parent else None, 'dim=%.2f %.2f %.2f' % tuple(d), 'loc=%.2f %.2f %.2f' % tuple(o.matrix_world.translation), extra)
    for m in bpy.data.materials:
        if m.use_nodes:
            print('MAT', m.name, [(n.type, n.image.name if n.type=='TEX_IMAGE' and n.image else '') for n in m.node_tree.nodes])
    print('actions', [a.name for a in bpy.data.actions])
