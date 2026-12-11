"""friend_man__idle_stand and friend_man__idle_sit: calm human idles from CMU mocap (never frozen, never fidgety)
+ blinks every 2-6 s keyed on the eyelid bones (MakeHuman UpperLidClosed pose units, 4-frame blinks).
idle_stand = CMU 111_28 'Standing still' 0-4.8 s (upright, arms relaxed by the thighs, weight shifts), played twice with a 0.6 s cross-fade.
idle_sit   = the seated stretch of CMU 111_09 'Get up from chair' (before he gets up), played at 0.45x speed and looped 4x with cross-fades
             -> slow breathing-like micro motion while seated; chair fitted under him (mocap.fit_chair).
    ~/bpyenv/bin/python idle_actions.py -- <base.blend> <out.blend> <results.json>"""
import bpy, sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import addon_utils
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
import fm_tools, lib_clip, face, face_friend
from fm_tools import mocap
rig = fm_tools.rig()
subs = [m for o in bpy.data.objects for m in getattr(o, 'modifiers', []) if m.type == 'SUBSURF' and m.show_viewport]
for m_ in subs:
    m_.show_viewport = False
curls = bpy.data.objects.get("FriendMan.curls")
if curls:
    curls.hide_viewport = True
base = rig.location.copy()
# where is he seated in get_up_from_chair? retarget once and look at the hips height
seq = mocap.Sequence(fps=30); seq.add("get_up_from_chair", start=0.0)
res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0)
hz = res.hips[:, 2]
seated = np.nonzero(hz < hz.min() + 0.03)[0]
# the first continuous seated run
run_end = seated[0]
while run_end + 1 < len(hz) and hz[run_end + 1] < hz.min() + 0.03:
    run_end += 1
t0, t1 = seated[0] / 30.0, max(seated[0] / 30.0 + 0.8, run_end / 30.0 - 0.15)
print("SEATED", t0, t1)
bpy.data.actions.remove(res.action)
lib_clip.SPECIAL["idle_stand"] = [dict(clip="idle_standing", start=0.0, end=4.8, blend=0.6), dict(clip="idle_standing", start=0.0, end=4.8, blend=0.6)]
# the calm seated stretch is short: loop it 4x with 0.6 s cross-fades (start/end poses are both calm seated)
lib_clip.SPECIAL["idle_sit"] = [dict(clip="get_up_from_chair", start=t0, end=t1, speed=0.45, blend=0.6) for _ in range(4)]
lib_clip.CHAIR.add("idle_sit")
results = {}
units = face.load_units()
lids = [b for u in ("LeftUpperLidClosed", "RightUpperLidClosed") for b in units[u]]
for name in ("idle_stand", "idle_sit"):
    r, props = lib_clip.process(rig, name, base)
    act = bpy.data.actions[f"friend_man__{name}"]
    rig.animation_data.action = act
    # idle rule (CLAUDE 10.12 A): no looking around - keep only 30 % of the actor's neck/head motion
    from mathutils import Quaternion
    for bn in ("Neck", "neck02", "neck03", "Head"):
        fc = [act.fcurves.find(f'pose.bones["{bn}"].rotation_quaternion', index=i) for i in range(4)]
        if not all(fc):
            continue
        n = len(fc[0].keyframe_points)
        co = [np.empty(n * 2) for _ in range(4)]
        for i in range(4):
            fc[i].keyframe_points.foreach_get("co", co[i])
        for j in range(n):
            q = Quaternion([co[i][2 * j + 1] for i in range(4)])
            q = Quaternion().slerp(q, 0.3)
            for i in range(4):
                co[i][2 * j + 1] = q[i]
        for i in range(4):
            fc[i].keyframe_points.foreach_set("co", co[i]); fc[i].update()
    f0, f1 = (int(x) for x in act.frame_range)
    # blinks: eyelid bones only (face shape keys stay free for the video's expressions)
    rng = np.random.default_rng(3 if name == "idle_stand" else 5)
    f = f0 + 20
    blinks = []
    while f < f1 - 6:
        blinks.append(f)
        f += int(rng.uniform(2.0, 6.0) * 30)
    for b in lids:
        rig.pose.bones[b].rotation_mode = 'QUATERNION'
    def key_lids(w, fr):
        face_friend.set_controls(rig, {"blink": w}, units)
        for b in lids:
            rig.pose.bones[b].keyframe_insert("rotation_quaternion", frame=fr, group="face")
    key_lids(0.0, f0)
    for b_ in blinks:
        for df, w in ((-2, 0.0), (0, 0.65), (1, 1.0), (2, 0.6), (4, 0.0)):
            key_lids(w, b_ + df)
    key_lids(0.0, f1)
    r["blinks"] = blinks
    act.use_fake_user = True
    results[name] = r
    for p in props:
        p.hide_viewport = True; p.hide_render = True
    print("IDLE", name, json.dumps(r)[:400], flush=True)
rig.animation_data.action = None
rig.location = base
for m_ in subs:
    m_.show_viewport = True
if curls:
    curls.hide_viewport = False
json.dump(results, open(a[2], "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
