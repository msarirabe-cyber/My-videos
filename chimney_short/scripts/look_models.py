import bpy, sys, os, math, numpy as np
from mathutils import Vector
A = "/home/user/My-videos/assets/"; OUT = "build/look/"; os.makedirs(OUT, exist_ok=True)
FILES = {"bar_ext": "buildings/building_interior_effect/source/maya2sketchfab.fbx",
         "bar_int": "buildings/barranco_bar/source/bar_end.fbx",
         "firetruck": "vehicles/fire_truck/source/fire truck.glb",
         "police": "vehicles/police_car_modern/Police_car.usdz",
         "cool": "characters/cool_man/scene.gltf", "mr": "characters/mr_man_walking/scene.gltf"}
which = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else FILES
for k in which:
    p = A + FILES[k]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if p.endswith(".fbx"): bpy.ops.import_scene.fbx(filepath=p)
    elif p.endswith((".glb", ".gltf")): bpy.ops.import_scene.gltf(filepath=p)
    else: bpy.ops.wm.usd_import(filepath=p)
    bpy.context.view_layer.update()
    ms = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
    pts = np.array([o.matrix_world @ Vector(c) for o in ms for c in o.bound_box])
    lo, hi = pts.min(0), pts.max(0); c = (lo + hi) / 2; r = np.linalg.norm(hi - lo) / 2
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = 420
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    bpy.ops.object.light_add(type="SUN", rotation=(0.7, 0.2, 0.8)); bpy.context.object.data.energy = 3
    cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_start = r * 0.01; cam.data.clip_end = r * 20
    for i, (yaw, pit) in enumerate([(30, 25), (150, 25), (250, 20), (0, 85)]):
        y, pp = math.radians(yaw), math.radians(pit)
        cam.location = Vector(c) + Vector((math.sin(y) * math.cos(pp), -math.cos(y) * math.cos(pp), math.sin(pp))) * r * 2.4
        cam.rotation_euler = (Vector(c) - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{OUT}{k}_{i}.png"; bpy.ops.render.render(write_still=True)
