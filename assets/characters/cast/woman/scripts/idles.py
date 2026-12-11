"""woman__idle_stand and woman__idle_sit (CLAUDE 10.3 / 10.12 A): calm, alive, never frozen, never fidgety.
idle_stand: CMU 111_28 'Standing still' (arms relaxed at the sides, breathing, small weight shifts), 10 s,
            extra-calm smoothing on the upper body, blinks every 2-6 s (eased, 4 frames).
idle_sit  : CMU 111_09 'Get up from chair' - only its calm seated first 1.6 s, played slowed (0.6x) forward /
            backward / forward (a ping-pong of real seated mocap, ~8 s), on a fitted chair; blinks.
~/bpyenv/bin/python idles.py -- <woman.blend in> <woman.blend out>"""
import bpy, sys, os, json, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import common, mocap, pipeline, libtools, limits, expressions as X

a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
rig = common.rig()
pipeline.install()
T = limits.table(rig)
out = {}


def blinks(f0, f1, seed):
    rnd = random.Random(seed)
    f = f0 + rnd.randint(20, 60)
    X.key(rig, {}, f0)
    while f < f1 - 8:
        X.blink(rig, f)
        f += rnd.randint(60, 180)          # every 2-6 s
    X.key(rig, {}, f1)


def calm_head(act, keep=0.35, bones=("Neck", "neck02", "neck03", "Head")):
    """idle = tiny head settles only (CLAUDE 10.12 A): keep 35 % of the clip's head/neck motion around the rest
    pose (rest = looking straight ahead), so she never stares up or down"""
    from mathutils import Quaternion
    for b in bones:
        fcs = [act.fcurves.find(f'pose.bones["{b}"].rotation_quaternion', index=i) for i in range(4)]
        if not all(fcs):
            continue
        cos = [libtools._get(fc) for fc in fcs]
        for k in range(len(cos[0])):
            q = Quaternion([cos[i][k, 1] for i in range(4)])
            q = Quaternion().slerp(q, keep)
            for i in range(4):
                cos[i][k, 1] = q[i]
        for i in range(4):
            libtools._set(fcs[i], cos[i])


def level_head(act, f0, f1, target=2.0):
    """keep the head level (owner: head level, no staring up/down): per frame, tilt the Head bone so the head's
    up-axis pitch is ~2 deg (rest look-ahead), dense keys on the Head bone only"""
    from mathutils import Quaternion
    import math
    sc = bpy.context.scene
    pb = rig.pose.bones["Head"]

    def pitch():
        y = (rig.matrix_world @ pb.matrix).to_3x3().col[1].normalized()
        return math.degrees(math.asin(max(-1, min(1, y.y))))
    sc.frame_set(f0)
    q0 = pb.rotation_quaternion.copy(); p0 = pitch()
    pb.rotation_quaternion = q0 @ Quaternion((1, 0, 0), math.radians(5)); bpy.context.view_layer.update()
    sgn = 1 if pitch() > p0 else -1
    pb.rotation_quaternion = q0
    vals = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        q = pb.rotation_quaternion.copy()
        d = pitch() - target
        vals.append(q @ Quaternion((1, 0, 0), math.radians(-sgn * d)))
    fcs = [act.fcurves.find('pose.bones["Head"].rotation_quaternion', index=i) for i in range(4)]
    for i in range(4):
        libtools._set(fcs[i], np.array([[f0 + k, vals[k][i]] for k in range(len(vals))]))
    libtools.smooth_action(act, 1.5, per_bone={"Head": 1.5}, skip=set(b.name for b in rig.pose.bones if b.name != "Head"))


def lift_shuffles(name, res, height=0.022):
    """grounded feet that shuffle on the floor -> small lifted re-plant steps (leg IK), like the library pipeline"""
    import libtools as L
    out = []
    for it in range(3):
        sl, bad = L.foot_slide(rig, *res.frames, runs=True)
        if not bad:
            break
        L.sync_result(rig, res)
        out.append(L.lift_drags(rig, res, bad, height=height))
        mocap.write_action(res.T, res.M, res.hips, res.frames[0], name)
        L.own_action(rig, name)
        L.strip_bones(rig.animation_data.action, common.face_bones())
    return out


def _desc(T, i, root):
    p = T.parent[i]
    while p >= 0:
        if p == root:
            return True
        p = T.parent[p]
    return False


def lock_feet(name, res):
    """idle = no steps: each ankle is locked to its average position for the whole clip (two-bone leg IK, the foot
    keeps its own rotation) so the planted shoes can neither slide nor hover"""
    import libtools as L
    L.sync_result(rig, res)
    M = res.M
    for s_ in ("Left", "Right"):
        P = mocap.target_fk(res.T, M, res.hips)
        a = P[:, res.T.map[s_ + 'Foot']]
        tgt = np.repeat(np.median(a, axis=0)[None], len(a), 0)
        M = mocap.leg_ik(res.T, M, res.hips, s_, tgt, P)
        # the whole foot (and toes) keeps one world orientation too -> the shoe is completely planted
        fi = res.T.map[s_ + 'Foot']
        k = len(M) // 2
        sub = [fi] + [i for i in range(len(res.T.parent)) if _desc(res.T, i, fi)]
        for i in sub:
            M[:, i] = M[k, i]
    res.M = M
    mocap.write_action(res.T, res.M, res.hips, res.frames[0], name)
    L.own_action(rig, name)
    L.strip_bones(rig.animation_data.action, common.face_bones())


def finish(name, res, r, obstacles=()):
    act = rig.animation_data.action
    act["prop_boxes"] = json.dumps({o.name: [round(x, 3) for x in o.location] + [round(x, 3) for x in o.dimensions]
                                    for o in obstacles if o.type == 'MESH'})
    act.use_fake_user = True
    out[name] = r


# ---------------- standing idle
seq = mocap.Sequence(fps=30); seq.add("idle_standing", start=6.0, end=15.8)
res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0, name="woman__idle_stand")
r = {}
libtools.smooth_action(rig.animation_data.action, 2.0, skip={"Hips", "LeftUpLeg", "RightUpLeg", "LeftLeg",
                                                            "RightLeg", "LeftFoot", "RightFoot"})
calm_head(rig.animation_data.action)
pipeline.process(rig, res, "woman__idle_stand", r, lying=False, obstacles=[], T=T)
libtools.lean_fix(rig, rig.animation_data.action, *res.frames)
libtools.level_head(rig, rig.animation_data.action, *res.frames, keep=0.25)
r["ground_cm"] = libtools.ground(rig, rig.animation_data.action, *res.frames)

libtools.compress(rig.animation_data.action)
blinks(*res.frames, seed=3)
finish("woman__idle_stand", res, r)
rig.animation_data.action = None

# ---------------- seated idle: ping-pong of the calm seated start of 111_09
src = os.path.join(common.ROOT, "mocap", "clips", "get_up_from_chair.bvh")
lines = open(src).read().splitlines()
m = next(i for i, l in enumerate(lines) if l.strip().startswith("Frame Time"))
ft = float(lines[m].split()[-1])
frames = [l for l in lines[m + 1:] if l.strip()]
seg = frames[1:1 + int(1.6 / ft)]
pp = seg + seg[::-1][1:] + seg[1:]
os.makedirs("/tmp/claude-0", exist_ok=True)
pth = "/tmp/claude-0/idle_sit_pingpong.bvh"
hdr = lines[:m + 1]
hdr = [l if not l.startswith("Frames:") else f"Frames: {len(pp) + 1}" for l in hdr]
open(pth, "w").write("\n".join(hdr + [frames[0]] + pp) + "\n")
seq = mocap.Sequence(fps=30); seq.add(pth, speed=0.6)
res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0, name="woman__idle_sit")
_sf = mocap._seated_frames
mocap._seated_frames = lambda T_, P_, H_: np.arange(len(P_))
chair = mocap.fit_chair(rig, res)
mocap._seated_frames = _sf
mocap.fix_hands(rig, res, chair)
r = {}
libtools.smooth_action(rig.animation_data.action, 2.0, skip={"Hips", "LeftUpLeg", "RightUpLeg", "LeftLeg",
                                                            "RightLeg", "LeftFoot", "RightFoot"})
calm_head(rig.animation_data.action)
pipeline.process(rig, res, "woman__idle_sit", r, lying=False, obstacles=chair, T=T)
libtools.level_head(rig, rig.animation_data.action, *res.frames, keep=0.25)
g = libtools.ground(rig, rig.animation_data.action, *res.frames, target=0.004)
for o in chair:                       # the seat goes down with her, so she still sits ON it
    o.location.z -= g[0] / 100
bpy.context.view_layer.update()
r["ground_cm"] = g

libtools.compress(rig.animation_data.action)
blinks(*res.frames, seed=5)
finish("woman__idle_sit", res, r, chair)
for o in chair:
    bpy.data.objects.remove(o)
for c in [c for c in bpy.data.collections if c.name.startswith("Chair")]:
    bpy.data.collections.remove(c)
rig.animation_data.action = bpy.data.actions["woman__idle_stand"]
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
json.dump(out, open(a[1].replace(".blend", "_idles.json"), "w"), indent=1)
for k, v in out.items():
    print("IDLE", k, "fails", v.get("fails"), v.get("check"), v.get("slide_cm"))
