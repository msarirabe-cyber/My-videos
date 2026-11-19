"""render the scene at given frames from a fixed camera aimed at a character: posecheck.py frames char dx dy dz [outname]"""
import bpy, sys, os
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
from lib import *
from PIL import Image, ImageDraw
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
frames = list(map(int, argv[0].split(","))); chname = argv[1]; off = Vector(tuple(map(float, argv[2:5]))); out = argv[5]
bpy.ops.wm.open_mainfile(filepath="/home/user/My-videos/lemon_short/work/film.blend")
sc = bpy.context.scene
cam = bpy.data.objects.new("PC", bpy.data.cameras.new("PC")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 35; cam.data.clip_start = 0.02
arm = [o for o in bpy.data.collections["C_" + chname].objects if o.type == "ARMATURE"][0]
root = bpy.data.objects["CHAR_" + chname]
sc.render.engine = "CYCLES"; sc.cycles.samples = 8; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 300, 400; sc.view_settings.view_transform = "AgX"; sc.render.use_motion_blur = False
tiles = []
for f in frames:
    sc.frame_set(f)
    hb = [b for b in arm.pose.bones if canon(b.name) == "Spine2"][0]; c = arm.matrix_world @ hb.head
    R = root.matrix_world.to_3x3().normalized()
    cam.location = c + R @ off; cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    p = SCR + f"pc_{f}.png"; sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    im = Image.open(p).convert("RGB"); ImageDraw.Draw(im).text((4, 4), str(f), fill=(255, 255, 0)); tiles.append(im)
n = len(tiles); cols = min(6, n); rows = (n + cols - 1) // cols
S = Image.new("RGB", (300 * cols, 400 * rows))
for k, im in enumerate(tiles): S.paste(im, ((k % cols) * 300, (k // cols) * 400))
S.save(SCR + out)
