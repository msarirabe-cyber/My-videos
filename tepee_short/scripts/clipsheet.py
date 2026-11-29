"""Contact sheet of a mocap clip section on Awinita (Workbench, fast) to choose sections.
~/bpyenv/bin/python clipsheet.py -- out.jpg clip start end [step_s] [cam_angle]"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
AW = os.path.join(REPO, "assets/characters/cast/awinita")
sys.path[:0] = [os.path.join(AW, "scripts"), os.path.join(REPO, "mocap")]
a = sys.argv[sys.argv.index("--") + 1:]
out, clip, t0, t1 = a[0], a[1], float(a[2]), float(a[3]); step = float(a[4]) if len(a) > 4 else 0.25
ang = math.radians(float(a[5]) if len(a) > 5 else 30)
bpy.ops.wm.open_mainfile(filepath=os.environ.get("AWI", "/tmp/claude-0/work/awinita.blend"))
import mocap, posefix
from mathutils import Vector
rig = bpy.data.objects["Awinita.rig"]
r = posefix.apply_clean(rig, mocap.Sequence().add(clip, start=t0, end=t1), start_frame=1)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'
sc.render.resolution_x, sc.render.resolution_y = 240, 400
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 35
from PIL import Image, ImageDraw
tiles = []
n = int((t1 - t0) / step) + 1
for k in range(n):
    f = 1 + int(round(k * step * 30)); sc.frame_set(f)
    hip = rig.matrix_world @ rig.pose.bones["Hips"].head
    cam.location = (hip.x + 4.0 * math.sin(ang), hip.y - 4.0 * math.cos(ang), 1.0)
    cam.rotation_euler = (Vector((hip.x, hip.y, 0.9)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    p = f"/tmp/claude-0/work/cs_{k:03d}.png"; sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    im = Image.open(p).convert("RGB"); ImageDraw.Draw(im).text((4, 4), f"{t0 + k * step:.2f}", fill=(255, 0, 0)); tiles.append(im)
cols = 10; rows = (len(tiles) + cols - 1) // cols
S = Image.new("RGB", (240 * cols, 400 * rows), "white")
for i, im in enumerate(tiles): S.paste(im, (240 * (i % cols), 400 * (i // cols)))
S.save(out, quality=80); print("SHEET", out, len(tiles))
