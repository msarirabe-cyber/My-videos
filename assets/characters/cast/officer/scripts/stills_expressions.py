"""expressions.png: close-up grid of the face controls (police outfit)
~/bpyenv/bin/python stills_expressions.py <out.png> [spp]"""
import sys, os, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common, mocap, outfit, pose_cast, facectl
from PIL import Image, ImageDraw
out = sys.argv[1]; spp = int(sys.argv[2]) if len(sys.argv) > 2 else 48
rig = common.open_officer()
# rest pose for the face close-ups: head perfectly level and frontal (arms are out of frame)
outfit.set_outfit(rig, "police")
common.stage(); common.render_settings(480, 600, spp)
sc = bpy.context.scene; sc.frame_set(15)
H = rig.matrix_world @ rig.pose.bones["Head"].head
EY = (rig.matrix_world @ rig.pose.bones["eye.L"].head + rig.matrix_world @ rig.pose.bones["eye.R"].head) / 2
hm = rig.matrix_world @ rig.pose.bones["Head"].matrix
fwd = hm.to_3x3().col[2].normalized(); fwd.z = 0; fwd.normalize()
from mathutils import Vector
side = Vector((-fwd.y, fwd.x, 0))
cam_at = EY + fwd * 0.85 + side * 0.08 + Vector((0, 0, 0.01))
common.camera(tuple(cam_at), (EY.x, EY.y, EY.z - 0.04), 85)
SHOTS = [("neutral", {}), ("smile", {"smile": 1}), ("big smile", {"big_smile": 1}), ("shock", {"shock": 1}),
         ("sad", {"sad": 1}), ("angry", {"angry": 1}), ("disgusted", {"disgust": 1}), ("blink", {"blink": 1}),
         ("talk (AA)", {"v_AA": 1}), ("O shape", {"v_O": 1}), ("frown", {"frown": 1}),
         ("look left", {"look_left": 1}), ("look right", {"look_right": 1})]
only = sys.argv[3].split(",") if len(sys.argv) > 3 else None
tiles = []
for i, (lab, v) in enumerate(SHOTS):
    if only and lab not in only:
        continue
    facectl.reset(rig); facectl.set_face(rig, **v)
    sc.frame_set(15)
    p = f"/tmp/claude-0/expr_{i:02d}.png"
    common.render(p)
    tiles.append((lab, p))
cols = 5
rows = (len(tiles) + cols - 1) // cols
W = Image.new("RGB", (cols * 480, rows * 640), (20, 20, 20))
d = ImageDraw.Draw(W)
for i, (lab, p) in enumerate(tiles):
    x, y = (i % cols) * 480, (i // cols) * 640
    W.paste(Image.open(p).convert("RGB"), (x, y))
    d.text((x + 12, y + 608), lab, fill=(255, 255, 255))
W.save(out)
print("WROTE", out)
