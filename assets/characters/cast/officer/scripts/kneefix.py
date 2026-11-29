"""Knees never bend backwards (CLAUDE.md 10.2): on frames where a knee is straight or hyper-extended, re-solve the leg
with the ankle kept exactly where it is (no foot sliding) and the knee pole pointing FORWARD (pelvis facing), with the
hips lowered by the few mm needed for a >= 4 deg forward bend. Works on res.M / res.hips (mocap.py world rotations)."""
import math
import numpy as np
import mocap
from scipy.ndimage import gaussian_filter1d, maximum_filter1d


def knee_state(T, P, side, M):
    """signed knee bend (deg, > 0 = normal) about the shin's own hinge axis (bone X), and the thigh's front direction"""
    iu, il = T.map[side + 'UpLeg'], T.map[side + 'Leg']
    hp, kn, an = P[:, iu], P[:, il], P[:, T.map[side + 'Foot']]
    lat = M[:, il][:, :, 0]
    fwd = -M[:, iu][:, :, 2]
    u, v = kn - hp, an - kn
    cross = (np.cross(u, v) * lat).sum(-1)
    ang = np.degrees(np.arcsin(np.clip(cross / (np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1) + 1e-9), -1, 1)))
    return ang, fwd       # ang > 0 = normal forward bend


def fix_knees(T, M, hips, min_bend=4.0):
    P = mocap.target_fk(T, M, hips)
    lower = np.zeros(len(M))
    bad_any = np.zeros(len(M), bool)
    for s in ('Left', 'Right'):
        ang, fwd = knee_state(T, P, s, M)
        bad = (ang < min_bend)
        bad_any |= bad
        a = np.linalg.norm(P[:, T.map[s + 'Leg']] - P[:, T.map[s + 'UpLeg']], axis=-1)
        b = np.linalg.norm(P[:, T.map[s + 'Foot']] - P[:, T.map[s + 'Leg']], axis=-1)
        dmax = np.sqrt(a * a + b * b + 2 * a * b * math.cos(math.radians(min_bend + 2)))
        d = np.linalg.norm(P[:, T.map[s + 'Foot']] - P[:, T.map[s + 'UpLeg']], axis=-1)
        need = np.where(bad, np.maximum(0, d - dmax), 0)
        lower = np.maximum(lower, need)
    if not bad_any.any():
        return M, hips, 0
    lower = gaussian_filter1d(maximum_filter1d(lower, 9), 2.0)
    hips2 = hips.copy(); hips2[:, 2] -= lower
    P2 = mocap.target_fk(T, M, hips2)
    w = gaussian_filter1d(maximum_filter1d(bad_any.astype(float), 7), 2.0).clip(0, 1)
    for s in ('Left', 'Right'):
        iu, il, ia = T.map[s + 'UpLeg'], T.map[s + 'Leg'], T.map[s + 'Foot']
        hp, kn, an = P2[:, iu], P2[:, il], P2[:, ia]
        target = P[:, ia]                                 # ankles stay where they were
        _, fwd = knee_state(T, P2, s, M)
        cur = kn - (hp + an) / 2
        cur /= np.linalg.norm(cur, axis=-1, keepdims=True) + 1e-9
        pv = cur * (1 - w[:, None]) + fwd * w[:, None]
        pole = (hp + an) / 2 + pv * 1.0
        new_knee, new_ank = mocap.two_bone_ik(hp, kn, an, target, pole)
        M0 = M; M = M.copy()
        R1 = mocap.swing(kn - hp, new_knee - hp)
        kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp)
        an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
        R2 = mocap.swing(an1 - kn1, new_ank - kn1)
        M[:, iu] = R1 @ M[:, iu]
        M[:, il] = R2 @ R1 @ M[:, il]
        # the foot keeps its world rotation
        M[:, ia] = M0[:, ia]
        for j in [j for j, n in enumerate(T.bnames) if T.parent[j] == ia]:
            pass
        M = mocap._carry_twins(T, M0, M, (iu, il))
        P2 = mocap.target_fk(T, M, hips2)
    return M, hips2, int(bad_any.sum())
