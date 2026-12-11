"""pose helpers on top of mocap.apply for lead_man"""
import os, sys, bpy
from mathutils import Vector, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "mocap"))
import mocap, lead


def upright(rig, bones=("Spine", "spine04", "Spine1", "spine02", "Spine2", "Neck", "neck02", "neck03", "Head"), act=None):
    """remove the sideways lean (twist about the bone-local axis nearest world forward) of spine/neck/head
    on every keyed frame (owner 2026-11-29: head always level)"""
    act = act or rig.animation_data.action
    for bn in bones:
        pb = rig.pose.bones.get(bn)
        if pb is None:
            continue
        fc = [act.fcurves.find(f'pose.bones["{bn}"].rotation_quaternion', index=i) for i in range(4)]
        if not all(fc):
            continue
        mat = (rig.matrix_world.to_3x3() @ pb.bone.matrix_local.to_3x3())
        axes = [mat.col[i].normalized() for i in range(3)]
        k = max(range(3), key=lambda i: abs(axes[i].dot(Vector((0, -1, 0)))))
        ax = Vector([1.0 if i == k else 0.0 for i in range(3)])
        n = len(fc[0].keyframe_points)
        import numpy as np
        vals = np.empty((4, n * 2))
        for i in range(4):
            fc[i].keyframe_points.foreach_get("co", vals[i])
        V = vals[:, 1::2]
        for t in range(n):
            q = Quaternion(V[:, t]).normalized()
            p = Vector((q.x, q.y, q.z)).project(ax)
            tw = Quaternion((q.w, p.x, p.y, p.z)).normalized()
            sw = q @ tw.inverted()
            V[:, t] = tuple(sw)
        vals[:, 1::2] = V
        for i in range(4):
            fc[i].keyframe_points.foreach_set("co", vals[i]); fc[i].update()


def idle_pose(rig, clip="idle_standing", start=0.0, end=3.0, frame=20, library=None):
    """library = a lead_man__* action name in the open file (or a .blend path holding it): use that checked action"""
    if library:
        act = bpy.data.actions.get(library)
        if act is None and os.path.exists(str(library)):
            with bpy.data.libraries.load(library) as (s_, d_):
                d_.actions = [n for n in s_.actions if n.startswith("lead_man__idle_stand")]
            act = d_.actions[0]
        rig.animation_data_create(); rig.animation_data.action = act
        lead.relax_hands(rig)
        bpy.context.scene.frame_set(frame)
        return None
    seq = mocap.Sequence(fps=30); seq.add(clip, start=start, end=end)
    res = mocap.apply(rig, seq, start_frame=1, at=(0, 0), heading=0)
    upright(rig)
    lead.strip_bones(rig, lead.FACE_BONES | lead.FINGER_BONES)
    lead.relax_hands(rig)
    bpy.context.scene.frame_set(frame)
    return res


def smooth_action(act, sigma=1.0, bones=None, skip=()):
    """Gaussian smoothing of every quaternion / location fcurve group of the action (sign-continuous,
    re-normalised). bones=None -> all bones in the action."""
    import numpy as np
    from scipy.ndimage import gaussian_filter1d
    groups = {}
    for fc in act.fcurves:
        if not fc.data_path.startswith('pose.bones["'):
            continue
        bn = fc.data_path.split('"')[1]
        if (bones is not None and bn not in bones) or bn in skip:
            continue
        groups.setdefault((bn, fc.data_path.rsplit('.', 1)[1]), {})[fc.array_index] = fc
    for (bn, prop), fcs in groups.items():
        idx = sorted(fcs)
        n = len(fcs[idx[0]].keyframe_points)
        if n < 5 or any(len(fcs[i].keyframe_points) != n for i in idx):
            continue
        V = np.empty((len(idx), n))
        co = np.empty(n * 2)
        for k, i in enumerate(idx):
            fcs[i].keyframe_points.foreach_get("co", co); V[k] = co[1::2]
        frames = co[0::2].copy()
        if prop == "rotation_quaternion" and len(idx) == 4:
            Q = V.T.copy()
            for t in range(1, n):
                if np.dot(Q[t], Q[t - 1]) < 0:
                    Q[t] = -Q[t]
            Q = gaussian_filter1d(Q, sigma, axis=0, mode='nearest')
            Q /= np.linalg.norm(Q, axis=1, keepdims=True)
            V = Q.T
        else:
            V = gaussian_filter1d(V, sigma, axis=1, mode='nearest')
        for k, i in enumerate(idx):
            co[0::2] = frames; co[1::2] = V[k]
            fcs[i].keyframe_points.foreach_set("co", co); fcs[i].update()


def floor_fix(rig, act, frames, floor_z=0.0, tol=0.004):
    """raise the Hips (action location keys) on frames where any visible mesh of the character dips below the
    floor; the lift is spread smoothly (dilate + Gaussian) so it never pops"""
    import numpy as np
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    sc = bpy.context.scene
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig and o.visible_get()]
    f0, f1 = frames
    need = np.zeros(f1 - f0 + 1)
    for k, f in enumerate(range(f0, f1 + 1)):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        mz = 1e9
        for o in meshes:
            e = o.evaluated_get(dg); me = e.to_mesh()
            c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
            W = np.array(e.matrix_world)
            mz = min(mz, float((c.reshape(-1, 3) @ W[:3, 2:3].ravel()[:3] if False else (c.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3])[:, 2]).min()))
            e.to_mesh_clear()
        need[k] = (floor_z - mz) if mz < floor_z - tol else 0.0     # only real penetration (> tol) lifts
    if need.max() <= 0.0:
        return 0.0
    lift = gaussian_filter1d(maximum_filter1d(need, 7), 1.5)
    lift = np.maximum(lift, need)
    hb = rig.pose.bones["Hips"].bone
    Rl = np.array(hb.matrix_local)[:3, :3]
    Rw = np.array(rig.matrix_world)[:3, :3]
    for i in range(3):
        fc = act.fcurves.find('pose.bones["Hips"].location', index=i)
        if fc is None:
            continue
        n = len(fc.keyframe_points)
        co = np.empty(n * 2); fc.keyframe_points.foreach_get("co", co)
        fr = co[0::2].astype(int)
        # world +Z lift expressed in the Hips bone's local axes
        dl = (Rl.T @ np.linalg.inv(Rw) @ np.array([0, 0, 1.0]))[i]
        for t, f in enumerate(fr):
            if f0 <= f <= f1:
                co[2 * t + 1] += dl * lift[f - f0]
        fc.keyframe_points.foreach_set("co", co); fc.update()
    return float(lift.max())


# ---------------------------------------------------------------------------------------------------------
# action <-> mocap arrays, joint-limit clamp, mesh-based foot grounding
# ---------------------------------------------------------------------------------------------------------
def action_to_M(T, act, frames):
    """world rotations M[F,B,3,3] + hips world positions from the action keys (inverse of mocap.write_action)"""
    import numpy as np
    from mathutils import Quaternion
    f0, f1 = frames
    F = f1 - f0 + 1
    B = len(T.bnames)
    q = np.zeros((F, B, 4)); q[..., 0] = 1
    for i, n in enumerate(T.bnames):
        fcs = [act.fcurves.find(f'pose.bones["{n}"].rotation_quaternion', index=k) for k in range(4)]
        if not all(fcs):
            continue
        for k in range(4):
            q[:, i, k] = [fcs[k].evaluate(f) for f in range(f0, f1 + 1)]
    from scipy.spatial.transform import Rotation as Rot
    qn = q / np.linalg.norm(q, axis=-1, keepdims=True)
    basis = Rot.from_quat(qn.reshape(-1, 4)[:, [1, 2, 3, 0]]).as_matrix().reshape(F, B, 3, 3)
    M = np.empty_like(basis)
    for i in T.order:
        p = T.parent[i]
        M[:, i] = T.R[i] @ basis[:, i] if p < 0 else M[:, p] @ T.R[p].T @ T.R[i] @ basis[:, i]
    hi = T.map['Hips']
    loc = np.zeros((F, 3))
    for k in range(3):
        fc = act.fcurves.find(f'pose.bones["{T.bnames[hi]}"].location', index=k)
        if fc:
            loc[:, k] = [fc.evaluate(f) for f in range(f0, f1 + 1)]
    hips_arm = loc @ T.Rl[hi].T + T.Hl[hi]
    hips = hips_arm @ T.W[:3, :3].T + T.W[:3, 3]
    return M, hips


WORST = {}


def clamp_action(rig, act):
    """clamp every limited bone's keyed rotation to its Limit Rotation constraint ranges (same Euler order),
    so the constraint never has to act (no Euler-branch flips at evaluation); returns max correction (deg)"""
    import math
    import numpy as np
    from mathutils import Quaternion, Euler
    worst = 0.0
    for pb in rig.pose.bones:
        cs = [c for c in pb.constraints if c.type == 'LIMIT_ROTATION' and not c.mute]
        if not cs:
            continue
        c = cs[0]
        fcs = [act.fcurves.find(f'pose.bones["{pb.name}"].rotation_quaternion', index=k) for k in range(4)]
        if not all(fcs):
            continue
        n = len(fcs[0].keyframe_points)
        if any(len(f.keyframe_points) != n for f in fcs):
            continue
        V = np.empty((4, n)); co = np.empty(n * 2)
        for k in range(4):
            fcs[k].keyframe_points.foreach_get("co", co); V[k] = co[1::2]
        frames = co[0::2].copy()
        lo = (c.min_x, c.min_y, c.min_z); hi = (c.max_x, c.max_y, c.max_z)
        order = c.euler_order
        mid = "XYZ".index(order[1])
        prev = None
        for t in range(n):
            q = Quaternion(V[:, t]).normalized()
            e = q.to_euler(order)
            # the two Euler solutions of the same rotation: (a, b, c) and (a+pi, pi-b, c+pi) (b = middle axis)
            alt = [e[i] + math.pi if i != mid else math.pi - e[i] for i in range(3)]
            alt = [(v + math.pi) % (2 * math.pi) - math.pi for v in alt]
            def viol(v):
                return sum(max(0.0, lo[i] - v[i]) + max(0.0, v[i] - hi[i]) for i in range(3))
            best = min((list(e), alt), key=viol)
            e2 = Euler([min(max(best[i], lo[i]), hi[i]) for i in range(3)], order)
            q2 = e2.to_quaternion()
            if prev is not None and q2.dot(prev) < 0:
                q2.negate()
            prev = q2
            dq = math.degrees(q.rotation_difference(q2).angle)
            dq = min(dq, 360 - dq)
            if dq > worst:
                worst = dq
            WORST[pb.name] = max(WORST.get(pb.name, 0.0), dq)
            V[:, t] = tuple(q2)
        for k in range(4):
            co[0::2] = frames; co[1::2] = V[k]
            fcs[k].keyframe_points.foreach_set("co", co); fcs[k].update()
    return worst


def _sole_heights(rig, frames):
    """lowest shoe vertex per foot per frame (evaluated, subdivided shoes)"""
    import numpy as np
    sh = [o for o in bpy.data.objects if o.parent == rig and o.type == 'MESH' and "shoes" in o.name][0]
    gi = {g.index: g.name for g in sh.vertex_groups}
    side = np.array([gi[max(v.groups, key=lambda e: e.weight).group].startswith(("Left",)) or
                     gi[max(v.groups, key=lambda e: e.weight).group].endswith(".L") if v.groups else False
                     for v in sh.data.vertices])
    mods = [m for m in sh.modifiers if m.type == 'SUBSURF']
    for m in mods:
        m.show_viewport = False          # keep vertex order = base mesh (side labels)
    f0, f1 = frames
    out = {"Left": [], "Right": []}
    sc = bpy.context.scene
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        e = sh.evaluated_get(dg); me = e.to_mesh()
        c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", c)
        W = np.array(e.matrix_world)
        z = (c.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3])[:, 2]
        e.to_mesh_clear()
        out["Left"].append(z[side].min()); out["Right"].append(z[~side].min())
    return {k: np.array(v) for k, v in out.items()}


def ground_feet(rig, res, act, floor_z=0.0, iters=3, elevated=0.05):
    """put planted soles exactly on the floor (mesh-based): hips go down by the larger sole gap of the planted
    feet, then two-bone leg IK lifts the other planted foot / any penetrating foot back to the floor.
    Contacts = mocap foot-planting flags; contacts higher than `elevated` (rungs, steps) are left alone.
    Rewrites the action; returns (max gap before, max gap after) in cm."""
    import numpy as np
    from scipy.ndimage import gaussian_filter1d
    T = res.T
    f0, f1 = res.frames
    flags = res.info.get('contacts', {})
    before = None
    for it in range(iters):
        S = _sole_heights(rig, res.frames)
        F = len(S["Left"])
        C = {s: np.asarray(flags.get(s, np.zeros(F, bool)), bool)[:F].copy() for s in ("Left", "Right")}
        for s in C:            # elevated contacts are not floor contacts
            for a, b in mocap._intervals(C[s]):
                if S[s][a:b].mean() - floor_z > elevated:
                    C[s][a:b] = False
        gaps = [S[s][C[s]] - floor_z for s in C if C[s].any()]
        g = max((float(np.abs(x).max()) for x in gaps), default=0.0)
        if before is None:
            before = g
        if g < 0.003:
            break
        M, hips = action_to_M(T, act, res.frames)
        # one smooth correction per contact (median gap over the contact), eased in/out between contacts
        G = {}
        for s in C:
            g_ = np.full(F, np.nan)
            for a, b in mocap._intervals(C[s]):
                g_[a:b] = float(np.median(S[s][a:b] - floor_z))
            G[s] = g_
        dz = np.full(F, np.nan)
        for t in range(F):
            planted = [G[s][t] for s in C if C[s][t]]
            if planted:
                dz[t] = -max(planted)
        idx = np.nonzero(~np.isnan(dz))[0]
        if not len(idx):
            break
        dz = np.interp(np.arange(F), idx, dz[idx])
        dz = gaussian_filter1d(dz, 2.0, mode='nearest')
        hips = hips + np.stack([0 * dz, 0 * dz, dz], 1)
        P = mocap.target_fk(T, M, hips)
        for s in ("Left", "Right"):
            a = T.map[s + 'Foot']
            # predicted sole after the hips move; lift planted feet to the floor, keep swinging feet above it
            gs = np.where(C[s], G[s], np.nan) + dz          # predicted planted gap after the hips move
            idx2 = np.nonzero(~np.isnan(gs))[0]
            up = -np.interp(np.arange(F), idx2, gs[idx2]) if len(idx2) else np.zeros(F)
            up = gaussian_filter1d(up, 2.0, mode='nearest')
            up = np.maximum(up, floor_z - (S[s] + dz))       # a swinging foot never dips into the floor
            tgt = P[:, a] + np.stack([0 * up, 0 * up, up], 1)
            M = mocap.leg_ik(T, M, hips, s, tgt, P)
            P = mocap.target_fk(T, M, hips)
        name = act.name
        new = mocap.write_action(T, M, hips, f0, name + "_g")
        # keep non-bone curves (face controls) and the stripped bone set of the old action
        keep = {fc.data_path.split('"')[1] for fc in act.fcurves if fc.data_path.startswith('pose.bones["')}
        for fc in list(new.fcurves):
            if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] not in keep:
                new.fcurves.remove(fc)
        rig.animation_data.action = new
        bpy.data.actions.remove(act)
        new.name = name
        act = new
        res.action = act
        res.M, res.hips = M, hips
    S = _sole_heights(rig, res.frames)
    after = max((float(np.abs(S[s][C[s]] - floor_z).max()) for s in C if C[s].any()), default=0.0)
    return act, round(before * 100, 2), round(after * 100, 2)


def ground_hips(rig, res, act, floor_z=0.0, elevated=0.05):
    """mesh-based grounding with the hips only: per foot contact the median sole gap is measured on the evaluated
    shoes; the body moves vertically so the lowest planted sole sits on the floor (smooth, eased between
    contacts; no IK, so no slide). Returns (max gap before, max gap after) in cm over planted frames."""
    import numpy as np
    from scipy.ndimage import gaussian_filter1d
    flags = res.info.get('contacts', {})
    S = _sole_heights(rig, res.frames)
    F = len(S["Left"])
    C = {s: np.asarray(flags.get(s, np.zeros(F, bool)), bool)[:F].copy() for s in ("Left", "Right")}
    for s in C:
        for a, b in mocap._intervals(C[s]):
            if S[s][a:b].mean() - floor_z > elevated:
                C[s][a:b] = False
    G = {}
    for s in C:
        g_ = np.full(F, np.nan)
        for a, b in mocap._intervals(C[s]):
            g_[a:b] = float(np.median(S[s][a:b] - floor_z))
        G[s] = g_
    dz = np.full(F, np.nan)
    for t in range(F):
        pl = [G[s][t] for s in C if C[s][t]]
        if pl:
            dz[t] = -(min(pl) if os.environ.get("LEADMODE") == "B" else max(pl))   # A: every planted sole reaches the floor
    before = max((float(np.abs(S[s][C[s]] - floor_z).max()) for s in C if C[s].any()), default=0.0)
    idx = np.nonzero(~np.isnan(dz))[0]
    if len(idx):
        dz = np.interp(np.arange(F), idx, dz[idx])
        dz = gaussian_filter1d(dz, 2.0, mode='nearest')
        _add_hips_z(rig, act, res.frames, dz)
    S = _sole_heights(rig, res.frames)
    after = max((float(np.abs(S[s][C[s]] - floor_z).max()) for s in C if C[s].any()), default=0.0)
    return round(before * 100, 2), round(after * 100, 2)


def _add_hips_z(rig, act, frames, dz):
    import numpy as np
    f0, f1 = frames
    hb = rig.pose.bones["Hips"].bone
    Rl = np.array(hb.matrix_local)[:3, :3]
    Rw = np.array(rig.matrix_world)[:3, :3]
    dl = Rl.T @ np.linalg.inv(Rw) @ np.array([0, 0, 1.0])
    for i in range(3):
        fc = act.fcurves.find('pose.bones["Hips"].location', index=i)
        if fc is None:
            continue
        n = len(fc.keyframe_points)
        co = np.empty(n * 2); fc.keyframe_points.foreach_get("co", co)
        fr = co[0::2].astype(int)
        for t, f in enumerate(fr):
            if f0 <= f <= f1:
                co[2 * t + 1] += dl[i] * dz[f - f0]
        fc.keyframe_points.foreach_set("co", co); fc.update()


def _is_child(T, j, a):
    p = T.parent[j]
    while p >= 0:
        if p == a:
            return True
        p = T.parent[p]
    return False


def _ease(n, edge):
    """weights 0->1->0 over a contact of n frames: smoothstep ramps of `edge` frames at both ends"""
    import numpy as np
    w = np.ones(n)
    e = min(edge, n // 2)
    for k in range(e):
        x = (k + 1) / (e + 1)
        w[k] = w[-1 - k] = x * x * (3 - 2 * x)
    return w


def plant_soles(rig, res, act, floor_z=0.0, elevated=0.05, iters=4, edge=5):
    """after ground_hips: two-bone leg IK moves each planted foot straight up/down so its lowest sole vertex sits
    on the floor (gap smoothed over the contact, eased in/out over `edge` frames; no horizontal change).
    Returns (act, max planted gap before, after) in cm."""
    import numpy as np
    from scipy.ndimage import gaussian_filter1d
    T = res.T
    flags = res.info.get('contacts', {})
    before = None
    for it in range(iters):
        S = _sole_heights(rig, res.frames)
        F = len(S["Left"])
        C = {s: np.asarray(flags.get(s, np.zeros(F, bool)), bool)[:F].copy() for s in ("Left", "Right")}
        corr = {}
        worst = 0.0
        for s in C:
            c = np.zeros(F)
            for a, b in mocap._intervals(C[s]):
                g = S[s][a:b] - floor_z
                if g.mean() > elevated:
                    continue
                gs = gaussian_filter1d(g, 4.0, mode='nearest')     # mesh minimum is noisy (vertex switching)
                w = _ease(b - a, edge)
                c[a:b] = -gs * w
                worst = max(worst, float(np.abs(g[edge:len(g) - edge]).max()) if len(g) > 2 * edge else 0.0)
            cs = gaussian_filter1d(c, 2.0, mode='nearest')
            # any frame where this sole is under the floor (also outside detected contacts): lift the foot onto it
            need = floor_z - S[s]                     # >0: the sole would be under the floor
            if (need - cs).max() > 0.002:
                cs = np.maximum(cs, need)               # exactly enough to stay on top of the floor
                cs = np.maximum(gaussian_filter1d(cs, 1.0, mode='nearest'), need)
            corr[s] = cs
        if before is None:
            before = worst
        if worst < 0.004 and it > 1 and min(S[x].min() for x in S) > floor_z - 0.003:
            break
        M, hips = action_to_M(T, act, res.frames)
        P = mocap.target_fk(T, M, hips)
        for s in ("Left", "Right"):
            a = T.map[s + 'Foot']
            # horizontal lock: during a ground contact the ankle stays where it is mid-contact (eased in/out)
            dxy = np.zeros((F, 2))
            for a0, b0 in mocap._intervals(C[s]):
                if S[s][a0:b0].mean() - floor_z > elevated or b0 - a0 < 3:
                    continue
                core = P[a0 + min(edge, (b0 - a0) // 3):b0 - min(edge, (b0 - a0) // 3), a, :2]
                anchor = np.median(core, axis=0)
                w = _ease(b0 - a0, edge)
                dxy[a0:b0] = (anchor - P[a0:b0, a, :2]) * w[:, None]
                # (foot rotation is left to the mocap planting: locking it here caused rotation pops at the ramps)
            dxy = gaussian_filter1d(dxy, 2.0, axis=0, mode='nearest')
            if os.environ.get("LEADMODE") == "B":
                dxy[:] = 0.0                            # variant B: vertical correction only
            tgt = P[:, a] + np.stack([dxy[:, 0], dxy[:, 1], corr[s]], 1)
            M = mocap.leg_ik(T, M, hips, s, tgt, P)
            P = mocap.target_fk(T, M, hips)
        keep = {fc.data_path.split('"')[1] for fc in act.fcurves if fc.data_path.startswith('pose.bones["')}
        name = act.name
        new = write_action_precise(T, M, hips, res.frames[0], name + "_p")
        for fc in list(new.fcurves):
            if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] not in keep:
                new.fcurves.remove(fc)
        # carry over non-bone curves (face controls)
        for fc in act.fcurves:
            if not fc.data_path.startswith('pose.bones["'):
                nf = new.fcurves.new(fc.data_path, index=fc.array_index)
                for kp in fc.keyframe_points:
                    nf.keyframe_points.insert(kp.co.x, kp.co.y)
        rig.animation_data.action = new
        bpy.data.actions.remove(act)
        new.name = name
        act = new; res.action = act
    S = _sole_heights(rig, res.frames)
    F = len(S["Left"])
    after = 0.0
    for s in ("Left", "Right"):
        cf = np.asarray(flags.get(s, np.zeros(F, bool)), bool)[:F]
        for a, b in mocap._intervals(cf):
            g = S[s][a:b] - floor_z
            if g.mean() <= elevated and len(g) > 2 * edge:
                after = max(after, float(np.abs(g[edge:len(g) - edge]).max()))
    return act, round((before or 0) * 100, 2), round(after * 100, 2)


def write_action_precise(T, M, hips, start_frame=1, name='mocap'):
    """mocap.write_action with a robust matrix->quaternion (scipy, projects to the nearest rotation): the
    branchless conversion in mocap.py amplifies tiny non-orthogonality (~1e-3) into ~1 deg errors on a round trip"""
    import numpy as np
    from scipy.spatial.transform import Rotation as Rot
    arm = T.arm
    F, B = M.shape[:2]
    basis = np.empty_like(M)
    for i in range(B):
        p = T.parent[i]
        basis[:, i] = T.R[i].T @ M[:, i] if p < 0 else T.R[i].T @ T.R[p] @ np.swapaxes(M[:, p], -1, -2) @ M[:, i]
    q = Rot.from_matrix(basis.reshape(-1, 3, 3)).as_quat().reshape(F, B, 4)[..., [3, 0, 1, 2]]
    for t in range(1, F):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    hi = T.map['Hips']
    hips_arm = (hips - T.W[:3, 3]) @ np.linalg.inv(T.W[:3, :3]).T
    loc = (hips_arm - T.Hl[hi]) @ T.Rl[hi]
    act = bpy.data.actions.new(name)
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = act
    frames = np.arange(F, dtype=float) + start_frame

    def put(path, idx, vals, group):
        fc = act.fcurves.new(path, index=idx, action_group=group)
        fc.keyframe_points.add(F)
        fc.keyframe_points.foreach_set('co', np.stack([frames, vals], 1).ravel())
        fc.keyframe_points.foreach_set('interpolation', [1] * F)
        fc.update()
    for i, n in enumerate(T.bnames):
        if np.allclose(q[:, i], [1, 0, 0, 0], atol=1e-6):
            continue
        arm.pose.bones[n].rotation_mode = 'QUATERNION'
        for k in range(4):
            put(f'pose.bones["{n}"].rotation_quaternion', k, q[:, i, k], n)
    for k in range(3):
        put(f'pose.bones["{T.bnames[hi]}"].location', k, loc[:, k], T.bnames[hi])
    return act


def _head_elev(rig):
    import math
    h = rig.matrix_world @ rig.pose.bones['Head'].head
    e = (rig.matrix_world @ rig.pose.bones['eye.L'].head + rig.matrix_world @ rig.pose.bones['eye.R'].head) / 2
    v = e - h
    return math.degrees(math.asin(max(-1.0, min(1.0, v.z / v.length))))


def level_head(rig, act, frames, keep=5.0, strength=0.8):
    """owner rule: head level. Where the chin is raised more than `keep` deg above the rest pose (CMU head pitch +
    retarget offset), rotate the Head bone down by `strength` of the excess (smooth; never lowers a level head).
    Returns the max correction in deg."""
    import math
    import numpy as np
    from scipy.ndimage import gaussian_filter1d
    from mathutils import Quaternion, Vector
    sc = bpy.context.scene
    pp = rig.data.pose_position
    rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    rest = _head_elev(rig)
    rig.data.pose_position = pp; bpy.context.view_layer.update()
    f0, f1 = frames
    el, axes = [], []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        el.append(_head_elev(rig))
        pb = rig.pose.bones['Head']
        Wm = (rig.matrix_world @ pb.matrix).to_3x3().normalized()
        L = rig.matrix_world.to_3x3() @ (rig.pose.bones['LeftUpLeg'].head - rig.pose.bones['RightUpLeg'].head)
        L.z = 0
        L = L.normalized() if L.length > 1e-6 else Vector((1, 0, 0))
        axes.append(Wm.inverted() @ L)          # world left->right axis in the head's local frame
    el = np.array(el)
    corr = np.maximum(0.0, el - rest - keep) * strength
    corr = gaussian_filter1d(corr, 3.0, mode='nearest')
    if corr.max() < 0.5:
        return 0.0
    fcs = [act.fcurves.find('pose.bones["Head"].rotation_quaternion', index=k) for k in range(4)]
    if not all(fcs):
        return 0.0
    n = len(fcs[0].keyframe_points)
    V = np.empty((4, n)); co = np.empty(n * 2)
    for k in range(4):
        fcs[k].keyframe_points.foreach_get("co", co); V[k] = co[1::2]
    fr = co[0::2].astype(int)
    # sign: rotating about the left-right axis by +a lowers or raises the chin depending on the axis direction;
    # test on the frame with the largest correction
    t = int(np.argmax(corr))
    for sign in (1.0, -1.0):
        q0 = Quaternion(V[:, t])
        qn = q0 @ Quaternion(axes[t], math.radians(sign * corr[t]))
        for k in range(4):
            fcs[k].keyframe_points[t].co.y = qn[k]
        sc.frame_set(int(fr[t])); e2 = _head_elev(rig)
        for k in range(4):
            fcs[k].keyframe_points[t].co.y = V[k, t]
        if e2 < el[t]:
            break
    for i in range(n):
        f = int(fr[i])
        if f0 <= f <= f1 and corr[f - f0] > 0.01:
            qn = Quaternion(V[:, i]) @ Quaternion(axes[f - f0], math.radians(sign * corr[f - f0]))
            V[:, i] = tuple(qn)
    for k in range(4):
        co[1::2] = V[k]; co[0::2] = fr
        fcs[k].keyframe_points.foreach_set("co", co); fcs[k].update()
    return float(corr.max())
