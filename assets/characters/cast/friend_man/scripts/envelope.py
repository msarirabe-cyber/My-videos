"""envelope of local Euler (XZY) rotations of every constrained bone over all library actions -> face/limits_envelope.json"""
import bpy, sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from mathutils import Quaternion
import limits
a = sys.argv[sys.argv.index("--") + 1:]
env = {}
for f in a:
    bpy.ops.wm.open_mainfile(filepath=f)
    rig = bpy.data.objects["FriendMan.rig"]
    T = limits.table(rig)
    for act in bpy.data.actions:
        if not act.name.startswith("friend_man__"):
            continue
        for b in T:
            fc = [act.fcurves.find(f'pose.bones["{b}"].rotation_quaternion', index=i) for i in range(4)]
            if not all(fc):
                continue
            n = len(fc[0].keyframe_points)
            vals = np.empty((4, n * 2))
            for i in range(4):
                fc[i].keyframe_points.foreach_get("co", vals[i])
            q = vals[:, 1::2].T
            e = np.degrees(np.array([Quaternion(v).to_euler('XZY')[:] for v in q]))
            cur = env.setdefault(b, [[999, -999], [999, -999], [999, -999]])
            for k in range(3):
                cur[k][0] = min(cur[k][0], float(e[:, k].min())); cur[k][1] = max(cur[k][1], float(e[:, k].max()))
out = os.path.join(HERE, "..", "face", "limits_envelope.json")
json.dump({b: [[round(x, 1) for x in ax] for ax in v] for b, v in env.items()}, open(out, "w"), indent=0)
print("ENVELOPE", len(env))
