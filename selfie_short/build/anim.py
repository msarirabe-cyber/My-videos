"""layers on top of mocap results: head look-at (small head turns), smoothing (no shaking)."""
import numpy as np, math, sys
sys.path.insert(0, '/home/user/My-videos/mocap')
import mocap
from mocap import rot_axis, target_fk, smooth


# --- fix: rig root bones above the hips (e.g. glTF 'rootJoint') must stay at rest, otherwise
# Blender rotates the hips' location about them (the motion drifts / turns in the render).
_orig_write_action = mocap.write_action


def write_action(T, M, hips, start_frame=1, name='mocap'):
    M = M.copy()
    hi = T.map['Hips']
    for i in range(len(T.bnames)):
        if T.parent[i] < 0 and i != hi:
            M[:, i] = T.R[i]
    return _orig_write_action(T, M, hips, start_frame, name)


mocap.write_action = write_action


def _face_fwd_rest(T):
    a = math.radians(mocap.rest_heading(T))
    return np.array([math.sin(a), -math.cos(a), 0.0])


def _ortho(M):
    U, _, Vt = np.linalg.svd(M)
    R = U @ Vt
    d = np.linalg.det(R)
    U[..., :, -1] *= np.sign(d)[..., None]
    return U @ Vt


def smooth_motion(res, sigma=1.5, hips_sigma=1.0):
    """gaussian-filter all bone rotations (+ hips) over time: removes mocap jitter"""
    M = smooth(res.M, sigma, axis=0)
    res.M = _ortho(M)
    res.hips = smooth(res.hips, hips_sigma, axis=0)
    res.action = write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)
    return res


def _descendants(T, ib):
    desc = {ib}
    for i in T.order:
        if T.parent[i] in desc:
            desc.add(i)
    return desc


def head_look(res, keys, max_deg=50, chain=(('Spine2', 0.15), ('Neck', 0.35), ('Head', 0.5))):
    """keys: list of (frame, target) where target is a world point (x,y,z) or None (= no correction).
    Weights are interpolated (eased) between keys. Rotates the head chain so the face points at
    the target; split over spine2/neck/head. Rewrites the action."""
    T = res.T; M = res.M.copy(); F = len(M)
    f0 = res.frames[0]
    ih = T.j('Head')
    fr = np.array(_face_fwd_rest(T))
    # per-frame target + weight (smoothstep between keys)
    keys = sorted(keys, key=lambda k: k[0])
    tgt = np.zeros((F, 3)); w = np.zeros(F)
    for t in range(F):
        f = t + f0
        prev = max([k for k in keys if k[0] <= f], default=keys[0], key=lambda k: k[0])
        nxt = min([k for k in keys if k[0] > f], default=None, key=lambda k: k[0])
        def wt(k): return 0.0 if k[1] is None else 1.0
        def tp(k): return np.array(k[1], float) if k[1] is not None else None
        if nxt is None or f < keys[0][0]:
            k = prev if f >= keys[0][0] else keys[0]
            w[t] = wt(k); tgt[t] = tp(k) if k[1] is not None else 0
        else:
            u = (f - prev[0]) / (nxt[0] - prev[0]); u = u * u * (3 - 2 * u)
            a, b = tp(prev), tp(nxt)
            w[t] = wt(prev) * (1 - u) + wt(nxt) * u
            if a is None: tgt[t] = b
            elif b is None: tgt[t] = a
            else: tgt[t] = a * (1 - u) + b * u
    for t in range(F):
        if w[t] <= 1e-4:
            continue
        P = target_fk(T, M[t:t + 1], res.hips[t:t + 1])[0]
        hp = P[ih]
        fwd = M[t, ih] @ T.R[ih].T @ fr
        d = tgt[t] - (hp + np.array([0, 0, 0.08]))
        d /= np.linalg.norm(d) + 1e-9
        ax = np.cross(fwd, d); s = np.linalg.norm(ax); c = float(np.dot(fwd, d))
        if s < 1e-6:
            continue
        ang = min(math.atan2(s, c), math.radians(max_deg)) * w[t]
        ax /= s
        for bone, share in chain:
            ib = T.j(bone)
            if ib is None:
                continue
            R = rot_axis(ax, ang * share)
            for i in _descendants(T, ib):
                M[t, i] = R @ M[t, i]
    res.M = M
    res.action = write_action(T, M, res.hips, f0, res.action.name)
    return res


UPPER_ROOT = 'Spine'


def _yaw_mat(m):
    """yaw-only rotation from a bone's world matrix (character facing)"""
    a = np.array([mocap.yaw_of(x) for x in m]) if m.ndim == 3 else mocap.yaw_of(m)
    return rot_axis('Z', a)


def splice_upper(base, up, lean_deg=0.0, offset=0):
    """legs/hips from `base` (e.g. a seated clip), spine-and-up from `up` (any clip) applied
    with the base's facing. Both results must be on the same armature. Rewrites base's action."""
    T = base.T
    F = len(base.M)
    Mu = up.M
    if len(Mu) < F + offset:      # hold the last pose of `up`
        Mu = np.concatenate([Mu, np.repeat(Mu[-1:], F + offset - len(Mu), 0)])
    Mu = Mu[offset:offset + F]
    ih = T.map['Hips']
    # facing from the hip line (robust when the pelvis is tilted back, e.g. seated)
    def _yaw(M, hips):
        P = target_fk(T, M, hips)
        side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
        f = np.cross(side, np.array([0, 0, 1.0]))
        return np.arctan2(f[:, 0], -f[:, 1])
    uh = up.hips
    if len(uh) < F + offset:
        uh = np.concatenate([uh, np.repeat(uh[-1:], F + offset - len(uh), 0)])
    yb = _yaw(base.M, base.hips)
    yu = _yaw(Mu, uh[offset:offset + F])
    R = rot_axis('Z', yb - yu)
    if lean_deg:
        side = np.stack([np.cos(yb), np.sin(yb), np.zeros_like(yb)], 1)
        R = rot_axis(side, np.full(F, math.radians(lean_deg))) @ R
    M = base.M.copy()
    for i in _descendants(T, T.map[UPPER_ROOT]):
        M[:, i] = R @ Mu[:, i]
    base.M = M
    base.action = write_action(T, M, base.hips, base.frames[0], base.action.name)
    return base


def hand_to(res, side, keys, P=None):
    """IK one wrist onto targets. keys: list of (frame, point or None); eased blend between
    the clip's own wrist (None) and the target."""
    T = res.T; F = len(res.M); f0 = res.frames[0]
    P = target_fk(T, res.M, res.hips)
    cur = P[:, T.map[side + 'Hand']]
    keys = sorted(keys, key=lambda k: k[0])
    tgt = cur.copy()
    for t in range(F):
        f = t + f0
        prev = [k for k in keys if k[0] <= f]; nxt = [k for k in keys if k[0] > f]
        a = prev[-1] if prev else keys[0]; b = nxt[0] if nxt else None
        pa = cur[t] if a[1] is None else np.array(a[1], float)
        if b is None or not prev:
            tgt[t] = pa; continue
        pb = cur[t] if b[1] is None else np.array(b[1], float)
        u = (f - a[0]) / (b[0] - a[0]); u = u * u * (3 - 2 * u)
        tgt[t] = pa * (1 - u) + pb * u
    res.M = mocap.arm_ik(T, res.M, res.hips, side, tgt, P)
    res.action = write_action(T, res.M, res.hips, f0, res.action.name)
    return res


def hand_dir(res, side, keys):
    """turn the hand (and fingers) so the fingers point along a world direction. keys: (frame, dir|None)"""
    T = res.T; M = res.M.copy(); F = len(M); f0 = res.frames[0]
    ih = T.map[side + 'Hand']
    im = None
    for n in (side + 'HandMiddle1',):
        im = T.map.get(n)
    if im is None:
        im = [i for i, b in enumerate(T.bnames) if (side + 'HandMiddle1') in b][0]
    keys = sorted(keys, key=lambda k: k[0])
    P = target_fk(T, M, res.hips)
    for t in range(F):
        f = t + f0
        prev = [k for k in keys if k[0] <= f]; nxt = [k for k in keys if k[0] > f]
        if not prev: continue
        a = prev[-1]; b = nxt[0] if nxt else None
        wa = 0.0 if a[1] is None else 1.0
        if b is None:
            u = 0.0; wb = wa; db = a[1]
        else:
            u = (f - a[0]) / (b[0] - a[0]); u = u * u * (3 - 2 * u); wb = 0.0 if b[1] is None else 1.0; db = b[1]
        w = wa * (1 - u) + wb * u
        if w < 1e-4: continue
        d = np.array(a[1] if a[1] is not None else db, float)
        if a[1] is not None and db is not None:
            d = np.array(a[1], float) * (1 - u) + np.array(db, float) * u
        cur = P[t, im] - P[t, ih]
        R = mocap.swing(cur, d)
        # partial: slerp from identity by w
        ax = np.cross(cur / np.linalg.norm(cur), d / np.linalg.norm(d)); s = np.linalg.norm(ax)
        if s < 1e-6: continue
        ang = math.atan2(s, float(np.dot(cur, d) / np.linalg.norm(cur) / np.linalg.norm(d))) * w
        R = rot_axis(ax / s, ang)
        for i in _descendants(T, ih):
            M[t, i] = R @ M[t, i]
    res.M = M
    res.action = mocap.write_action(T, M, res.hips, f0, res.action.name)
    return res


def fix_arms(res):
    """push forearms/hands out of the torso and thighs (mocap.fix_arms) and rewrite the action"""
    rad = res.rad or mocap.capsule_radii(res.T)
    res.rad = rad
    res.M = mocap.fix_arms(res.T, res.M, res.hips, rad)
    res.action = mocap.write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)
    return res


def unlock_knees(res, drop=0.02):
    """standing clips with knees locked slightly backwards: lower the hips a little and
    re-solve both legs to the same ankle positions, so the knees bend forward"""
    T = res.T
    P = target_fk(T, res.M, res.hips)
    hips = res.hips.copy(); hips[:, 2] -= drop
    M = res.M.copy()
    fwd = np.cross(P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']], np.array([0, 0, 1.0]))
    fwd[:, 2] = 0; fwd /= np.linalg.norm(fwd, axis=-1, keepdims=True) + 1e-9
    P2 = target_fk(T, M, hips)
    for s in ('Left', 'Right'):
        tgt = P[:, T.map[s + 'Foot']]
        iu, il, ia = T.map[s + 'UpLeg'], T.map[s + 'Leg'], T.map[s + 'Foot']
        hp, kn, an = P2[:, iu], P2[:, il], P2[:, ia]
        pole = (hp + an) / 2 + fwd * 0.6          # knees always point forward
        nk, na = mocap.two_bone_ik(hp, kn, an, tgt, pole)
        R1 = mocap.swing(kn - hp, nk - hp)
        kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp)
        an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
        R2 = mocap.swing(an1 - kn1, na - kn1)
        Rf = R2 @ R1
        M[:, iu] = R1 @ M[:, iu]; M[:, il] = Rf @ M[:, il]
        # keep the foot (and toes) in their original world orientation
        P2 = target_fk(T, M, hips)
    res.M, res.hips = M, hips
    res.action = mocap.write_action(T, M, hips, res.frames[0], res.action.name)
    return res
