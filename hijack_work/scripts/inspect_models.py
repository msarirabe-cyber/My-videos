import bpy,sys
bpy.ops.wm.read_factory_settings(use_empty=True)
for p in sys.argv[sys.argv.index('--')+1:]:
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    new=[o for o in bpy.data.objects if o not in before]
    print('==',p)
    for o in new:
        if o.type=='MESH':
            print(o.name, len(o.data.vertices), [m.name for m in o.data.materials], o.dimensions[:])
        elif o.type=='ARMATURE': print('ARM',o.name,len(o.data.bones),[b.name for b in o.data.bones][:70])
    acts=[a.name for a in bpy.data.actions]; print('actions',acts)
