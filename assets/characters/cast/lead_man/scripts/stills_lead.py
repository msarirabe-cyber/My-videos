"""Stills for lead_man: turnaround, outfits, expressions, face test (1080x1920) + 3 s open/close clip, compare.
~/bpyenv/bin/python stills_lead.py -- <lead_man.blend> <outdir> <what,csv> [spp] [threads]
what: turnaround, outfits, expressions, facetest, faceclip, compare"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
a = sys.argv[sys.argv.index("--") + 1:]
src, outd, what = a[0], a[1], a[2].split(",")
spp = int(a[3]) if len(a) > 3 else 32
threads = int(a[4]) if len(a) > 4 else 0
bpy.ops.wm.open_mainfile(filepath=src)
import lead, pose_util, look_common
from mathutils import Vector
os.makedirs(outd, exist_ok=True)
R = lead.rig()
sc = bpy.context.scene
pose_util.idle_pose(R, library="lead_man__idle_stand", frame=60)
look_common.studio(sc, spp, 720, 1280)
if threads:
    sc.render.threads_mode = 'FIXED'; sc.render.threads = threads
F = 60
sc.frame_set(F)


def shot(path, loc, tgt, lens, w=720, h=1280):
    sc.render.resolution_x, sc.render.resolution_y = w, h
    look_common.cam(sc, loc, tgt, lens)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def turn(yaw):
    R.rotation_euler.z = math.radians(yaw)
    bpy.context.view_layer.update()


def full(path, yaw):
    turn(yaw)
    shot(path, (0, -4.6, 1.02), (0, 0, 0.9), 40)


def grid(paths, cols, out, w=360):
    from PIL import Image
    ims = [Image.open(p).convert("RGB") for p in paths]
    h = int(ims[0].height * w / ims[0].width)
    rows = (len(ims) + cols - 1) // cols
    G = Image.new("RGB", (w * cols, h * rows), (20, 20, 20))
    for i, im in enumerate(ims):
        G.paste(im.resize((w, h), Image.LANCZOS), ((i % cols) * w, (i // cols) * h))
    G.save(out)


T = os.path.join(outd, "_tmp"); os.makedirs(T, exist_ok=True)
if "turnaround" in what:
    lead.set_outfit(R, "hoodie")
    ps = []
    for name, yaw in (("front", 0), ("34", -35), ("side", -90), ("back", 180)):
        p = f"{T}/turn_{name}.png"; full(p, yaw); ps.append(p)
    grid(ps, 4, os.path.join(outd, "turnaround.png"), 480)
    turn(0)
if "outfits" in what:
    ps = []
    for of in ("hoodie", "jacket", "tee"):
        lead.set_outfit(R, of)
        for name, yaw in (("front", 0), ("back", 180)):
            p = f"{T}/outfit_{of}_{name}.png"; full(p, yaw); ps.append(p)
        # side too (owner rule: every character complete from every angle)
        p = f"{T}/outfit_{of}_side.png"; full(p, -90); ps.append(p)
    grid(ps, 3, os.path.join(outd, "outfits.png"), 360)
    lead.set_outfit(R, "hoodie"); turn(0)
EXPR = [("neutral", {}), ("smile", "smile"), ("big_smile", "big_smile"), ("shock", "shock"), ("sad", "sad"),
        ("angry", "angry"), ("disgusted", "disgusted"), ("blink", "blink"), ("talk", "talk"),
        ("mouth_O", {"mouth_O": 0.5}), ("look_left", "look_left"), ("look_right", "look_right")]
if "expressions" in what:
    ps = []
    for name, ex in EXPR:
        if isinstance(ex, str):
            lead.set_expression(R, ex)
        else:
            lead.set_controls(R, ex)
        bpy.context.view_layer.update()
        p = f"{T}/expr_{name}.png"
        shot(p, *look_common.head_cam(R, dist=0.75, lens=85), w=720, h=900)
        ps.append(p)
    grid(ps, 4, os.path.join(outd, "expressions.png"), 360)
    lead.set_controls(R, {})
if "facetest" in what:     # UPDATES 2026-11-28: face close-ups at 1080x1920
    d = os.path.join(outd, "face_test"); os.makedirs(d, exist_ok=True)
    ps = []
    for name, ex in (("neutral", {}), ("talk_open", "talk"), ("blink", "blink"), ("smile", "smile"),
                     ("shock", "shock"), ("sad", "sad")):
        lead.set_expression(R, ex) if isinstance(ex, str) else lead.set_controls(R, ex)
        p = f"{d}/{name}.png"
        shot(p, *look_common.head_cam(R, dist=0.62, lens=85), w=1080, h=1920)
        ps.append(p)
    grid(ps, 6, os.path.join(outd, "face_test.png"), 300)
    lead.set_controls(R, {})
if "faceclip" in what:     # 3 s talk open/close + blink + smile, eased
    d = os.path.join(T, "faceclip"); os.makedirs(d, exist_ok=True)
    R.animation_data.action = None
    pose_util.idle_pose(R, library="lead_man__idle_stand", frame=1)
    keys = [(1, {}), (8, {"vis_AA": 0.6}), (14, {"vis_MBP": 0.6}), (20, {"vis_EE": 0.6}), (26, {"vis_OO": 0.6}),
            (32, {"vis_AA": 0.5}), (40, {}), (52, {"smile_L": 0.5, "smile_R": 0.5, "cheeks_up": 0.2}),
            (70, {"smile_L": 0.5, "smile_R": 0.5, "cheeks_up": 0.2}), (80, {}), (91, {})]
    for f, v in keys:
        lead.key_controls(R, v, f)
    lead.key_blink(R, 44)
    for fc in R.animation_data.action.fcurves:
        if fc.data_path.startswith('["'):
            for k in fc.keyframe_points:
                k.interpolation = 'BEZIER'; k.easing = 'AUTO'
    for f in range(1, 91):
        sc.frame_set(f)
        p = f"{d}/f{f:03d}.png"
        shot(p, *look_common.head_cam(R, dist=0.62, lens=85), w=540, h=960)
    os.system(f"ffmpeg -y -loglevel error -framerate 30 -i {d}/f%03d.png -c:v libx264 -pix_fmt yuv420p -crf 20 "
              f"{os.path.join(outd, 'face_test', 'face_open_close_3s.mp4')}")
if "compare" in what:
    lead.set_outfit(R, "jacket")
    for name, yaw in (("front", 0), ("34", -35), ("side", -90)):
        turn(yaw)
        shot(f"{T}/lead_full_{name}.png", (0, -4.6, 1.02), (0, 0, 0.9), 40)
        shot(f"{T}/lead_head_{name}.png", *look_common.head_cam(R, dist=0.95, lens=85))
    turn(0); lead.set_outfit(R, "hoodie")
print("STILLS DONE", what)
