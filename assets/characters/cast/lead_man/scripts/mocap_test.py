"""mocap_test.mp4 (CAST_TASK): 6 s - walk, wave hello (smile + blink), sit down on a chair. All body motion = CMU
mocap (walk 143_32, wave_hello 141_16, sit_down_get_up 143_18) chained with mocap.Sequence blends; face = controls.
~/bpyenv/bin/python mocap_test.py -- <lead_man.blend> <outdir> [spp] [res_y]"""
import bpy, sys, os, math, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
a = sys.argv[sys.argv.index("--") + 1:]
src, outd = a[0], a[1]
spp = int(a[2]) if len(a) > 2 else 8
ry = int(a[3]) if len(a) > 3 else 960
bpy.ops.wm.open_mainfile(filepath=src)
import lead, pose_util, look_common, scans, mocap_patch
import mocap
from mathutils import Vector
mocap_patch.install(1.5)
os.makedirs(outd, exist_ok=True)
R = lead.rig()
sc = bpy.context.scene
lead.set_outfit(R, "hoodie")
seq = mocap.Sequence(fps=30)
seq.add("walk", start=0.3, end=2.2)
seq.add("wave_hello", start=0.2, end=2.3, blend=0.45)
seq.add("sit_down_get_up", start=0.5, end=2.9, blend=0.45, turn=180)
res = mocap.apply(R, seq, start_frame=1, at=(0, 1.2), heading=0, name="lead_man__mocap_test")
act = R.animation_data.action
lead.strip_bones(R, lead.FACE_BONES | lead.FINGER_BONES, act)
pose_util.upright(R, act=act)
wood = bpy.data.materials.new("chair_wood"); wood.use_nodes = True
wood.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.32, 0.2, 0.11, 1)
chair = mocap.fit_chair(R, res, wood, back=True)
mocap.fix_hands(R, res, chair)
act = R.animation_data.action; res.action = act
lead.strip_bones(R, lead.FACE_BONES | lead.FINGER_BONES, act)
pose_util.upright(R, act=act)
pose_util.clamp_action(R, act)
gap = pose_util.ground_hips(R, res, act)
LEGS = {f"{S}{b}" for S in ("Left", "Right") for b in ("UpLeg", "Leg", "Foot")} | {
    f"{b}.{S}" for S in ("L", "R") for b in ("upperleg02", "lowerleg02")} | {"Hips"}
pose_util.smooth_action(act, 1.0, skip=LEGS)
for it in range(5):
    j = scans.scan(R, res, chair, jitter_only=True)
    bad = [b for b, v in j["jitter_bones"].items() if v[2] > 0]
    if not bad:
        break
    pose_util.smooth_action(act, 1.0, bones={x for x in act.fcurves.keys()} if False else None,
                            skip=LEGS if not any(b in ("Hips", "Spine", "Neck", "Head") for b in bad) else ())
pose_util.clamp_action(R, act)
pose_util.floor_fix(R, act, res.frames)
lead.relax_hands(R)
# face: neutral walk, smile during the wave, blinks
mk = res.info["marks"]
fw = 1 + mk[1][0] if len(mk) > 1 else 60
fs = 1 + mk[2][0] if len(mk) > 2 else 120
lead.key_controls(R, {}, 1)
lead.key_controls(R, {}, fw - 4)
lead.key_controls(R, {"smile_L": 0.55, "smile_R": 0.55, "cheeks_up": 0.25, "brow_up_L": 0.1, "brow_up_R": 0.1}, fw + 6)
lead.key_controls(R, {"smile_L": 0.55, "smile_R": 0.55, "cheeks_up": 0.25, "brow_up_L": 0.1, "brow_up_R": 0.1}, fs + 10)
lead.key_controls(R, {"smile_L": 0.2, "smile_R": 0.2}, fs + 30)
for f in (30, fw + 25, fs + 40):
    lead.key_blink(R, f)
for fc in act.fcurves:
    if fc.data_path.startswith('["'):
        for k in fc.keyframe_points:
            k.interpolation = 'BEZIER'
rep = mocap.check(R, res, obstacles=chair, verbose=False)
sc_ = scans.scan(R, res, chair)
json.dump({"check": {"floor": len(rep["floor"]), "props": {k: len(v) for k, v in rep["props"].items()},
                     "self": {k: v[0] for k, v in rep["self"].items()}, "joints": {k: len(v) for k, v in rep["joints"].items()}},
           "scan": sc_["summary"], "marks": mk, "sole_gap_cm": gap},
          open(os.path.join(outd, "mocap_test.json"), "w"), indent=1)
# render: camera glides along at 3/4 front, framing the whole body
look_common.studio(sc, spp, ry * 9 // 16, ry)
sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get("THREADS", "2"))
fd = os.path.join(outd, "_mt"); os.makedirs(fd, exist_ok=True)
f0, f1 = res.frames
f1 = min(f1, f0 + 180 - 1)
hp = []
for f in range(f0, f1 + 1):
    sc.frame_set(f); hp.append(tuple(R.matrix_world @ R.pose.bones["Hips"].head))
from scipy.ndimage import gaussian_filter1d
hp = gaussian_filter1d(np.array(hp), 12, axis=0, mode='nearest')
for i, f in enumerate(range(f0, f1 + 1)):
    sc.frame_set(f)
    c = Vector(hp[i]); u = i / max(1, f1 - f0)
    tgt = Vector((c.x, c.y, 0.95 - 0.15 * u))
    cam = tgt + Vector((-2.2 + 0.6 * u, -3.4 + 0.5 * u, 0.25))
    look_common.cam(sc, cam, tgt, 38 + 8 * u)
    sc.render.filepath = os.path.join(fd, f"f{i:04d}.png")
    bpy.ops.render.render(write_still=True)
os.system(f"ffmpeg -y -loglevel error -framerate 30 -i {fd}/f%04d.png -c:v libx264 -pix_fmt yuv420p -crf 20 "
          f"{os.path.join(outd, 'mocap_test.mp4')}")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outd, "_mocap_test_scene.blend"), compress=True)
print("MOCAP TEST DONE", json.dumps(sc_["summary"]))
