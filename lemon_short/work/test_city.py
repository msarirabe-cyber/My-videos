import bpy, sys, math
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
from lib import *
import sets as S
reset(); sc = bpy.context.scene
S.base_mats(); col = S.col_("SETS"); S.city(col)
c = [o for o in bpy.data.objects if o.name == "city"][0]
import numpy as np
print("city bbox", [round(x) for x in c.bound_box[0]], [round(x) for x in c.bound_box[6]])
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.66, 0.95, 1)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 20000; cam.data.lens = 24
sc.render.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"
sc.render.resolution_x, sc.render.resolution_y = 270, 480
from PIL import Image
views = [((-1400, -1100, 650), (0, 0, 50)), ((-500, -500, 220), (100, 100, 60)), ((-250, -260, 95), (60, 40, 40)), ((300, -900, 400), (0, 0, 50))]
tiles = []
for i, (l, t) in enumerate(views):
    cam.location = S.CITY + Vector(l); cam.rotation_euler = (S.CITY + Vector(t) - cam.location).to_track_quat("-Z", "Y").to_euler()
    p = SCR + f"city{i}.png"; sc.render.filepath = p; bpy.ops.render.render(write_still=True); tiles.append(p)
Sh = Image.new("RGB", (270 * len(tiles), 480))
for k, p in enumerate(tiles): Sh.paste(Image.open(p).convert("RGB"), (270 * k, 0))
Sh.save(SCR + "city_test.png")
