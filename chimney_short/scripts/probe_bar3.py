import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath="/home/user/My-videos/assets/buildings/building_interior_effect/source/maya2sketchfab.fbx")
for m in bpy.data.materials:
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image: print(m.name, n.image.filepath, n.image.size[:])
