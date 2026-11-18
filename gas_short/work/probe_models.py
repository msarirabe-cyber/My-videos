import bpy, sys
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
for name, path, kind in [("cool","assets/cool_man/scene.gltf","gltf"),("mr","assets/mr_man/scene.gltf","gltf"),("dancer","assets/dancer/source/Wave Hip Hop Dance (1).fbx","fbx")]:
    clear()
    if kind=="gltf": bpy.ops.import_scene.gltf(filepath=path)
    else: bpy.ops.import_scene.fbx(filepath=path)
    print("=====", name)
    for o in bpy.data.objects:
        print(o.type, o.name, tuple(round(v,3) for v in o.dimensions), "parent=", o.parent.name if o.parent else None, "scale", tuple(round(v,3) for v in o.scale))
        if o.type=="ARMATURE":
            print("  bones:", len(o.data.bones), [b.name for b in o.data.bones][:70])
        if o.type=="MESH":
            print("  mats:", [m.name for m in o.data.materials if m], "verts", len(o.data.vertices))
    for a in bpy.data.actions:
        print("  action", a.name, tuple(a.frame_range))
