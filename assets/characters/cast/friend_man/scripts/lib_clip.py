"""Retarget mocap clips onto friend_man and save each as a clean named Action `friend_man__<clip>`.
Per clip: smoothed source (Gaussian over ~5 frames, no shaking), mocap.apply (proportions kept, arms out of the body,
foot planting = no sliding), head/neck/spine levelled (no sideways lean), face + finger curves stripped (relaxed hand
pose keyed), props fitted where the clip needs one (chair / ladder), floor fix for falls, Limit Rotation constraints
active, then the checks: mocap.check (floor, props, self, knees/elbows) + jitter scan + joint-angle scan + head roll.
    ~/bpyenv/bin/python lib_clip.py -- <base.blend> <out.blend> <results.json> clip1,clip2,...
"""
import bpy, sys, os, json, math, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fm_tools, limits
from fm_tools import mocap, pose_cast
from scipy.ndimage import gaussian_filter1d

MAX_S = 15.0
# clip sections (seconds) where the clip notes say "use a section" or the take is very long
SECTION = {"drag_heavy": (3.5, 10.5), "walk_drunk": (0, 15), "sad": (0, 15), "scared": (0, 15),
           "walk_frustrated": (0, 15), "walk_frustrated_2": (0, 15), "walk_sneaky_2": (0, 15),
           "point_direct_traffic": (0, 15), "joy": (0, 15), "quarrel": (0, 15), "sit_stool_stand_up": (0, 15),
           "sit_ground": (0, 15)}
CHAIR = {"sit_down_get_up", "get_up_from_chair", "sit_stool_stand_up", "sit_on_stool", "typing_laptop",
         "tv_channel_surf", "drive"}
LADDER = {"climb_ladder", "climb_ladder_2"}
LYING = {"fall_on_face", "fall_banana_slip", "fall_rug_pull", "get_up_from_floor", "get_up_from_floor_2",
         "lay_down", "sit_ground"}
WATCH = ["Head", "Neck", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm",
         "LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "Hips", "LeftFoot", "RightFoot",
         "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg"]
SIGMA = 1.6          # source smoothing (frames at 30 fps)


# ---------------------------------------------------------------- source smoothing (patched into Sequence.build)
_orig_build = mocap.Sequence.build


def _smooth_build(self):
    ref, local, root, marks = _orig_build(self)
    q = mocap.mat_to_quat(local)                      # F,B,4
    for t in range(1, len(q)):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    q = gaussian_filter1d(q, SIGMA, axis=0, mode='nearest')
    q /= np.linalg.norm(q, axis=-1, keepdims=True)
    local = mocap.quat_to_mat(q)
    root = gaussian_filter1d(root, SIGMA * 0.8, axis=0, mode='nearest')
    return ref, local, root, marks


mocap.Sequence.build = _smooth_build


def clip_len(name):
    b = mocap.load_clip(name)
    return (len(b.local) - 1) * b.frame_time


def section(name):
    if name in SECTION:
        return SECTION[name]
    return (0.0, min(clip_len(name) - 0.05, MAX_S))


# ---------------------------------------------------------------- scans on the evaluated rig (constraints on)
def bone_tracks(rig, f0, f1):
    sc = bpy.context.scene
    pos = {b: [] for b in WATCH}; rot = {b: [] for b in WATCH}
    ang = {k: [] for k in ("LeftElbow", "RightElbow", "LeftKnee", "RightKnee", "LeftWrist", "RightWrist")}
    roll = []
    mw = rig.matrix_world
    P = rig.pose.bones
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        for b in WATCH:
            m = mw @ P[b].matrix
            pos[b].append(tuple(m.translation)); rot[b].append(tuple(m.to_quaternion()))

        def seg(b):
            return (mw @ P[b].tail) - (mw @ P[b].head)
        for s in ("Left", "Right"):
            ang[s + "Elbow"].append(math.degrees(seg(s + "Arm").angle(seg(s + "ForeArm"))))
            ang[s + "Knee"].append(math.degrees(seg(s + "UpLeg").angle(seg(s + "Leg"))))
            # wrist bend = angle between forearm and hand (the hand bone points to the knuckles)
            ang[s + "Wrist"].append(math.degrees(seg(s + "ForeArm").angle(seg(s + "Hand"))))
        # head roll relative to the shoulders: ear-to-ear line vs shoulder line, about the facing axis
        hx = (mw @ P["Head"].matrix).to_3x3().col[0].normalized()
        sh = ((mw @ P["LeftArm"].head) - (mw @ P["RightArm"].head)).normalized()
        roll.append(math.degrees(math.asin(max(-1, min(1, hx.z - sh.z)))) if True else 0)
    return pos, rot, ang, roll


def _zigzag(d2, thr):
    """frames where the acceleration flips back and forth (shaking): d2[t].d2[t+1] < 0 and d2[t+1].d2[t+2] < 0
    with all three above the threshold. A single hard stop (foot strike) is NOT shaking."""
    n = np.linalg.norm(d2, axis=1)
    dots = (d2[:-1] * d2[1:]).sum(1)
    z = (dots[:-1] < 0) & (dots[1:] < 0) & (n[:-2] > thr) & (n[1:-1] > thr) & (n[2:] > thr)
    return z


def _angvel(q):
    """per-frame rotation vectors (deg) between consecutive quaternions"""
    from mathutils import Quaternion
    out = []
    for i in range(1, len(q)):
        d = Quaternion(q[i]) @ Quaternion(q[i - 1]).inverted()
        out.append(np.array(d.to_axis_angle()[0]) * np.degrees(d.to_axis_angle()[1]))
    return np.array(out)


def jitter(pos, rot):
    """UPDATES 2026-11-29 scan 1. Per bone: position 2nd difference (mm/frame^2) and rotation acceleration
    (deg/frame^2). SHAKING = back-and-forth acceleration above 2 mm / 2 deg on 3 frames in a row (zig-zag).
    Also reports the raw peak acceleration (includes real impacts like foot strikes)."""
    out = {}
    worst = 0
    for b in WATCH:
        a = np.array(pos[b]) * 1000.0
        d2p = np.diff(a, 2, axis=0)
        q = np.array(rot[b])
        for i in range(1, len(q)):
            if np.dot(q[i], q[i - 1]) < 0:
                q[i] = -q[i]
        w = _angvel(q)
        d2r = np.diff(w, 1, axis=0)
        zp = _zigzag(d2p, 2.0); zr = _zigzag(d2r, 2.0)
        bad = int(zp.sum() + zr.sum())
        fr = sorted(set((np.nonzero(zp)[0] + 2).tolist() + (np.nonzero(zr)[0] + 2).tolist()))
        out[b] = (round(float(np.linalg.norm(d2p, axis=1).max()), 2), round(float(np.linalg.norm(d2r, axis=1).max()), 2), bad, fr[:12])
        worst += bad
    return out, worst


def wrist_rest(rig):
    out = {}
    for s in ("Left", "Right"):
        a = rig.data.bones[s + "ForeArm"]; h = rig.data.bones[s + "Hand"]
        out[s] = math.degrees((a.tail_local - a.head_local).angle(h.tail_local - h.head_local))
    return out


def process(rig, clip, base_loc):
    t0 = time.time()
    s0, s1 = section(clip)
    rig.location = base_loc
    seq = mocap.Sequence(fps=30)
    seq.add(clip, start=s0, end=s1)
    res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0, name=f"friend_man__{clip}")
    # de-pop: per-frame arm fixes (arms pushed out of the torso) and IK switching can leave 1-frame pops.
    # Smooth the final world rotations a little (upper body 1.5 frames, legs 1.0) + the hips path, rewrite.
    T = res.T
    q = mocap.mat_to_quat(res.M)
    for t in range(1, len(q)):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    import mocap_patch
    legs = set()
    for n in ("pelvis.L", "pelvis.R", "LeftUpLeg", "RightUpLeg"):
        if n in T.bi:
            legs |= set(mocap_patch._subtree(T, T.bi[n]))
    qs = q.copy()
    hip_i = T.map['Hips']
    for i in range(q.shape[1]):
        if i in legs or i == hip_i:
            continue            # legs are solved by the foot-planting IK: smoothing them would make the feet slide
        qs[:, i] = gaussian_filter1d(q[:, i], 1.5, axis=0, mode='nearest')
    qs /= np.linalg.norm(qs, axis=-1, keepdims=True)
    res.M = mocap.quat_to_mat(qs)
    bpy.data.actions.remove(res.action)
    res.action = mocap.write_action(T, res.M, res.hips, 1, f"friend_man__{clip}")
    act = res.action
    fm_tools.upright(rig, bones=("Neck", "neck02", "neck03", "Head"))
    fm_tools.upright(rig, bones=("Spine", "Spine1", "Spine2"), amount=0.5 if clip in LYING else 1.0)
    fm_tools.strip(rig, fm_tools.face_bones() | set(pose_cast.finger_bones(rig)))
    pose_cast.relax_hands(rig, frame=1)
    # neutral face keyed once so a library action never carries an old expression
    props = []
    note = ""
    if clip in CHAIR:
        try:
            props = mocap.fit_chair(rig, res)
        except Exception as e:
            note += f"chair: {e}; "
    if clip in LADDER:
        try:
            props = mocap.fit_ladder(rig, res)
        except Exception as e:
            note += f"ladder: {e}; "
    f0, f1 = res.frames
    rep = mocap.check(rig, res, obstacles=props, verbose=False)
    lift = 0.0
    if rep['floor']:
        lift = mocap.fix_floor(rig, res)
        fm_tools.upright(rig, bones=("Neck", "neck02", "neck03", "Head"))
        fm_tools.upright(rig, bones=("Spine", "Spine1", "Spine2"), amount=0.5 if clip in LYING else 1.0)
        fm_tools.strip(rig, fm_tools.face_bones() | set(pose_cast.finger_bones(rig)))
        pose_cast.relax_hands(rig, frame=1)
        rep = mocap.check(rig, res, obstacles=props, verbose=False)
    if props and rep['props']:
        try:
            mocap.fix_hands(rig, res, props)
            fm_tools.upright(rig, bones=("Neck", "neck02", "neck03", "Head"))
            fm_tools.strip(rig, fm_tools.face_bones() | set(pose_cast.finger_bones(rig)))
            pose_cast.relax_hands(rig, frame=1)
            rep = mocap.check(rig, res, obstacles=props, verbose=False)
        except Exception as e:
            note += f"fix_hands: {e}; "
    nfail = (len(rep['floor']) + sum(len(v) for v in rep['props'].values()) +
             sum(v[0] for v in rep['self'].values()) + sum(len(v) for v in rep['joints'].values()))
    pos, rot, ang, roll = bone_tracks(rig, f0, f1)
    jit, jbad = jitter(pos, rot)
    wr = wrist_rest(rig)
    jl = {}
    lim = {"Elbow": 150.0, "Knee": 145.0}
    jbad_lim = 0
    for k, v in ang.items():
        v = np.array(v)
        kind = k.replace("Left", "").replace("Right", "")
        if kind == "Wrist":
            dev = np.abs(v - wr["Left" if k.startswith("Left") else "Right"])
            jl[k] = round(float(dev.max()), 1); n = int((dev > 80).sum())
        else:
            jl[k] = round(float(v.max()), 1); n = int((v > lim[kind]).sum())
        jbad_lim += n
    roll = np.abs(np.array(roll))
    upright_frames = [i for i in range(len(roll))]
    roll_bad = 0 if clip in LYING else int((roll > 10).sum())
    # fix_floor / fix_hands rewrite the action (new datablock): keep only the final one under the clean name
    act = rig.animation_data.action
    for a_ in list(bpy.data.actions):
        if a_ != act and a_.name.split(".")[0] == f"friend_man__{clip}":
            bpy.data.actions.remove(a_)
    act.name = f"friend_man__{clip}"
    res.action = act
    # foot slide on the evaluated rig during every planted contact (cm)
    slide = {}
    cf = res.info.get('contacts', {})
    for s_ in ("Left", "Right"):
        fp = np.array(pos[s_ + "Foot"])
        worst = 0.0
        if s_ in cf:
            c = np.asarray(cf[s_])
            for (a_, b_) in mocap._intervals(c):
                seg = fp[a_:b_, :2]
                if len(seg) > 1:
                    worst = max(worst, float(np.linalg.norm(seg - seg.mean(0), axis=1).max()))
        slide[s_] = round(worst * 100, 2)
    act.use_fake_user = True
    out = dict(clip=clip, section=[round(s0, 2), round(s1, 2)], frames=f1 - f0 + 1,
               check_fail=nfail, floor=len(rep['floor']), props={k: len(v) for k, v in rep['props'].items()},
               self={k: v[0] for k, v in rep['self'].items()}, joints={k: len(v) for k, v in rep['joints'].items()},
               slide_cm=rep['slide_cm'], slide_eval_cm=slide, jitter_bad=jbad, jitter_worst=max((max(v[0], v[1]) for v in jit.values())),
               jitter_by_bone={k: v for k, v in jit.items() if v[2]}, angle_max=jl, angle_bad=jbad_lim,
               head_roll_max=round(float(roll.max()), 1), head_roll_bad=roll_bad, floor_lift_cm=round(lift * 100, 1),
               props_objs=[p.name for p in props], note=note, secs=round(time.time() - t0, 1))
    act["fm_result"] = json.dumps(out)
    # keep props for the library (renamed per clip), hidden
    for p in props:
        p.name = f"friend_man__{clip}__{p.name}"
        p["for_action"] = act.name
    return out, props


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    src, outp, rjson, clips = a[0], a[1], a[2], a[3].split(",")
    import addon_utils
    addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
    bpy.ops.wm.open_mainfile(filepath=src)
    rig = fm_tools.rig()
    if not os.environ.get("NOLIM"): limits.add(rig)
    # the hair curves and inactive outfits don't matter for the checks: hide curls for speed
    curls = bpy.data.objects.get("FriendMan.curls")
    if curls:
        curls.hide_viewport = True
    base = rig.location.copy()
    results = {}
    if os.path.exists(rjson):
        results = json.load(open(rjson))
    allprops = []
    for c in clips:
        try:
            r, props = process(rig, c, base)
        except Exception as e:
            import traceback; traceback.print_exc()
            r, props = dict(clip=c, error=repr(e)), []
        results[c] = r
        allprops += props
        for p in props:
            p.hide_viewport = True; p.hide_render = True
        json.dump(results, open(rjson, "w"), indent=1)
        print("CLIP", json.dumps(r)[:600], flush=True)
    rig.animation_data.action = None
    rig.location = base
    if curls:
        curls.hide_viewport = False
    bpy.ops.wm.save_as_mainfile(filepath=outp, compress=True)
    print("SAVED", outp)
