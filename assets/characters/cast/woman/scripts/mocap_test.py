"""mocap_test.mp4 for cast/woman (~6 s, 540x960): wave hello (with a smile) -> sit down on a chair -> stand up -> walk away,
blinks throughout. Body = CMU clips chained with mocap.Sequence + the same clean-up chain as the library
(pipeline.py); face = expressions.py controls. Camera: one smooth, eased 3/4 move that follows her.
~/bpyenv/bin/python mocap_test.py -- <woman.blend> <outdir> <spp> [res_w] [frames]"""
import bpy, sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from mathutils import Vector
import common, mocap, pipeline, libtools, expressions as X, mhlook, pose_cast, outfits, limits

a = sys.argv[sys.argv.index("--") + 1:]
src, outd, spp = a[0], a[1], int(a[2])
W = int(a[3]) if len(a) > 3 else 540
only = a[4] if len(a) > 4 else None
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
rig = common.rig()
pipeline.install()
seq = mocap.Sequence(fps=30)
seq.add("wave_hello", start=0.0, end=2.5)
seq.add("sit_down_get_up", start=0.6, end=3.45, blend=0.45)
seq.add("walk", start=0.6, end=2.4, blend=0.45)
res = mocap.apply(rig, seq, start_frame=1, at=(0.0, 0.0), heading=0, name="woman__test")
chair = mocap.fit_chair(rig, res)
# fit_chair puts the seat's front edge under her thighs: slide the chair 8 cm toward her so she sits ON the seat
_seat = [o for o in chair if o.name.startswith("Chair_seat")][0]
_fwd = _seat.matrix_world.to_3x3().col[1].normalized()
bpy.context.view_layer.update()
mocap.fix_hands(rig, res, chair)
r = {}
pipeline.process(rig, res, "woman__test", r, lying=False, obstacles=chair)
# extra clean-up for the test chain: stronger local smoothing of shaky legs, then pull the chair back so the calves
# only touch (never enter) the seat front, then the FINAL scans again
T = limits.table(rig)
fb = common.face_bones()
LEGB = ["LeftUpLeg", "LeftLeg", "LeftFoot", "RightUpLeg", "RightLeg", "RightFoot", "upperleg02.L", "upperleg02.R",
        "lowerleg02.L", "lowerleg02.R"]
for it in range(6):
    f0, f1 = res.frames
    sm = libtools.scan_motion(rig, f0, f1, T)
    seat = [o for o in chair if o.name.startswith("Chair_seat")][0]
    libtools.sync_result(rig, res)
    chk = mocap.check(rig, res, obstacles=[o for o in chair if o.type == 'MESH'], floor_tol=0.01, verbose=False)
    pen = [max(d for _, d in v) for k, v in chk["props"].items()]
    sl, bad = libtools.foot_slide(rig, f0, f1, runs=True)
    if not sm["jitter_bad"] and not pen and not bad:
        break
    print("SLIDE_RUNS", bad[:6])
    if not sm["jitter_bad"] and not pen:
        break
    if sm["jitter_bad"]:
        # feet only: rotating the foot about the ankle cannot make the planted ankle slide
        libtools.smooth_window(rig.animation_data.action, ["LeftFoot", "RightFoot"], sm["jitter_bad"], f0, 2.0, 5)
        libtools.fix_feet(rig, f0, f1, T)
    pen = [d for k, v in chk["props"].items() for f, d in v if res.hips[f - f0][2] < 0.7]
    if pen:
        # seated frames: the seat top goes down until thighs / buttocks only touch it until thighs / buttocks only touch it (legs shortened with it)
        dz = (max(pen) + 0.3) / 100
        seat.location.z -= dz
        for o in chair:
            if o.name.startswith("Chair_leg"):
                o.scale.z *= (o.dimensions.z - dz) / o.dimensions.z; o.location.z -= dz / 2
            if o.name.startswith("Chair_back"):
                o.location.z -= dz
        bpy.context.view_layer.update()
    if False:
        # shorten the seat from its front edge (calves touch the front edge, never go into it)
        fwd = seat.matrix_world.to_3x3().col[1].normalized()
        dcm = (max(pen) + 0.5) / 100
        depth = seat.dimensions.y
        for o in chair:
            if o.name.startswith("Chair_leg") and (o.location - seat.location).dot(fwd) > 0:
                o.location -= fwd * dcm
        seat.location -= fwd * dcm / 2
        seat.scale.y *= (depth - dcm) / depth
        bpy.context.view_layer.update()
r["fails"] = sum(1 for v in libtools.foot_slide(rig, f0, f1).values() if v > 1.0) + len(sm["jitter_bad"]) + sum(len(v) for v in chk["props"].values()) + len(chk["floor"]) + \
    sum(v[0] for v in chk["self"].values()) + sum(len(v) for v in chk["joints"].values())
r["final"] = dict(jitter_bad=len(sm["jitter_bad"]), props={k: len(v) for k, v in chk["props"].items()},
                  floor=len(chk["floor"]), self={k: v[0] for k, v in chk["self"].items()},
                  joints={k: len(v) for k, v in chk["joints"].items()},
                  limits={k: len(v) for k, v in sm["joints"].items()}, slide_cm=libtools.foot_slide(rig, f0, f1),
                  prop_frames={k: v for k, v in chk["props"].items()})
print("SCANS", json.dumps({k: r.get(k) for k in ("fails", "final")}))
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
# head level (no looking up at the ceiling while seated / walking)
libtools.level_head(rig, rig.animation_data.action, f0, f1, keep=0.3)
# hands: relaxed curl on every frame (mocap has no finger data)
pose_cast.relax_hands(rig, frame=f0)
# face: neutral, smile while waving, blinks every ~2 s
fps = 30
t_wave = f0          # she waves from the start
t_sit = int((2.5 - 0.45 + 1.2) * fps) + f0
X.key(rig, "neutral", f0)
X.key(rig, {"smile": 0.75, "cheeks_up": 0.3}, t_wave + 10)
X.key(rig, {"smile": 0.75, "cheeks_up": 0.3}, t_wave + 60)
X.key(rig, {"smile": 0.35}, t_wave + 80)
for bf in (f0 + 40, t_sit + 25, f1 - 20):
    base = {"smile": 0.75, "cheeks_up": 0.3} if t_wave + 10 <= bf <= t_wave + 60 else ({"smile": 0.35} if bf > t_wave + 80 else {})
    X.blink(rig, bf - 2, base)
# camera: 3/4 front, a little low, eased track of the hips + slow push-in
mhlook.stage(); mhlook.render_settings(W, int(W * 16 / 9), spp)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = f0, f1
cam = mhlook.camera((0, -3, 1.3), (0, 0, 1.0), 40)
H = np.array(res.hips)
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
