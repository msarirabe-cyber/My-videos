import bpy, sys, math
sys.path.insert(0, "/home/user/My-videos/mocap/examples")
import scene_utils as su
from mathutils import Vector
for k, p in [("cool", "cool_man"), ("mr", "mr_man_walking")]:
    su.clear(); cam = su.stage((360, 640), 16)
    root, arm, meshes = su.import_character(f"/home/user/My-videos/assets/characters/{p}/scene.gltf", 1.8)
    for o in meshes:
        print(k, o.name, len(o.data.vertices), [s.material.name for s in o.material_slots])
    for i, yaw in enumerate([0, 90, 180]):
        su.aim(cam, (0, 0, 0.95), 3.6, yaw, 5, 45)
        bpy.context.scene.render.filepath = f"build/look/ch_{k}_{i}.png"; bpy.ops.render.render(write_still=True)
