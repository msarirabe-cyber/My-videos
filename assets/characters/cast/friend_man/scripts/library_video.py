"""mocap_library.mp4: a quick montage of every friend_man__<clip> action (about 1.3 s each, in clips.csv order,
no on-screen text - the order is listed in the README). Camera: 3/4 front, follows the hips, full body.
    ~/bpyenv/bin/python library_video.py -- <library.blend> <frames_dir> [spp] [WxH] [seconds] [clip,clip,..]"""
import bpy, sys, os, math, csv, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import addon_utils
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
a = sys.argv[sys.argv.index("--") + 1:]
src, outd = a[0], a[1]
spp = int(a[2]) if len(a) > 2 else 8
W, H = (int(x) for x in (a[3].split("x") if len(a) > 3 else ("360", "640")))
secs = float(a[4]) if len(a) > 4 else 1.3
only = a[5].split(",") if len(a) > 5 and a[5] != 'all' else None
step = int(a[6]) if len(a) > 6 else 2      # render every 2nd frame (15 fps montage) to keep 82 clips affordable
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
import fm_tools, look_friend, mhlook
from mathutils import Vector
rig = fm_tools.rig()
look_friend.mhlook.TEX = mhlook.TEX
mhlook.stage(); mhlook.render_settings(W, H, spp)
sc = bpy.context.scene
cam = mhlook.camera((0, -4, 1.3), (0, 0, 1.0), 32)
clips = [r["name"] for r in csv.DictReader(open(os.path.join(fm_tools.ROOT, "mocap", "clips.csv")))]
LYING = {"fall_on_face", "fall_banana_slip", "fall_rug_pull", "get_up_from_floor", "get_up_from_floor_2", "lay_down",
         "sit_ground"}
# where in each clip the montage piece starts (seconds) - the characteristic part of the clip
START = {"cheer": 3.4, "surprised": 4.2, "kneel": 1.0, "fall_on_face": 0.8, "fall_banana_slip": 0.6, "fall_rug_pull": 0.4,
         "sit_down_get_up": 1.0, "get_up_from_chair": 1.0, "pick_up_box": 1.5, "place_object": 2.8, "lay_down": 3.0,
         "jump_up": 0.6, "jump_vertical": 0.5, "jump_forward": 0.5, "wave": 1.0, "drink_coffee": 2.0, "phone_answer": 1.0,
         "climb_ladder": 1.0, "climb_ladder_2": 2.0, "stretch_yawn": 0.8, "drag_heavy": 1.0, "dig": 1.0, "dig_hole": 1.0,
         "shrug": 0.5, "shrug_2": 0.5, "high_five": 0.2, "handshake": 0.4, "laugh": 1.0, "cry": 1.0}
index = []
fr = 0
props = {o.name: o for o in bpy.data.objects if o.name.startswith("friend_man__")}
for clip in clips + ["idle_stand", "idle_sit"]:
    if only and clip not in only:
        continue
    act = bpy.data.actions.get(f"friend_man__{clip}")
    if act is None:
        continue
    rig.animation_data.action = act
    f0, f1 = (int(x) for x in act.frame_range)
    n = int(secs * 30)
    s = f0 + int(START.get(clip, 0.0) * 30)
    s = max(f0, min(s, f1 - n))
    for o in props.values():
        on = o.name.startswith(f"friend_man__{clip}__")
        o.hide_render = not on; o.hide_viewport = not on
    index.append((clip, fr / 30.0))
    for f in range(s, min(f1, s + n) + 1, step):
        sc.frame_set(f)
        h = rig.matrix_world @ rig.pose.bones["Hips"].head
        hd = rig.matrix_world @ rig.pose.bones["Head"].head
        cz = (h.z + hd.z) / 2 if clip not in LYING else max(0.45, (h.z + hd.z) / 2)
        if clip not in LYING:
            cz = 0.9
        # fixed 3/4 front offset from a slowly following anchor (computed once per clip piece)
        if f == s:
            anchor = Vector((h.x, h.y, 0))
        tgt = anchor.lerp(Vector((h.x, h.y, 0)), 0.85)
        cam.location = tgt + Vector((-2.2, -3.6, 0)) + Vector((0, 0, 1.35 if clip not in LYING else 1.6))
        d = Vector((tgt.x, tgt.y, cz)) - cam.location
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(outd, f"f{fr:05d}.png")
        if not os.path.exists(sc.render.filepath):
            bpy.ops.render.render(write_still=True)
        fr += 1
    print("CLIPDONE", clip, fr, flush=True)
json.dump(index, open(os.path.join(outd, "index.json"), "w"), indent=0)
