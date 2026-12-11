"""Retarget ONE clip of mocap/clips.csv onto lead_man, clean it, check it, save it as action lead_man__<clip>.
    ~/bpyenv/bin/python lib_clip.py -- <lead_man.blend> <clip> <outdir> [sigma]
Writes <outdir>/<clip>.blend (the action + its fitted props) and <outdir>/<clip>.json (scan results).
Pipeline: mocap.apply (with a Gaussian smoothing pass on the retargeted rotations, see mocap_patch.py) ->
props (chair / stool / ladder / steps) -> upright head+spine -> fix_floor -> mocap.check (0 failures) ->
scans on the EVALUATED pose with the 10.2 Limit Rotation constraints: floor, foot slide, jitter, clamp size."""
import os, sys, json, math, time
import bpy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
src, clip, outd = args[0], args[1], args[2]
sigma = float(args[3]) if len(args) > 3 else 1.5
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
import lead, pose_util, mocap_patch, scans
import mocap
mocap_patch.install(sigma)
mocap.write_action = pose_util.write_action_precise     # robust quaternions for every mocap.py rewrite
_orig_seated = mocap._seated_frames
t0 = time.time()

R = lead.rig()
for md in lead.body().modifiers:    # mocap.py labels vertices of the whole skin: outfit masks off while processing
    if md.type == 'MASK':
        md.show_viewport = False
for o in bpy.data.objects:          # checks run on the base mesh (subdivision is render-only smoothing)
    for md in getattr(o, "modifiers", []):
        if md.type == 'SUBSURF':
            md.show_viewport = False
CAP = 13.0
SECTION = {   # long takes: a representative section (s)
    "walk_drunk": (2.0, 14.0), "walk_sneaky_2": (1.0, 13.0), "walk_frustrated": (1.0, 13.0),
    "walk_frustrated_2": (1.0, 13.0), "point_direct_traffic": (1.0, 13.0), "sad": (1.0, 13.0),
    "scared": (1.0, 13.0), "joy": (1.0, 13.0), "sit_stool_stand_up": (0.2, 19.3),
    "lay_down": (0.2, 13.5), "get_up_from_floor": (0.2, 12.7), "get_up_from_floor_2": (0.2, 12.8),
    "climb_ladder_2": (0.2, 12.5),
}
CHAIR = {"sit_down_get_up": True, "get_up_from_chair": True, "typing_laptop": True, "tv_channel_surf": True,
         "drive": True, "sit_on_stool": False, "sit_stool_stand_up": False}
LADDER = {"climb_ladder", "climb_ladder_2"}
STEPS = {"climb_stairs", "climb_stairs_2"}

# tested idles (CAST_TASK): calm CMU sections, slowed where needed, + blinks every 2-6 s
IDLES = {"idle_stand": ("idle_still", 0.5, 10.5, 1.0), "idle_sit": ("get_up_from_chair", 0.0, 2.7, 0.6)}
src_clip, speed = clip, 1.0
if clip in IDLES:
    src_clip, s0, s1, speed = IDLES[clip]
    if clip == "idle_sit":
        CHAIR[clip] = True
bvh = mocap.load_clip(src_clip)
length = (len(bvh.local) - 1) * bvh.frame_time
if clip not in IDLES:
    s0, s1 = SECTION.get(clip, (0.0, min(length, CAP)))
s1 = min(s1, length)
seq = mocap.Sequence(fps=30)
seq.add(src_clip, start=s0, end=s1, speed=speed)
res = mocap.apply(R, seq, start_frame=1, at=(0, 0), heading=0, name=f"lead_man__{clip}")
act = res.action
if not os.environ.get("NOUPRIGHT"): pose_util.upright(R, act=act)
lead.strip_bones(R, lead.FACE_BONES | lead.FINGER_BONES, act)
lead.relax_hands(R)
lead.set_controls(R, {})

wood = bpy.data.materials.get("prop_wood") or bpy.data.materials.new("prop_wood")
wood.use_nodes = True
b = wood.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.32, 0.2, 0.11, 1); b.inputs["Roughness"].default_value = 0.55
props, prop_note = [], ""


def _resync():
    # mocap.fix_floor / fix_hands write a NEW action (write_action) without updating res.action
    global act
    old = res.action
    act = R.animation_data.action
    res.action = act
    if act is not old:
        bpy.data.actions.remove(old)
        if not os.environ.get("NOUPRIGHT"): pose_util.upright(R, act=act)
        lead.strip_bones(R, lead.FACE_BONES | lead.FINGER_BONES | {"LeftHand", "RightHand"}, act)


lift = mocap.fix_floor(R, res)
_resync()
LOOK_UP = {"binoculars", "cheer", "joy", "stretch_yawn", "climb_ladder", "climb_ladder_2", "jump_up", "jump_vertical",
           "jump_forward", "fall_on_face", "fall_banana_slip", "fall_rug_pull", "lay_down", "get_up_from_floor",
           "get_up_from_floor_2", "look_around", "surprised", "sit_ground", "laugh", "laugh_2"}
head_fix = 0.0 if clip in LOOK_UP else pose_util.level_head(R, act, res.frames)
# wrists: the CMU wrist channels are unreliable (rotations far past 90 deg, flips); keep the wrist neutral = the
# MakeHuman rest (13 deg relaxed flex) - also the owner's rule for waves (open hand, wrist nearly straight).
# Hand poses / grips are set per shot on top.
WRISTS = {"LeftHand", "RightHand"}
lead.strip_bones(R, WRISTS, act)
for w_ in WRISTS:
    R.pose.bones[w_].rotation_quaternion = (1, 0, 0, 0)
# smoothing: light global pass, then extra smoothing only on the limb chains that still fail the jitter scan
CHAINS = {
    "Hand": lambda S: [f"{S}Shoulder", f"shoulder01.{S[0]}", f"{S}Arm", f"upperarm02.{S[0]}", f"{S}ForeArm",
                       f"lowerarm02.{S[0]}", f"{S}Hand"],
    # (planted feet are re-locked afterwards by pose_util.plant_soles, so the hips may be smoothed)
    "Head": lambda S: ["Hips", "Spine", "spine04", "Spine1", "spine02", "Spine2", "Neck", "neck02", "neck03", "Head"],
    "Spine": lambda S: ["Hips", "Spine", "spine04", "Spine1", "spine02", "Spine2"],
}


def chain_for(bone):
    S = "Left" if bone.startswith("Left") else ("Right" if bone.startswith("Right") else "")
    if any(k in bone for k in ("Hand", "Arm", "Shoulder")):
        return CHAINS["Hand"](S)
    if bone in ("Neck", "Head"):
        return CHAINS["Head"](S)
    if bone in ("Hips", "Spine", "Spine1", "Spine2"):
        return CHAINS["Spine"](S)
    if any(k in bone for k in ("Leg", "Foot")):
        return [f"{S}UpLeg", f"upperleg02.{S[0]}", f"{S}Leg", f"lowerleg02.{S[0]}", f"{S}Foot"]
    return [bone]


clamp1 = pose_util.clamp_action(R, act)
LEGS = {f"{S}{b}" for S in ("Left", "Right") for b in ("UpLeg", "Leg", "Foot")} | {
    f"{b}.{S}" for S in ("L", "R") for b in ("upperleg02", "lowerleg02")} | {"Hips"}
pose_util.smooth_action(act, 1.0, skip=LEGS)
post_used = {"all_but_legs": 1.0}
for it in range(6):
    j = scans.scan(R, res, props, jitter_only=True)
    bad = [b for b, v in j["jitter_bones"].items() if v[2] > 0]
    if not bad:
        break
    chain = set()
    for b in bad:
        chain |= set(chain_for(b))
    pose_util.smooth_action(act, 1.0, bones=chain)
    for b in sorted(chain):
        post_used[b] = round(post_used.get(b, 1.0) + 1.0, 1)   # repeated sigma-1 passes ~ sqrt(n) sigma
clamp2 = pose_util.clamp_action(R, act)
# feet last: hips to the planted sole, then leg IK puts each planted sole on the floor (vertical moves only)
# (clamp -> ground -> plant twice: the leg IK can push a joint a little past its limit; re-clamping and
#  re-planting converges so the constraints never act at playback)
if clip in IDLES:      # an idle never steps: both feet are planted for the whole clip
    for side_ in ("Left", "Right"):
        res.info["contacts"][side_] = np.ones_like(np.asarray(res.info["contacts"][side_], bool))
for rnd in range(2):
    ground = list(pose_util.ground_hips(R, res, act))
    act, pg0, pg1 = pose_util.plant_soles(R, res, act)
    ground += [pg0, pg1]
    c3 = pose_util.clamp_action(R, act) if (rnd == 0 or clip not in IDLES) else 0.0
clamp2 = max(clamp2, c3)
# props are fitted to the FINAL motion (after grounding), so the seat / rungs / steps match it exactly
res.M, res.hips = pose_util.action_to_M(res.T, act, res.frames)
H = float(np.linalg.norm(res.T.head('Head') - res.T.head('LeftFoot')) + 0.1)
rest_hz = float(res.T.head('Hips')[2])
if clip in ("sit_on_stool", "sit_stool_stand_up"):       # high stool: the hips drop less than on a chair
    mocap._seated_frames = lambda T, P, H_: np.nonzero(P[:, T.map['Hips'], 2] < rest_hz - 0.06 * H_)[0]
else:                                                   # seated vs the standing rest height (works for clips seated throughout)
    mocap._seated_frames = lambda T, P, H_: np.nonzero(P[:, T.map['Hips'], 2] < rest_hz - 0.16 * H_)[0]
try:
    if clip in CHAIR:
        props = mocap.fit_chair(R, res, wood, back=CHAIR[clip]); prop_note = "chair" if CHAIR[clip] else "stool"
    elif clip in LADDER:
        props = mocap.fit_ladder(R, res, wood); prop_note = "ladder"
    elif clip in STEPS:
        import fit_steps
        props = fit_steps.fit_steps(R, res, wood); prop_note = "steps"
except Exception as ex:      # no seated / elevated frames found
    prop_note = f"no prop: {ex}"
if props:
    mocap.fix_hands(R, res, props)          # hands resting ON the prop, not inside (rewrites from res.M)
    _resync()
pose_util.floor_fix(R, act, res.frames, floor_z=0.0)
res.M, res.hips = pose_util.action_to_M(res.T, act, res.frames)    # checks see the final motion
if clip in IDLES:      # blinks (4 frames) on the face controls, every 2-6 s
    import random
    rnd = random.Random(7)
    f = 1 + int(30 * rnd.uniform(1.0, 2.5))
    while f < res.frames[1] - 6:
        lead.key_blink(R, f)
        f += int(30 * rnd.uniform(2.0, 6.0))
    for fc in act.fcurves:
        if fc.data_path.startswith('["blink'):
            for k in fc.keyframe_points:
                k.interpolation = 'BEZIER'
act.name = f"lead_man__{clip}"
rep = mocap.check(R, res, obstacles=props, verbose=False)
sc = scans.scan(R, res, props)
info = {
    "clip": clip, "source": src_clip, "speed": speed, "section_s": [round(s0, 2), round(s1, 2)], "frames": res.frames[1] - res.frames[0] + 1,
    "sigma": sigma, "post_sigma": post_used, "prop": prop_note, "floor_lift_cm": round(lift * 100, 1),
    "limit_clamp_deg": [round(clamp1, 1), round(clamp2, 1)], "head_level_fix_deg": round(head_fix, 1),
    "clamp_bones": {k: round(v, 1) for k, v in sorted(pose_util.WORST.items(), key=lambda kv: -kv[1])[:4]}, "sole_gap_cm": ground,
    "check": {"floor": len(rep["floor"]), "props": {k: len(v) for k, v in rep["props"].items()},
              "self": {k: v[0] for k, v in rep["self"].items()}, "joints": {k: len(v) for k, v in rep["joints"].items()},
              "slide_cm": rep["slide_cm"]},
    "scan": sc, "secs": round(time.time() - t0, 1),
}
info["check_fail"] = (len(rep["floor"]) + sum(len(v) for v in rep["props"].values()) +
                      sum(v[0] for v in rep["self"].values()) + sum(len(v) for v in rep["joints"].values()))
json.dump(info, open(os.path.join(outd, clip + ".json"), "w"), indent=1)
# store props with the action: collection lead_man__<clip>__props
blocks = {act}
if props:
    col = bpy.data.collections.new(f"lead_man__{clip}__props")
    for p in props:
        col.objects.link(p)
    blocks.add(col)
    act["props"] = col.name
act["clip"] = clip; act["section_s"] = [s0, s1]; act["prop"] = prop_note
act.use_fake_user = True
bpy.data.libraries.write(os.path.join(outd, clip + ".blend"), blocks, compress=True, fake_user=True)
print("CLIPDONE", clip, json.dumps({k: info[k] for k in ("frames", "prop", "check_fail")}), json.dumps(sc["summary"]))
