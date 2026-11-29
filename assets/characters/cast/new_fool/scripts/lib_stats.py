"""Phase A of the mocap library: retarget every clip (constraints muted) and record each body bone's local Euler XYZ
range (the space the Limit Rotation constraints work in). joint_limits.install(rig, observed=...) uses it so the
constraints never cut clean mocap, while hinges stay strictly anatomical.
    ~/bpyenv/bin/python lib_stats.py -- <rig.blend> <out.json> <i> <n>     (worker i of n)"""
import bpy, sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from scipy.spatial.transform import Rotation
import lib_tools as L, mocap, clip_sections as CS
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); out = a[1]; wi, wn = int(a[2]), int(a[3])
rig = bpy.data.objects["NewFool.rig"]
for pb in rig.pose.bones:
    for c in pb.constraints:
        c.mute = True
clips = [r["name"] for r in mocap.clip_index()][wi::wn]
stats = {}
for clip in clips:
    b = mocap.load_clip(clip)
    s, e = CS.section(clip, (len(b.local) - 1) * b.frame_time)
    seq = mocap.Sequence(30); seq.add(clip, start=s, end=e)
    res = L.apply_clean(rig, seq, level=clip not in CS.NO_LEVEL)
    act = rig.animation_data.action
    q = {}
    for fc in act.fcurves:
        if fc.data_path.endswith("rotation_quaternion"):
            bn = fc.data_path.split('"')[1]
            n = len(fc.keyframe_points); co = np.empty(n * 2); fc.keyframe_points.foreach_get("co", co)
            q.setdefault(bn, [None] * 4)[fc.array_index] = co[1::2]
    for bn, comps in q.items():
        if any(c is None for c in comps):
            continue
        w, x, y, z = comps
        eul = np.degrees(Rotation.from_quat(np.stack([x, y, z, w], 1)).as_euler("xyz"))
        lo, hi = np.percentile(eul, 0.5, axis=0), np.percentile(eul, 99.5, axis=0)
        st = stats.setdefault(bn, {"lo": [999] * 3, "hi": [-999] * 3, "by": {}})
        st["lo"] = np.minimum(st["lo"], lo).tolist(); st["hi"] = np.maximum(st["hi"], hi).tolist()
        st["by"][clip] = [lo.round(1).tolist(), hi.round(1).tolist()]
    bpy.data.actions.remove(act)
    print("STAT", clip, flush=True)
json.dump(stats, open(out, "w"))
print("STATS DONE")
