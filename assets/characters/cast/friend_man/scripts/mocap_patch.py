"""Monkeypatch for mocap/mocap.py (CAST_COMMON: shared files are not edited; the coordinator may merge this).

BUG: mocap.mat_to_quat takes each quaternion component as sqrt(1 +- m00 +- m11 +- m22)/2. For small rotations the
terms under the sqrt nearly cancel, so a ~5e-5 non-orthogonality in the rest matrices (MPFB rig) changes small
components by 10-30 %. Every bone then gets a slightly different error on every frame = visible SHAKING
(friend_man walk: feet jumping 3-8 cm, head 1.5 cm frame to frame).
FIX: orthonormalise (SVD polar decomposition) and use Shepperd's method (largest diagonal first)."""
import numpy as np


def mat_to_quat(m):
    m = np.asarray(m, float)
    U, _, Vt = np.linalg.svd(m)
    R = U @ Vt
    neg = np.linalg.det(R) < 0
    if np.any(neg):
        U[neg, :, -1] *= -1
        R = U @ Vt
    shp = R.shape[:-2]
    R = R.reshape(-1, 3, 3)
    q = np.empty((len(R), 4))
    tr = R[:, 0, 0] + R[:, 1, 1] + R[:, 2, 2]
    d = np.stack([tr, R[:, 0, 0], R[:, 1, 1], R[:, 2, 2]], 1)
    k = d.argmax(1)
    for i in range(len(R)):
        r = R[i]
        if k[i] == 0:
            s = np.sqrt(1.0 + tr[i]) * 2
            q[i] = (0.25 * s, (r[2, 1] - r[1, 2]) / s, (r[0, 2] - r[2, 0]) / s, (r[1, 0] - r[0, 1]) / s)
        elif k[i] == 1:
            s = np.sqrt(1.0 + r[0, 0] - r[1, 1] - r[2, 2]) * 2
            q[i] = ((r[2, 1] - r[1, 2]) / s, 0.25 * s, (r[0, 1] + r[1, 0]) / s, (r[0, 2] + r[2, 0]) / s)
        elif k[i] == 2:
            s = np.sqrt(1.0 + r[1, 1] - r[0, 0] - r[2, 2]) * 2
            q[i] = ((r[0, 2] - r[2, 0]) / s, (r[0, 1] + r[1, 0]) / s, 0.25 * s, (r[1, 2] + r[2, 1]) / s)
        else:
            s = np.sqrt(1.0 + r[2, 2] - r[0, 0] - r[1, 1]) * 2
            q[i] = ((r[1, 0] - r[0, 1]) / s, (r[0, 2] + r[2, 0]) / s, (r[1, 2] + r[2, 1]) / s, 0.25 * s)
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    q[q[:, 0] < 0] *= -1
    return q.reshape(shp + (4,))


def install(mocap):
    mocap.mat_to_quat = mat_to_quat
    install_hinges(mocap)
    install_leg_ik(mocap)
    install_foot_plant(mocap)
    install_eval_labels(mocap)
    install_skin_capsules(mocap)


# ------------------------------------------------------------------ hinge pre-conditioning
MIN_FLEX = {"Leg": 3.0, "ForeArm": 4.0}


def _subtree(T, i):
    out = [i]
    for j in range(len(T.bnames)):
        k = T.parent[j]
        while k >= 0:
            if k == i:
                out.append(j); break
            k = T.parent[k]
    return out


def _rot(ax, ang):
    ax = ax / (np.linalg.norm(ax, axis=-1, keepdims=True) + 1e-12)
    x, y, z = ax[..., 0], ax[..., 1], ax[..., 2]
    c, s = np.cos(ang), np.sin(ang); C = 1 - c
    R = np.empty(ax.shape[:-1] + (3, 3))
    R[..., 0, 0] = c + x * x * C; R[..., 0, 1] = x * y * C - z * s; R[..., 0, 2] = x * z * C + y * s
    R[..., 1, 0] = y * x * C + z * s; R[..., 1, 1] = c + y * y * C; R[..., 1, 2] = y * z * C - x * s
    R[..., 2, 0] = z * x * C - y * s; R[..., 2, 1] = z * y * C + x * s; R[..., 2, 2] = c + z * z * C
    return R


def hinge_flex(T, M, side, lower):
    """signed flexion (deg) of the knee ('Leg') / elbow ('ForeArm'): + = normal bend direction"""
    upper = {"Leg": "UpLeg", "ForeArm": "Arm"}[lower]
    u, l = T.map[side + upper], T.map[side + lower]
    t = M[:, u][:, :, 1]; s = M[:, l][:, :, 1]; a = M[:, l][:, :, 0]
    return np.degrees(np.arctan2((np.cross(t, s) * a).sum(-1), (t * s).sum(-1)))


def fix_hinges(T, M):
    """knees/elbows never straighter than MIN_FLEX (CMU actors lock/hyperextend knees; a hyperextended knee also
    makes the leg IK flip its plane frame to frame). Rotates the lower limb subtree about the hinge axis."""
    M = M.copy()
    for side in ("Left", "Right"):
        for lower, mn in MIN_FLEX.items():
            if T.j(side + lower) is None:
                continue
            l = T.map[side + lower]
            ang = hinge_flex(T, M, side, lower)
            # which rotation sign increases flexion? test a small + rotation about the hinge axis
            a = M[:, l][:, :, 0]
            Rt = _rot(a[:1], np.radians(1.0))
            Mt = M.copy(); Mt[:1, l] = Rt @ M[:1, l]
            sgn = 1.0 if hinge_flex(T, Mt[:1], side, lower)[0] > ang[0] else -1.0
            need = np.clip(mn - ang, 0, None)
            if not need.any():
                continue
            # smooth the correction in time so it never pops
            from scipy.ndimage import gaussian_filter1d, maximum_filter1d
            need = gaussian_filter1d(maximum_filter1d(need, 5), 1.5)
            R = _rot(a, np.radians(need) * sgn)
            for j in _subtree(T, l):
                M[:, j] = R @ M[:, j]
    return M


def match_source_knees(T, M, src, local, root):
    """the retarget (A-pose rest swung onto the CMU T-pose, stance-width keeping) bends this rig's knees ~7-12 deg
    more than the actor's; the hips then sit too high for the feet, foot planting lowers them and the knees bend
    even more (crouched walk / stance). Rotate each shin about its hinge axis so the knee angle equals the actor's."""
    W, P = src.fk(local, root)
    M = M.copy()
    for side in ("Left", "Right"):
        ih, ik, ia = src.idx[side + 'UpLeg'], src.idx[side + 'Leg'], src.idx[side + 'Foot']
        u = P[:, ik] - P[:, ih]; v = P[:, ia] - P[:, ik]
        s_ang = np.degrees(np.arccos(np.clip((u * v).sum(-1) / (np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1)), -1, 1)))
        t_ang = hinge_flex(T, M, side, "Leg")
        l = T.map[side + 'Leg']
        a = M[:, l][:, :, 0]
        Rt = _rot(a[:1], np.radians(1.0))
        Mt = M.copy(); Mt[:1, l] = Rt @ M[:1, l]
        sgn = 1.0 if hinge_flex(T, Mt[:1], side, "Leg")[0] > t_ang[0] else -1.0
        corr = np.clip(s_ang, MIN_FLEX["Leg"], None) - t_ang          # negative = straighten
        R = _rot(a, np.radians(corr) * sgn)
        for j in _subtree(T, l):
            M[:, j] = R @ M[:, j]
    return M


def install_hinges(mocap):
    orig = mocap.retarget

    def retarget(T, src, local, root):
        M, hips, scale = orig(T, src, local, root)
        M = match_source_knees(T, M, src, local, root)
        return fix_hinges(T, M), hips, scale
    mocap.retarget = retarget
    mocap._fm_hinge_fix = True


# ------------------------------------------------------------------ leg IK: stable knee plane + never fully straight
def install_leg_ik(mocap):
    """mocap.leg_ik takes the knee's bend plane from (knee - hip/ankle midpoint); on a nearly straight leg that vector
    is tiny and noisy, so the knee plane flips frame to frame (knee pops backwards, foot shakes). Here the pole comes
    from the knee's hinge axis (Leg bone local X), which is always well defined, and the IK never fully straightens
    the knee (>= MIN_FLEX['Leg'] deg)."""
    swing, _carry_twins, target_fk = mocap.swing, mocap._carry_twins, mocap.target_fk

    def two_bone_ik(Phip, Pknee, Pank, target, pole_hint, min_flex=MIN_FLEX["Leg"]):
        a = np.linalg.norm(Pknee - Phip, axis=-1); b = np.linalg.norm(Pank - Pknee, axis=-1)
        dmax = np.sqrt(a * a + b * b + 2 * a * b * np.cos(np.radians(min_flex)))
        d_vec = target - Phip
        d = np.linalg.norm(d_vec, axis=-1)
        d = np.clip(d, np.abs(a - b) + 1e-4, dmax)
        u = d_vec / (np.linalg.norm(d_vec, axis=-1, keepdims=True) + 1e-9)
        x = (a * a - b * b + d * d) / (2 * d)
        hgt = np.sqrt(np.maximum(0, a * a - x * x))
        pole = pole_hint - Phip
        pole = pole - (pole * u).sum(-1, keepdims=True) * u
        pole /= np.linalg.norm(pole, axis=-1, keepdims=True) + 1e-9
        knee = Phip + u * x[..., None] + pole * hgt[..., None]
        ank = Phip + u * d[..., None]
        return knee, ank

    def leg_ik(T, M, hips, side, target, P=None):
        if P is None:
            P = target_fk(T, M, hips)
        iu, il, ia = T.map[side + 'UpLeg'], T.map[side + 'Leg'], T.map[side + 'Foot']
        hp, kn, an = P[:, iu], P[:, il], P[:, ia]
        # knee-forward direction from the hinge axis, sign fixed from the rest pose (knee cap points to -Y)
        ar, tr = T.R[il][:, 0], T.R[iu][:, 1]
        sg = 1.0 if np.dot(np.cross(ar, tr), [0, -1.0, 0]) > 0 else -1.0
        ax = M[:, il][:, :, 0]
        th = (kn - hp) / (np.linalg.norm(kn - hp, axis=-1, keepdims=True) + 1e-9)
        fwd = sg * np.cross(ax, th)
        # no knock-knees: the knee may not point towards the body's midline
        out = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
        out /= np.linalg.norm(out, axis=-1, keepdims=True) + 1e-9
        if side == 'Right':
            out = -out
        c = (fwd * out).sum(-1, keepdims=True)
        fwd = fwd - np.minimum(c, 0) * out
        pole = kn + fwd * 0.5
        new_knee, new_ank = two_bone_ik(hp, kn, an, target, pole)
        M0 = M; M = M.copy()
        R1 = swing(kn - hp, new_knee - hp)
        kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp)
        an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
        R2 = swing(an1 - kn1, new_ank - kn1)
        M[:, iu] = R1 @ M[:, iu]
        M[:, il] = R2 @ R1 @ M[:, il]
        return _carry_twins(T, M0, M, (iu, il))

    mocap.leg_ik = leg_ik


# ------------------------------------------------------------------ foot planting: smooth IK targets
def install_foot_plant(mocap):
    """the planted-foot target is the ankle path + an offset eased in over 4 frames; when the foot is still moving at
    contact start this gives a 2-frame velocity reversal (a visible pop / shake). Smoothing the target path
    (Gaussian sigma 1.5 frames) keeps every lock exactly (a constant stays constant) and removes the pop.
    Implemented by re-compiling mocap.foot_plant with one extra line (mocap.py itself is not edited)."""
    import inspect, textwrap
    src = textwrap.dedent(inspect.getsource(mocap.foot_plant))
    old = "        targets[s] = ank + off\n"
    assert old in src, "foot_plant changed - update mocap_patch"
    src = src.replace(old, old + "        targets[s] = smooth(targets[s], 1.5)\n")
    ns = mocap.__dict__
    exec(compile(src, mocap.__file__, "exec"), ns)


# ------------------------------------------------------------------ evaluated-vertex labels + fully seated clips
def install_eval_labels(mocap):
    """mocap.vertex_parts labels o.data.vertices, but _eval_points reads the EVALUATED mesh. MPFB bodies carry
    Mask modifiers (skin hidden under clothes), so the counts differ and fit_chair / fit_ladder / check crash.
    Label the evaluated mesh instead (vertex groups survive the mask modifier)."""
    def vertex_parts(objs, step=1):
        import bpy
        dg = bpy.context.evaluated_depsgraph_get()
        out = []
        for o in objs:
            arm = next((m.object for m in o.modifiers if m.type == 'ARMATURE' and m.object), None)
            bones = set(arm.data.bones.keys()) if arm else None
            # only bone groups (MPFB meshes also carry helper groups 'body', 'Left', 'Right', 'Delete.*' ...)
            g = {x.index: mocap.canonical(x.name) for x in o.vertex_groups if bones is None or x.name in bones}
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            lab = []
            for v in me.vertices:
                gs = [q for q in v.groups if q.group in g]
                lab.append(g[max(gs, key=lambda q: q.weight).group] if gs else '?')
            e.to_mesh_clear()
            out.append(np.array(lab, dtype=object)[::step])
        return np.concatenate(out) if out else np.zeros(0, dtype=object)
    mocap.vertex_parts = vertex_parts
    orig_pg = mocap._part_group

    def _part_group(name):
        n = name.split(".")[0]
        if n.startswith("pelvis"):
            return 'hips'
        if n in ("spine04", "spine02") or n.startswith("breast"):
            return 'torso'
        if n in ("neck02", "neck03"):
            return 'neck'
        if n.startswith("metacarpal"):
            return 'hand'
        if n.startswith("toe"):
            return 'foot'
        g = orig_pg(name)
        if g == name and name not in ('?',):      # MakeHuman face bones (jaw, eyes, lids, lips, tongue ...)
            return 'head'
        return g
    mocap._part_group = _part_group

    orig = mocap._seated_frames

    def _seated_frames(T, P, H):
        sf = orig(T, P, H)
        if len(sf):
            return sf
        hz = P[:, T.map['Hips'], 2]
        rest = T.head('Hips')[2]
        if np.median(hz) < rest - 0.22 * H / 1.75:          # seated the whole clip
            return np.nonzero(hz < rest - 0.18 * H / 1.75)[0]
        if getattr(mocap, "_force_seated", False):         # perched on a high stool the whole clip (CMU 79 typing/TV/driving)
            return np.arange(len(hz))
        return sf
    mocap._seated_frames = _seated_frames


# ------------------------------------------------------------------ legs brushing through each other
LEG_PAIRS = [('l_shin', 'r_shin'), ('l_thigh', 'r_thigh'), ('l_foot', 'r_foot'), ('l_shin', 'r_foot'), ('r_shin', 'l_foot')]


def fix_legs(mocap, T, M, hips, rad, contacts=None, tol=0.02, max_deg=16.0):
    """swing the MOVING leg a little outward (about the hip, around the pelvis' forward axis) on frames where the
    shin/thigh/foot capsules of the two legs overlap by more than tol. The planted leg is never moved (no slide)."""
    M = M.copy()
    F = len(M)
    P = mocap.target_fk(T, M, hips)

    def pen_of(P):
        pen = np.zeros(F)
        for s1, s2 in LEG_PAIRS:
            if s1 in rad and s2 in rad:
                d = mocap._seg_dist(*mocap.seg_ends(T, s1, P), *mocap.seg_ends(T, s2, P))
                pen = np.maximum(pen, rad[s1] + rad[s2] - d - tol)
        return pen
    if not (pen_of(P) > 0).any():
        return M, 0
    # which leg moves: not in contact, else the faster ankle
    spd = {s: np.r_[0, np.linalg.norm(np.diff(P[:, T.map[s + 'Foot']], axis=0), axis=1)] for s in ("Left", "Right")}
    mover = np.where(spd["Left"] >= spd["Right"], 0, 1)
    if contacts is not None and "Left" in contacts and "Right" in contacts:
        cl, cr = np.asarray(contacts["Left"]), np.asarray(contacts["Right"])
        mover = np.where(cl & ~cr, 1, np.where(cr & ~cl, 0, mover))
        mover = np.where(cl & cr, -1, mover)          # both feet planted: never move a planted foot
    side_sign = {"Left": 1.0, "Right": -1.0}
    fwd = np.cross(P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']], [0, 0, 1.0])
    fwd /= np.linalg.norm(fwd, axis=-1, keepdims=True) + 1e-9
    ang = np.zeros((2, F))
    for step in range(int(max_deg / 1.0)):
        Mt = M.copy()
        for k, s in enumerate(("Left", "Right")):
            if ang[k].any():
                R = _rot(fwd * side_sign[s], np.radians(ang[k]))
                for j in _subtree(T, T.map[s + 'UpLeg']):
                    Mt[:, j] = R @ M[:, j]
        bad = pen_of(mocap.target_fk(T, Mt, hips)) > 0
        if not bad.any():
            break
        ang[0] += np.where(bad & (mover == 0), 1.0, 0.0)
        ang[1] += np.where(bad & (mover == 1), 1.0, 0.0)
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    nfix = int((ang.max(0) > 0).sum())
    for k, s in enumerate(("Left", "Right")):
        a = gaussian_filter1d(maximum_filter1d(ang[k], 5), 1.5)
        if contacts is not None and s in contacts:
            c = np.asarray(contacts[s], float)
            a = a * np.clip(1.0 - gaussian_filter1d(c, 0.7) * 1.5, 0.0, 1.0)     # never move a planted foot
        if a.any():
            R = _rot(fwd * side_sign[s], np.radians(a))
            for j in _subtree(T, T.map[s + 'UpLeg']):
                M[:, j] = R @ M[:, j]
    return M, nfix


def dezigzag(mocap, T, M, hips, thr_mm=2.0, thr_deg=2.0, keep=(), contacts=None, legs_too=False):
    """local smoothing of every bone around frames where any bone's acceleration flips back and forth (shake);
    bones in `keep` (e.g. planted legs) are left alone."""
    from scipy.ndimage import gaussian_filter1d
    F = len(M)
    P = mocap.target_fk(T, M, hips)
    flag = np.zeros(F, bool)
    for i in range(len(T.bnames)):
        d2 = np.diff(P[:, i] * 1000, 2, axis=0)
        n = np.linalg.norm(d2, axis=1)
        dots = (d2[:-1] * d2[1:]).sum(1)
        z = (dots[:-1] < 0) & (dots[1:] < 0) & (n[:-2] > thr_mm) & (n[1:-1] > thr_mm) & (n[2:] > thr_mm)
        flag[2:-2] |= z
    # rotation shake too: angular velocity (rotation vector per frame) flipping back and forth
    qw = mat_to_quat(M)
    for t in range(1, F):
        fl = (qw[t] * qw[t - 1]).sum(-1) < 0
        qw[t, fl] *= -1
    for i in range(len(T.bnames)):
        q = qw[:, i]
        # relative rotation q[t] * q[t-1]^-1 -> rotation vector (deg)
        w0, v = q[1:, 0] * q[:-1, 0] + (q[1:, 1:] * q[:-1, 1:]).sum(-1), \
            q[:-1, :1] * q[1:, 1:] - q[1:, :1] * q[:-1, 1:] - np.cross(q[1:, 1:], q[:-1, 1:])
        ang = 2 * np.degrees(np.arctan2(np.linalg.norm(v, axis=1), np.abs(w0)))
        rv = v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-12) * ang[:, None] * np.sign(w0 + 1e-12)[:, None]
        d2 = np.diff(rv, axis=0)
        n = np.linalg.norm(d2, axis=1)
        dots = (d2[:-1] * d2[1:]).sum(1)
        z = (dots[:-1] < 0) & (dots[1:] < 0) & (n[:-2] > thr_deg) & (n[1:-1] > thr_deg) & (n[2:] > thr_deg)
        flag[2:2 + len(z)] |= z
    if not flag.any():
        return M, 0
    w = gaussian_filter1d(flag.astype(float), 2.0)
    w = np.clip(w / (w.max() + 1e-9) * 1.5, 0, 1)
    q = mat_to_quat(M)
    for t in range(1, F):
        fl = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, fl] *= -1
    qs = gaussian_filter1d(q, 1.5, axis=0, mode='nearest')
    out = q.copy()
    legw = {}
    for s_ in ("Left", "Right"):
        c = np.zeros(F, bool) if not contacts or s_ not in contacts else np.asarray(contacts[s_], bool)
        # a planted foot (and its whole leg, and the hips that carry it) is never smoothed: no slide
        cw = gaussian_filter1d(c.astype(float), 1.0) > 0.01
        if legs_too:
            cw = np.zeros(F, bool)
        for j in _subtree(T, T.map[s_ + 'UpLeg']):
            legw[j] = np.where(cw, 0.0, w)
        pel = T.bi.get('pelvis.' + s_[0])
        if pel is not None:
            legw[pel] = np.where(cw, 0.0, w)
    hip_i = T.map['Hips']
    anyc = np.zeros(F, bool)
    for s_ in ("Left", "Right"):
        if contacts and s_ in contacts:
            anyc |= np.asarray(contacts[s_], bool)
    legw[hip_i] = np.where((gaussian_filter1d(anyc.astype(float), 1.0) > 0.01) & (not legs_too), 0.0, w)
    for i in range(q.shape[1]):
        if i in keep:
            continue
        wi = legw.get(i, w)
        out[:, i] = q[:, i] * (1 - wi[:, None]) + qs[:, i] * wi[:, None]
    out /= np.linalg.norm(out, axis=-1, keepdims=True)
    from mocap import quat_to_mat  # noqa
    return mocap.quat_to_mat(out), int(flag.sum())


# ------------------------------------------------------------------ head level + elbow fold cap
def level_head(mocap, T, M, max_deg=5.0):
    """owner rule (head level, no sideways tilt): measure the head's ear-to-shoulder tilt relative to the chest
    (Spine2) on every frame and rotate neck+head back so it never exceeds max_deg (half on the neck, half on the head)."""
    from scipy.ndimage import gaussian_filter1d
    M = M.copy()
    c, h, n = T.map['Spine2'], T.map['Head'], T.map['Neck']
    for _ in range(2):
        Rc = M[:, c]
        up = M[:, h][:, :, 1]
        uc = np.einsum('fji,fj->fi', Rc, up)
        tilt = np.degrees(np.arctan2(uc[:, 0], uc[:, 1]))
        corr = gaussian_filter1d(np.clip(tilt, -max_deg, max_deg) - tilt, 1.0)
        if np.abs(corr).max() < 0.05:
            break
        ax = Rc[:, :, 2]
        # sign: test which direction reduces the tilt
        R1 = _rot(ax[:1], np.radians(1.0))
        up1 = (R1 @ up[:1, :, None])[:, :, 0]
        t1 = np.degrees(np.arctan2(np.einsum('fji,fj->fi', Rc[:1], up1)[:, 0], np.einsum('fji,fj->fi', Rc[:1], up1)[:, 1]))
        sgn = 1.0 if (t1[0] - tilt[0]) > 0 else -1.0
        Rh = _rot(ax, np.radians(corr * sgn * 0.5))
        for j in _subtree(T, n):
            M[:, j] = Rh @ M[:, j]
        for j in _subtree(T, h):
            M[:, j] = Rh @ M[:, j]
    return M


def cap_elbows(T, M, max_flex=145.0):
    M = M.copy()
    for side in ("Left", "Right"):
        ang = hinge_flex(T, M, side, "ForeArm")
        over = np.clip(ang - max_flex, 0, None)
        if not over.any():
            continue
        from scipy.ndimage import gaussian_filter1d, maximum_filter1d
        over = gaussian_filter1d(maximum_filter1d(over, 5), 1.5) + over * 0.0
        l = T.map[side + 'ForeArm']
        a = M[:, l][:, :, 0]
        Rt = _rot(a[:1], np.radians(1.0)); Mt = M.copy(); Mt[:1, l] = Rt @ M[:1, l]
        sgn = 1.0 if hinge_flex(T, Mt[:1], side, "ForeArm")[0] > ang[0] else -1.0
        R = _rot(a, -np.radians(over + 0.5 * (over > 0)) * sgn)
        for j in _subtree(T, l):
            M[:, j] = R @ M[:, j]
    return M


def install_skin_capsules(mocap, body_name="FriendMan"):
    """mocap.capsule_radii measures every armature-deformed mesh, so the clothes (jeans, jacket) make the limb
    capsules fatter than the body: two denim legs brushing in a walk / on a ladder rung count as 'legs through
    each other'. The self-intersection test is about BODY parts, so measure the capsules on the skin mesh only."""
    import inspect, textwrap
    src = textwrap.dedent(inspect.getsource(mocap.capsule_radii))
    old = "meshes = [o for o in bpy.data.objects if o.type == 'MESH' and any("
    assert old in src
    src = src.replace(old, "meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.name == _SKIN_BODY and any(")
    mocap.__dict__["_SKIN_BODY"] = body_name
    exec(compile(src, mocap.__file__, "exec"), mocap.__dict__)


def lock_foot_rotation(mocap, T, M, contacts, ease=4, hips=None, floor_z=0.0, flat_below=0.06):
    """foot planting locks the ankle POSITION only; the CMU foot keeps turning a little while planted, so the toes
    swivel 1-2 cm over the floor. Hold the foot's world rotation (mean of the contact interval) while planted, eased
    in/out over `ease` frames; ankle position and the leg above are untouched."""
    if not contacts:
        return M
    M = M.copy()
    F = len(M)
    for side in ("Left", "Right"):
        if side not in contacts:
            continue
        c = np.asarray(contacts[side], bool)
        fj = T.map[side + 'Foot']
        sub = _subtree(T, fj)
        q = mat_to_quat(M[:, fj])
        for t in range(1, F):
            if (q[t] * q[t - 1]).sum() < 0:
                q[t] *= -1
        i = 0
        P = mocap.target_fk(T, M, hips) if hips is not None else None
        rest_ank = T.head(side + 'Foot')[2] - floor_z
        while i < F:
            if not c[i]:
                i += 1; continue
            j = i
            while j < F and c[j]:
                j += 1
            # a contact on the floor (not a ladder rung / stool ring): put the sole flat
            flat = P is not None and (P[i:j, fj, 2].min() - floor_z - rest_ank) < flat_below
            qm = q[i:j].mean(0); qm /= np.linalg.norm(qm)
            if flat:
                # sole flat on the floor: the rest-pose foot orientation turned only about Z (keep the heading)
                Rm = mocap.quat_to_mat(qm[None])[0]
                R0 = T.R[fj]
                y_now = Rm[:, 1].copy(); y_now[2] = 0
                y_rest = R0[:, 1].copy(); y_rest[2] = 0
                if np.linalg.norm(y_now) > 1e-6 and np.linalg.norm(y_rest) > 1e-6:
                    a1 = np.arctan2(y_now[1], y_now[0]); a0 = np.arctan2(y_rest[1], y_rest[0])
                    Rf = _rot(np.array([0, 0, 1.0]), a1 - a0) @ R0
                    qm = mat_to_quat(Rf[None])[0]
            for t in range(max(0, i - ease), min(F, j + ease)):
                if i <= t < j:
                    w = 1.0
                elif t < i:
                    w = 0.5 - 0.5 * np.cos(np.pi * (t - (i - ease - 1)) / (ease + 1))
                else:
                    w = 0.5 - 0.5 * np.cos(np.pi * ((j + ease) - t) / (ease + 1))
                qt = q[t] * (1 - w) + (qm if (qm * q[t]).sum() >= 0 else -qm) * w
                qt /= np.linalg.norm(qt)
                Rt = mocap.quat_to_mat(qt[None])[0]
                D = Rt @ M[t, fj].T
                for k in sub:
                    M[t, k] = D @ M[t, k]
            i = j
    return M
