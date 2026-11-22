import bpy, sys, mathutils
R="/home/user/My-videos/assets/"
def stats(tag):
    print("==",tag)
    for o in bpy.data.objects:
        if o.type=='MESH':
            bb=[o.matrix_world@mathutils.Vector(c) for c in o.bound_box]
            mn=[min(v[i] for v in bb) for i in range(3)]; mx=[max(v[i] for v in bb) for i in range(3)]
            print(o.name, len(o.data.vertices), [round(x,2) for x in mn],[round(x,2) for x in mx], [m.name for m in o.data.materials][:4], list(o.data.shape_keys.key_blocks.keys())[:5] if o.data.shape_keys else '')
        elif o.type=='ARMATURE':
            print("ARM",o.name,len(o.data.bones),[b.name for b in o.data.bones][:80])
        else: print(o.type,o.name)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=R+"characters/muscular_man/source/Surprised_Stretch_0418080342_texture_obj/Surprised_Stretch_0418080342_texture.obj")
stats("man")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=R+"animals/german_shepherd/German_Shepherd.usdz")
stats("dog")
print([ (i.name,i.size[:]) for i in bpy.data.images])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=R+"characters/mr_man_walking/scene.gltf")
stats("mrman")
