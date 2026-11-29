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


def install_hinges(mocap):
    orig = mocap.retarget

    def retarget(T, src, local, root):
        M, hips, scale = orig(T, src, local, root)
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
