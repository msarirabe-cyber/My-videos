"""arm IK that also turns the twist bones between shoulder-elbow-wrist (MakeHuman upperarm02/lowerarm02).
mocap.arm_ik rotates only the mapped bones, which breaks rigs with twist bones in the chain."""
import numpy as np
import mocap
from mocap import target_fk, swing, two_bone_ik


def _between(T, top, bottom):
    """bones on the parent chain from bottom up to (excluding) top, excluding bottom"""
    out = []
    p = T.parent[bottom]
    while p >= 0 and p != top:
        out.append(p); p = T.parent[p]
    return out if p == top else []


def arm_ik(T, M, hips, side, target, P=None):
    if P is None:
        P = target_fk(T, M, hips)
    ia, ie, ih = T.map[side + 'Arm'], T.map[side + 'ForeArm'], T.map[side + 'Hand']
    sh, el, wr = P[:, ia], P[:, ie], P[:, ih]
    pole = el + (el - (sh + wr) / 2) * 2.0
    new_el, new_wr = two_bone_ik(sh, el, wr, target, pole)
    M = M.copy()
    R1 = swing(el - sh, new_el - sh)
    el1 = sh + np.einsum('fij,fj->fi', R1, el - sh)
    wr1 = el1 + np.einsum('fij,fj->fi', R1, wr - el)
    R2 = swing(wr1 - el1, new_wr - el1)
    for b in [ia] + _between(T, ia, ie):
        M[:, b] = R1 @ M[:, b]
    for b in [ie] + _between(T, ie, ih):
        M[:, b] = R2 @ R1 @ M[:, b]
    return M


def install():
    import rig, act
    mocap.arm_ik = arm_ik
    rig.arm_ik = arm_ik
    act.arm_ik = arm_ik
