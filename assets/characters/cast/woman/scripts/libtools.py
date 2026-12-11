"""Post-processing + scans for retargeted mocap actions on cast/woman.
smooth_action  - Gaussian smoothing of every bone curve (quaternion sign-continuous), optional per-bone sigma
compress       - constant curves -> 1 key; Ramer-Douglas-Peucker key reduction with a tiny error bound
scan_motion    - per-frame jitter (UPDATES 2026-11-29 metric), joint limits (limits.py), feet height
"""
import math, bpy
import numpy as np
from scipy.ndimage import gaussian_filter1d

WATCH = ["Head", "Neck", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm",
         "LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "Hips", "LeftFoot", "RightFoot",
         "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg"]
ROT_STRICT = {"Head", "Neck", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder", "LeftHand", "RightHand"}


def _bone_curves(act):
    d = {}
    for fc in act.fcurves:
        if not fc.data_path.startswith('pose.bones["'):
            continue
        b = fc.data_path.split('"')[1]
        prop = fc.data_path.rsplit(".", 1)[1]
        d.setdefault((b, prop), {})[fc.array_index] = fc
    return d


def _get(fc):
    n = len(fc.keyframe_points)
    a = np.empty(n * 2); fc.keyframe_points.foreach_get("co", a)
    return a.reshape(n, 2)


def _set(fc, co):
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(co))
    fc.keyframe_points.foreach_set("co", co.ravel())
    fc.keyframe_points.foreach_set("interpolation", [1] * len(co))
    fc.update()


def smooth_action(act, sigma=1.0, per_bone=None, skip=()):
    per_bone = per_bone or {}
    for (b, prop), fcs in _bone_curves(act).items():
        if b in skip:
            continue
        s = per_bone.get(b, sigma)
        if s <= 0:
            continue
        if prop == "rotation_quaternion" and len(fcs) == 4:
            cos = [_get(fcs[i]) for i in range(4)]
            if len(cos[0]) < 5:
                continue
            q = np.stack([c[:, 1] for c in cos], 1)
            for t in range(1, len(q)):
                if np.dot(q[t], q[t - 1]) < 0:
                    q[t] = -q[t]
            q = gaussian_filter1d(q, s, axis=0, mode='nearest')
            q /= np.linalg.norm(q, axis=1, keepdims=True)
            for i in range(4):
                c = cos[i].copy(); c[:, 1] = q[:, i]; _set(fcs[i], c)
        elif prop == "location":
            for i, fc in fcs.items():
                c = _get(fc)
                if len(c) < 5:
                    continue
                c[:, 1] = gaussian_filter1d(c[:, 1], s, mode='nearest'); _set(fc, c)


def _rdp(x, y, eps):
    keep = np.zeros(len(x), bool); keep[0] = keep[-1] = True
    stack = [(0, len(x) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        t = (x[i + 1:j] - x[i]) / (x[j] - x[i])
        yy = y[i] + t * (y[j] - y[i])
        err = np.abs(y[i + 1:j] - yy)
        k = int(np.argmax(err))
        if err[k] > eps:
            m = i + 1 + k
            keep[m] = True
            stack += [(i, m), (m, j)]
    return keep


def compress(act, eps_rot=0.0004, eps_loc=0.0003):
    """drop keys that linear interpolation reproduces within eps (quaternion units ~0.05 deg / metres).
    The 4 quaternion channels of a bone keep the union of their key frames (no channel drift)."""
    before = after = 0
    for (b, prop), fcs in _bone_curves(act).items():
        cos = {i: _get(fc) for i, fc in fcs.items()}
        n = len(next(iter(cos.values())))
        before += n * len(cos)
        if n < 3:
            after += n * len(cos); continue
        x = next(iter(cos.values()))[:, 0]
        eps = eps_rot if prop.startswith("rotation") else eps_loc
        keep = np.zeros(n, bool)
        for c in cos.values():
            keep |= _rdp(x, c[:, 1], eps)
        for i, fc in fcs.items():
            _set(fc, cos[i][keep])
        after += int(keep.sum()) * len(cos)
    return before, after


def strip_bones(act, bones):
    bones = set(bones)
    for fc in list(act.fcurves):
        if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] in bones:
            act.fcurves.remove(fc)


def jitter_pos(arr):
    a_ = np.array(arr); res = a_ - gaussian_filter1d(a_, 1.2, axis=0, mode='nearest')
    return np.linalg.norm(np.diff(res, 2, axis=0), axis=1) * 1000.0           # mm / frame^2


def jitter_rot(arr):
    q = np.array(arr)
    for i in range(1, len(q)):
        if np.dot(q[i], q[i - 1]) < 0:
            q[i] = -q[i]
    res = q - gaussian_filter1d(q, 1.2, axis=0, mode='nearest')
    return np.degrees(2 * np.linalg.norm(np.diff(res, 2, axis=0), axis=1))   # ~deg / frame^2


def zigzag(res, thr, run=4):
    """frames where the residual (signal - smooth trend) flips sign on `run` consecutive frames with a
    peak-to-peak above thr = real shaking/vibration. Smooth fast motion (a run, a fall, standing up) has a smooth
    residual and is NOT flagged; a single kink is not flagged either."""
    res = np.atleast_2d(res.T).T if res.ndim == 1 else res
    bad = np.zeros(len(res), bool)
    for c in range(res.shape[1]):
        r = res[:, c]
        sg = np.sign(r)
        flip = (sg[1:] * sg[:-1]) < 0
        for t in range(len(flip) - run + 2):
            w = slice(t, t + run - 1)
            if flip[w].all():
                seg = r[t:t + run]
                if seg.max() - seg.min() > thr:
                    bad[t:t + run] = True
    return bad


def shake(arr, thr, kind):
    a_ = np.array(arr, float)
    if kind == "rot":
        for i in range(1, len(a_)):
            if np.dot(a_[i], a_[i - 1]) < 0:
                a_[i] = -a_[i]
        res = np.degrees(2 * (a_ - gaussian_filter1d(a_, 2.0, axis=0, mode='nearest')))
    else:
        res = (a_ - gaussian_filter1d(a_, 2.0, axis=0, mode='nearest')) * 1000.0
    return zigzag(res, thr)


def scan_motion(rig, f0, f1, T=None, lim=None):
    """evaluate every frame: jitter of WATCH bones (world), joint-limit violations, angle extremes"""
    import limits
    T = T or limits.table(rig)
    sc = bpy.context.scene
    pos = {b: [] for b in WATCH}; rot = {b: [] for b in WATCH}
    viol = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        mw = rig.matrix_world
        for b in WATCH:
            m = mw @ rig.pose.bones[b].matrix
            pos[b].append(tuple(m.translation)); rot[b].append(tuple(m.to_quaternion()))
        for b, kind, v in limits.violations(rig, T, tol=2.0):
            viol.setdefault(f"{b}.{kind}", []).append((f, v))
    jit = {}
    bad_frames = set()
    for b in WATCH:
        jp, jr = jitter_pos(pos[b]), jitter_rot(rot[b])          # UPDATES 2026-11-29 acceleration metric (info)
        thr_r = 2.0 if b in ROT_STRICT else 4.0
        sb = shake(pos[b], 2.0, "pos") | shake(rot[b], thr_r, "rot")   # vibration test (pass/fail)
        bad = np.nonzero(sb)[0]
        jit[b] = (round(float(jp.max()), 2), round(float(jr.max()), 2), int(len(bad)))
        bad_frames |= set((bad + f0).tolist())
    return dict(jitter=jit, jitter_bad=sorted(bad_frames), joints=viol)


def sync_result(rig, res):
    """read the FINAL evaluated pose (constraints, upright, smoothing) back into res.M / res.hips so that
    mocap.check tests exactly what is saved"""
    T = res.T
    sc = bpy.context.scene
    f0, f1 = res.frames
    Rw = np.array(rig.matrix_world)[:3, :3]
    Rw = Rw / np.linalg.norm(Rw, axis=0)
    W = np.array(rig.matrix_world)
    M = np.empty((f1 - f0 + 1, len(T.bnames), 3, 3)); hips = np.empty((f1 - f0 + 1, 3))
    pbs = [rig.pose.bones[n] for n in T.bnames]
    hi = T.map['Hips']
    for k, f in enumerate(range(f0, f1 + 1)):
        sc.frame_set(f)
        for i, pb in enumerate(pbs):
            m = np.array(pb.matrix)
            r = m[:3, :3] / np.linalg.norm(m[:3, :3], axis=0)
            M[k, i] = Rw @ r
        hp = np.array(pbs[hi].matrix)[:3, 3]
        hips[k] = W[:3, :3] @ hp + W[:3, 3]
    res.M, res.hips = M, hips
    return res


def own_action(rig, name):
    """after fix_floor / fix_hands (they write a new action), keep only the rig's current one under `name`"""
    act = rig.animation_data.action
    for a in list(bpy.data.actions):
        if a is not act and (a.name == name or a.name.startswith(name + ".")):
            bpy.data.actions.remove(a)
    act.name = name
    return act


def smooth_window(act, bones, frames, f0, sigma=1.5, pad=4):
    """smooth only around the given (scene) frames, eased in/out over `pad` frames"""
    if not frames:
        return
    bones = set(bones)
    for (b, prop), fcs in _bone_curves(act).items():
        if b not in bones:
            continue
        cos = {i: _get(fc) for i, fc in fcs.items()}
        x = next(iter(cos.values()))[:, 0]
        if len(x) < 5:
            continue
        w = np.zeros(len(x))
        for f in frames:
            w = np.maximum(w, np.clip(1 - (np.abs(x - f) - pad) / pad, 0, 1))
        if prop == "rotation_quaternion" and len(fcs) == 4:
            q = np.stack([cos[i][:, 1] for i in range(4)], 1)
            for t in range(1, len(q)):
                if np.dot(q[t], q[t - 1]) < 0:
                    q[t] = -q[t]
            qs = gaussian_filter1d(q, sigma, axis=0, mode='nearest')
            q = q * (1 - w[:, None]) + qs * w[:, None]
            q /= np.linalg.norm(q, axis=1, keepdims=True)
            for i in range(4):
                c = cos[i].copy(); c[:, 1] = q[:, i]; _set(fcs[i], c)
        elif prop == "location":
            for i, fc in fcs.items():
                c = cos[i].copy()
                c[:, 1] = c[:, 1] * (1 - w) + gaussian_filter1d(c[:, 1], sigma, mode='nearest') * w
                _set(fc, c)


def _shoe_points(rig, dg):
    import outfits
    out = []
    for o in outfits.current(rig, "shoes"):
        e = o.evaluated_get(dg); me = e.to_mesh()
        c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
        mw = np.array(e.matrix_world)
        out.append(c.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    return np.concatenate(out)


def fix_feet(rig, f0, f1, T, floor_z=0.0, margin=0.002, passes=3):
    """toe-off / heel-strike: where a shoe dips below the floor, pitch that foot at the ankle (toes up for the toe,
    toes down for the heel) just enough to clear it, eased over neighbouring frames. Returns worst cm left."""
    from mathutils import Quaternion, Vector
    sc = bpy.context.scene
    act = rig.animation_data.action
    worst = 0.0
    for _ in range(passes):
        F = f1 - f0 + 1
        ang = {s: np.zeros(F) for s in ("Left", "Right")}
        worst = 0.0
        for k, f in enumerate(range(f0, f1 + 1)):
            sc.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            P = _shoe_points(rig, dg)
            mw = rig.matrix_world
            heads = {s: np.array(mw @ rig.pose.bones[s + "Foot"].head) for s in ang}
            side = np.where(np.linalg.norm(P - heads["Left"], axis=1) < np.linalg.norm(P - heads["Right"], axis=1), 0, 1)
            for j, s in enumerate(("Left", "Right")):
                Q = P[side == j]
                d = floor_z - Q[:, 2].min()
                if d <= -margin:
                    continue
                worst = max(worst, d)
                low = Q[Q[:, 2].argmin()]
                fwd = np.array(mw.to_3x3() @ rig.pose.bones[s + "Foot"].y_axis)   # foot bone points to the toes
                fwd[2] = 0; fwd /= np.linalg.norm(fwd) + 1e-9
                lever = (low - heads[s]) @ fwd
                if abs(lever) < 0.03:
                    continue
                a = math.asin(min(1.0, (d + margin) / abs(lever)))
                ang[s][k] = a if lever > 0 else -a      # + = toes up
        if worst <= margin:
            break
        for s, a in ang.items():
            if not a.any():
                continue
            pad = 3
            pa = np.concatenate([np.zeros(pad), a, np.zeros(pad)])
            mx = np.array([pa[i:i + F] for i in range(2 * pad + 1)])
            a = np.where(np.abs(mx).max(0) > 0, mx[np.abs(mx).argmax(0), np.arange(F)], 0.0)
            a = gaussian_filter1d(a, 1.2)
            t = T[s + "Foot"]
            axis = Vector([1.0 if i == t["fi"] else 0.0 for i in range(3)]) * t["fs"]
            fcs = [act.fcurves.find(f'pose.bones["{s}Foot"].rotation_quaternion', index=i) for i in range(4)]
            if not all(fcs):
                continue
            cos = [_get(fc) for fc in fcs]
            for i in range(4):
                if len(cos[i]) != F:
                    cos[i] = np.stack([np.arange(f0, f1 + 1, dtype=float), [fcs[i].evaluate(f) for f in range(f0, f1 + 1)]], 1)
            for k in range(F):
                if a[k] == 0:
                    continue
                q = Quaternion([cos[i][k, 1] for i in range(4)]) @ Quaternion(axis, a[k])
                for i in range(4):
                    cos[i][k, 1] = q[i]
            for i in range(4):
                _set(fcs[i], cos[i])
    return worst * 100


def foot_slide(rig, f0, f1, floor_z=0.0, touch=0.01, min_run=4, runs=False):
    """foot sliding (UPDATES: planted foot moves < 1 cm): every shoe vertex that stays on the floor (within 1 cm)
    for >= 4 consecutive frames is tracked; its horizontal travel during that time is the slide. Fast skims of a
    swinging foot (1-3 frames) are steps, not slides. returns max cm per side (and the offending runs)."""
    sc = bpy.context.scene
    Ps = []
    side = None
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        P = _shoe_points(rig, bpy.context.evaluated_depsgraph_get())
        if side is None:
            mw = rig.matrix_world
            hl = np.array(mw @ rig.pose.bones["LeftFoot"].head); hr = np.array(mw @ rig.pose.bones["RightFoot"].head)
            side = np.where(np.linalg.norm(P - hl, axis=1) < np.linalg.norm(P - hr, axis=1), 0, 1)
        Ps.append(P)
    P = np.array(Ps)
    c = P[:, :, 2] < floor_z + touch
    worst = [0.0, 0.0]
    bad = []
    for i in range(P.shape[1]):
        t = 0
        col = c[:, i]
        while t < len(col):
            if col[t]:
                j = t
                while j + 1 < len(col) and col[j + 1]:
                    j += 1
                if j - t + 1 >= min_run:
                    d = np.linalg.norm(P[t:j + 1, i, :2] - P[t, i, :2], axis=1)
                    if d.max() > worst[side[i]]:
                        worst[side[i]] = float(d.max())
                    if d.max() > 0.01:
                        bad.append((("Left", "Right")[side[i]], t + f0, j + f0, float(d.max())))
                t = j + 1
            else:
                t += 1
    out = {"Left": round(worst[0] * 100, 2), "Right": round(worst[1] * 100, 2)}
    return (out, bad) if runs else out


def lift_drags(rig, res, bad, height=0.02, ease=4):
    """turn a slow foot drag into a small lifted shuffle step: the ankle is raised (bell curve, `height`) over the
    drag interval with leg IK, so the foot clears the floor while it moves"""
    import mocap
    T = res.T
    f0 = res.frames[0]
    F = len(res.M)
    lift = {"Left": np.zeros(F), "Right": np.zeros(F)}
    merged = {}
    for s, a, b, d in bad:
        merged.setdefault(s, []).append((a - f0, b - f0))
    for s, iv in merged.items():
        for a, b in iv:
            a0, b0 = max(0, a - ease), min(F - 1, b + ease)
            t = np.arange(a0, b0 + 1)
            w = np.sin(np.clip((t - a0) / max(b0 - a0, 1), 0, 1) * math.pi)
            lift[s][a0:b0 + 1] = np.maximum(lift[s][a0:b0 + 1], height * w)
    M, hips = res.M, res.hips
    for s, L in lift.items():
        if not L.any():
            continue
        P = mocap.target_fk(T, M, hips)
        tgt = P[:, T.map[s + 'Foot']].copy()
        tgt[:, 2] += L
        M = mocap.leg_ik(T, M, hips, s, tgt, P)
    res.M = M
    return {s: float(L.max()) for s, L in lift.items()}


def crop(act, lo, hi, f0=1):
    """keep only frames lo..hi of every curve and move them to start at f0"""
    for fc in act.fcurves:
        co = _get(fc)
        if len(co) == 0:
            continue
        x = np.arange(lo, hi + 1, dtype=float)
        y = np.array([fc.evaluate(f) for f in x])
        if len(co) == 1:
            x, y = x[:1], y[:1]
        _set(fc, np.stack([x - lo + f0, y], 1))


def level_head(rig, act, f0, f1, target=2.0, keep=0.0, roll=True):
    """keep the head level (owner: head level, never staring up/down, no sideways tilt): per frame turn the Head
    bone so its up-axis has ~target deg pitch and 0 deg roll; keep = fraction of the original deviation kept"""
    from mathutils import Quaternion
    sc = bpy.context.scene
    pb = rig.pose.bones["Head"]

    def angles():
        m = (rig.matrix_world @ pb.matrix).to_3x3()
        y = m.col[1].normalized()
        return math.degrees(math.asin(max(-1, min(1, y.y)))), math.degrees(math.asin(max(-1, min(1, y.x))))

    def sign(axis):
        sc.frame_set(f0)
        q0 = pb.rotation_quaternion.copy(); a0 = angles()
        pb.rotation_quaternion = q0 @ Quaternion(axis, math.radians(5)); bpy.context.view_layer.update()
        a1 = angles()
        pb.rotation_quaternion = q0; bpy.context.view_layer.update()
        return a1[0] - a0[0], a1[1] - a0[1]
    dX, dZ = sign((1, 0, 0)), sign((0, 0, 1))
    vals = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        q = pb.rotation_quaternion.copy()
        p, r = angles()
        ep, er = (p - target) * (1 - keep), (r if roll else 0.0) * (1 - keep)
        # solve [dX dZ] * [ax az] / 5 = -[ep er]
        A = np.array([[dX[0], dZ[0]], [dX[1], dZ[1]]]) / 5.0
        try:
            ax, az = np.linalg.solve(A, [-ep, -er])
        except np.linalg.LinAlgError:
            ax, az = -ep * 5 / (dX[0] or 1), 0.0
        vals.append(q @ Quaternion((1, 0, 0), math.radians(ax)) @ Quaternion((0, 0, 1), math.radians(az)))
    fcs = [act.fcurves.find('pose.bones["Head"].rotation_quaternion', index=i) for i in range(4)]
    for i in range(4):
        _set(fcs[i], np.array([[f0 + k, vals[k][i]] for k in range(len(vals))]))
    smooth_action(act, 0.0, per_bone={"Head": 1.5})


def _dense(fc, f0, f1):
    x = np.arange(f0, f1 + 1, dtype=float)
    return x, np.array([fc.evaluate(f) for f in x])


def ground(rig, act, f0, f1, airborne=0.06, constant=False, sigma=2.0, upright_only=False, target=0.0015):
    """nothing floats (CLAUDE 5): move the whole body down/up so the lowest shoe point rests on the floor
    (0-3 mm) on every frame a foot is on the ground; frames where both feet are higher than `airborne`
    (jumps, steps over) are left alone, eased. constant=True: one offset for the whole clip (seated clips,
    so the body keeps its contact with the fitted seat). Returns (median offset cm, max offset cm)."""
    sc = bpy.context.scene
    m, hz = [], []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        m.append(_shoe_points(rig, bpy.context.evaluated_depsgraph_get())[:, 2].min())
        hz.append((rig.matrix_world @ rig.pose.bones["Hips"].head).z)
    m, hz = np.array(m), np.array(hz)
    on = m < airborne
    if not on.any():
        return 0.0, 0.0
    pass
    if constant:
        off = np.full(len(m), np.median(m[on]) - target)
    else:
        off = np.where(on, m - target, np.nan)
        idx = np.arange(len(m))
        off = np.interp(idx, idx[on], off[on])          # airborne frames: interpolate between contacts
        if upright_only:                                # falls / lying: only while she is still upright
            off = np.where(hz > 0.6, off, 0.0)
        off = gaussian_filter1d(off, sigma, mode='nearest')
        off = np.minimum(off, m - 0.0005)               # never push a shoe through the floor
    # world z offset -> Hips bone local location
    from mathutils import Vector
    hb = rig.data.bones["Hips"]
    Rinv = (rig.matrix_world.to_3x3() @ hb.matrix_local.to_3x3()).inverted()
    dl = np.array([list(Rinv @ Vector((0, 0, -o))) for o in off])
    for i in range(3):
        fc = act.fcurves.find('pose.bones["Hips"].location', index=i)
        x, y = _dense(fc, f0, f1)
        _set(fc, np.stack([x, y + dl[:, i]], 1))
    return round(float(np.median(off)) * 100, 2), round(float(np.abs(off).max()) * 100, 2)


def float_frames(rig, f0, f1, airborne=0.06, tol=0.01):
    """frames where a foot should be on the floor (lowest shoe point below `airborne`) but floats > tol"""
    sc = bpy.context.scene
    bad = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        z = _shoe_points(rig, bpy.context.evaluated_depsgraph_get())[:, 2].min()
        if tol < z < airborne:
            bad.append((f, round(float(z) * 100, 1)))
    return bad


def lean_fix(rig, act, f0, f1, keep=0.2):
    """weight over the feet (CLAUDE 10.10): pitch the lowest spine bone so the neck is above the middle of the
    feet (sagittal plane); keep = fraction of the original lean kept. Feet are not moved."""
    from mathutils import Quaternion, Vector
    sc = bpy.context.scene
    pb = rig.pose.bones["Spine"]
    mw = rig.matrix_world

    def lean():
        P = lambda b: mw @ rig.pose.bones[b].head
        feet = (P("LeftFoot") + P("RightFoot")) / 2
        lr = P("LeftUpLeg") - P("RightUpLeg")
        fwd = Vector((0, 0, 1)).cross(lr).normalized() * -1
        v = P("Neck") - feet
        return math.degrees(math.atan2(v.dot(fwd), v.z))
    sc.frame_set(f0)
    q0 = pb.rotation_quaternion.copy(); a0 = lean()
    pb.rotation_quaternion = q0 @ Quaternion((1, 0, 0), math.radians(5)); bpy.context.view_layer.update()
    gain = (lean() - a0) / 5.0
    pb.rotation_quaternion = q0; bpy.context.view_layer.update()
    vals = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        q = pb.rotation_quaternion.copy()
        corr = -lean() * (1 - keep) / (gain or 1)
        vals.append(q @ Quaternion((1, 0, 0), math.radians(corr)))
    fcs = [act.fcurves.find('pose.bones["Spine"].rotation_quaternion', index=i) for i in range(4)]
    for i in range(4):
        _set(fcs[i], np.array([[f0 + k, vals[k][i]] for k in range(len(vals))]))
    smooth_action(act, 0.0, per_bone={"Spine": 2.0})


def plant_floor(rig, res, name, strip=(), reach=0.012, target=0.0015):
    """per foot: when its shoe is within `reach` of the floor, move that ankle up/down (two-bone leg IK, hips
    untouched) so the lowest shoe point rests on the floor; eased in/out with the height so lifted steps stay.
    Rewrites the action (face keys are stripped - add face keys afterwards)."""
    import mocap
    sc = bpy.context.scene
    f0, f1 = res.frames
    F = f1 - f0 + 1
    dz = {"Left": np.zeros(F), "Right": np.zeros(F)}
    for k, f in enumerate(range(f0, f1 + 1)):
        sc.frame_set(f)
        P = _shoe_points(rig, bpy.context.evaluated_depsgraph_get())
        mw = rig.matrix_world
        hl = np.array(mw @ rig.pose.bones["LeftFoot"].head); hr = np.array(mw @ rig.pose.bones["RightFoot"].head)
        side = np.linalg.norm(P - hl, axis=1) < np.linalg.norm(P - hr, axis=1)
        for s, msk in (("Left", side), ("Right", ~side)):
            z = P[msk, 2].min()
            w = np.clip((reach + 0.01 - z) / 0.01, 0, 1)
            dz[s][k] = (target - z) * w
    sync_result(rig, res)
    M = res.M
    for s in dz:
        d = gaussian_filter1d(dz[s], 1.0, mode='nearest')
        if np.abs(d).max() < 0.0005:
            continue
        Pp = mocap.target_fk(res.T, M, res.hips)
        tgt = Pp[:, res.T.map[s + 'Foot']].copy(); tgt[:, 2] += d
        M = mocap.leg_ik(res.T, M, res.hips, s, tgt, Pp)
    res.M = M
    mocap.write_action(res.T, res.M, res.hips, f0, name)
    act = own_action(rig, name)
    strip_bones(act, strip)
    return {s: round(float(np.abs(v).max()) * 100, 2) for s, v in dz.items()}


def float_frames2(rig, f0, f1, tol=0.01, airborne=0.06, still=0.006, run=4, min_hips=0.35):
    """FLOATING = the body is supported by a foot (lowest shoe point 1-6 cm up) but that foot is standing still
    (moves < 6 mm/frame) for >= 4 frames - a planted foot hovering. Flight phases of runs/jumps (feet moving) and
    lying on the floor (hips below 35 cm) are not floating."""
    sc = bpy.context.scene
    low, spd, hz = [], [], []
    prev = None
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        P = _shoe_points(rig, bpy.context.evaluated_depsgraph_get())
        i = int(np.argmin(P[:, 2]))
        low.append(P[i, 2])
        spd.append(0.0 if prev is None else float(np.linalg.norm(P[i] - prev[i])) if len(prev) == len(P) else 0.0)
        prev = P
        hz.append((rig.matrix_world @ rig.pose.bones["Hips"].head).z)
    low, spd, hz = np.array(low), np.array(spd), np.array(hz)
    cand = (low > tol) & (low < airborne) & (spd < still) & (hz > min_hips)
    bad = np.zeros(len(cand), bool)
    k = 0
    while k < len(cand):
        if cand[k]:
            j = k
            while j + 1 < len(cand) and cand[j + 1]:
                j += 1
            if j - k + 1 >= run:
                bad[k:j + 1] = True
            k = j + 1
        else:
            k += 1
    return [(f0 + i, round(float(low[i]) * 100, 1)) for i in np.nonzero(bad)[0]]
