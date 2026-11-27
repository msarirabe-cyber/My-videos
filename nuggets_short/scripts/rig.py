"""mocap timeline per shot + IK layers (phone grip, flat palms, finger poses)"""
import os as _os; REPO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import bpy, math, numpy as np, sys
sys.path.insert(0, REPO + '/mocap')
import mocap
from mocap import rot_axis, slerp_mats, target_fk, arm_ik
from mathutils import Matrix, Vector

FPS = 30
# shots (seconds), re-timed to the Whisper word times of nuggets_voice.mp3
SHOTS = [(0.00, 1.75), (1.75, 2.80), (2.80, 4.60), (4.60, 6.20), (6.20, 7.35), (7.35, 9.10), (9.10, 10.95),
         (10.95, 12.95), (12.95, 13.90), (13.90, 15.45), (15.45, 16.30), (16.30, 17.35), (17.35, 18.35),
         (18.35, 19.00), (19.00, 20.45), (20.45, 23.40)]
NF = int(round(23.4 * FPS))      # 702 frames, frame 1 = t 0


def F(t):
    return int(round(t * FPS)) + 1


def shot_frames(i):
    a, b = SHOTS[i - 1]; return F(a), F(b)


def timeline(arm, segs, at, heading, anchors=None):
    """segs: list of (shot_no, clip, clip_start, speed[, turn]) covering shots in order;
    each segment spans exactly its shot (1-frame blend at the cut). Returns mocap Result."""
    seq = mocap.Sequence(fps=FPS)
    for k, sg in enumerate(segs):
        shot, clip, cs, sp = sg[:4]; turn = sg[4] if len(sg) > 4 else 0.0
        f0, f1 = shot_frames(shot) if not isinstance(shot, tuple) else (shot_frames(shot[0])[0], shot_frames(shot[1])[1])
        n = f1 - f0 + 1
        clip_len = len(mocap.load_clip(clip).local) - 2
        clip_len_s = clip_len * mocap.load_clip(clip).frame_time
        end = cs + (n - 1) / FPS * sp
        hold = 0.0
        if end > clip_len_s - 0.02:
            hold = (end - (clip_len_s - 0.02)) / sp; end = clip_len_s - 0.02
            # keep frame count exact
        seq.add(clip, start=cs, end=end, speed=sp, blend=1.0 / FPS, turn=turn, hold=hold)
    res = mocap.apply(arm, seq, start_frame=1, at=at, heading=heading)
    # length fix (rounding): pad / trim to NF
    M, H = res.M, res.hips
    if len(M) < NF:
        k = NF - len(M); M = np.concatenate([M, np.repeat(M[-1:], k, 0)]); H = np.concatenate([H, np.repeat(H[-1:], k, 0)])
    res.M, res.hips = M[:NF], H[:NF]
    res.M = limit_neck(res.T, res.M, 14.0)      # calm head: no big rolls from the clip
    if anchors:
        # per-shot constant xy offset so the character stands where the shot needs (changes only at cuts)
        for shot, xy in anchors.items():
            f0, f1 = shot_frames(shot)
            sl = slice(f0 - 1, (f1 - 1) if shot < len(SHOTS) else NF)     # f1 is the next shot's first frame
            d = np.array(xy) - res.hips[min(f0 + 1, NF - 1), :2]
            res.hips[sl, :2] += d
    return res


def write(res):
    res.frames = (1, len(res.M))
    T = res.T
    i = T.parent[T.map['Hips']]
    while i >= 0:                       # bones above the hips (glTF root joints) stay at rest
        res.M[:, i] = T.R[i]; i = T.parent[i]
    res.M = limit_neck(T, res.M, 40.0)          # safety: never past the human limit
    mocap.write_action(res.T, res.M, res.hips, 1, res.action.name)


# --------------------------------------------------------------- body frame helpers
def body_axes(T, M, hips, f):
    P = target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
    right = P[T.map['RightUpLeg']] - P[T.map['LeftUpLeg']]; right[2] = 0; right /= np.linalg.norm(right)
    up = np.array([0, 0, 1.0]); fwd = np.cross(up, right)
    return right, fwd, up, P


def descendants(T, i):
    d = {i}
    for j in T.order:
        if T.parent[j] in d: d.add(j)
    return sorted(d - {i})


def rot_hand(T, M, side, Rnew, w):
    """set the hand's world rotation (blend weight w[F]) and carry the fingers along"""
    ih = T.map[side + 'Hand']
    R = slerp_mats(M[:, ih], Rnew if Rnew.ndim == 3 else np.repeat(Rnew[None], len(M), 0), w)
    D = R @ np.swapaxes(M[:, ih], -1, -2)
    M[:, ih] = R
    for j in descendants(T, ih):
        M[:, j] = D @ M[:, j]
    return M


def hand_basis_rest(T, side):
    h, m1, i1, p1 = (T.H[T.map[side + n]] for n in ('Hand', 'HandMiddle1', 'HandIndex1', 'HandPinky1'))
    f = m1 - h; f /= np.linalg.norm(f)
    s = i1 - p1; s -= f * (s @ f); s /= np.linalg.norm(s)
    n = np.cross(f, s)
    palm = -n if side == 'Right' else n
    return f, s, palm


def hand_rot_from(T, side, f, palm):
    """world rotation of the hand bone that points the fingers along f with the palm facing `palm`"""
    f0, s0, p0 = hand_basis_rest(T, side)
    f = f / np.linalg.norm(f); palm = palm - f * (palm @ f); palm /= np.linalg.norm(palm)
    s = np.cross(palm, f) if side == 'Right' else np.cross(f, palm)
    # rest basis with the same handedness
    s0b = np.cross(p0, f0) if side == 'Right' else np.cross(f0, p0)
    B0 = np.stack([f0, s0b, p0], 1); B = np.stack([f, s, palm], 1)
    return B @ B0.T @ T.R[T.map[side + 'Hand']]


def hand_len(T, side):
    return np.linalg.norm(T.H[T.map[side + 'HandMiddle1']] - T.H[T.map[side + 'Hand']])


def reach(T, M, hips, side, wrist_target, w):
    """IK wrist to target, blended by weight w[F] from the mocap pose"""
    P = target_fk(T, M, hips)
    cur = P[:, T.map[side + 'Hand']]
    tgt = cur * (1 - w[:, None]) + wrist_target * w[:, None]
    return arm_ik(T, M, hips, side, tgt, P)


def set_fingers(T, M, side, curls, w):
    """curls: {finger: (deg1, deg2, deg3)} curl toward the palm, relative to straight; blended by w"""
    h = T.map[side + 'Hand']
    i1, p1 = T.map[side + 'HandIndex1'], T.map[side + 'HandPinky1']
    sg = 1 if side == 'Left' else -1
    n = sg * np.cross(T.H[i1] - T.H[h], T.H[p1] - T.H[h]); n /= np.linalg.norm(n)
    for fname, angs in curls.items():
        for k in (1, 2, 3):
            b = T.j(f'{side}Hand{fname}{k}'); c = T.j(f'{side}Hand{fname}{k + 1}')
            if b is None or c is None: continue
            p = T.parent[b]
            d = T.H[c] - T.H[b]
            ax = np.cross(n, d)
            if fname == 'Thumb': ax = np.cross(n, d) * 0.7 + d * 0.0
            Rk = rot_axis(ax, math.radians(angs[k - 1]))
            Bb = T.R[b].T @ Rk @ T.R[b]
            target = M[:, p] @ T.R[p].T @ T.R[b] @ Bb
            M[:, b] = slerp_mats(M[:, b], target, np.asarray(w, float))
            # children of this finger bone follow automatically next iteration (we recompute from parent)
    return M


def ease(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def ramp(f_on0, f_on1, f_off0=None, f_off1=None, n=NF):
    """weight curve over frames 1..n: eased up between f_on0..f_on1, down between f_off0..f_off1"""
    fr = np.arange(1, n + 1, dtype=float)
    w = ease((fr - f_on0) / max(f_on1 - f_on0, 1))
    if f_off0 is not None:
        w = w * (1 - ease((fr - f_off0) / max(f_off1 - f_off0, 1)))
    return w


def head_layer(T, M, hips, yaw_deg, pitch_deg):
    """small head/neck turns (allowed on top of mocap); yaw/pitch arrays [F] degrees"""
    P = target_fk(T, M, hips)
    for bone, share in (('Neck', 0.35), ('Head', 0.65)):
        ib = T.map[bone]
        side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
        Ry = rot_axis(np.array([0, 0, 1.0]), np.radians(yaw_deg * share))
        Rp = rot_axis(side, np.radians(pitch_deg * share))
        R = Ry @ Rp
        for j in [ib] + descendants(T, ib):
            M[:, j] = R @ M[:, j]
        P = target_fk(T, M, hips)
    return M


def spine_twist(T, M, hips, yaw_deg):
    """twist the upper body (spine chain shares the turn) - used for a look/point over the shoulder"""
    for bone, share in (('Spine', 0.25), ('Spine1', 0.35), ('Spine2', 0.4)):
        ib = T.j(bone)
        if ib is None: continue
        R = rot_axis(np.array([0, 0, 1.0]), np.radians(yaw_deg * share))
        P = target_fk(T, M, hips)
        piv = P[:, ib]
        for j in [ib] + descendants(T, ib):
            M[:, j] = R @ M[:, j]
    return M


# --------------------------------------------------------------- neck limiter (CLAUDE.md 10.2: ear to shoulder 45, chin 45...)
def _qmul(a, b):
    w1, x1, y1, z1 = np.moveaxis(a, -1, 0); w2, x2, y2, z2 = np.moveaxis(b, -1, 0)
    return np.stack([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                     w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2], -1)


def limit_neck(T, M, lim_deg=15.0):
    """clamp the head's bend (swing) relative to the upper spine to lim_deg, keep the turn (twist);
    neck takes 40 % of the result, head the rest. Removes the clip's big head rolls."""
    from mocap import mat_to_quat, quat_to_mat
    iS = T.j('Spine2') if T.j('Spine2') is not None else T.map['Spine1']
    iN, iH = T.map['Neck'], T.map['Head']
    DS = M[:, iS] @ T.R[iS].T; DH = M[:, iH] @ T.R[iH].T
    rel = np.swapaxes(DS, -1, -2) @ DH
    q = mat_to_quat(rel)
    q = q * np.sign(q[:, :1] + 1e-12)
    u = T.R[iH] @ np.array([0, 1.0, 0]); u /= np.linalg.norm(u)
    proj = (q[:, 1:] @ u)[:, None] * u[None]
    tw = np.concatenate([q[:, :1], proj], 1); tw /= np.linalg.norm(tw, axis=1, keepdims=True) + 1e-12
    twi = tw * np.array([1, -1, -1, -1.0])
    sw = _qmul(q, twi)
    sw = sw * np.sign(sw[:, :1] + 1e-12)
    th = 2 * np.arccos(np.clip(sw[:, 0], -1, 1))
    lim = math.radians(lim_deg)
    k = np.where(th > lim, lim / np.maximum(th, 1e-9), 1.0)
    # scaled swing
    ang = th * k
    axis = sw[:, 1:] / (np.linalg.norm(sw[:, 1:], axis=1, keepdims=True) + 1e-12)
    sw2 = np.concatenate([np.cos(ang / 2)[:, None], axis * np.sin(ang / 2)[:, None]], 1)
    q2 = _qmul(sw2, tw)
    rel2 = quat_to_mat(q2)
    # neck 40 %, head the rest
    relN = slerp_mats(np.repeat(np.eye(3)[None], len(M), 0), rel2, np.full(len(M), 0.4))
    newN = DS @ relN @ T.R[iN]; newH = DS @ rel2 @ T.R[iH]
    dH = newH @ np.swapaxes(M[:, iH], -1, -2)
    M[:, iN] = newN
    for j in descendants(T, iH):
        M[:, j] = dH @ M[:, j]
    M[:, iH] = newH
    return M


def spine_bend(T, M, hips, deg):
    """lean the upper body forward (deg[F], + = forward) about the character's left-right axis"""
    for bone, share in (('Spine', 0.3), ('Spine1', 0.35), ('Spine2', 0.35)):
        ib = T.j(bone)
        if ib is None: continue
        P = target_fk(T, M, hips)
        side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
        R = rot_axis(side, np.radians(deg * share))
        for j in [ib] + descendants(T, ib):
            M[:, j] = R @ M[:, j]
    return M
