"""Retarget mocap clips onto the old woman, clean them (posefix), fit props, fix floor contact, run mocap.check +
qa_scan, save each as Action 'old_woman__<clip>' (fake user).
~/bpyenv/bin/python build_library.py -- old_woman.blend out.blend results.json clip1,clip2,...
Every clip starts at frame 1, at (0,0), facing -Y."""
import bpy, sys, os, json, time, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "mocap"))
a = sys.argv[sys.argv.index("--") + 1:]
src, out, resj, clips = a[0], a[1], a[2], a[3].split(",")
bpy.ops.wm.open_mainfile(filepath=src)
import numpy as np
import mocap, posefix, qa_scan, outfits

rig = bpy.data.objects["OldWoman.rig"]
sc = bpy.context.scene
CHAIR = {"sit_down_get_up", "get_up_from_chair", "sit_on_stool", "sit_stool_stand_up", "typing_laptop",
         "tv_channel_surf", "drive"}
LADDER = {"climb_ladder", "climb_ladder_2"}
results = json.load(open(resj)) if os.path.exists(resj) else {}


def prop_dict(o):
    return {"name": o.name, "location": list(o.location), "rotation_z": o.rotation_euler.z,
            "dimensions": list(o.dimensions)}


def scan_jitter_only(f0, f1):
    return qa_scan.scan(rig, f0, f1, feet=False)


for clip in clips:
    t0 = time.time()
    name = "old_woman__" + clip
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    seq = mocap.Sequence(fps=30); seq.add(clip)
    res = posefix.apply_clean(rig, seq, name=name)
    obstacles, props = [], []
    try:
        if clip in CHAIR:
            try:
                ch = mocap.fit_chair(rig, res)
            except RuntimeError:
                ch = posefix.fit_seat(rig, res)
            obstacles += ch; props += [("chair", o) for o in ch]
        if clip in LADDER:
            ld = mocap.fit_ladder(rig, res)
            obstacles += ld; props += [("ladder", o) for o in ld]
        if clip in CHAIR:
            mocap.fix_hands(rig, res, obstacles)
    except Exception as e:
        print("PROPFAIL", clip, e)
    # floor: anything of the skinned mesh below the floor -> raise the hips (falls / lying / kneeling)
    lift = mocap.fix_floor(rig, res)
    act = rig.animation_data.action
    if act.name != name:                      # fix_floor / fix_hands re-wrote the action
        posefix.clean_action(rig, act, res.frames[0])
        posefix.smooth_action_upper(rig, act, 1.2, 1.6)
        bpy.data.actions.remove(bpy.data.actions[name]) if name in bpy.data.actions and bpy.data.actions[name] != act else None
        act.name = name
    # jitter: raise the smoothing of the upper body until the shake scan passes (max sigma 3)
    r = scan_jitter_only(*res.frames)
    sig = 1.6
    while r["jitter_fail"] and sig < 3.01:
        sig += 0.5
        posefix.smooth_action_upper(rig, act, 0.6, sig - 0.4)
        r = scan_jitter_only(*res.frames)
    rep = mocap.check(rig, res, obstacles=obstacles, verbose=False)
    q = qa_scan.scan(rig, *res.frames)
    act.use_fake_user = True
    act["clip"] = clip
    act["frames"] = list(res.frames)
    act["props"] = json.dumps([dict(kind=k, **prop_dict(o)) for k, o in props])
    nfail = (len(rep["floor"]) + sum(len(v) for v in rep["props"].values()) + sum(v[0] for v in rep["self"].values())
             + sum(len(v) for v in rep["joints"].values()))
    results[clip] = {
        "frames": res.frames[1] - res.frames[0] + 1,
        "check_fail": nfail,
        "check": {"floor": len(rep["floor"]), "props": {k: len(v) for k, v in rep["props"].items()},
                  "self": {k: v[:2] for k, v in rep["self"].items()}, "joints": {k: len(v) for k, v in rep["joints"].items()},
                  "slide_cm": rep["slide_cm"]},
        "floor_lift_cm": round(lift * 100, 1),
        "jitter_fail": q["jitter_fail"], "jitter_worst": {k: v for k, v in q["jitter"].items() if v[2]},
        "joint_fail": q["joint_fail"], "joints": q["joints"],
        "feet_fail": q.get("feet_fail", 0), "feet": q.get("feet"),
        "arm_sigma": sig, "clamped": res.info.get("clamped_post"), "stance_widen_deg": res.info.get("stance_widen_deg"),
        "props": [dict(kind=k, **prop_dict(o)) for k, o in props],
        "sec": round(time.time() - t0, 1),
    }
    print("CLIP", clip, json.dumps({k: results[clip][k] for k in ("frames", "check_fail", "jitter_fail", "joint_fail", "feet_fail", "sec")}), flush=True)
    for k, o in props:
        bpy.data.objects.remove(o)
    json.dump(results, open(resj, "w"), indent=1)
    rig.animation_data.action = None

# keep only the library actions in the output
for ac in list(bpy.data.actions):
    if not ac.name.startswith("old_woman__"):
        bpy.data.actions.remove(ac)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("SAVED", out)
