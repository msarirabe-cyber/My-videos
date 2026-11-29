"""Final QA of the friend_man mocap library ON THE EVALUATED RIG (Limit Rotation constraints active):
for every action friend_man__<clip>: mocap.check (floor, props, self-intersection capsules, knees/elbows backwards)
rebuilt from the evaluated bone matrices, + jitter (zig-zag) scan, joint angles, head side-tilt, foot slide,
constraint influence (how far the limits move any bone).
    ~/bpyenv/bin/python qa_lib.py -- <library.blend> <out.json> [clip,clip,...]"""
import bpy, sys, os, json, math, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import addon_utils
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
a = sys.argv[sys.argv.index("--") + 1:]
src, outp = a[0], a[1]
only = a[2].split(",") if len(a) > 2 else None
bpy.ops.wm.open_mainfile(filepath=src)
import fm_tools, limits, lib_clip
from fm_tools import mocap
rig = fm_tools.rig()
limits.add(rig)
for pb in rig.pose.bones:
    pb.rotation_mode = 'QUATERNION'
curls = bpy.data.objects.get("FriendMan.curls")
if curls:
    curls.hide_viewport = True
for o in bpy.data.objects:
    for m in getattr(o, 'modifiers', []):
        if m.type == 'SUBSURF':
            m.show_viewport = False
sc = bpy.context.scene
T = mocap.Target(rig)
LYING = lib_clip.LYING
results = json.load(open(outp)) if os.path.exists(outp) else {}


class R:
    pass


def evaluated_res(f0, f1):
    F = f1 - f0 + 1
    M = np.empty((F, len(T.bnames), 3, 3)); hips = np.empty((F, 3))
    mw = rig.matrix_world
    for k, f in enumerate(range(f0, f1 + 1)):
        sc.frame_set(f)
        for i, n in enumerate(T.bnames):
            m = np.array((mw @ rig.pose.bones[n].matrix).to_3x3())
            m /= np.linalg.norm(m, axis=0, keepdims=True)
            M[k, i] = m
        hips[k] = np.array(mw @ rig.pose.bones["Hips"].head)
    r = R(); r.T, r.M, r.hips, r.frames, r.floor_z, r.info, r.rad = T, M, hips, (f0, f1), 0.0, {}, None
    return r


def constraint_influence(f0, f1, every=3):
    worst = {}
    def grab():
        out = []
        for f in range(f0, f1 + 1, every):
            sc.frame_set(f)
            out.append({pb.name: ((pb.parent.matrix.inverted() @ pb.matrix) if pb.parent else pb.matrix).to_quaternion()
                        for pb in rig.pose.bones if pb.constraints})
        return out
    A = grab(); limits.mute(rig, True); B = grab(); limits.mute(rig, False)
    for x, y in zip(A, B):
        for n in x:
            d = math.degrees(x[n].rotation_difference(y[n]).angle); d = min(d, 360 - d)
            worst[n] = max(worst.get(n, 0.0), d)
    return {k: round(v, 2) for k, v in worst.items() if v > 0.05}


def slide(res, fps=30):
    """foot sliding: for the ankle (heel) and the ball of the foot separately, every interval where that point is
    planted (speed < 0.08 m/s for >= 3 frames) -> max horizontal drift from its mean (cm). A heel lifting at toe-off
    is not a slide, so each point is judged only while it is itself planted."""
    P = mocap.target_fk(res.T, res.M, res.hips)
    out = {}
    for s_, k in (("Left", "L"), ("Right", "R")):
        worst = 0.0
        for bn in (s_ + "Foot", f"toe3-1.{k}"):
            j = res.T.bi.get(bn)
            if j is None:
                continue
            pt = P[:, j]
            cf = mocap.contacts(pt, fps, 0.08)
            for (a_, b_) in mocap._intervals(cf):
                seg = pt[a_:b_]
                if len(seg) >= 3:
                    worst = max(worst, float(np.linalg.norm(seg[:, :2] - seg[:, :2].mean(0), axis=1).max()))
        out[s_] = round(worst * 100, 2)
    return out


acts = sorted(a_.name for a_ in bpy.data.actions if a_.name.startswith("friend_man__"))
for an in acts:
    clip = an[len("friend_man__"):]
    if only and clip not in only:
        continue
    t0 = time.time()
    act = bpy.data.actions[an]
    rig.animation_data.action = act
    f0, f1 = (int(x) for x in act.frame_range)
    props = [o for o in bpy.data.objects if o.name.startswith(f"{an}__") and o.type == 'MESH']
    for o in props:
        o.hide_viewport = False
    res = evaluated_res(f0, f1)
    rep = mocap.check(rig, res, obstacles=props, verbose=False)
    pos, rot, ang, roll = lib_clip.bone_tracks(rig, f0, f1)
    jit, jbad = lib_clip.jitter(pos, rot)
    wr = lib_clip.wrist_rest(rig)
    jl, jbad_lim = {}, 0
    for k, v in ang.items():
        v = np.array(v); kind = k.replace("Left", "").replace("Right", "")
        if kind == "Wrist":
            dev = np.abs(v - wr["Left" if k.startswith("Left") else "Right"]); jl[k] = round(float(dev.max()), 1)
            jbad_lim += int((dev > 80).sum())
        else:
            lim = {"Elbow": 150.0, "Knee": 145.0}[kind]
            jl[k] = round(float(v.max()), 1); jbad_lim += int((v > lim).sum())
    roll = np.abs(np.array(roll))
    roll_bad = 0 if clip in LYING else int((roll > 10).sum())
    sl = slide(res)
    infl = constraint_influence(f0, f1)
    nfail = (len(rep['floor']) + sum(len(v) for v in rep['props'].values()) +
             sum(v[0] for v in rep['self'].values()) + sum(len(v) for v in rep['joints'].values()))
    results[clip] = dict(frames=f1 - f0 + 1, check_fail=nfail, floor=rep['floor'][:5],
                         props={k: len(v) for k, v in rep['props'].items()},
                         self={k: v[0] for k, v in rep['self'].items()}, joints={k: len(v) for k, v in rep['joints'].items()},
                         jitter_bad=jbad, jitter_by_bone={k: v for k, v in jit.items() if v[2]}, angle_max=jl,
                         angle_bad=jbad_lim, head_tilt_max=round(float(roll.max()), 1), head_tilt_bad=roll_bad,
                         slide_cm=sl, limit_influence_deg=infl, props_objs=[p.name for p in props],
                         secs=round(time.time() - t0, 1))
    for o in props:
        o.hide_viewport = True
    json.dump(results, open(outp, "w"), indent=1)
    print("QA", clip, nfail, jbad, jbad_lim, roll_bad, sl, max(infl.values()) if infl else 0, flush=True)
