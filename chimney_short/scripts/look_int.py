import bpy, math, numpy as np
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath="/home/user/My-videos/assets/buildings/barranco_bar/source/bar_end.fbx")
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = True
sc.render.resolution_x = 560; sc.render.resolution_y = 420
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0.5
for o in bpy.data.objects:
    if o.type == "LIGHT": print("LIGHT", o.name, o.data.type, o.data.energy, tuple(o.location))
bpy.ops.object.light_add(type="POINT", location=(0, 24, 3.5)); bpy.context.object.data.energy = 3000; bpy.context.object.data.shadow_soft_size = 3
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 16
for i, (pos, tgt) in enumerate([((0, 13, 1.7), (0, 30, 1.2)), ((0, 35, 1.7), (0, 15, 1.2)), ((-8, 24, 1.7), (8, 24, 1.2)), ((8, 24, 1.7), (-8, 24, 1.2))]):
    cam.location = pos; cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"build/look/int_{i}.png"; bpy.ops.render.render(write_still=True)
