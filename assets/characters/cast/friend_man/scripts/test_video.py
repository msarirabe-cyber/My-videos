"""mocap_test.mp4 (6 s): walk -> wave hello with a smile -> sit down on a chair, blinks. Every body movement is CMU
mocap (walk, wave_hello, sit_down_get_up) chained with mocap.Sequence; face = face_friend controls.
    ~/bpyenv/bin/python test_video.py -- <base.blend> <frames_dir> [spp] [WxH] [step]"""
import bpy, sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import addon_utils
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
a = sys.argv[sys.argv.index("--") + 1:]
src, outd = a[0], a[1]
spp = int(a[2]) if len(a) > 2 else 16
W, H = (int(x) for x in (a[3].split("x") if len(a) > 3 else ("540", "960")))
step = int(a[4]) if len(a) > 4 else 1
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
import fm_tools, limits, face, face_friend, look_friend, mhlook
from fm_tools import mocap, pose_cast
import lib_clip   # source smoothing patch
from mathutils import Vector
rig = fm_tools.rig()
limits.add(rig)
look_friend.set_outfit_grounded("casual")
seq = mocap.Sequence(fps=30)
seq.add("walk", start=0.3, end=2.1)
seq.add("wave_hello", start=0.0, end=2.4, blend=0.45)
seq.add("sit_down_get_up", start=0.2, end=3.1, blend=0.45)
res = mocap.apply(rig, seq, start_frame=1, at=(0.0, 1.2), heading=0)
fm_tools.upright(rig)
fm_tools.strip(rig, fm_tools.face_bones() | set(pose_cast.finger_bones(rig)))
pose_cast.relax_hands(rig, frame=1)
chair = mocap.fit_chair(rig, res)
rep = mocap.check(rig, res, obstacles=chair)
F0, F1 = res.frames
print("FRAMES", F0, F1, "marks", res.info['marks'])
units = face.load_units()
m = res.info['marks']
wave0 = m[1][0] + 1
sit0 = m[2][0] + 1
keys = [(1, {}), (wave0 - 6, {}), (wave0 + 8, {"smile": 0.85}), (sit0 - 2, {"smile": 0.85}), (sit0 + 12, {"smile": 0.3}),
        (F1, {"smile": 0.3})]
for f, c in keys:
    face_friend.key_controls(rig, c, f, units)
# blinks (4 frames: 2 closing, 2 opening) - merged on top of the current controls
def ctl_at(f):
    prev = keys[0]
    for k in keys:
        if k[0] <= f:
            prev = k
    return dict(prev[1])
for b in (24, 98, 160):
    for df, w in ((-2, 0.0), (0, 0.6), (1, 1.0), (2, 0.6), (4, 0.0)):
        c = ctl_at(b + df); c["blink"] = w
        face_friend.key_controls(rig, c, b + df, units)
# chair: plain wooden look (test prop)
wood = bpy.data.materials.new("chair_wood"); wood.use_nodes = True
wb = wood.node_tree.nodes["Principled BSDF"]; wb.inputs['Base Color'].default_value = (0.25, 0.14, 0.07, 1)
wb.inputs['Roughness'].default_value = 0.5
for p in chair:
    p.data.materials.clear(); p.data.materials.append(wood)
    bev = p.modifiers.new("bevel", 'BEVEL'); bev.width = 0.008; bev.segments = 3
look_friend.mhlook.TEX = mhlook.TEX
mhlook.stage(); mhlook.render_settings(W, H, spp)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = F0, F1
sc.render.fps = 30
# camera: 3/4 front, slow drift following the hips (never still), medium-wide lens
cam = mhlook.camera((0, -4, 1.3), (0, 0, 1.0), 38)
P = rig.pose.bones
for f in range(F0, F1 + 1, 6):
    sc.frame_set(f)
    h = rig.matrix_world @ P["Hips"].head
    t = f / F1
    cam.location = (h.x - 2.4 + 0.6 * t, h.y - 3.3 + 0.4 * t, 1.45 - 0.15 * t)
    d = Vector((h.x, h.y, 1.0 - 0.15 * t)) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
for fc in cam.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'BEZIER'
json.dump({"check": {k: (v if not isinstance(v, dict) else {kk: str(vv)[:80] for kk, vv in v.items()}) for k, v in rep.items()}},
          open(os.path.join(outd, "check.json"), "w"), default=str)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outd, "mocap_test_scene.blend"), compress=True)
for f in range(F0, F1 + 1, step):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(outd, f"f{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print("FRAME", f, flush=True)
