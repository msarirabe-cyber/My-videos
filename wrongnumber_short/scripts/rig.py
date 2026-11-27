"""hand/arm helpers layered on top of mocap results (mocap.Result):
grips on props, finger curls, finger aiming, head turns. All work on res.M
(world bone rotations [F,B,3,3]) and are written back with commit()."""
import math
import numpy as np
import mocap
from mocap import swing, rot_axis, slerp_mats, target_fk, arm_ik

FINGERS = ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def ramp(F, f0, f1, f2=None, f3=None):
    """weight curve over F frames (0-based): 0 before f0, eases to 1 at f1,
    stays 1, eases back to 0 between f2 and f3"""
    t = np.arange(F, dtype=float)
    w = ease((t - f0) / max(1e-6, f1 - f0)) if f1 > f0 else (t >= f0).astype(float)
    if f2 is not None:
        w = w * (1 - (ease((t - f2) / max(1e-6, f3 - f2)) if f3 > f2 else (t >= f2).astype(float)))
    return w


def descendants(T, i):
    out = []
    for j in T.order:
        p = T.parent[j]
        while p >= 0:
            if p == i:
                out.append(j)
                break
            p = T.parent[p]
    return out


def rotate_subtree(T, M, i, D, frames=None):
    """apply world rotation D[F,3,3] to bone i and everything below it"""
    idx = [i] + descendants(T, i)
    if frames is None:
        for j in idx:
            M[:, j] = D @ M[:, j]
    else:
        for j in idx:
            M[frames, j] = D[frames] @ M[frames, j]
    return M


def hand_rest(T, side):
    """rest-pose hand data in world space: wrist, palm centre, palm normal n0
    (pointing out of the palm), finger direction d0"""
    h = T.j(side + 'Hand')
    m1 = T.j(side + 'HandMiddle1')
    i1 = T.j(side + 'HandIndex1')
    p1 = T.j(side + 'HandPinky1')
    W = T.H[h]
    if m1 is None:   # rig without fingers: use the hand bone direction
        d0 = T.R[h][:, 1]
        d0 = d0 / np.linalg.norm(d0)
        n0 = np.array([0, 0, -1.0])
        n0 = n0 - d0 * (n0 @ d0)
        n0 /= np.linalg.norm(n0)
        L = 0.08
        return W, W + d0 * L * 0.6, n0, d0
    K = T.H[m1]
    d0 = K - W
    d0 /= np.linalg.norm(d0)
    # palm normal from the hand's own anatomy (no guessing from the rest pose):
    # left hand: n = -(fingers x index->pinky), right hand: n = fingers x index->pinky
    n0 = np.cross(T.H[i1] - W, T.H[p1] - W)
    n0 -= d0 * (n0 @ d0)
    n0 /= np.linalg.norm(n0)
    if n0[2] > 0:            # rest poses (T/A) have the palms facing down
        n0 = -n0
    palm = W + (K - W) * 0.55
    return W, palm, n0, d0


def frame_rot(a0, b0, a, b):
    """rotation taking orthonormalised (a0,b0) to (a,b); a,b [F,3]"""
    def basis(a, b):
        a = a / np.linalg.norm(a, axis=-1, keepdims=True)
        b = b - a * (a * b).sum(-1, keepdims=True)
        b = b / np.linalg.norm(b, axis=-1, keepdims=True)
        c = np.cross(a, b)
        return np.stack([a, b, c], -1)
    B0 = basis(a0[None], b0[None])[0]
    B = basis(a, b)
    return B @ B0.T


def grip(res, side, palm_pt, n, d, w, thick=0.012):
    """move the hand so the centre of its palm surface sits on palm_pt[F,3] with
    the palm facing n[F,3] (out of the palm, i.e. towards the object) and the
    fingers pointing along d[F,3]; w[F] blends from the mocap (0) to the grip (1)"""
    T, M, hips = res.T, res.M, res.hips
    F = len(M)
    ih = T.map[side + 'Hand']
    W0, palm0, n0, d0 = hand_rest(T, side)
    Rt = frame_rot(n0, d0, n, d)                       # world delta for the hand
    Mh_t = Rt @ T.R[ih]
    Mh_new = slerp_mats(M[:, ih], Mh_t, w)
    D = Mh_new @ np.swapaxes(M[:, ih], -1, -2)
    M = rotate_subtree(T, M, ih, D)
    # wrist target
    off = np.einsum('fij,j->fi', Rt, palm0 - W0)
    wrist_t = palm_pt - n * thick - off
    P = target_fk(T, M, hips)
    cur = P[:, ih]
    tgt = cur * (1 - w[:, None]) + wrist_t * w[:, None]
    M = arm_ik(T, M, hips, side, tgt, P)
    res.M = M
    P = target_fk(T, M, hips)
    err = np.linalg.norm(P[:, ih] - tgt, axis=1)
    return float(err.max())


def flex_axis(T, b, child, n_world_rest):
    d = T.H[child] - T.H[b]
    d /= np.linalg.norm(d)
    a = np.cross(d, n_world_rest)
    return a / (np.linalg.norm(a) + 1e-9)


def curl(res, side, angles, w, spread=None):
    """set finger curls (deg per joint 1..3) relative to the REST hand, blended by w.
    angles: {'Index': (a1,a2,a3), ...}. Positive = toward the palm."""
    T, M = res.T, res.M
    ih = T.j(side + 'Hand')
    if T.j(side + 'HandIndex1') is None:
        return
    _, _, n0, _ = hand_rest(T, side)
    for f, angs in angles.items():
        for k in (1, 2, 3):
            b = T.j(f'{side}Hand{f}{k}')
            c = T.j(f'{side}Hand{f}{k + 1}')
            if b is None or c is None:
                continue
            p = T.parent[b]
            if f == 'Thumb':
                ax = flex_axis(T, b, c, n0) * 0.7 + n0 * 0.0
                ax /= np.linalg.norm(ax)
            else:
                ax = flex_axis(T, b, c, n0)
            ang = angs[k - 1]
            if spread is not None and k == 1 and f in spread:
                Rs = rot_axis(n0, math.radians(spread[f]))
            else:
                Rs = np.eye(3)
            Rk = rot_axis(ax, math.radians(ang)) @ Rs
            B = T.R[b].T @ Rk @ T.R[b]
            want = M[:, p] @ (T.R[p].T @ T.R[b] @ B)
            new = slerp_mats(M[:, b], want, w)
            D = new @ np.swapaxes(M[:, b], -1, -2)
            M = rotate_subtree(T, M, b, D)
    res.M = M


def aim_finger(res, side, finger, target, w, tip_extra=0.0):
    """swing the finger's first bone so the fingertip points at target[F,3]
    (the chain keeps its current bend)"""
    T, M, hips = res.T, res.M, res.hips
    b = T.j(f'{side}Hand{finger}1')
    e = T.j(f'{side}Hand{finger}4')
    if e is None:
        e = T.j(f'{side}Hand{finger}3')
    if b is None or e is None:
        return
    P = target_fk(T, M, hips)
    v1 = P[:, e] - P[:, b]
    v2 = target - P[:, b]
    R = swing(v1, v2)
    I = np.broadcast_to(np.eye(3), R.shape)
    R = slerp_mats(I, R, w)
    res.M = rotate_subtree(T, M, b, R)


def tip_pos(res, side, finger):
    T = res.T
    P = target_fk(T, res.M, res.hips)
    e = T.j(f'{side}Hand{finger}4') or T.j(f'{side}Hand{finger}3')
    return P[:, e]


def turn_bone(res, canon, axis_world, deg, w):
    """extra world rotation of one bone (and its children), e.g. head turns/tilts.
    axis_world [3] or [F,3]; deg scalar or [F]"""
    T, M = res.T, res.M
    i = T.map[canon]
    F = len(M)
    ax = np.broadcast_to(np.asarray(axis_world, float), (F, 3))
    dg = np.broadcast_to(np.asarray(deg, float), (F,)) * w
    R = np.stack([rot_axis(ax[f], math.radians(dg[f])) for f in range(F)])
    res.M = rotate_subtree(T, M, i, R)


def look_at(res, target, w, max_deg=60, bones=(('Neck', 0.35), ('Head', 0.65))):
    """turn neck+head so the face points at target[F,3]"""
    T = res.T
    for canon, share in bones:
        if T.j(canon) is None:
            continue
        P = target_fk(T, res.M, res.hips)
        ih = T.map['Head']
        # face direction: the head's forward = rest forward (-Y) rotated with the head
        Dh = res.M[:, ih] @ T.R[ih].T
        fwd = np.einsum('fij,j->fi', Dh, np.array([0, -1.0, 0]))
        eye = P[:, ih] + np.einsum('fij,j->fi', Dh, np.array([0, -0.06, 0.09]))
        want = target - eye
        R = swing(fwd, want)
        # limit + share
        I = np.broadcast_to(np.eye(3), R.shape)
        ang = np.degrees(np.arccos(np.clip((np.trace(R, axis1=1, axis2=2) - 1) / 2, -1, 1)))
        k = np.minimum(1, max_deg / np.maximum(ang, 1e-6)) * share * w
        R = slerp_mats(I, R, k)
        i = T.map[canon]
        res.M = rotate_subtree(T, res.M, i, R)


def smooth_M(res, sigma=1.5, bones=None):
    """gaussian-smooth bone rotations over time (no jitter)"""
    from mocap import mat_to_quat, quat_to_mat, smooth
    T = res.T
    idx = range(len(T.bnames)) if bones is None else [T.map[b] for b in bones if T.j(b) is not None]
    for i in idx:
        q = mat_to_quat(res.M[:, i])
        for t in range(1, len(q)):
            if (q[t] * q[t - 1]).sum() < 0:
                q[t] *= -1
        q = smooth(q, sigma)
        q /= np.linalg.norm(q, axis=1, keepdims=True)
        res.M[:, i] = quat_to_mat(q)


def commit(res):
    mocap.write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)


def bone_world(res, canon):
    """world rotation [F,3,3] and head position [F,3] of a canonical bone"""
    T = res.T
    i = T.map[canon] if canon in T.map else T.bi[canon]
    P = target_fk(T, res.M, res.hips)
    return res.M[:, i], P[:, i]
