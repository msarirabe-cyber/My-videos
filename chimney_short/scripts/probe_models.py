import bpy, sys, os, numpy as np
from mathutils import Vector
A = "/home/user/My-videos/assets/"
FILES = {"bar_ext": "buildings/building_interior_effect/source/maya2sketchfab.fbx",
         "bar_int": "buildings/barranco_bar/source/bar_end.fbx",
         "firetruck": "vehicles/fire_truck/source/fire truck.glb",
         "police": "vehicles/police_car_modern/Police_car.usdz"}
for k, p in FILES.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p = A + p
    if p.endswith(".fbx"): bpy.ops.import_scene.fbx(filepath=p)
    elif p.endswith(".glb"): bpy.ops.import_scene.gltf(filepath=p)
    else: bpy.ops.wm.usd_import(filepath=p)
    bpy.context.view_layer.update()
    ms = [o for o in bpy.data.objects if o.type == "MESH"]
    pts = np.array([o.matrix_world @ Vector(c) for o in ms for c in o.bound_box])
    print("==", k, len(ms), "meshes", "bbox min", pts.min(0).round(2), "max", pts.max(0).round(2))
    for o in sorted(ms, key=lambda o: -len(o.data.vertices))[:25]:
        b = np.array([o.matrix_world @ Vector(c) for o in [o] for c in o.bound_box])
        print("  %-40s v=%6d mats=%s min=%s max=%s" % (o.name[:40], len(o.data.vertices), [m.name[:18] for m in o.data.materials if m][:3], b.min(0).round(2), b.max(0).round(2)))
