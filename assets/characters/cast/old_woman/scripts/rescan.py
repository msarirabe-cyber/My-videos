"""Re-run qa_scan (final definition) on saved library actions; updates the results JSON in place.
~/bpyenv/bin/python rescan.py -- old_woman.blend lib.blend results.json"""
import bpy, sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "mocap"))
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
import qa_scan
with bpy.data.libraries.load(a[1]) as (s_, d_):
    d_.actions = [n for n in s_.actions if n.startswith("old_woman__")]
R = json.load(open(a[2]))
rig = bpy.data.objects["OldWoman.rig"]
if rig.animation_data is None:
    rig.animation_data_create()
for act in d_.actions:
    clip = act.name.replace("old_woman__", "")
    rig.animation_data.action = act
    f0, f1 = [int(x) for x in act["frames"]]
    q = qa_scan.scan(rig, f0, f1)
    r = R[clip]
    r.update({"jitter_fail": q["jitter_fail"], "jitter_worst": {k: v for k, v in q["jitter"].items() if v[2]},
              "joint_fail": q["joint_fail"], "joints": q["joints"], "feet_fail": q.get("feet_fail", 0), "feet": q.get("feet")})
    print("RESCAN", clip, q["jitter_fail"], q["joint_fail"], q.get("feet_fail", 0), flush=True)
json.dump(R, open(a[2], "w"), indent=1)
