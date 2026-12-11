"""Retarget mocap clips onto the kid and save each as a named action kid__<clip>, with checks.
~/bpyenv/bin/python library.py -- <kid.blend> <out_shard.blend> <out.json> clip1,clip2,...
Per clip: mocap.apply (+ kid leg-IK patch + smoothing before foot planting) -> upright spine/neck/head ->
props the motion needs (chair / ladder / steps, fitted) + fix_floor / fix_hands -> relaxed fingers, no face keys ->
joint limits baked (rig_kid.clamp_action) -> mocap.check (obstacles = the fitted props) + scan_kid (every frame:
jitter, joint limits, knees, elbows, head roll, sinking, foot slide)."""
import bpy, sys, os, json, time, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "mocap"))
import numpy as np
import mocap, mocap_patch, kidmotion, rig_kid, scan_kid, look_kid

mocap_patch.install(mocap)

a = sys.argv[sys.argv.index("--") + 1:]
src, out_blend, out_json, clips = a[0], a[1], a[2], a[3].split(",")
bpy.ops.wm.open_mainfile(filepath=src)
rig = bpy.data.objects["Kid.rig"]
look_kid.set_outfit(look_kid.DEFAULT_OUTFIT, rig)
for o in bpy.data.objects:               # fast evaluation for the checks (subdivision only matters for renders)
    for md in getattr(o, "modifiers", []):
        if md.type == 'SUBSURF':
            md.levels = 0
if not any(c.type == 'LIMIT_ROTATION' for c in rig.pose.bones["LeftLeg"].constraints):
    rig_kid.add_constraints(rig)
kidmotion.install(mocap, limits=rig_kid.limits(rig))
import face_kid
FACE = face_kid.face_bones()
idx = {r.split(",")[0]: r for r in open(os.path.join(HERE, "..", "..", "..", "..", "..", "mocap", "clips.csv")).read().splitlines()[1:]}
CAT = {k: v.split(",")[2] for k, v in idx.items()}
SEATED = {"sit_stool_stand_up", "sit_down_get_up", "get_up_from_chair", "sit_stool_stand_up", "sit_on_stool", "typing_laptop",
          "tv_channel_surf", "drive", "jockey_ride"}
STOOL = {"sit_on_stool", "sit_stool_stand_up"}
LADDER = {"climb_ladder", "climb_ladder_2"}
STAIRS = {"climb_stairs", "climb_stairs_2"}
GROUND = {"fall_on_face", "fall_banana_slip", "fall_rug_pull", "get_up_from_floor", "get_up_from_floor_2", "lay_down",
          "sit_ground", "kneel", "surprised", "dig", "dig_hole", "place_object", "pick_up_box", "jump_forward",
          "jump_up", "jump_vertical", "walk_stumble", "cry", "scared"}
SIGMA_UP = float(os.environ.get("SIGMA_UP", "1.6"))
SIGMA_HIP = float(os.environ.get("SIGMA_HIP", "1.5"))
SIGMA_ACT = float(os.environ.get("SIGMA_ACT", "1.5"))
# the kid's own idles (CLAUDE 10.12 A): real CMU standing / seated idle, slowed a little, + eyelid blinks
SPECIAL = {"idle_stand": [("idle_standing", 0.0, None, 0.85)],
           "idle_sit": [("get_up_from_chair", 0.0, 1.55, 0.45)]}
SEATED |= {"idle_sit"}
results = json.load(open(out_json)) if os.path.exists(out_json) else {}
mat = bpy.data.materials.get("PropGrey") or bpy.data.materials.new("PropGrey")


def clear_props():
    for cn in ("Chair", "Ladder", "Steps"):
        for c in [c for c in bpy.data.collections if c.name.startswith(cn)]:
            for o in list(c.objects):
                bpy.data.objects.remove(o)
            bpy.data.collections.remove(c)


def run_clip(clip, SIGMA_UP, SIGMA_HIP, SIGMA_ACT):
    t0 = time.time()
    clear_props()
    R = {"clip": clip, "sigma": [SIGMA_UP, SIGMA_ACT]}
    try:
        seq = mocap.Sequence(fps=30)
        for (sc_, st_, en_, sp_) in SPECIAL.get(clip, [(clip, 0.0, None, 1.0)]):
            seq.add(sc_, start=st_, end=en_, speed=sp_)
        res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0, name="kid__" + clip)
        P0 = mocap.target_fk(res.T, res.M, res.hips)
        ank0 = {s_: P0[:, res.T.map[s_ + 'Foot']].copy() for s_ in ('Left', 'Right')}
        res.M = kidmotion.upright(mocap, res.T, res.M, res.hips)
        res.M = kidmotion.smooth_upper(mocap, res.T, res.M, SIGMA_UP)
        res.M = mocap.fix_arms(res.T, res.M, res.hips, res.rad or mocap.capsule_radii(res.T), max_deg=60)
        res.hips = kidmotion.gaussian_filter1d(res.hips, SIGMA_HIP, axis=0, mode='nearest')
        for s_ in ('Left', 'Right'):            # legs back onto the planted ankles (feet keep their world rotation)
            res.M = mocap.leg_ik(res.T, res.M, res.hips, s_, ank0[s_])
        mocap.write_action(res.T, res.M, res.hips, 1, res.action.name)
        res.action = rig.animation_data.action
        props = []
        notes = []
        if clip in SEATED:
            orig_sf = mocap._seated_frames
            if clip == "idle_sit":                      # seated the whole time
                mocap._seated_frames = lambda T, P, H: np.arange(len(P))
            elif clip in STOOL:                         # high stool: the hips drop less
                mocap._seated_frames = lambda T, P, H: np.nonzero(P[:, T.map['Hips'], 2] < np.percentile(P[:, T.map['Hips'], 2], 95) - 0.07 * H)[0]
            try:
                props = mocap.fit_chair(rig, res, mat)
                mocap.fix_hands(rig, res, props)
                notes.append("chair fitted (seat %.2f m)" % max(o.matrix_world.translation.z for o in props if o.name.startswith("Chair_seat")))
            except RuntimeError as e:
                notes.append("no chair: " + str(e))
            mocap._seated_frames = orig_sf
        if clip in LADDER:
            props = mocap.fit_ladder(rig, res, mat)
            mocap.fix_hands(rig, res, props)
            notes.append("ladder fitted (%d parts)" % len(props))
        if clip in STAIRS:
            props = kidmotion.fit_steps(mocap, rig, res, mat)
            notes.append("steps fitted (%d blocks)" % len(props))
        lift = mocap.fix_floor(rig, res) if clip in GROUND else 0.0
        if lift > 0.003:
            notes.append("fix_floor lifted %.1f cm" % (lift * 100))
        act = rig.animation_data.action
        for old in [x for x in bpy.data.actions if x != act and (x.name == "kid__" + clip or x.name.startswith("kid__" + clip + ".") or x.name.startswith("mocap_"))]:
            bpy.data.actions.remove(old)
        act.name = "kid__" + clip
        kidmotion.strip_bones(rig, FACE)
        kidmotion.relax_fingers(rig, 1)
        kidmotion.smooth_action(rig, act, SIGMA_ACT)
        if clip in SPECIAL:                    # blinks every 2-6 s (bone-only eyelid units), eased
            import random
            rnd = random.Random(7)
            f = 20
            while f < res.frames[1] - 8:
                for df, w in ((0, 0.0), (2, 1.0), (3, 1.0), (5, 0.0)):
                    face_kid.set_controls(rig, {"blink": w})
                    for bn in face_kid.face_bones():
                        rig.pose.bones[bn].keyframe_insert("rotation_quaternion", frame=f + df, group="face")
                f += rnd.randint(60, 150)
            face_kid.set_controls(rig, {})
        clamp = rig_kid.clamp_action(rig, act) if not os.environ.get("NOCLAMP") else {}
        if os.environ.get("NOCON"):
            for pb in rig.pose.bones:
                for c in pb.constraints: c.mute = True
        lift2 = kidmotion.lift_floor(rig, act, res.frames[0], res.frames[1], tol=0.002 if clip in GROUND else -0.008)
        if lift2 > 0.003:
            notes.append("final floor lift %.1f cm" % (lift2 * 100))
        rep = mocap.check(rig, res, obstacles=props, verbose=False)
        fails = len(rep["floor"]) + sum(len(v) for v in rep["props"].values()) + \
            sum(v[0] for v in rep["self"].values()) + sum(len(v) for v in rep["joints"].values())
        R["check"] = {"floor": len(rep["floor"]), "props": {k: len(v) for k, v in rep["props"].items()},
                      "self": {k: v[0] for k, v in rep["self"].items()},
                      "joints": {k: len(v) for k, v in rep["joints"].items()}, "slide_cm": rep["slide_cm"],
                      "failures": fails}
        scan_kid.ELEVATED = clip in LADDER or clip in STAIRS or clip in SEATED
        S = scan_kid.scan(rig, res.frames[0], res.frames[1], res.info.get("contacts"), 0.0)
        R["scan"] = S
        if os.environ.get("DBG"):
            Pm = mocap.target_fk(res.T, res.M, res.hips)
            bpy.context.scene.frame_set(76)
            P76 = Pm[75]
            for bn in ["Hips", "Spine", "spine04", "Spine1", "spine02", "Spine2", "Neck", "neck02", "neck03", "Head"]:
                print("DBG76", bn, round(float(np.linalg.norm(np.array(rig.matrix_world @ rig.pose.bones[bn].head) - P76[res.T.j(bn)]) * 1000), 2))
            for bn in ("Hips", "Head", "LeftHand"):
                jp = scan_kid._jit_pos(Pm[:, res.T.j(bn)])
                ev = []
                for f in range(res.frames[0], res.frames[1] + 1):
                    bpy.context.scene.frame_set(f); ev.append(np.array(rig.matrix_world @ rig.pose.bones[bn].head))
                ev = np.array(ev); dd = np.linalg.norm(ev - Pm[:, res.T.j(bn)], axis=1) * 1000
                print("DBG eval-vs-M mm", bn, round(float(dd.max()), 2), "at", (np.argsort(-dd)[:5] + 1).tolist(), [round(float(x), 2) for x in dd[70:82]])
                print("DBG M-space", bn, round(float(jp.max()), 2), int((jp > 2).sum()), "at", (np.argsort(-jp)[:4] + 2).tolist())
        R["frames"] = res.frames[1] - res.frames[0] + 1
        R["clamp_max_deg"] = round(max(clamp.values() or [0]), 1)
        R["clamped"] = {k: round(v, 1) for k, v in clamp.items() if v > 3}
        R["notes"] = notes
        R["props"] = [(o.name, [round(x, 3) for x in o.matrix_world.translation], [round(x, 3) for x in o.dimensions],
                       round(o.matrix_world.to_euler().z, 3)) for o in props]
        act.use_fake_user = True
        act["frames"] = R["frames"]
        act["props"] = json.dumps(R["props"])
        act["clip"] = clip
    except Exception as e:
        R["error"] = traceback.format_exc()[-1500:]
    R["sec"] = round(time.time() - t0, 1)
    return R


for clip in clips:
    for sig in ((SIGMA_UP, SIGMA_HIP, SIGMA_ACT), (2.4, 2.0, 2.4), (3.2, 2.5, 3.2)):
        R = run_clip(clip, *sig)
        if R.get("scan", {}).get("jitter_fail_frames", 0) == 0 or "error" in R:
            break
        print("RETRY", clip, "shake", R["scan"]["jitter_fail_frames"], flush=True)
    results[clip] = R
    print("CLIP", clip, json.dumps({k: R.get(k) for k in ("frames", "sec", "clamp_max_deg", "error")}),
          "check", R.get("check", {}).get("failures"), "jit", R.get("scan", {}).get("jitter_fail_frames"),
          "joint", len(R.get("scan", {}).get("joint_fail", {})), "kneeB", R.get("scan", {}).get("knee_backward_frames"),
          "slide", R.get("scan", {}).get("slide_cm"), flush=True)
    json.dump(results, open(out_json, "w"), indent=1)
    rig.animation_data.action = None

clear_props()
# shard: keep only the actions (the coordinator/merge step appends them into kid_mocap_library.blend)
bpy.ops.wm.save_as_mainfile(filepath=out_blend, compress=True)
print("SAVED", out_blend)
