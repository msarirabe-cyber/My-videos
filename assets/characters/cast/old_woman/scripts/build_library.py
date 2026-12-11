"""Retarget mocap clips onto the old woman, clean them (posefix), fit props, fix floor contact, run mocap.check +
qa_scan, save each as Action 'old_woman__<clip>' (fake user).
~/bpyenv/bin/python build_library.py -- old_woman.blend out.blend results.json clip1,clip2,...
Every clip starts at frame 1, at (0,0), facing -Y."""
import bpy, sys, os, json, time, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "mocap"))
a = sys.argv[sys.argv.index("--") + 1:]
src, outpath, resj, clips = a[0], a[1], a[2], a[3].split(",")
bpy.ops.wm.open_mainfile(filepath=src)
import numpy as np
import mocap, posefix, qa_scan, outfits

rig = bpy.data.objects["OldWoman.rig"]
sc = bpy.context.scene
CHAIR = {"sit_down_get_up", "get_up_from_chair", "sit_on_stool", "sit_stool_stand_up", "typing_laptop",
         "tv_channel_surf", "drive"}
SEAT_SLAB = {"drive", "typing_laptop", "tv_channel_surf", "sit_on_stool", "sit_stool_stand_up"}
LADDER = {"climb_ladder", "climb_ladder_2"}
results = json.load(open(resj)) if os.path.exists(resj) else {}


def prop_dict(o):
    return {"name": o.name, "location": list(o.location), "rotation_z": o.rotation_euler.z,
            "dimensions": list(o.dimensions)}


def scan_jitter_only(f0, f1):
    return qa_scan.scan(rig, f0, f1, feet=False)


# tested idles (CAST_TASK): real CMU idle mocap, slowed, + blinks every 2-6 s (eyelid face units keyed)
SPECIAL = {"idle_stand": dict(clip="idle_still", start=0.0, end=None, speed=0.8),
           "idle_sit": dict(clip="get_up_from_chair", start=0.0, end=2.3, speed=0.5)}
if any(c in SPECIAL for c in clips):
    CHAIR.add("idle_sit"); SEAT_SLAB.add("idle_sit")


def process(clip, hips_sigma):
    name = "old_woman__" + clip
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    seq = mocap.Sequence(fps=30)
    if clip in SPECIAL:
        sp = SPECIAL[clip]
        seq.add(sp["clip"], start=sp["start"], end=sp["end"], speed=sp["speed"])
    else:
        seq.add(clip)
    res = posefix.apply_clean(rig, seq, name=name, hips_sigma=hips_sigma)
    obstacles, props = [], []
    try:
        if clip in CHAIR:
            ch = posefix.fit_seat(rig, res) if clip in SEAT_SLAB else mocap.fit_chair(rig, res)
            obstacles += ch; props += [("chair", o) for o in ch]
        if clip in LADDER:
            ld = mocap.fit_ladder(rig, res)
            obstacles += ld; props += [("ladder", o) for o in ld]
        if clip in CHAIR:
            mocap.fix_hands(rig, res, obstacles)
    except Exception as e:
        print("PROPFAIL", clip, e)
    lift = mocap.fix_floor(rig, res)
    act = rig.animation_data.action
    if act.name != name:
        posefix.clean_action(rig, act, res.frames[0])
        posefix.smooth_action_upper(rig, act, 1.2, 1.6)
        if name in bpy.data.actions and bpy.data.actions[name] != act:
            bpy.data.actions.remove(bpy.data.actions[name])
        act.name = name
    r = scan_jitter_only(*res.frames)
    sig = 1.6
    while r["jitter_fail"] and sig < 3.01:
        sig += 0.5
        posefix.smooth_action_upper(rig, act, 0.6, sig - 0.4)
        r = scan_jitter_only(*res.frames)
    # still shaking somewhere: smooth only there (arm chain for a hand/arm, whole body + pelvis for the trunk)
    for it in range(8):
        if not r["jitter_fail"]:
            break
        for b, frs in r.get("jitter_frames", {}).items():
            if "Hand" in b or "Arm" in b or "Shoulder" in b:
                side = "Left" if b.startswith("Left") else "Right"
                posefix.smooth_action_local(rig, act, frs, set(posefix.ARM_CHAIN[side]), 3.0 + 1.5 * it, radius=6 + it)
            else:
                allb = {pb.name for pb in rig.pose.bones}
                posefix.smooth_action_local(rig, act, frs, allb, 2.5 + it, radius=6 + it, loc=True)
        r = scan_jitter_only(*res.frames)
    rep = mocap.check(rig, res, obstacles=obstacles, verbose=False)
    q = qa_scan.scan(rig, *res.frames)
    nfail = (len(rep["floor"]) + sum(len(v) for v in rep["props"].values()) + sum(v[0] for v in rep["self"].values())
             + sum(len(v) for v in rep["joints"].values()))
    out = {
        "frames": res.frames[1] - res.frames[0] + 1,
        "check_fail": nfail,
        "check": {"floor": len(rep["floor"]), "props": {k: len(v) for k, v in rep["props"].items()},
                  "self": {k: v[:3] for k, v in rep["self"].items()}, "joints": {k: v for k, v in rep["joints"].items()},
                  "slide_cm": rep["slide_cm"]},
        "floor_lift_cm": round(lift * 100, 1),
        "jitter_fail": q["jitter_fail"], "jitter_worst": {k: v for k, v in q["jitter"].items() if v[2]},
        "joint_fail": q["joint_fail"], "joints": q["joints"],
        "feet_fail": q.get("feet_fail", 0), "feet": q.get("feet"),
        "arm_sigma": sig, "hips_sigma": hips_sigma, "clamped": res.info.get("clamped_post"),
        "stance_widen_deg": res.info.get("stance_widen_deg"),
        "props": [dict(kind=k, **prop_dict(o)) for k, o in props],
    }
    return res, act, props, out


for clip in clips:
    t0 = time.time()
    best = None
    for hs in (1.5, 2.5, 3.5):
        res, act, props, out = process(clip, hs)
        tot = out["check_fail"] + out["jitter_fail"] + out["joint_fail"] + out["feet_fail"]
        if best is None or tot < best[0]:
            best = (tot, hs)
        for k, o in props:
            bpy.data.objects.remove(o)
        if tot == 0 or out["jitter_fail"] == 0:
            break
    if best[1] != hs:
        res, act, props, out = process(clip, best[1])
        for k, o in props:
            bpy.data.objects.remove(o)
    if clip in SPECIAL:
        import face_ow, random
        rnd = random.Random(7)
        f = res.frames[0] + 40
        face_ow.key_face(rig, res.frames[0], **face_ow.EXPRESSIONS["neutral"])
        while f + 4 < res.frames[1]:
            face_ow.key_blink(rig, f, face_ow.EXPRESSIONS["neutral"])
            f += rnd.randint(60, 150)
        rig.animation_data.action = act
    act.use_fake_user = True
    act["clip"] = clip
    act["frames"] = list(res.frames)
    act["props"] = json.dumps(out["props"])
    out["sec"] = round(time.time() - t0, 1)
    results[clip] = out
    print("CLIP", clip, json.dumps({k: out[k] for k in ("frames", "check_fail", "jitter_fail", "joint_fail", "feet_fail", "hips_sigma", "sec")}), flush=True)
    json.dump(results, open(resj, "w"), indent=1)
    rig.animation_data.action = None

# keep only the library actions in the output
for ac in list(bpy.data.actions):
    if not ac.name.startswith("old_woman__"):
        bpy.data.actions.remove(ac)
bpy.ops.wm.save_as_mainfile(filepath=outpath, compress=True)
print("SAVED", outpath)
