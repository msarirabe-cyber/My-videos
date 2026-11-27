import bpy
import os as _os; REPO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
A=REPO + '/assets/characters/'
bpy.ops.wm.read_factory_settings(use_empty=True)
for p in ['dancer_girl/source/Wave Hip Hop Dance (1).fbx','teen_boy/source/protagonist.fbx']:
    before=set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=A+p)
    new=[o for o in bpy.data.objects if o not in before]
    print('=====',p)
    for o in new:
        print(o.name,o.type,o.parent.name if o.parent else None, tuple(round(v,3) for v in o.dimensions), [m.name for m in o.data.materials] if o.type=='MESH' else '', len(o.data.vertices) if o.type=='MESH' else '')
        if o.type=='ARMATURE': print([b.name for b in o.data.bones])
        if o.type=='MESH' and o.data.shape_keys: print('  keys',[k.name for k in o.data.shape_keys.key_blocks][:60])
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=A+'cool_man/scene.gltf')
new=[o for o in bpy.data.objects if o not in before]
print('===== cool_man')
for o in new:
    print(o.name,o.type,o.parent.name if o.parent else None,[m.name for m in o.data.materials] if o.type=='MESH' else '', len(o.data.vertices) if o.type=='MESH' else '')
    if o.type=='MESH' and o.data.shape_keys: print('  keys',[k.name for k in o.data.shape_keys.key_blocks][:60])
for m in bpy.data.materials:
    imgs=[n.image.name for n in (m.node_tree.nodes if m.use_nodes else []) if n.type=='TEX_IMAGE' and n.image]
    print('MAT',m.name,imgs)
