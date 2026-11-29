"""hands.png: relaxed / fist / pointing / gripping a mug / gripping a handle / handshake with another cast member
(copcar idiot, assets/characters/mh_cast - owner-approved). Fingers posed by hand or by the auto-grip (grip.py).
~/bpyenv/bin/python stills_hands.py <out.png> [spp]"""
import sys, os, math, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common, outfit, pose_util, hands, props, grip, mocap, pose_cast, headlevel
import numpy as np
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw
out = sys.argv[1]; spp = int(sys.argv[2]) if len(sys.argv) > 2 else 48
rig = common.open_officer()
outfit.set_outfit(rig, "police")
sc = bpy.context.scene
common.stage(); common.render_settings(480, 480, spp)
# arm forward: the handshake clip at its most extended frame
pose_util.use_action(rig, "handshake")
f0, f1 = [int(x) for x in rig.animation_data.action["frames"]]
best, F = 1e9, f0
for f in range(f0, f1 + 1):
    sc.frame_set(f)
    y = (rig.matrix_world @ rig.pose.bones["RightHand"].head).y
    if y < best:
        best, F = y, f
sc.frame_set(F)
S = "Right"
tiles = []


def cam_on_hand(off=(0.18, -0.22, 0.10), lens=60):
    c, n, fd, ac = hands.palm_frame(rig, S)
    common.camera(tuple(c + Vector(off)), tuple(c), lens)


def snap(label):
    p = f"/tmp/claude-0/hand_{len(tiles)}.png"
    common.render(p); tiles.append((label, p))


hands.relaxed(rig, S); sc.frame_set(F); cam_on_hand(); snap("relaxed")
hands.fist(rig, S); sc.frame_set(F); cam_on_hand(); snap("fist")
hands.point(rig, S); sc.frame_set(F); cam_on_hand((0.22, -0.12, 0.08)); snap("pointing")
# mug
hands.clear(rig, S)
for pb in rig.pose.bones:
    if pb.name.startswith(S + "Hand") and pb.name[-1] in "123":
        pb.rotation_quaternion = (1, 0, 0, 0)
sc.frame_set(F)
c, n, fd, ac = hands.palm_frame(rig, S)
mug = props.cup()
props.place_axis(mug, c + n * (0.041 + 0.016) + fd * 0.01, ac, h=0.10)
res = grip.autogrip(rig, S, [mug])
print("MUG grip", {k: v for k, v in res.items()})
print("MUG contact", grip.contact_report(rig, S, [mug]))
cam_on_hand((0.10, -0.30, 0.12)); snap("gripping a mug")
mug.hide_render = True
# handle
for pb in rig.pose.bones:
    if pb.name.startswith(S + "Hand") and pb.name[-1] in "123":
        pb.rotation_quaternion = (1, 0, 0, 0)
bpy.context.view_layer.update()
c, n, fd, ac = hands.palm_frame(rig, S)
h = props.bar()
props.place_axis(h, c + n * (0.012 + 0.016) + fd * 0.025, ac)
res = grip.autogrip(rig, S, [h])
print("HANDLE contact", grip.contact_report(rig, S, [h]))
cam_on_hand((0.10, -0.25, 0.12)); snap("gripping a handle")
h.hide_render = True
for t in tiles:
    pass
cols = 3
W = Image.new("RGB", (cols * 480, 2 * 510), (20, 20, 20))
d = ImageDraw.Draw(W)
for i, (lab, p) in enumerate(tiles):
    x, y = (i % cols) * 480, (i // cols) * 510
    W.paste(Image.open(p).convert("RGB"), (x, y)); d.text((x + 10, y + 486), lab, fill=(255, 255, 255))
W.save(out)
print("WROTE", out)
