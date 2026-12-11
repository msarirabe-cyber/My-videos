"""face_test.mp4 frames (UPDATES 2026-11-28 'faces must look normal' test): 3.5 s face close-up on the calm standing
idle: talk (visemes open/close), blink, smile, back to neutral, shock, sad - all eased (0.15-0.4 s), never snapping.
    ~/bpyenv/bin/python face_test.py -- <friend_man.blend> <frames_dir> [spp] [WxH]"""
import bpy, sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import addon_utils
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
a = sys.argv[sys.argv.index("--") + 1:]
src, outd = a[0], a[1]
spp = int(a[2]) if len(a) > 2 else 12
W, H = (int(x) for x in (a[3].split("x") if len(a) > 3 else ("540", "960")))
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
import fm_tools, face, face_friend, look_friend, mhlook
from mathutils import Vector
rig = fm_tools.rig()
rig.animation_data_create()
rig.animation_data.action = bpy.data.actions["friend_man__idle_stand"].copy()
units = face.load_units()
# expression track (frame, controls)
K = [(1, {}), (6, {"v_aa": 0.8}), (10, {"v_O": 0.7}), (14, {"v_PP": 1.0}), (18, {"v_E": 0.8}), (22, {"v_aa": 0.9}),
     (26, {"v_sil": 1.0}), (30, {}), (34, {"blink": 1.0}), (37, {}), (44, {}), (54, {"smile": 0.85}), (66, {"smile": 0.85}),
     (76, {}), (80, {}), (88, {"shock": 1.0}), (98, {"shock": 1.0}), (104, {}), (110, {"sad": 1.0}), (118, {"sad": 1.0})]
for f, c in K:
    ctl = {}
    for k, v in c.items():
        if k in face_friend.EXPRESSIONS:
            ctl.update(face_friend.EXPRESSIONS[k])
        else:
            ctl[k] = v
    face_friend.key_controls(rig, ctl, f, units)
# idle_stand already blinks on its own: drop its eyelid keys inside this test so the planned blink is the only one
look_friend.mhlook.TEX = mhlook.TEX
mhlook.stage(); mhlook.render_settings(W, H, spp)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, 120
sc.frame_set(1)
P = rig.pose.bones
for f in range(1, 121, 10):
    sc.frame_set(f)
    eyes = (rig.matrix_world @ P["eye.L"].head + rig.matrix_world @ P["eye.R"].head) / 2
    head = rig.matrix_world @ P["Head"].head
    fwd = eyes - head; fwd.z = 0; fwd.normalize()
    tgt = eyes + Vector((0, 0, -0.03))
    cam = mhlook.camera(tuple(tgt + fwd * 0.62 + fwd.cross(Vector((0, 0, 1))) * (0.10 - 0.002 * f) + Vector((0, 0, 0.02))),
                        tuple(tgt), 60)
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
for f in range(1, 121):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(outd, f"f{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print("FRAME", f, flush=True)
