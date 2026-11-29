"""mocap_test.mp4 for cast/woman (6-7 s, 540x960): walk -> wave hello (with a smile) -> sit down on a chair,
blinks throughout. Body = CMU clips chained with mocap.Sequence + the same clean-up chain as the library
(pipeline.py); face = expressions.py controls. Camera: one smooth, eased 3/4 move that follows her.
~/bpyenv/bin/python mocap_test.py -- <woman.blend> <outdir> <spp> [res_w] [frames]"""
import bpy, sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from mathutils import Vector
import common, mocap, pipeline, expressions as X, mhlook, pose_cast, outfits, limits

a = sys.argv[sys.argv.index("--") + 1:]
src, outd, spp = a[0], a[1], int(a[2])
W = int(a[3]) if len(a) > 3 else 540
only = a[4] if len(a) > 4 else None
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
rig = common.rig()
pipeline.install()
seq = mocap.Sequence(fps=30)
seq.add("walk", start=0.9, end=2.6)
seq.add("wave_hello", start=0.0, end=2.5, blend=0.45)
seq.add("sit_down_get_up", start=0.6, end=4.0, blend=0.45)
res = mocap.apply(rig, seq, start_frame=1, at=(0.0, 1.6), heading=0, name="woman__test")
chair = mocap.fit_chair(rig, res)
mocap.fix_hands(rig, res, chair)
r = {}
pipeline.process(rig, res, "woman__test", r, lying=False, obstacles=chair)
print("SCANS", json.dumps({k: r.get(k) for k in ("fails", "jitter_bad", "joints", "slide_cm", "check")}))
json.dump(r, open(os.path.join(outd, "mocap_test_scans.json"), "w"), indent=1)
f0, f1 = res.frames
# chair: bevelled wood instead of plain boxes
wood = bpy.data.materials.new("chair_wood"); wood.use_nodes = True
bs = wood.node_tree.nodes["Principled BSDF"]
bs.inputs['Base Color'].default_value = (0.24, 0.13, 0.06, 1); bs.inputs['Roughness'].default_value = 0.45
for o in chair:
    if o.type != 'MESH':
        continue
    bv = o.modifiers.new("bevel", 'BEVEL'); bv.width = 0.006; bv.segments = 3
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.clear(); o.data.materials.append(wood)
# hands: relaxed curl on every frame (mocap has no finger data)
pose_cast.relax_hands(rig, frame=f0)
# face: neutral, smile while waving, blinks every ~2 s
fps = 30
t_wave = int((1.7 - 0.45) * fps) + f0          # wave starts (after the walk + blend)
t_sit = int((1.7 + 2.5 - 0.9) * fps) + f0
X.key(rig, "neutral", f0)
X.key(rig, "neutral", t_wave)
X.key(rig, {"smile": 0.75, "cheeks_up": 0.3}, t_wave + 10)
X.key(rig, {"smile": 0.75, "cheeks_up": 0.3}, t_wave + 60)
X.key(rig, {"smile": 0.35}, t_wave + 80)
for bf in (f0 + 28, t_wave + 35, t_sit + 25, f1 - 20):
    base = {"smile": 0.75, "cheeks_up": 0.3} if t_wave + 10 <= bf <= t_wave + 60 else ({"smile": 0.35} if bf > t_wave + 80 else {})
    X.blink(rig, bf - 2, base)
# camera: 3/4 front, a little low, eased track of the hips + slow push-in
look_woman_done = True
mhlook.stage(); mhlook.render_settings(W, int(W * 16 / 9), spp)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = f0, f1
cam = mhlook.camera((0, -3, 1.3), (0, 0, 1.0), 40)
H = np.array([list(rig.matrix_world @ Vector(res.hips[k] - 0)) if False else res.hips[k] for k in range(len(res.hips))])
from scipy.ndimage import gaussian_filter1d
Hs = gaussian_filter1d(H, 12, axis=0, mode='nearest')
n = len(Hs)
for k in range(n):
    t = k / (n - 1)
    e = t * t * (3 - 2 * t)
    tgt = Vector((Hs[k, 0], Hs[k, 1], 1.0 + 0.08 * e))
    off = Vector((-1.9 + 0.4 * e, -2.9 + 0.7 * e, 0.35 - 0.1 * e))
    cam.location = tgt + off
    d = tgt - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert("location", frame=f0 + k); cam.keyframe_insert("rotation_euler", frame=f0 + k)
# move the backdrop so it stays behind her
bd = bpy.data.objects.get("Backdrop")
if bd:
    bd.location = (H[:, 0].mean(), H[:, 1].mean() + 0.5, 0)
for L in [o for o in bpy.data.objects if o.type == 'LIGHT']:
    L.location.x += H[:, 0].mean(); L.location.y += H[:, 1].mean()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outd, "mocap_test_scene.blend"), compress=True)
sc.render.filepath = os.path.join(outd, "frames", "f_")
sc.render.image_settings.file_format = 'JPEG'
if only != "nosave":
    if only:
        sc.frame_start = sc.frame_end = int(only)
    bpy.ops.render.render(animation=True)
print("RENDERED", f0, f1)
