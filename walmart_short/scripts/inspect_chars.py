import bpy, sys
R="/home/user/My-videos/"
def imp(p):
    before=set(bpy.data.objects)
    if p.endswith(('.gltf','.glb')): bpy.ops.import_scene.gltf(filepath=p)
    else: bpy.ops.import_scene.fbx(filepath=p)
    return [o for o in bpy.data.objects if o not in before]
bpy.ops.wm.read_factory_settings(use_empty=True)
for name,p in [("cool",R+"assets/characters/cool_man/scene.gltf"),("fool",R+"assets/characters/the_fool/source/The Fool Character Model.fbx"),("dancer",R+"assets/characters/dancer_girl/source/Wave Hip Hop Dance (1).fbx"),("boy","/root/work/boy/source/saeedd.glb")]:
    new=imp(p)
    print("=====",name)
    for o in new:
        info=""
        if o.type=='MESH':
            info=f"verts={len(o.data.vertices)} mats={[m.name for m in o.data.materials if m]} sk={[k.name for k in o.data.shape_keys.key_blocks][:60] if o.data.shape_keys else None}"
        if o.type=='ARMATURE':
            info=f"bones={len(o.data.bones)} "+",".join(b.name for b in o.data.bones)
        print(o.type,o.name,info)
    for o in new: bpy.data.objects.remove(o)
