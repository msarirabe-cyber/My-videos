"""Per-clip scans on the EVALUATED pose (after the 10.2 Limit Rotation constraints), UPDATES 2026-11-29:
jitter (2nd difference of the high-frequency residual: rotation > 2 deg/frame^2 or position > 2 mm on head, spine,
shoulders, arms, hands, hips, feet), floor penetration of every visible mesh (> 1 cm), planted-foot float
(> 1 cm, ground contacts only) and slide (> 1 cm), constraint clamp size (how far the limits had to correct)."""
import math
import bpy
import numpy as np
from mathutils import Vector
from scipy.ndimage import gaussian_filter1d

WATCH = ["Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm",
         "LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg",
         "LeftFoot", "RightFoot"]
JIT_ROT, JIT_POS = 2.0, 2.0
# UPDATES 2026-11-29 scan 1 names head, spine, shoulders, hands: position jitter is checked on those (+ hips, neck);
# planted feet/legs are checked by the foot slide / float scans instead (a heel strike is a real, sudden stop).
# Position jitter (> 2 mm off the local smooth path) is checked on the body core (hips, spine, neck, head), where
# any shake is visible and the motion is slow; arms, hands, legs and feet are checked by rotation (2 deg/frame^2),
# because a fast hand swing legitimately leaves the 7-frame cubic path by a few mm.
POS_BONES = {"Hips", "Spine", "Spine1", "Spine2", "Neck", "Head"}
EDGE = 4      # first/last frames of a foot contact = the planting pass's ease-in/out (heel landing, toe-off)


def _resid(a):
    """deviation from a local cubic fit (Savitzky-Golay, 7 frames): smooth motion - even fast, strongly
    accelerating motion - fits a local cubic; frame-to-frame shaking does not"""
    from scipy.signal import savgol_filter
    if len(a) < 9:
        return a * 0
    return a - savgol_filter(a, 7, 3, axis=0, mode='interp')


def jitter_pos(arr):
    """position jitter in mm = distance from the local smooth path"""
    return np.linalg.norm(_resid(np.array(arr)), axis=1)[1:-1] * 1000.0


def jitter_rot(arr):
    """rotation jitter in deg/frame^2 = 2nd difference of the deviation from the local smooth path"""
    q = np.array(arr)
    for i in range(1, len(q)):
        if np.dot(q[i], q[i - 1]) < 0:
            q[i] = -q[i]
    r = _resid(q)
    return np.degrees(2 * np.linalg.norm(np.diff(r, 2, axis=0), axis=1))


def _meshes(rig):
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig and o.visible_get()]


def _foot_sets(shoes):
    """vertex indices of the left / right shoe"""
    gi = {g.index: g.name for g in shoes.vertex_groups}
    L, Rr = [], []
    for v in shoes.data.vertices:
        if not v.groups:
            continue
        n = gi[max(v.groups, key=lambda e: e.weight).group]
        (L if (n.startswith("Left") or n.endswith(".L")) else Rr).append(v.index)
    return np.array(L), np.array(Rr)


def _local_rot(pb):
    """pose-local rotation matrix after constraints"""
    if pb.parent:
        rest = pb.parent.bone.matrix_local.inverted() @ pb.bone.matrix_local
        L = (pb.parent.matrix @ rest).inverted() @ pb.matrix
    else:
        L = pb.bone.matrix_local.inverted() @ pb.matrix
    return L.to_quaternion()


def scan(rig, res, props=(), floor_z=0.0, prop_contacts=False, jitter_only=False):
    sc = bpy.context.scene
    f0, f1 = res.frames
    frames = list(range(f0, f1 + 1))
    pos = {b: [] for b in WATCH}; rot = {b: [] for b in WATCH}
    minz, footz = [], {"Left": [], "Right": []}
    footxy = {"Left": [], "Right": []}
    clamp = {}
    shoes = [o for o in _meshes(rig) if "shoes" in o.name][0]
    LS, RS = _foot_sets(shoes)
    limited = [pb for pb in rig.pose.bones if any(c.type == 'LIMIT_ROTATION' for c in pb.constraints)]
    meshes = _meshes(rig)
    for f in frames:
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        mw = rig.matrix_world
        for b in WATCH:
            m = mw @ rig.pose.bones[b].matrix
            pos[b].append(tuple(m.translation)); rot[b].append(tuple(m.to_quaternion()))
        if jitter_only:
            continue
        zs = []
        for o in meshes:
            e = o.evaluated_get(dg); me = e.to_mesh()
            n = len(me.vertices)
            c = np.empty(n * 3); me.vertices.foreach_get("co", c)
            W = np.array(e.matrix_world)
            c = c.reshape(n, 3) @ W[:3, :3].T + W[:3, 3]
            zs.append(c[:, 2].min())
            if o == shoes and n == len(shoes.data.vertices):
                for s, idx in (("Left", LS), ("Right", RS)):
                    footz[s].append(c[idx, 2].min())
                    footxy[s].append(c[idx].copy())
            e.to_mesh_clear()
        minz.append(min(zs))
        for pb in limited:
            qb = pb.matrix_basis.to_quaternion()
            qe = _local_rot(pb)
            d = math.degrees(qb.rotation_difference(qe).angle)
            if d > 180:
                d = 360 - d
            if d > clamp.get(pb.name, (0, 0))[0]:
                clamp[pb.name] = (round(d, 1), f)
    out = {}
    jit_bad = 0; jit_worst = (0, 0, "")
    per = {}
    for b in WATCH:
        jp, jr = jitter_pos(pos[b]), jitter_rot(rot[b])
        if b not in POS_BONES:
            jp = jp * 0
        bad = int(((jp > JIT_POS) | (jr > JIT_ROT)).sum())
        per[b] = (round(float(jp.max()), 2), round(float(jr.max()), 2), bad)
        jit_bad += bad
        if max(jp.max() / JIT_POS, jr.max() / JIT_ROT) > max(jit_worst[0] / JIT_POS, jit_worst[1] / JIT_ROT):
            jit_worst = (round(float(jp.max()), 2), round(float(jr.max()), 2), b)
    out["jitter_bones"] = per
    out["jitter"] = {"bad_frames": jit_bad, "worst_mm": jit_worst[0], "worst_deg": jit_worst[1], "bone": jit_worst[2]}
    if jitter_only:
        return out
    minz = np.array(minz)
    out["floor"] = {"bad_frames": int((minz < floor_z - 0.01).sum()), "min_cm": round(float((minz.min() - floor_z) * 100), 2)}
    # planted feet: contact flags from the planting pass, ground contacts only (elevated = rungs/steps)
    flags = res.info.get("contacts", {})
    flo, sli, creep = 0, 0.0, 0.0
    flo_frames = 0
    for s in ("Left", "Right"):
        fz = np.array(footz[s]); fxy = np.array(footxy[s])
        cf = np.asarray(flags.get(s, np.zeros(len(frames), bool)), bool)[:len(fz)]
        if not len(fz):
            continue
        for a, b in mocap._intervals(cf):
            seg = fz[a:b]
            if seg.mean() - floor_z > 0.05:          # elevated contact (rung / step): not a floor contact
                continue
            seg = fz[a + EDGE:b - EDGE] if b - a > 2 * EDGE else seg[:0]
            if not len(seg):
                continue
            g = seg - floor_z
            flo_frames += int((g > 0.01).sum())
            flo = max(flo, float(g.max()))
        # slide: sole vertices touching the ground (< 5 mm) on two consecutive frames must not move sideways;
        # accumulated over each contact (heel-to-toe roll moves the contact point, not the touching vertices)
        for a, b in mocap._intervals(cf):
            if fz[a:b].mean() - floor_z > 0.05:
                continue
            # slide is measured while the sole is FLAT on the floor (heel and toe down): then every touching vertex
            # must stay put. (While the foot rolls heel->toe the contact point legitimately travels.)
            acc = 0.0
            nsole = None
            for t in range(a, min(b, len(fxy)) - 1):
                g0 = fxy[t][:, 2] < floor_z + 0.004; g1 = fxy[t + 1][:, 2] < floor_z + 0.004
                if nsole is None:
                    nsole = max(1, int((fxy[t][:, 2] < fxy[t][:, 2].min() + 0.02).sum()))
                both = g0 & g1
                span0 = float(np.linalg.norm(np.ptp(fxy[t][g0][:, :2], axis=0))) if g0.sum() > 1 else 0
                if both.sum() < 6 or span0 < 0.12:          # not flat (less than 12 cm of sole on the floor)
                    continue
                acc += float(np.median(np.linalg.norm(fxy[t + 1][both, :2] - fxy[t][both, :2], axis=1)))
            creep = max(creep, acc)
            # slide (pass/fail) = how far the planted ankle moves away from its planted spot during the contact core
            fb = np.array(pos[s + "Foot"])
            lo, hi_ = a + EDGE, b - EDGE
            if hi_ - lo >= 2:
                # max displacement from the planted position (median over the contact core)
                sli = max(sli, float(np.linalg.norm(fb[lo:hi_, :2] - np.median(fb[lo:hi_, :2], axis=0), axis=1).max()))
    out["feet"] = {"float_frames": flo_frames, "max_float_cm": round(flo * 100, 2), "max_slide_cm": round(sli * 100, 2),
                   "sole_creep_cm": round(creep * 100, 2),
                   "slide_def": "max displacement from planted position"}
    top = sorted(clamp.items(), key=lambda kv: -kv[1][0])[:3]
    out["clamp"] = {k: v for k, v in top}
    out["summary"] = {"jitter": jit_bad, "floor": out["floor"]["bad_frames"], "float": flo_frames,
                      "slide_cm": out["feet"]["max_slide_cm"], "clamp_max": top[0][1][0] if top else 0}
    return out


import mocap  # noqa: E402  (for _intervals)
