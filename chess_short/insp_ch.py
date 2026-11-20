import bpy
for c in ['cool_man','mr_man_walking']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f'/home/user/My-videos/assets/characters/{c}/scene.gltf')
    for o in bpy.data.objects:
        if o.type=='MESH':
            sk=[k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else []
            print(c,o.name,len(o.data.vertices),[s.material.name for s in o.material_slots][:2],'SK',len(sk),sk[:60])
    a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    print(c,'BONES',[b.name for b in a.data.bones if any(k in b.name for k in ['Head','Eye','Jaw','eye','jaw','Neck'])])
