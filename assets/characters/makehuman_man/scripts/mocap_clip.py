"""3 s mocap test: CMU walk (143_32) blending into CMU standing idle (111_28), with a blink.
~/bvenv/bin/python mocap_clip.py <in.blend> <frames_dir> [pct] [samples]"""
import bpy, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "mocap"))
import look, face, mocap
from mathutils import Vector

args = sys.argv[1:]
src, outd = args[0], args[1]
pct = int(args[2]) if len(args) > 2 else 50
spp = int(args[3]) if len(args) > 3 else 24
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
rig = bpy.data.objects["MH_Man.rig"]
units = face.load_units()

seq = mocap.Sequence(fps=30)
seq.add("walk", start=1.0, end=3.0)                 # ~2 s of walking
seq.add("idle_standing", start=0.5, end=2.5, blend=0.5)
# walking along +X (heading 90), starting left of frame
res = mocap.apply(rig, seq, start_frame=1, at=(-1.9, 0.0), heading=90)
rep = mocap.check(rig, res)

# face: neutral, eyes on the path ahead; one blink after he stops (frames 72-76)
face.key_expression(rig, "neutral", 1, units)
face.key_expression(rig, "neutral", 70, units)
face.key_expression(rig, ({"LeftUpperLidClosed": 1.0, "RightUpperLidClosed": 1.0},
                          {"eyeBlinkLeft": 1.0, "eyeBlinkRight": 1.0}), 73, units)
face.key_expression(rig, "neutral", 76, units)

look.apply_look(); look.stage(); look.render_settings(1080, 1920, spp)
sc.render.resolution_percentage = pct
sc.frame_start, sc.frame_end = 1, 90
sc.render.fps = 30

# camera: front three-quarter, tracks him (side tracking that eases to a slow push-in as he stops)
cam = look.camera((0, -4, 1.3), (0, 0, 1.0), 35)
hips = rig.pose.bones["Hips"]
pts = []
for f in range(1, 91):
    sc.frame_set(f)
    pts.append((rig.matrix_world @ hips.head).copy())
# smooth the hips path (no jitter in the camera)
sm = []
for i in range(len(pts)):
    a = pts[max(0, i - 6):i + 7]
    sm.append(sum(a, Vector()) / len(a))
for i, p in enumerate(sm):
    f = i + 1
    t = i / 89.0
    dist = 3.6 - 0.9 * (t * t * (3 - 2 * t))        # slow push-in over the clip
    loc = Vector((p.x + 1.3 - 0.6 * t, p.y - dist, 1.35 - 0.1 * t))
    tgt = Vector((p.x + 0.25 * (1 - t), p.y, 1.05 + 0.25 * t))
    cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)

sc.render.filepath = os.path.join(outd, "f_")
bpy.ops.render.render(animation=True)
print("CLIP DONE", rep if not isinstance(rep, dict) else {k: (v if not isinstance(v, (list, dict)) else len(v)) for k, v in rep.items()})
