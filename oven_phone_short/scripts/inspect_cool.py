import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/user/My-videos/assets/characters/cool_man/scene.gltf')
for o in bpy.data.objects:
    print(o.type, o.name, [m.name for m in getattr(o.data,'materials',[]) if m] if o.type=='MESH' else '', len(o.data.vertices) if o.type=='MESH' else '')
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
print([b.name for b in arm.data.bones][:80])
