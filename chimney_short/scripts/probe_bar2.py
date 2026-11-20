import bpy, sys, numpy as np
sys.path.insert(0, "/home/user/My-videos/mocap/examples"); import scene_utils as su
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath="/home/user/My-videos/assets/buildings/building_interior_effect/source/maya2sketchfab.fbx")
bpy.context.view_layer.update()
for o in bpy.data.objects:
    print(o.name, o.type, o.parent.name if o.parent else None, tuple(round(v,3) for v in o.rotation_euler), tuple(round(v,3) for v in o.scale))
    if o.type=='MESH':
        lo, hi = su.mesh_bounds([o]); print("    ", lo.round(3), hi.round(3))
