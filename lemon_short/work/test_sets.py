import bpy, sys, math, time
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
from lib import *
from sets import *
reset(); t0 = time.time()
sc = bpy.context.scene
out = build_all(); print("built", time.time() - t0, len(bpy.data.objects))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.65, 0.9, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 5000
sc.render.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.resolution_x, sc.render.resolution_y = 270, 480
views = dict(book=(BOOK + Vector((1.2, -2.6, 1.6)), BOOK + Vector((0, 1.5, 1.3)), 24),
             jail=(JAIL + Vector((0.8, -3.2, 1.6)), JAIL + Vector((0, 0.5, 1.0)), 24),
             kitchen=(APT + Vector((0.5, -2.0, 1.6)), APT + Vector((-0.3, 1.5, 1.0)), 20),
             bath=(BATH + Vector((0.3, -1.3, 1.6)), BATH + Vector((0, 1.3, 1.4)), 20),
             door=(DOOR + Vector((0.8, -1.9, 1.6)), DOOR + Vector((0, 0.5, 1.2)), 20),
             city=(CITY + Vector((-500, -700, 400)), CITY + Vector((250, 0, 0)), 24),
             street=(STREET + Vector((-4, -4.5, 1.7)), STREET + Vector((3, 1.5, 1.6)), 20),
             bank1=(BANK1 + Vector((2.0, -4.0, 1.7)), BANK1 + Vector((-0.5, 2.5, 1.5)), 18),
             bank2=(BANK2 + Vector((-2.0, -4.0, 1.7)), BANK2 + Vector((0.5, 2.5, 1.5)), 18),
             tv=(TVROOM + Vector((0.8, -1.0, 1.2)), TVROOM + Vector((0, 1.5, 0.9)), 24),
             lab=(LAB + Vector((1.5, -2.2, 1.6)), LAB + Vector((-0.5, 2.0, 1.3)), 20),
             couch=(COUCH + Vector((0.6, -1.6, 1.3)), COUCH + Vector((0, 1.3, 0.7)), 22),
             dream=(DREAM + Vector((0, -4, 1.6)), DREAM + Vector((0, 0, 1.2)), 24))
from PIL import Image
tiles = []
for n, (loc, tgt, lens) in views.items():
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
    p = SCR + f"set_{n}.png"; sc.render.filepath = p; bpy.ops.render.render(write_still=True); tiles.append(p)
S = Image.new("RGB", (270 * 7, 480 * 2))
for k, p in enumerate(tiles): S.paste(Image.open(p).convert("RGB"), ((k % 7) * 270, (k // 7) * 480))
S.save(SCR + "sets.png"); print("done", time.time() - t0)
