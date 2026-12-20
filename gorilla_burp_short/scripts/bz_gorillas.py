"""Gorilla burp Short (HOW-TO version) - the 5 gorillas (same model + mouth as gorilla_short: g_gorilla.load/build_mouth).
Story (bz_layout.py): G1-G3 wait hunched by the far fence (-Y) when Jake lands; G4/G5 on the -X side. From ~1.3-2.1 s all
five come SLOWLY on all fours to an arc around JAKE_STOP (G_SLOT), arriving 6.0-8.5 s, and stay there crouched to the end
(G4/G5 sit back on their haunches ~9.2-9.8). G3 (nearest, biggest) burps back: chest rises 10.9-11.0, mouth wide 11.0-11.6.
Nobody walks off (no exit walk, no continuity cheat).
Body motion: CMU motion capture only (mocap/clips):
  bear_walk    (CMU 54_02, bear pantomime on all fours) 13.8-17.67 s, looped back to 15.33 s - the knuckle-walk.
               The human subject walks it in a small circle, so its HEADING and PATH are re-laid along each gorilla's
               path (path warp below): the body pose of every frame is the mocap's own; only the facing direction and
               the ground track are steered (with the clip's own step speed x stride factor k).
  ape_crouch   (CMU 55_28, monkey pantomime: deep hunched crouch, both arms hanging to the ground, 0-8 s) - waiting and
               watching; the first moment of its rise out of the crouch (src ~8.0) is G3's chest lift before the burp
  ape_squat    (CMU 55_24) - G4 and G5 sit back on their haunches
Hands (the model has no fingers): fists planted on the ground while low and slow (two-bone arm IK, no sliding, never under
the floor); in the crouched holds the chest leans down a little so the fists reach the ground. Feet: mocap.foot_plant
(in apply) + fix_floor/settle/foot_down. Neck/Head stay at rest (skull is skinned to Spine2). Jaw keyed by hand.
usage: import bz_gorillas; G = bz_gorillas.build(out)   -> list of dicts (arm, mesh, res, name, plan, track)"""
import bpy, sys, os, math
import numpy as np
sys.path[:0] = ['/home/user/My-videos/mocap', '/home/user/My-videos/gorilla_short/scripts', os.path.dirname(os.path.abspath(__file__))]
import mocap, g_gorilla
import bz_layout as L

FPS = L.FPS; LAST = L.LAST; NF = LAST           # sequence frame i = video frame i+1
T_END = NF / FPS + 0.05
LOOP = (13.8, 17.67, 15.33)  # bear_walk: first piece from >=13.8 to 17.67, then repeat 15.33-17.67
TWO_PI = 2 * math.pi
CROUCH_MAX = 7.85            # ape_crouch: the still crouch lasts to src ~8.0 (then it rises)
HOLD_PIECE = 2.6             # crouch played in pieces of ~2.6 s, cross-fading between still moments (small posture/head-height shifts)
HOLD_REACH = float(os.environ.get('BZ_REACH', 0.40))   # in the crouched holds a fist up to this high reaches down to the ground (arm IK)
DOWN = float(os.environ.get('BZ_DOWN', 0.0))           # chest lean-down allowed in holds (m of hand height); 0 = off
BURP_RISE_SRC = float(os.environ.get('BZ_RISE_SRC', 8.3))   # ape_crouch src where the rise starts (G3's chest lift)


def _wrap(a): return (a + math.pi) % TWO_PI - math.pi
def _yaw_to(d): return math.atan2(d[0], -d[1])          # heading (0 = faces -Y, +90 deg = faces +X), mocap.yaw_of convention


# ---------------------------------------------------------------- the five gorillas
SLOT_DR = {'G4': 0.32, 'G5': 0.2, 'G3': 0.18, 'G1': 0.5}   # G4/G5 sit back (wider bodies), G3 / G1 reach far forward: hips stop 0.1-0.32 m further out than G_SLOT
def _slot(name):
    a, r = L.G_SLOT[name]; a = math.radians(a); r += SLOT_DR.get(name, 0.0)
    return (L.ARC_C[0] + r * math.cos(a), L.ARC_C[1] + r * math.sin(a))


# name, start, scale, idle (clip, src) before the walk, walk start/arrive, walk playback speed, walk phase,
# hold srcs (ape_crouch pieces), squat (time, src) for the ones that sit back
SPEC = [
    dict(name='G1', start=L.G_START[0], scale=1.00, idle=('ape_crouch', 2.0), w0=1.20, w1=8.50, ws=1.45, ph=14.4, hsrc=(0.3, 4.6, 1.8), via=(-2.2, -2.6), lane_xmax=-1.45),
    dict(name='G2', start=L.G_START[1], scale=0.95, idle=('ape_crouch', 4.0), w0=1.65, w1=7.20, ws=1.78, ph=15.0, hsrc=(5.2, 0.8, 4.0, 2.4)),
    dict(name='G3', start=L.G_START[2], scale=1.08, idle=('ape_crouch', 1.0), w0=1.55, w1=7.95, ws=2.00, ph=13.8, hsrc=(0.0, 4.4), silver=True, burp=True),
    dict(name='G4', start=L.G_START[3], scale=0.93, idle=('ape_crouch', 3.0), w0=2.10, w1=6.00, ws=1.45, ph=14.8, hsrc=(0.5, 4.8), squat=(9.35, float(os.environ.get('BZ_SQ4', 0.0)))),
    dict(name='G5', start=L.G_START[4], scale=1.02, idle=('ape_crouch', 5.0), w0=1.90, w1=6.60, ws=1.25, ph=16.2, hsrc=(0.2, 5.0), squat=(9.65, float(os.environ.get('BZ_SQ5', 0.4)))),
]


def _pieces(t0, t1, ph, speed):
    """walk pieces (src_start, t0, t1) covering output t0..t1 with the loop LOOP"""
    out, t, s = [], t0, ph
    while t < t1 - 1e-6:
        avail = (LOOP[1] - s) / speed
        d = min(avail, t1 - t)
        if t1 - (t + d) < 0.35 and t + d < t1:   # don't leave a tiny piece at the end
            d = t1 - t
        out.append((s, t, t + d)); t += d; s = LOOP[2]
    return out


def _holds(t0, t1, srcs, bl0):
    """crouch hold t0..t1 in pieces of <= HOLD_PIECE s; each new piece cross-fades (0.7 s) to another still moment"""
    out, t, k = [], t0, 0
    while t < t1 - 1e-6:
        s = srcs[k % len(srcs)]
        d = min(HOLD_PIECE, CROUCH_MAX - s - 0.7, t1 - t)
        if t1 - (t + d) < 1.0 and s + (t1 - t) + 0.7 <= CROUCH_MAX: d = t1 - t
        out.append(('ape_crouch', s, 1.0, t, t + d, bl0 if k == 0 else 0.7, 'hold')); t += d; k += 1
    return out


def plan(g):
    """list of segments (clip, src_start, speed, t0, t1, blend_in, mode). Transitions are centred on t0."""
    S = [(g['idle'][0], g['idle'][1], 1.0, 0.0, g['w0'], 0.0, 'idle')]
    for k, (s, a, b) in enumerate(_pieces(g['w0'], g['w1'], g['ph'], g['ws'])):
        S.append(('bear_walk', s, g['ws'], a, b, 0.5 if k == 0 else 0.3, 'walk'))
    if g.get('squat'):
        ts, ss = g['squat']
        S += _holds(g['w1'], ts, g['hsrc'], 0.6)
        S.append(('ape_squat', ss, 1.0, ts, T_END, 0.6, 'hold'))
    elif g.get('burp'):
        tr = float(os.environ.get('BZ_RISE_T', 10.42))      # the mocap rise peaks ~0.65 s after tr -> chest up 10.9-11.1
        S += _holds(g['w1'], tr, g['hsrc'], 0.6)
        S.append(('ape_crouch', BURP_RISE_SRC, 1.0, tr, tr + 0.28, 0.3, 'hold'))   # chest/shoulders lift (mocap rise)
        S += _holds(tr + 0.28, T_END, (2.2, 4.0), 0.45)                              # settles back into the crouch
    else:
        S += _holds(g['w1'], T_END, g['hsrc'], 0.6)
    return S


def sequence(S):
    seq = mocap.Sequence(fps=FPS)
    for i, (clip, s0, sp, t0, t1, bl, mode) in enumerate(S):
        bn = S[i + 1][5] if i + 1 < len(S) else 0.0
        d = (t1 - t0) + bl / 2 + bn / 2
        seq.add(clip, start=s0, end=s0 + d * sp, blend=max(bl, 1.0 / FPS), speed=sp)
    return seq


def mode_track(S, n):
    """per output frame: 0 idle, 1 walk, 2 hold (by segment centre times)"""
    code = {'idle': 0, 'walk': 1, 'hold': 2}
    m = np.zeros(n, int); t = np.arange(n) / FPS
    for (clip, s0, sp, t0, t1, bl, mode) in S:
        m[(t >= t0) & (t < t1)] = code[mode]
    m[t >= S[-1][3]] = code[S[-1][6]]
    return m


# ---------------------------------------------------------------- path warp (target space, after retarget)
def warp(g, S, M, hips, T):
    """re-lay heading and ground track: heading H(f) follows the gorilla's path; the clip's own small yaw sway
    (yaw - smoothed yaw) and its own step velocity (in the smoothed body frame) are kept. Returns M, hips
    in WORLD coordinates (call mocap.apply with at=(0,0), heading=0)."""
    n = len(M); h = T.map['Hips']
    # heading from the hips' SIDE axis (well defined even when the body is bent far forward)
    sx = np.einsum('fij,j->fi', M[:, h] @ T.R[h].T, np.array([1.0, 0, 0]))
    yo = np.unwrap(np.arctan2(sx[:, 1], sx[:, 0]))
    ys = mocap.smooth(yo, 0.55 * FPS)
    v = np.zeros((n, 2)); v[:-1] = hips[1:, :2] - hips[:-1, :2]; v[-1] = v[-2]
    c, s = np.cos(-ys), np.sin(-ys)
    vl = np.stack([c * v[:, 0] - s * v[:, 1], s * v[:, 0] + c * v[:, 1]], 1)   # velocity in the smoothed body frame
    sp = np.linalg.norm(vl, axis=1)
    mode = mode_track(S, n)
    slot = np.array(_slot(g['name'])); C = np.array(L.ARC_C); start = np.array(g['start'])
    face_c = _yaw_to(C - slot)
    pos = start.astype(float).copy(); pos[0] = min(pos[0], L.WALL_X - 0.9); H = _yaw_to(slot - start)
    Hs = np.zeros(n); P = np.zeros((n, 2)); K = np.ones(n)
    f_arr = int(round(g['w1'] * FPS))
    rem_walk = np.cumsum(sp[::-1])[::-1]                                                       # clip distance still to come
    walk_left = lambda f: rem_walk[f] - (rem_walk[f_arr] if f_arr < n else 0.0)
    f_w0 = int(round(g['w0'] * FPS))
    g['_need'] = (float(np.linalg.norm(slot - start)), float(walk_left(f_w0)))
    for f in range(n):
        if mode[f] in (0, 1) and f < f_arr:
            via = g.get('via')
            if via is not None and pos[1] < via[1] - 0.3:      # keep to its own lane first (away from G3's)
                dvec = np.array(via) - pos
            else:
                dvec = slot - pos
            dist = np.linalg.norm(slot - pos)
            tgt = _yaw_to(dvec) if dist > 0.25 else face_c
            left = (f_arr - f) / FPS
            if left < 0.9:          # last steps: swing round to face the arc centre (Jake)
                w = 1 - left / 0.9; w = w * w * (3 - 2 * w)
                tgt = tgt + w * _wrap(face_c - tgt)
            rate = math.radians(120) / FPS
            k = 1.0 if mode[f] == 0 else float(np.clip(dist / max(walk_left(f), 1e-3), 0.8, 1.45))
        else:
            tgt = face_c; rate = math.radians(60) / FPS; k = 1.0      # hold: keep the slot (the clip's own small shifts only)
        dH = float(np.clip(_wrap(tgt - H), -rate, rate))
        H = H + dH
        Hs[f] = H; P[f] = pos; K[f] = k
        ca, sa = math.cos(H), math.sin(H)
        pos = pos + k * np.array([ca * vl[f, 0] - sa * vl[f, 1], sa * vl[f, 0] + ca * vl[f, 1]])
        pos[0] = min(pos[0], L.WALL_X - (0.85 if f < f_arr else 0.65))   # the wall (x=+1): hips 0.85 m off it while walking (arms swing wide)
    # arrive exactly on the slot: spread the remaining error over the walk (smoothstep), keep it after arrival
    e = slot - P[min(f_arr, n - 1)]
    w = np.clip((np.arange(n) - f_w0) / max(f_arr - f_w0, 1), 0, 1); w = w * w * (3 - 2 * w)
    P = P + w[:, None] * e[None, :]
    P[:f_arr, 0] = np.minimum(P[:f_arr, 0], L.WALL_X - 0.8)
    if g.get('lane_xmax') is not None:              # keep to its own lane (west of G3's) until it is past y=-2
        lx = g['lane_xmax']; m_ = (np.arange(n) < f_arr) & (P[:, 1] < -2.0)
        Px = P[:, 0].copy(); Px[m_] = np.minimum(Px[m_], lx); P[:, 0] = np.where(np.arange(n) < f_arr - 12, mocap.smooth(Px, 8.0), P[:, 0])
    g['_err'] = float(np.linalg.norm(e))
    Hs = mocap.smooth(Hs, 2.0)
    sw = np.degrees(np.abs(yo - ys)); g['_sway'] = (float(sw.max()), float(sw.argmax()) / FPS)
    lim = math.radians(18)                         # keep the clip's own yaw sway, but soft-limit it (clip-change transients)
    sway = lim * np.tanh((yo - ys) / lim)
    d = Hs + sway - yo
    Rz = np.zeros((n, 3, 3)); Rz[:, 0, 0] = np.cos(d); Rz[:, 0, 1] = -np.sin(d); Rz[:, 1, 0] = np.sin(d); Rz[:, 1, 1] = np.cos(d); Rz[:, 2, 2] = 1
    M = np.einsum('fij,fbjk->fbik', Rz, M)
    hips = hips.copy(); hips[:, :2] = P
    g['_track'] = P; g['_H'] = Hs; g['_K'] = K; g['_mode'] = mode
    print('WARP', g['name'], 'path %.2f m, clip walk %.2f m, k mean %.2f max %.2f, slot error spread %.2f m, final hips (%.2f,%.2f) slot (%.2f,%.2f) sway max %.0f deg @%.2f' % (
        g['_need'][0], g['_need'][1], K[mode == 1].mean() if (mode == 1).any() else 1, K.max(), g['_err'], P[-1, 0], P[-1, 1], slot[0], slot[1], g['_sway'][0], g['_sway'][1]))
    return M, hips


# ---------------------------------------------------------------- hands: fists on the ground, no sliding
def limb_points(T, me, bones, step=1):
    """rest-pose WORLD offsets (from the bone head) of the mesh vertices whose strongest weight is one of `bones`
    -> {bone index: [N,3]}"""
    W = me.matrix_world; names = {me.vertex_groups[i].name: i for i in range(len(me.vertex_groups))}
    want = {names['mixamorig:' + b]: T.map[b] for b in bones if 'mixamorig:' + b in names}
    out = {}
    for v in list(me.data.vertices)[::step]:
        if not v.groups: continue
        gmax = max(v.groups, key=lambda g: g.weight)
        if gmax.group in want and gmax.weight > 0.45:
            ib = want[gmax.group]; out.setdefault(ib, []).append(np.array(W @ v.co) - T.H[ib])
    return {k: np.array(v) for k, v in out.items()}


def lowest(T, M, P, pts):
    """per frame: lowest point [F,3] of the given limb points (rigid per bone)"""
    best = None
    for ib, rel in pts.items():
        Rd = M[:, ib] @ T.R[ib].T
        w = P[:, ib][:, None, :] + np.einsum('fij,vj->fvi', Rd, rel)
        k = w[:, :, 2].argmin(1); lo = w[np.arange(len(w)), k]
        best = lo if best is None else np.where((lo[:, 2] < best[:, 2])[:, None], lo, best)
    return best


def ground(T, M, hips, lp, floor=0.0):
    """whole-body height: the lowest hand/foot point touches the floor on every frame (nothing floats, nothing sinks).
    A gorilla walking on all fours always has a limb on the ground."""
    P = mocap.target_fk(T, M, hips)
    z = np.min([lowest(T, M, P, lp[k])[:, 2] for k in lp], axis=0) - floor
    z = mocap.smooth(z, 1.5)
    hips = hips.copy(); hips[:, 2] -= z
    return hips


def flat_feet(T, M, w=0.85):
    """gorillas walk flat-footed (the human performer is up on the balls of the feet): turn each foot (and toe) most of
    the way back to its rest orientation, keeping only its heading"""
    for s_ in ('Left', 'Right'):
        for b in (s_ + 'Foot', s_ + 'ToeBase'):
            ib = T.map.get(b)
            if ib is None: continue
            D = M[:, ib] @ T.R[ib].T
            yaw = mocap.yaw_of(D)
            Z = np.stack([mocap.rot_axis('Z', float(y)) for y in yaw])
            M[:, ib] = mocap.slerp_mats(D, Z, np.full((len(M), 1), w) if False else w) @ T.R[ib]
    return M


def ortho(M):
    """nearest true rotation (polar decomposition) - averaging rotation matrices (smoothing) shrinks them, and the
    quaternion conversion of a non-rotation can jump"""
    U, _, Vt = np.linalg.svd(M)
    R = U @ Vt
    neg = np.linalg.det(R) < 0
    if neg.any():
        U[neg, :, -1] *= -1; R = U @ Vt
    return R


def despike(M, deg=10.0, passes=2):
    """replace single-frame rotation outliers (a bone that jumps away and back) by the in-between of its neighbours"""
    for _ in range(passes):
        a, b, c = M[:-2], M[1:-1], M[2:]
        mid = mocap.slerp_mats(a, c, 0.5)
        def ang(x, y):
            tr = np.einsum('...ij,...ij->...', x, y)
            return np.degrees(np.arccos(np.clip((tr - 1) / 2, -1, 1)))
        bad = (ang(b, mid) > deg) & (ang(b, mid) > 1.5 * ang(a, c))
        if not bad.any(): break
        M = M.copy(); idx = np.nonzero(bad)
        M[1:-1][idx] = mid[idx]
    return M


def despike_arms(T, M, hips, tol=0.06, passes=3):
    """an elbow that flips for a frame or two (IK near full stretch): where the elbow or the wrist jumps away from
    the line between its neighbours, re-blend that arm's rotations from the neighbouring frames"""
    for side in ('Left', 'Right'):
        chain = [T.map[side + b] for b in ('Arm', 'ForeArm', 'Hand') if side + b in T.map]
        for _ in range(passes):
            P = mocap.target_fk(T, M, hips)
            bad = np.zeros(len(M), bool)
            for ib in (T.map[side + 'ForeArm'], T.map[side + 'Hand']):
                for w in (1, 2):
                    if len(M) <= 2 * w: continue
                    mid = 0.5 * (P[:-2 * w, ib] + P[2 * w:, ib])
                    dev = np.linalg.norm(P[w:-w, ib] - mid, axis=1)
                    span = np.linalg.norm(P[2 * w:, ib] - P[:-2 * w, ib], axis=1)
                    bad[w:-w] |= (dev > tol) & (dev > 0.6 * span)
            if not bad.any(): break
            idx = np.nonzero(bad)[0]
            good = np.nonzero(~bad)[0]
            for f in idx:
                lo = good[good < f]; hi = good[good > f]
                if not len(lo) or not len(hi): continue
                a, b = lo[-1], hi[0]; w = (f - a) / (b - a)
                for ib in chain:
                    M[f, ib] = mocap.slerp_mats(M[a, ib], M[b, ib], w)
    return M


def _rodrigues(a, th):
    """[F,3] unit axes, [F] angles -> [F,3,3]"""
    K = np.zeros((len(a), 3, 3)); K[:, 0, 1] = -a[:, 2]; K[:, 0, 2] = a[:, 1]; K[:, 1, 0] = a[:, 2]; K[:, 1, 2] = -a[:, 0]; K[:, 2, 0] = -a[:, 1]; K[:, 2, 1] = a[:, 0]
    s, c = np.sin(th)[:, None, None], np.cos(th)[:, None, None]
    return np.eye(3)[None] + s * K + (1 - c) * (K @ K)


def posture(T, M, hips, lp, floor=0.0, cap=0.45, hold=None, down=0.22):
    """proportion fix: a gorilla's arms are far longer than the human performer's, so the human's on-all-fours lean
    puts the gorilla on its hands with its feet in the air. Lift the chest (rotate the spine back about the body's
    side axis, at the Spine joint) just enough that the hands and the feet reach the floor together."""
    P = mocap.target_fk(T, M, hips)
    fz = lowest(T, M, P, lp['feet'])[:, 2] - floor
    hz = np.minimum(lowest(T, M, P, lp['Left'])[:, 2], lowest(T, M, P, lp['Right'])[:, 2]) - floor
    hw = np.zeros(len(M)) if hold is None else hold                  # 0..1: crouched hold (fists may come DOWN to the floor)
    need = mocap.smooth(np.clip(fz - hz, -down * hw, cap), 2.0)      # how much higher (or, in holds, lower) the hands must be
    if np.abs(need).max() < 0.01: return M
    isp = T.map['Spine']; sub = [i for i in T.order if i == isp or any(a == isp for a in _anc(T, i))]
    ih = T.map['Hips']
    side = np.einsum('fij,j->fi', M[:, ih] @ T.R[ih].T, np.array([1.0, 0, 0])); side[:, 2] = 0
    side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
    piv = P[:, isp]
    def hands_low(th):
        R = _rodrigues(side, th); M2 = M.copy(); M2[:, sub] = np.einsum('fij,fbjk->fbik', R, M[:, sub])
        P2 = mocap.target_fk(T, M2, hips)
        return np.minimum(lowest(T, M2, P2, lp['Left'])[:, 2], lowest(T, M2, P2, lp['Right'])[:, 2]) - floor, M2
    th = np.zeros(len(M)); h0 = hz
    for it in range(4):                                             # secant steps on the angle
        e = 0.02
        hp_, _ = hands_low(th + e); hc, _ = hands_low(th)
        d = (hp_ - hc) / e
        if it == 0 and np.nanmedian(d) < 0: side = -side; continue
        th = th + np.clip((h0 + need - hc) / np.where(np.abs(d) < 1e-3, 1e-3, d), -0.3, 0.3)
        th = np.clip(th, -math.radians(16) * hw, math.radians(40))
    th = np.array([np.median(th[max(0, i - 3):i + 4]) for i in range(len(th))])     # no single-frame outliers
    th = mocap.smooth(th, 2.0)
    _, M = hands_low(th)
    print('POSTURE chest lift: max %.0f deg, mean %.0f deg, chest down in holds max %.0f deg' % (math.degrees(th.max()), math.degrees(th.mean()), -math.degrees(th.min())))
    return M


def _anc(T, i):
    out = []
    while T.parent[i] >= 0:
        i = T.parent[i]; out.append(i)
    return out


def plant_hands(T, M, hips, lp, floor=0.0, fps=FPS, low=0.07):
    """low: contact height, a number or a per-frame array"""
    """per side: lowest fist/forearm point. Contact = low and slow -> lock xy, put it on the floor.
    Any frame with it under the floor -> lift it to the floor. Two-bone arm IK (mocap.arm_ik)."""
    P = mocap.target_fk(T, M, hips)
    for side in ('Left', 'Right'):
        ih = T.map[side + 'Hand']
        bot = lowest(T, M, P, lp[side])
        z = bot[:, 2] - floor
        vel = np.r_[0, np.linalg.norm(np.diff(bot[:, :2], axis=0), axis=1)] * fps
        c = (z < low) & (vel < 0.9)
        for i in range(1, len(c) - 1):
            if not c[i] and c[i - 1] and c[i + 1]: c[i] = True
        n = len(c); off = np.zeros((n, 3)); wgt = np.zeros(n)
        i = 0
        while i < n:
            if not c[i]: i += 1; continue
            j = i
            while j + 1 < n and c[j + 1]: j += 1
            if j - i >= 2:
                span = np.ptp(bot[i:j + 1, :2], axis=0).max()
                lock = bot[i:j + 1, :2].mean(0) if (j - i < 8 or span < 0.06) else None
                for f in range(i, j + 1):
                    lk = lock if lock is not None else bot[f, :2]
                    off[f, :2] = lk - bot[f, :2]; off[f, 2] = -z[f]; wgt[f] = 1.0
                for e in range(1, 7):                                  # ease the lock in/out over 6 frames
                    for f, fsrc in ((i - e, i), (j + e, j)):
                        we = 0.5 + 0.5 * math.cos(math.pi * e / 7)
                        if 0 <= f < n and wgt[f] < we:
                            off[f] = off[fsrc] * we; wgt[f] = we
            i = j + 1
        off = mocap.smooth(off, 1.5)
        off[:, 2] = np.maximum(off[:, 2], -z)                       # never under the floor
        if np.abs(off).max() > 1e-4:
            M = mocap.arm_ik(T, M, hips, side, P[:, ih] + off, P)
            P = mocap.target_fk(T, M, hips)
    return M


# ---------------------------------------------------------------- material: silverback saddle
def silver_saddle(me):
    """lighter grey saddle on the back (rest-pose Generated coordinates, so it stays put on the skin)"""
    for slot in me.material_slots:
        m = slot.material
        if not m or not m.use_nodes: continue
        m = m.copy(); slot.material = m
        nt = m.node_tree; bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not bsdf: continue
        link = bsdf.inputs['Base Color'].links
        src = link[0].from_socket if link else None
        tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Generated'], sep.inputs[0])
        # back = +Y half (model faces -Y), between the hips and the shoulders
        my = nt.nodes.new('ShaderNodeMapRange'); my.inputs['From Min'].default_value = 0.52; my.inputs['From Max'].default_value = 0.62
        nt.links.new(sep.outputs['Y'], my.inputs['Value'])
        mz1 = nt.nodes.new('ShaderNodeMapRange'); mz1.inputs['From Min'].default_value = 0.33; mz1.inputs['From Max'].default_value = 0.40
        nt.links.new(sep.outputs['Z'], mz1.inputs['Value'])
        mz2 = nt.nodes.new('ShaderNodeMapRange'); mz2.inputs['From Min'].default_value = 0.72; mz2.inputs['From Max'].default_value = 0.64
        nt.links.new(sep.outputs['Z'], mz2.inputs['Value'])
        mx = nt.nodes.new('ShaderNodeMapRange'); mx.inputs['From Min'].default_value = 0.30; mx.inputs['From Max'].default_value = 0.22
        ax = nt.nodes.new('ShaderNodeMath'); ax.operation = 'ABSOLUTE'
        sub = nt.nodes.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = 0.5
        nt.links.new(sep.outputs['X'], sub.inputs[0]); nt.links.new(sub.outputs[0], ax.inputs[0]); nt.links.new(ax.outputs[0], mx.inputs['Value'])
        m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'
        m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'
        m3 = nt.nodes.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; m3.inputs[1].default_value = 0.55
        nt.links.new(my.outputs[0], m1.inputs[0]); nt.links.new(mz1.outputs[0], m1.inputs[1])
        nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(mz2.outputs[0], m2.inputs[1])
        m4 = nt.nodes.new('ShaderNodeMath'); m4.operation = 'MULTIPLY'
        nt.links.new(m2.outputs[0], m4.inputs[0]); nt.links.new(mx.outputs[0], m4.inputs[1])
        nt.links.new(m4.outputs[0], m3.inputs[0])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'SCREEN'
        nt.links.new(m3.outputs[0], mix.inputs['Factor'])
        if src: nt.links.new(src, mix.inputs[6])
        else: mix.inputs[6].default_value = bsdf.inputs['Base Color'].default_value
        mix.inputs[7].default_value = (0.42, 0.42, 0.42, 1)
        nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])


# ---------------------------------------------------------------- build
def settle(arm, res, tol=0.006):
    """like g_gorilla.settle (floating comes down, sinking comes up, measured on the skinned mesh) but the
    correction is smoothed so it can never pop on a single frame"""
    scn = bpy.context.scene; meshes = mocap.body_meshes(arm); a0, a1 = res.frames
    gap = np.zeros(a1 - a0 + 1)
    for f in range(a0, a1 + 1):
        scn.frame_set(f); pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=2)
        gap[f - a0] = pts[:, 2].min() - res.floor_z - tol * 0.5
    g = np.array([np.median(gap[max(0, i - 2):i + 3]) for i in range(len(gap))])
    g = mocap.smooth(g, 1.5)
    res.hips = res.hips - np.stack([0 * g, 0 * g, g], 1)
    mocap.write_action(res.T, res.M, res.hips, a0, res.action.name)
    print('SETTLE', arm.name, 'max drop %.3f max lift %.3f' % (g.max(), -g.min()))


def _animate(g, arm, me):
    S = plan(g); seq = sequence(S)
    orig = mocap.retarget
    def patched(T, src, local, root):
        M, hips, sc = orig(T, src, local, root)
        if len(M) < NF:                            # pad to the last frame
            k = NF - len(M); M = np.concatenate([M, np.repeat(M[-1:], k, 0)]); hips = np.concatenate([hips, np.repeat(hips[-1:], k, 0)])
        M, hips = M[:NF], hips[:NF]
        M, hips = warp(g, S, M, hips, T)
        return M, hips, sc
    mocap.retarget = patched
    try:
        res = mocap.apply(arm, seq, start_frame=1, at=(0.0, 0.0), heading=0.0)
    finally:
        mocap.retarget = orig
    # place() subtracted the first hips xy and added at=(0,0): put the track back in the world
    T = res.T; hip0 = g['_track'][0]
    res.hips = res.hips + [hip0[0], hip0[1], 0.0]
    lp = {'Left': limb_points(T, me, ('LeftHand', 'LeftForeArm'), 2), 'Right': limb_points(T, me, ('RightHand', 'RightForeArm'), 2),
          'feet': limb_points(T, me, ('LeftFoot', 'LeftToeBase', 'RightFoot', 'RightToeBase'), 2)}
    # crouched-hold weight (ape_crouch still parts; not the walk, not the squat, not G3's chest lift): there the chest
    # may lean down a little so the hanging fists reach the ground
    tt = np.arange(NF) / FPS; hw = np.zeros(NF)
    for (clip, s0, sp_, t0, t1, bl, mode) in S:
        if clip == 'ape_crouch' and s0 < 7.5: hw[(tt >= t0) & (tt < t1)] = 1.0
    hw = np.clip(mocap.smooth(hw, 5.0), 0, 1); g['_hw'] = hw
    res.M = ortho(mocap.smooth(res.M, 0.7))        # no jitter
    res.M = flat_feet(T, res.M)
    res.hips = ground(T, res.M, res.hips, lp)
    if os.environ.get('BZ_NO_POSTURE') != '1': res.M = posture(T, res.M, res.hips, lp, hold=hw, down=DOWN)
    res.hips = ground(T, res.M, res.hips, lp)
    res.M = despike(res.M)
    res.M = plant_hands(T, res.M, res.hips, lp, low=0.07 + HOLD_REACH * hw)
    res.M = despike(res.M)
    res.M = despike_arms(T, res.M, res.hips)
    res.M = ortho(res.M)
    if os.environ.get('BZ_DBG'):
        h = T.map['Hips']; sp = T.map['Spine']
        def ang(x, y): return np.degrees(np.arccos(np.clip((np.einsum('...ij,...ij->...', x, y) - 1) / 2, -1, 1)))
        for b in (h, sp, T.map['Spine1'], T.map['Spine2']):
            a_ = ang(res.M[1:, b], res.M[:-1, b]); k = int(np.nanargmax(a_))
            print('MDBG', g['name'], T.bnames[b], 'max step %.1f deg @%.2f' % (a_[k], k / FPS), 'nan', int(np.isnan(res.M[:, b]).any()), 'f18', np.round(a_[15:21], 1))
    act = mocap.write_action(T, res.M, res.hips, 1, 'bz_' + g['name']); res.action = arm.animation_data.action
    mocap.fix_floor(arm, res, tol=0.006, every=2)
    settle(arm, res)
    import mixseq
    mixseq.foot_down(arm, res, 1, NF, FPS)
    settle(arm, res)
    act = arm.animation_data.action; res.action = act
    for fc in list(act.fcurves):
        if any(fc.data_path.startswith('pose.bones["mixamorig:%s"]' % n) for n in ('Neck', 'Head')) and 'rotation' in fc.data_path:
            act.fcurves.remove(fc)
    for n in ('Neck', 'Head'):
        pb = arm.pose.bones.get('mixamorig:' + n)
        if pb: pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
    # report: how high the fists hang in the crouched holds (lowest fist point above the floor)
    P = mocap.target_fk(T, res.M, res.hips)
    g['_fist'] = np.stack([lowest(T, res.M, P, lp[sd])[:, 2] for sd in ('Left', 'Right')], 1)
    return res, S


def build(out=None):
    import time; t0 = time.time()
    G = []
    for g in SPEC:
        if os.environ.get('BZ_ONLY') and g['name'] not in os.environ['BZ_ONLY'].split(','): continue
        arm, me = g_gorilla.load()
        g_gorilla.build_mouth(arm, me)
        arm.name = 'Gorilla_' + g['name']; me.name = 'Gorilla_body_' + g['name']
        arm.scale = arm.scale * (g_gorilla.HEIGHT / 2.587 * g['scale']); bpy.context.view_layer.update()
        if g.get('silver') and os.environ.get('BZ_SADDLE') == '1':      # off: the Generated-coordinate mask lit the legs (see report)
            try: silver_saddle(me)
            except Exception as e: print('SADDLE skipped', e)
        res, S = _animate(g, arm, me)
        # jaw (by hand): small calm huffs while waiting/watching (none after 10.4 s, so only G3 moves its mouth at the
        # burp); G3 burps back: mouth opens wide 11.0-11.6 (30 deg = the widest gorilla_short used), closes, settles
        jk = [(0, 0)]
        for k, tt in enumerate(np.arange(g['w1'] + 0.9 + 0.43 * SPEC.index(g), 10.0, 2.3)):
            jk += [(tt, 0), (tt + 0.2, 5), (tt + 0.55, 0)]
        if g.get('burp'):
            jk = [k for k in jk if k[0] < 10.3]
            J = float(os.environ.get('BZ_JAW', 46))     # 30 = gorilla_short's widest; 34/40 tested clean (no tearing) from the front
            jk += [(10.95, 0), (11.06, 0.45 * J), (11.2, 0.9 * J), (11.42, J), (11.58, 0.85 * J), (11.78, 0.2 * J), (11.95, 1), (12.1, 0)]
        jk += [(T_END, 0)]
        jk.sort()
        g_gorilla.key_jaw(arm, jk)
        print('GORILLA', g['name'], 'built', round(time.time() - t0, 1), 's')
        G.append(dict(name=g['name'], arm=arm, mesh=me, res=res, plan=S, track=g['_track'], hold_w=g['_hw'], fist=g['_fist'], arrive=g['w1'], walk_start=g['w0']))
    if out is not None: out['gorillas'] = G
    print('BZ_GORILLAS build time', round(time.time() - t0, 1), 's')
    return G
