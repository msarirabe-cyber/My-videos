"""mocap_test.mp4 (6 s, 540x960): walk -> sit down on a real chair (Poly Haven dining_chair_02, CC0, fitted to the
motion's seat) -> seated wave (right arm only, masked from the CMU 'wave_hello' clip) -> smile -> blink.
All body motion is CMU mocap (lib_tools.apply_clean); the face uses the face controls.
    ~/bpyenv/bin/python render_test.py -- <new_fool.blend> <out.mp4> [spp]"""
import bpy, sys, os, math, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import studio, face_ctl, lib_tools as L, mocap, pose_cast
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index("--") + 1:]
src, out = a[0], a[1]; spp = int(a[2]) if len(a) > 2 else 16
bpy.ops.wm.open_mainfile(filepath=src)
rig = bpy.data.objects["NewFool.rig"]
sc = bpy.context.scene
FPS = 30
# ---- body: walk 1.6 s into the sit-down, hold seated
seq = mocap.Sequence(FPS)
seq.add("walk", start=0.6, end=2.4)
seq.add("sit_down_get_up", start=0.2, end=2.3, blend=0.8, hold=4.0, turn=90)   # walk in from the side, turn, sit
res = L.apply_clean(rig, seq, sigma=2.0, name="test_body")
F0, F1 = res.frames
# ---- right arm from the wave clip while seated
seqw = mocap.Sequence(FPS); seqw.add("wave", start=3.5, end=5.0)        # hand up beside the head, waving
tmp = bpy.data.objects.new("tmp_rig", rig.data); sc.collection.objects.link(tmp); bpy.context.view_layer.update()
tmp.matrix_world = rig.matrix_world
resw = L.apply_clean(tmp, seqw, sigma=2.0, name="test_wave", plant=False)
ARM = ["RightShoulder", "shoulder01.R", "RightArm", "upperarm02.R", "RightForeArm", "lowerarm02.R", "RightHand"]
act, actw = res.action, resw.action
t_wave = int(3.2 * FPS)              # wave starts at 3.2 s (seated by then)
nb = int(0.45 * FPS)
for bn in ARM:
    for i in range(4):
        fa = act.fcurves.find(f'pose.bones["{bn}"].rotation_quaternion', index=i)
        fw = actw.fcurves.find(f'pose.bones["{bn}"].rotation_quaternion', index=i)
        if fa is None or fw is None:
            continue
        n = len(fa.keyframe_points); co = np.empty(n * 2); fa.keyframe_points.foreach_get("co", co)
        m = len(fw.keyframe_points); cw = np.empty(m * 2); fw.keyframe_points.foreach_get("co", cw)
        va, vw = co[1::2], cw[1::2]
        for k in range(m):
            f = t_wave + k
            if f >= n:
                break
            w = min(1.0, k / nb, (m - 1 - k) / nb)
            w = 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, w)))
            va[f] = va[f] * (1 - w) + vw[k] * w            # (renormalised by Blender)
        co[1::2] = va; fa.keyframe_points.foreach_set("co", co); fa.update()
bpy.data.objects.remove(tmp); bpy.data.actions.remove(actw)
rig.animation_data.action = act
# open hand while waving (finger pose only - allowed on top of mocap), relaxed before/after
import pose_cast as _pc
for f, open_ in ((t_wave, False), (t_wave + 8, True), (t_wave + 40, True), (t_wave + 52, False)):
    for F in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
        for k, a_ in zip((1, 2, 3), _pc.RELAX[F]):
            pb = rig.pose.bones[f"RightHand{F}{k}"]; pb.rotation_mode = 'QUATERNION'
            from mathutils import Quaternion as _Q
            pb.rotation_quaternion = _Q((1, 0, 0), math.radians(a_ * (0.25 if open_ else 1.0)))
            pb.keyframe_insert("rotation_quaternion", frame=f + 1)
# ---- chair: real model placed on the seat the motion needs
cb = L.check_mode(rig)                      # fit_chair needs unmasked, unsubdivided meshes
chair_box = mocap.fit_chair(rig, res, None)
bpy.data.objects.remove(cb); bpy.data.objects["NewFool"].hide_viewport = False
seat = [o for o in chair_box if o.name.startswith("Chair_seat")][0]
bb = np.array([seat.matrix_world @ Vector(c) for c in seat.bound_box])
seat_top = bb[:, 2].max(); seat_c = bb.mean(0)
back = [o for o in chair_box if "back" in o.name]
back_c = np.array(back[0].matrix_world.translation) if back else seat_c + np.array([0, 0.2, 0])
for o in chair_box:
    bpy.data.objects.remove(o)
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, "..", "props", "dining_chair_02", "dining_chair_02.gltf"))
chair = [o for o in bpy.data.objects if o not in before and o.type == 'MESH' and len(o.data.vertices) > 100][0]
for o in set(bpy.data.objects) - before - {chair}:
    bpy.data.objects.remove(o)
chair.parent = None; chair.matrix_world = Matrix.Identity(4); bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
tree = BVHTree.FromObject(chair, dg)
hit = tree.ray_cast(Vector((0, -0.05, 0.7)), Vector((0, 0, -1)))
model_seat = hit[0].z if hit[0] else 0.46
sc_f = seat_top / model_seat
yaw = math.atan2(back_c[1] - seat_c[1], back_c[0] - seat_c[0]) - math.pi / 2     # model back is +Y
chair.matrix_world = Matrix.Translation(Vector((seat_c[0], seat_c[1], 0))) @ Matrix.Rotation(yaw, 4, 'Z') @ \
    Matrix.Diagonal((sc_f, sc_f, sc_f, 1)) @ Matrix.Translation(Vector((0, 0.03, 0)))
print("CHAIR scale", round(sc_f, 3), "seat", round(seat_top, 3))
# ---- face: neutral, smile after the wave, blink, back to a soft smile
pose_cast.strip_fcurves(rig, face_ctl.face_bones())
face_ctl.key(rig, F0)
face_ctl.key(rig, int(4.5 * FPS))
face_ctl.key(rig, int(4.9 * FPS), "smile")
face_ctl.blink(rig, int(2.3 * FPS))
face_ctl.blink(rig, int(5.3 * FPS), "smile")
face_ctl.key(rig, F1, "smile")
# ---- render
studio.render_settings(540, 960, spp); studio.stage()
sc.render.fps = FPS
cam = studio.camera((0, 0, 1.0), 4.0, 0, 1.2, 40)
P = mocap.target_fk(res.T, res.M, res.hips)
hp = P[:, res.T.map["Hips"]]
lr = P[:, res.T.map["LeftUpLeg"]] - P[:, res.T.map["RightUpLeg"]]
fwd = np.cross(lr, [0, 0, 1.0]); yaw = np.unwrap(np.arctan2(fwd[:, 0], -fwd[:, 1]))
from scipy.ndimage import gaussian_filter1d as _g
yaw = _g(yaw, 12.0, mode="nearest")                      # camera keeps a front-3/4 view as he turns to sit
for f in range(F0, min(F1, F0 + 6 * FPS) + 1):
    k = f - F0
    tgt = Vector((hp[k, 0], hp[k, 1], 0.95))
    # camera glides with him, slight push-in as he sits (front 3/4 view)
    push = min(1.0, max(0.0, (k - 135) / 30.0))                  # push in on the face for the smile + blink
    tgt = tgt.lerp(Vector((hp[k, 0], hp[k, 1], 1.25)), push)
    off = Vector((-1.6 + 0.2 * k / 180, -3.4 + 0.6 * k / 180, 0.25)) * (1.0 - 0.6 * push)
    off.rotate(Matrix.Rotation(yaw[k], 3, 'Z'))
    cam.location = tgt + off
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
for fc in cam.animation_data.action.fcurves:
    n = len(fc.keyframe_points); co = np.empty(n * 2); fc.keyframe_points.foreach_get("co", co)
    from scipy.ndimage import gaussian_filter1d
    co[1::2] = gaussian_filter1d(co[1::2], 6.0, mode="nearest"); fc.keyframe_points.foreach_set("co", co); fc.update()
tmpd = out + "_frames"; os.makedirs(tmpd, exist_ok=True)
sc.frame_start, sc.frame_end = F0, min(F1, F0 + 6 * FPS - 1)
sc.render.filepath = tmpd + "/f_"
bpy.ops.render.render(animation=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-start_number", str(F0), "-i", tmpd + "/f_%04d.png",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", out], check=True)
shutil.rmtree(tmpd)
bpy.ops.wm.save_as_mainfile(filepath=out.replace(".mp4", "_scene.blend"), compress=True)
print("TEST DONE", out)
