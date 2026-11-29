"""hand helpers on top of mocap.py world-rotation arrays (M[F,B,3,3])

    set_hand(T, M, side, frames, fwd, palm)  - aim a hand: fingers along `fwd`,
                                              palm normal along `palm` (world)
    curl(T, M, side, frames, angs)            - curl fingers toward the palm
    reach(T, M, hips, side, target)           - two-bone IK so the wrist reaches target
"""
import os, sys, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'mocap'))
import mocap  # noqa: E402

FINGERS = ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb')


def _children(T, i):
    return [k for k in range(len(T.parent)) if T.parent[k] == i]


def _subtree(T, i):
    out = [i]
    for c in _children(T, i):
        out += _subtree(T, c)
    return out


def rest_palm(T, side):
    """rest-pose (world) finger direction d and palm normal n of a hand.
    n points OUT OF THE PALM (the mocap.py cross product gives the back of the
    hand on these Mixamo rigs - checked on Cool Man A-pose and Teen T-pose)."""
    h = T.j(side + 'Hand'); i1 = T.j(side + 'HandIndex1'); p1 = T.j(side + 'HandPinky1')
    m1 = T.j(side + 'HandMiddle1') or i1
    d = T.H[m1] - T.H[h]; d /= np.linalg.norm(d)
    sgn = 1 if side == 'Left' else -1
    n = -sgn * np.cross(T.H[i1] - T.H[h], T.H[p1] - T.H[h])
    n -= d * (n @ d); n /= np.linalg.norm(n)
    return d, n


def _frame(d, n):
    d = d / np.linalg.norm(d)
    n = n - d * (n @ d); n /= np.linalg.norm(n)
    return np.stack([d, n, np.cross(d, n)], 1)


def set_hand(T, M, side, frames, fwd, palm, palm_sign=1.0):
    """rotate the hand (and its fingers, rigidly) so fingers point along fwd and
    the palm faces `palm`. palm_sign flips if the rig's palm normal is inverted."""
    h = T.j(side + 'Hand')
    d0, n0 = rest_palm(T, side)
    n0 = n0 * palm_sign
    A0 = _frame(d0, n0)
    A1 = _frame(np.asarray(fwd, float), np.asarray(palm, float))
    Rw = A1 @ A0.T                         # world rotation rest-hand -> target hand
    sub = _subtree(T, h)
    for f in frames:
        old = M[f, h].copy()
        new = Rw @ T.R[h]
        delta = new @ old.T
        for k in sub:
            M[f, k] = delta @ M[f, k]
    return M


def curl(T, M, side, frames, angs, thumb=(20, 25, 15), spread=0.0):
    """curl each finger joint by angs=(a1,a2,a3) degrees toward the palm"""
    h = T.j(side + 'Hand')
    for f in frames:
        # palm normal at this frame = rest normal carried by the hand's rotation
        d0, n0 = rest_palm(T, side)
        Rh = M[f, h] @ T.R[h].T
        n = Rh @ n0
        for fg in FINGERS:
            a = thumb if fg == 'Thumb' else angs
            for k in (1, 2, 3):
                b = T.j(f'{side}Hand{fg}{k}'); c = T.j(f'{side}Hand{fg}{k + 1}')
                if b is None:
                    continue
                if c is None:
                    kids = _children(T, b)
                    if not kids:
                        continue
                    c = kids[0]
                # current world bone direction
                pb = M[f, b] @ T.R[b].T
                d = pb @ (T.H[c] - T.H[b]); d /= np.linalg.norm(d) + 1e-9
                ax = np.cross(d, n)          # rotating d about this moves it toward the palm
                if np.linalg.norm(ax) < 1e-6:
                    continue
                Rk = mocap.rot_axis(ax / np.linalg.norm(ax), math.radians(a[k - 1]))
                for s in _subtree(T, b):
                    # rotate about the bone's head
                    M[f, s] = Rk @ M[f, s]
    return M


def reach(T, M, hips, side, target, pole=None):
    """two-bone arm IK; `pole` (world point or offset-from-shoulder callable) sets
    where the elbow points; default keeps the mocap elbow direction"""
    target = np.broadcast_to(np.asarray(target, float), (len(M), 3)).copy()
    if pole is None:
        return mocap.arm_ik(T, M, hips, side, target)
    P = mocap.target_fk(T, M, hips)
    ia, ie, ih = T.map[side + 'Arm'], T.map[side + 'ForeArm'], T.map[side + 'Hand']
    sh, el, wr = P[:, ia], P[:, ie], P[:, ih]
    pl = np.broadcast_to(np.asarray(pole, float), (len(M), 3))
    new_el, new_wr = mocap.two_bone_ik(sh, el, wr, target, pl)
    M = M.copy()
    R1 = mocap.swing(el - sh, new_el - sh)
    el1 = sh + np.einsum('fij,fj->fi', R1, el - sh)
    wr1 = el1 + np.einsum('fij,fj->fi', R1, wr - el)
    R2 = mocap.swing(wr1 - el1, new_wr - el1)
    M[:, ia] = R1 @ M[:, ia]
    M[:, ie] = R2 @ R1 @ M[:, ie]
    return M


def hand_pos(T, M, hips, side):
    P = mocap.target_fk(T, M, hips)
    return P[:, T.j(side + 'Hand')]


def shrug(T, M, hips, side, frames, deg):
    """lift the shoulder (clavicle) so the arm root rises - what a real shoulder
    blade does when the arm goes overhead"""
    s = T.j(side + 'Shoulder'); a = T.j(side + 'Arm')
    if s is None:
        return M
    P = mocap.target_fk(T, M, hips)
    for f in frames:
        d = P[f, a] - P[f, s]
        ax = np.cross(d, [0, 0, 1.0]); ax /= np.linalg.norm(ax) + 1e-9
        Rk = mocap.rot_axis(ax, math.radians(deg))
        for k in _subtree(T, s):
            M[f, k] = Rk @ M[f, k]
    return M
