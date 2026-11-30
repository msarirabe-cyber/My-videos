"""mocap_test.mp4 (~7 s, 540x960): walk -> stop and wave hello (smile, blink) -> sit down on a real chair
(Poly Haven CC0 'Dining Chair 02', fitted to the seated frames). All body motion = CMU mocap via posefix.
~/bpyenv/bin/python mocap_test.py -- old_woman.blend outdir [spp] [check-only 0/1]"""
import bpy, sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "mocap"))
a = sys.argv[sys.argv.index("--") + 1:]
src, outd = a[0], a[1]
spp = int(a[2]) if len(a) > 2 else 12
check_only = len(a) > 3 and a[3] == "1"
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
import numpy as np
import mocap, mhlook, posefix, qa_scan, face_ow as F
import look_old_woman as L
from mathutils import Vector, Matrix
mhlook.TEX = L.mhlook.TEX
rig = bpy.data.objects["OldWoman.rig"]
sc = bpy.context.scene
import outfits
outfits.set_outfit("knit_slacks")      # slacks read better than the midi skirt when she sits (see README)

seq = mocap.Sequence(fps=30)
seq.add("walk", start=0.2, end=2.4)
seq.add("wave_hello", start=0.0, end=2.5, blend=0.6, turn=90)   # turns to face front as she starts to wave
seq.add("sit_down_get_up", start=0.0, end=2.2, blend=0.5)   # ends seated (she gets up after ~2.5 s)
res = posefix.apply_clean(rig, seq, name="mocap_test")
f0, f1 = res.frames
T = res.T
P = mocap.target_fk(T, res.M, res.hips)

# ---- real chair under the seated frames
chair_path = os.path.join(HERE, "..", "props", "dining_chair_02", "dining_chair_02_1k.gltf")
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=chair_path)
chair = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
chair.parent = None
from mathutils.bvhtree import BVHTree
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
t = BVHTree.FromObject(chair, dg)
hit = t.ray_cast(Vector((0, 0.0, 2.0)), Vector((0, 0, -1)))
seat_h = hit[0].z if hit[0] is not None else 0.46
# where mocap.fit_chair would put the seat (same fit as the library clip) -> put the real chair's seat there
parts = mocap.fit_chair(rig, res, back=False)
seat = [o for o in parts if "seat" in o.name.lower()][0]
st_c = seat.matrix_world.translation.copy(); st_top = st_c.z + seat.dimensions.z / 2
st_yaw = seat.matrix_world.to_euler().z
for o in parts:
    bpy.data.objects.remove(o)
# chair seat centre in its own frame: vertices within 2 cm of the seat top
me = chair.data
vs = [v.co for v in me.vertices if abs((chair.matrix_world @ v.co).z - seat_h) < 0.02]
cx = sum(v.x for v in vs) / len(vs); cy = sum(v.y for v in vs) / len(vs)
s = st_top / seat_h
hi = [v.co for v in me.vertices if (chair.matrix_world @ v.co).z > seat_h + 0.15]
back_y = sum(v.y for v in hi) / len(hi)
flip = math.pi if back_y > cy else 0.0          # fit_chair's +Y = towards her knees = the chair's FRONT
print("CHAIR back_y", back_y, "cy", cy, "flip", flip)
st_yaw += flip
# fit_chair's seat: its local -Y? the box is built with yaw = facing - 90deg, so the chair's -Y front maps the same way
def place(off, sxy):
    fw = Vector((-math.sin(st_yaw - flip), math.cos(st_yaw - flip), 0))     # her facing (fit_chair +Y)
    S = Matrix.Diagonal((s * sxy, s * sxy, s, 1.0))
    chair.matrix_world = (Matrix.Translation((st_c.x, st_c.y, 0)) @ Matrix.Translation(fw * off) @ Matrix.Rotation(st_yaw, 4, 'Z')
                          @ S @ Matrix.Translation((-cx, -cy, 0)))
    bpy.context.view_layer.update()


# search: chair a little forward/back and a little narrower/deeper so nothing of her goes into it on the sit frames
meshes = mocap.body_meshes(rig)
hz = P[:, T.map["Hips"], 2]
lo_f = int(np.argmin(hz))
probe = sorted(set([max(0, min(len(hz) - 1, lo_f + k)) for k in range(-50, 30, 3)]))
PTS = []
for f in probe:
    sc.frame_set(f0 + f)
    PTS.append(mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=3))
best = None
for off in np.arange(-0.10, 0.061, 0.02):
    for sxy in (0.7, 0.75, 0.8, 0.85, 0.95, 1.05):
        place(off, sxy)
        dgx = bpy.context.evaluated_depsgraph_get()
        tr = BVHTree.FromObject(chair, dgx)
        mwi = chair.matrix_world.inverted()
        pen = 0
        for pts in PTS:
            for p in pts:
                lp = mwi @ Vector(p)
                loc, nrm, _, d = tr.find_nearest(lp)
                if loc is not None and (lp - loc).dot(nrm) < 0 and d * s < 0.15:
                    pen += 1 + d * s * 1000
        if best is None or pen < best[0]:
            best = (pen, off, sxy)
print("CHAIRFIT", best)
place(best[1], best[2])
mocap.fix_floor(rig, res)
# (mocap.fix_hands not needed: no hand touches the chair; it folded the left elbow when tried)
act = rig.animation_data.action
posefix.clean_action(rig, act, f0)
posefix.smooth_action_upper(rig, act, 1.2, 1.6)

# ---- face: smile while waving, blinks
marks = res.info["marks"]
w0 = f0 + marks[1][0]; s0 = f0 + marks[2][0]
F.key_face(rig, f0, **F.EXPRESSIONS["neutral"])
F.key_face(rig, w0, **F.EXPRESSIONS["neutral"])
F.key_face(rig, w0 + 10, **F.EXPRESSIONS["smile"])
F.key_blink(rig, w0 + 28, F.EXPRESSIONS["smile"])
F.key_face(rig, s0 + 5, **F.EXPRESSIONS["smile"])
F.key_face(rig, s0 + 20, **F.EXPRESSIONS["neutral"])
F.key_blink(rig, f0 + 20, F.EXPRESSIONS["neutral"])
F.key_blink(rig, f1 - 20, F.EXPRESSIONS["neutral"])

rep = mocap.check(rig, res, obstacles=[chair], verbose=True)
print("PROPFRAMES", {k: [f for f, _ in v] for k, v in rep["props"].items()}, "JOINTS", rep["joints"], "MARKS", res.info["marks"])
q = qa_scan.scan(rig, f0, f1)
summary = {"frames": f1 - f0 + 1, "chair_scale": round(s, 3), "chair_fit": [int(best[0]), float(best[1]), best[2]], "check": {"floor": len(rep["floor"]),
           "props": {k: len(v) for k, v in rep["props"].items()}, "self": {k: v[:2] for k, v in rep["self"].items()},
           "joints": {k: len(v) for k, v in rep["joints"].items()}, "slide_cm": rep["slide_cm"]},
           "jitter_fail": q["jitter_fail"], "joint_fail": q["joint_fail"], "feet": q["feet"]}
json.dump(summary, open(os.path.join(outd, "mocap_test_qa.json"), "w"), indent=1)
print("QA", json.dumps(summary))
if check_only:
    sys.exit(0)

# ---- stage + smooth camera: slow lateral glide following her, gentle push-in at the end
mhlook.stage(); mhlook.render_settings(540, 960, spp)
sc.render.image_settings.file_format = 'PNG'
sc.frame_start, sc.frame_end = f0, f1
cam = sc.camera or mhlook.camera((0, -4, 1), (0, 0, 1), 40)
cam = sc.camera
cam.data.lens = 38
hp = P[:, T.map['Hips']]
from posefix import gsmooth
tgt = gsmooth(hp, 12.0)
for i, f in enumerate(range(f0, f1 + 1)):
    u = i / max(1, f1 - f0)
    tx, ty = tgt[i, 0], tgt[i, 1]
    tz = 0.95 - 0.25 * max(0, (u - 0.6) / 0.4)
    dist = 3.6 - 0.8 * u
    loc = Vector((tx + 1.2 - 0.8 * u, ty - dist, 1.25))
    cam.location = loc
    d = Vector((tx, ty, tz)) - loc
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
sc.render.filepath = os.path.join(outd, "mt_")
bpy.ops.render.render(animation=True)
print("RENDERED", f0, f1)
