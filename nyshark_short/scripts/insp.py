import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
def imp(f):
    before=set(bpy.data.objects)
    if f.endswith('fbx'): bpy.ops.import_scene.fbx(filepath=f)
    elif f.endswith('glb'): bpy.ops.import_scene.gltf(filepath=f)
    else:
        with bpy.data.libraries.load(f) as (s,d): d.objects=s.objects
        for o in d.objects:
            if o: bpy.context.scene.collection.objects.link(o)
    new=[o for o in bpy.data.objects if o not in before]
    for o in new:
        print(f.split('/')[-1], o.name, o.type, tuple(round(x,3) for x in o.dimensions), len(o.data.vertices) if o.type=='MESH' else '', [s.material.name for s in o.material_slots if s.material] if o.type=='MESH' else '', o.data.shape_keys and len(o.data.shape_keys.key_blocks) if o.type=='MESH' else '')
    for a in bpy.data.actions: print('ACTION',a.name,a.frame_range)
    return new
for f in sys.argv[sys.argv.index('--')+1:]: imp(f)
