"""swing_short beats 4-5 - RE-TIMED: 5.10-8.10 s = frames 154-244 (times in the code are on the old clock, +1.0 s).
4  5.10-6.60  the idiot jogs round to the back of the swing, holds the back chains, steps each leg over the back
              wall and out through its leg hole, pushes his hips down into the bucket; the swing swings back and settles.
5  6.60-8.10  NO celebration: he sits wedged, fists on the front chains, small proud look (chin up); at "winning"
              (6.88) a confetti burst pops around him and falls onto him / the grass and settles. Friends watch.
Camera: 5.10 key -> low push -> round his left -> over his shoulder (friends' faces) -> crane over the beam -> 8.10 key.
  python beat_45.py -- [--render START END] [--res 1280] [--samples 12] [--out DIR] [--check]"""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(HERE + '/../..')
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
import chars, props, park, mocap, handpose as hp
import closeups as cu

FPS = 30
# RE-TIME 2026-11-29: this segment moved 1.0 s earlier (was 6.10-9.10, now 5.10-8.10 = frames 154-244).
# All times below are written on the OLD clock; F() maps them to the new frames.
T_SHIFT = 1.0
def F(t): return int(round((t - T_SHIFT) * FPS)) + 1
F0, F1 = F(6.10), F(9.10)          # 184 .. 274
N = F1 - F0 + 1                    # 91
def I(t): return F(t) - F0         # local index

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None, n=1):
    if k in args:
        i = args.index(k); return args[i + 1:i + 1 + n] if n > 1 else args[i + 1]
    return d

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = FPS; scn.frame_start = F0; scn.frame_end = F1
info = park.build(light='evening', ambulance=False)
SW = info['swing']; TOP = SW['top']
CAMS = json.load(open(os.path.join(HERE, 'cams.json')))


def ease(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def fix_ctrl(T, M):
    """bones above/outside the Hips subtree (rig controls) back to rest: mocap.apply's
    turned-rig path rotates them too, which mirrors every hips translation about the rig origin"""
    sub = set(hp._subtree(T, T.j('Hips')))
    for i in T.order:
        if i in sub:
            continue
        p = T.parent[i]
        M[:, i] = T.R[i] if p < 0 else M[:, p] @ T.R[p].T @ T.R[i]
    return M


def write(res, start=F0):
    res.M = fix_ctrl(res.T, res.M)
    mocap.write_action(res.T, res.M, res.hips, start, res.action.name)


def yaw_body(T, M, hips, f, ang, pivot):
    """rotate the whole pose of frame f about the vertical through `pivot`"""
    Rz = mocap.rot_axis(np.array([0, 0, 1.0]), ang)
    for k in hp._subtree(T, T.j('Hips')):
        M[f, k] = Rz @ M[f, k]
    hips[f] = pivot + Rz @ (hips[f] - pivot)


def leg_to(T, M, hips, side, f, target, pole_dir):
    """two-bone IK of one leg on frame f with an explicit knee direction"""
    P = mocap.target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
    iu, il, ia = T.map[side + 'UpLeg'], T.map[side + 'Leg'], T.map[side + 'Foot']
    hp_, kn, an = P[iu], P[il], P[ia]
    nk, na = mocap.two_bone_ik(hp_[None], kn[None], an[None], np.asarray(target, float)[None], (hp_ + pole_dir)[None])
    R1 = mocap.swing((kn - hp_)[None], (nk[0] - hp_)[None])[0]
    kn1 = hp_ + R1 @ (kn - hp_); an1 = kn1 + R1 @ (an - kn)
    R2 = mocap.swing((an1 - kn1)[None], (na[0] - kn1)[None])[0]
    Rf = M[f, ia].copy()
    M[f, iu] = R1 @ M[f, iu]; M[f, il] = R2 @ R1 @ M[f, il]
    # foot keeps its world rotation unless told otherwise
    for k in hp._subtree(T, ia):
        pass
    return M


def slerp_pose(Ma, Mb, w):
    return mocap.slerp_mats(Ma, Mb, np.full(Ma.shape[:-2] + (1,), w)[..., 0][..., None, None] if False else w)


# ======================================================================= the wedged end pose
# (same construction as closeups.wedged(): seated clip frame, bucket rebuilt around his hips)
I_root, I_arm, I_meshes = chars.make_idiot()
I_root.location = (0, 0, 0); bpy.context.view_layer.update()
seqw = mocap.Sequence(fps=30); seqw.add('get_up_from_chair', end=0.8)
rw = mocap.apply(I_arm, seqw, at=(0, 0), heading=0, plant_feet=False)
T = rw.T
rw.M = hp.upright(T, rw.M, rw.hips); write(rw, 1)
Pw = mocap.target_fk(T, rw.M, rw.hips)
fw = int(np.argmin(rw.hips[:, 2]))
scn.frame_set(1 + fw)
hip = Pw[fw, T.j('Hips')]
jeans = [o for o in I_meshes if o.data.materials and o.data.materials[0].name == 'IdiotJeans']
jp = cu.body_pts(jeans)
near = jp[(jp[:, 2] < hip[2] + 0.02) & (jp[:, 1] > hip[1] - 0.10)]
butt_z = near[:, 2].min(); hw = near[:, 0].max() - near[:, 0].min()
d_b = 0.44
w_b = hw + 2 * 0.014 + 0.064
seat_bottom = butt_z - 0.014 - 0.002 - 0.008
dx, dy = TOP.x - hip[0], TOP.y - 0.02 - hip[1]
OFF = np.array([dx, dy, 0.42 - seat_bottom])
holes = []; HOLE_W = []
for sd in ('Left', 'Right'):
    h0 = Pw[fw, T.j(sd + 'UpLeg')] + OFF; k0 = Pw[fw, T.j(sd + 'Leg')] + OFF
    y_wall = TOP.y - d_b * 0.42
    t = (y_wall - h0[1]) / (k0[1] - h0[1]); p = h0 + t * (k0 - h0)
    v = k0 - h0; tilt = math.degrees(math.atan2(-v[1], -v[2]))
    holes.append((p[0] - TOP.x, p[2] - 0.42, tilt)); HOLE_W.append(p)
props.BUCKET['h_back'] = 0.32      # lower back rim: his thighs clear it when he steps over
props.BUCKET['h_front'] = 0.15     # low front rim: the leg holes open into it, his thighs ride over it
seat = props.bucket_seat(color=SW['color'], w=w_b, d=d_b, holes=holes, leg_r=0.13)
if arg('--export-bucket'):
    import json as _j
    _j.dump(dict(w=float(w_b), d=float(d_b), holes=[[float(x) for x in h] for h in holes], leg_r=0.13,
                 color=[float(c) for c in SW['color']], hang_z=0.42, BUCKET={k: float(v) for k, v in props.BUCKET.items()},
                 usage="props.BUCKET.update(BUCKET); seat = props.bucket_seat(color=color, w=w, d=d, holes=holes, leg_r=leg_r); props.hang_seat(sw, seat, hang_z)"),
            open(arg('--export-bucket'), 'w'), indent=1)
    print('BUCKET EXPORTED'); sys.exit(0)
props.hang_seat(SW, seat, 0.42)
bpy.context.view_layer.update()
Mw = rw.M[fw].copy(); Hw = rw.hips[fw] + OFF
# wedged: he sits a little forward (8 deg) - his back clears the bucket's high back rim and the back chains
_Rl = mocap.rot_axis(np.array([1.0, 0, 0]), math.radians(8))
for _k in hp._subtree(T, T.j('Spine')):
    Mw[_k] = _Rl @ Mw[_k]
print('WEDGE hips', np.round(Hw, 3), 'holes', [np.round(h, 3) for h in HOLE_W], 'hipw', round(float(hw), 3))
FRONT = cu._front_chains(SW)       # (+X, -X) = his (left, right) when seated


def chain_point(ch, z):
    p0 = np.array(ch.matrix_world.translation); d = np.array(ch.matrix_world.to_3x3() @ Vector((0, 0, -1)))
    return p0 + d * ((p0[2] - z) / max(-d[2], 1e-6))


# ======================================================================= idiot: jog round to the back of the swing (mocap)
# Real life: the side chains (a V from each hanger to the front/back eyes) block a body from
# entering sideways, and from the front his legs can't reach the holes. So he hurries round
# to the BACK, holds the two back chains, steps each leg over the back wall and out through
# its leg hole, then pushes his hips down into the tub.
START = np.array([-0.6, -2.0])
PATH = [np.array(p) for p in ((-0.6, -2.0), (-0.90, -0.75), (-0.88, 0.25), (-0.45, 0.62), (0.0, 0.50))]   # wide of the -X chains
STOP_T = 7.12
def dense_path(pts, n=400):
    pts = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for k in range(len(pts) - 3):
        p0, p1, p2, p3 = pts[k:k + 4]
        for t in np.linspace(0, 1, n // (len(pts) - 3), endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-2])
    out = np.array(out); seg = np.linalg.norm(np.diff(out, axis=0), axis=1)
    return out, np.concatenate([[0], np.cumsum(seg)])
CP, CS = dense_path(PATH); LP = CS[-1]
def curve(s):
    s = float(np.clip(s, 0, LP)); k = min(int(np.searchsorted(CS, s)) , len(CS) - 1); k = max(k, 1)
    w = (s - CS[k - 1]) / max(CS[k] - CS[k - 1], 1e-9); p = CP[k - 1] * (1 - w) + CP[k] * w
    tng = CP[k] - CP[k - 1]; return p, math.atan2(tng[1], tng[0])
clip_s = 1.3
for it in range(1):
    seq = mocap.Sequence(FPS)
    seq.add('run_jog', start=0.05, end=0.05 + clip_s, speed=1.3)
    seq.add('idle_still', start=0.5, blend=0.35)
    while len(seq.build()[1]) < N + 5:
        seq.add('idle_still', start=0.5, blend=0.5)
    I_root.location = (START[0], START[1], 0); bpy.context.view_layer.update()
    ri = mocap.apply(I_arm, seq, at=tuple(START), heading=180)
    T = ri.T
    ri.M = ri.M[:N].copy(); ri.hips = ri.hips[:N].copy()
    d = ri.hips[:, :2] - START
    u0 = d[I(STOP_T) + 8] / np.linalg.norm(d[I(STOP_T) + 8])
    s_i = d @ u0
    print('JOG it', it, 'clip', round(clip_s, 2), 'dist', round(float(s_i.max()), 2), 'want', round(float(LP), 2))
    if abs(s_i.max() - LP) < 0.05:
        break
    clip_s *= (LP / s_i.max()) ** 0.8
s_i = np.maximum.accumulate(s_i)
e_i = d[:, 0] * u0[1] - d[:, 1] * u0[0]          # sideways sway (right of the travel line)
a0 = math.atan2(u0[1], u0[0])
for f in range(N):
    p, tang = curve(s_i[f] * LP / s_i.max())
    nrm = np.array([math.sin(tang), -math.cos(tang)])
    yaw_body(T, ri.M, ri.hips, f, tang - a0, ri.hips[f].copy())
    ri.hips[f, :2] = p + nrm * e_i[f]
ri.M, ri.hips, _fi = mocap.foot_plant(T, ri.M, ri.hips, FPS)
ri.M = hp.upright(T, ri.M, ri.hips)
M = ri.M; H = ri.hips
P = mocap.target_fk(T, M, H)
def abduct(T, M, H, frames, deg, sides=('Left', 'Right')):
    """lift both upper arms sideways by deg (about the shoulder) - sleeves clear the jacket"""
    for i in frames:
        Pf = mocap.target_fk(T, M[i:i + 1], H[i:i + 1])[0]
        lat = Pf[T.j('LeftUpLeg')] - Pf[T.j('RightUpLeg')]; lat[2] = 0; lat /= np.linalg.norm(lat)
        for sd, sg in (('Left', 1.0), ('Right', -1.0)):
            if sd not in sides:
                continue
            d = Pf[T.j(sd + 'ForeArm')] - Pf[T.j(sd + 'Arm')]; nd = np.linalg.norm(d); d /= nd
            d2 = d + lat * sg * math.tan(math.radians(deg)); d2 /= np.linalg.norm(d2)
            R = mocap.swing(d[None], d2[None])[0]
            for k in hp._subtree(T, T.j(sd + 'Arm')):
                M[i, k] = R @ M[i, k]
    return M
for i_ in range(0, I(7.10) + 10):
    fade = 1.0 - float(ease((i_ - I(7.10) - 2) / 8))
    near_chain = False
    M = abduct(T, M, H, [i_], (22.0 if i_ >= I(7.0) else 15.0) * fade, sides=('Left',))
    M = abduct(T, M, H, [i_], (5.0 if near_chain else (22.0 if i_ >= I(7.0) else 15.0)) * fade, sides=('Right',))
# ======================================================================= idiot: climb in (IK on top of the idle)
def heading_of(f):
    Pf = mocap.target_fk(T, M[f:f + 1], H[f:f + 1])[0]
    l = Pf[T.j('LeftUpLeg')] - Pf[T.j('RightUpLeg')]
    fwd = np.cross(l, [0, 0, 1.0])     # facing
    return math.atan2(fwd[1], fwd[0])


iA, iB, iC, iD, iE = I(7.10), I(7.40), I(7.62), I(7.78), I(7.95)
z_st = H[iA, 2]
BACK_Y = TOP.y + d_b / 2          # outer back wall
HK = [(iA, H[iA].copy()),
      ((iA + iB) // 2, np.array([-0.02, BACK_Y + 0.38, z_st + 0.02])),   # leans back: the rising knee stays behind the back wall
      (iB, np.array([-0.03, BACK_Y + 0.17, z_st + 0.04])),      # right leg over: hips just behind the back wall
      (iC, np.array([0.0, BACK_Y + 0.07, z_st + 0.06])),        # left leg over: crotch above the back wall top
      (iD, np.array([Hw[0], Hw[1] + 0.05, Hw[2] + 0.17])),      # pushes his hips down into the tub
      (iE, Hw.copy())]
YK = [(iA, heading_of(iA)), (iA + 5, math.radians(-90)), (iE, math.radians(-90))]


def keyed(keys, i):
    if i <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if i <= b:
            w = float(ease((i - a) / (b - a)))
            return va * (1 - w) + vb * w
    return keys[-1][1]


for i in range(iA, N):
    hpos = keyed(HK, i); yw = keyed(YK, i)
    yaw_body(T, M, H, i, yw - heading_of(i), H[i].copy())
    H[i] = hpos
    w = float(ease((i - iC) / (iE - iC)))
    if w > 0:
        M[i] = mocap.slerp_mats(M[i], Mw, np.full(len(Mw), w))
    tw = math.sin(math.pi * min(1.0, max(0.0, (i - (iC - 6)) / ((iE + 4) - (iC - 6)))))
    if False and tw > 0:                # (disabled: owner keeps the 0-deg arm) turns his chest 7 deg to the right while he drops in: left shoulder clears the left back chain
        Ry = mocap.rot_axis(np.array([0, 0, 1.0]), math.radians(-7.0 * tw))
        for k_ in hp._subtree(T, T.j('Spine1')):
            M[i, k_] = Ry @ M[i, k_]
P = mocap.target_fk(T, M, H)

FW = {sd: Pw[fw, T.j(sd + 'Foot')] + OFF for sd in ('Left', 'Right')}
holeL, holeR = (HOLE_W[0], HOLE_W[1])
foot_plan = {'Right': (iA + 2, iB + 2, holeR), 'Left': (iB + 1, iC + 3, holeL)}
def catmull(pts, u):
    pts = [pts[0]] + list(pts) + [pts[-1]]
    n = len(pts) - 3; x = min(u * n, n - 1e-6); k = int(x); t = x - k
    p0, p1, p2, p3 = pts[k:k + 4]
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
for sd, (a, b, hole) in foot_plan.items():
    f_start = P[a, T.j(sd + 'Foot')].copy()
    lift = np.array([hole[0], BACK_Y + (0.36 if sd == 'Right' else 0.22), 0.95 if sd == 'Right' else 1.02])           # knee comes up behind the wall
    over = np.array([hole[0] * 0.75, BACK_Y + 0.02, 1.05 if sd == 'Right' else 1.10])     # toes (15 cm ahead of the ankle) pass above the rim           # ankle over the back wall top (sole clears it)
    inn = np.array([hole[0] * 0.75, TOP.y + 0.02, 0.74])     # boots stay in the middle of the tub              # inside the tub, above the hole
    thru = np.array([hole[0] * 0.75, hole[1] - 0.16, hole[2] + 0.05])          # through the middle of the hole                  # out through the hole, toes first
    ground = np.array([hole[0], hole[1] - 0.42, 0.26])    # the leg hangs through the hole (he is held by the rim + chains), shallow through its middle
    pts = [f_start, lift, over, inn, thru, ground]
    for i in range(a, N):
        if i <= b:
            tg = catmull(pts, float(ease((i - a) / (b - a))))
        else:
            w = float(ease((i - b) / max(1, iE - b)))
            tg = ground * (1 - w) + FW[sd] * w
        if i >= iE:
            tg = FW[sd]
        fwd = np.array([0, -1.0, 0])
        if i <= b and sd == 'Left':           # second leg: knee goes out to the side and up, over the side rim
            pole = np.array([0.45, -0.35, 0.8])
        elif i <= b:
            pole = fwd * 0.45 + np.array([0, 0, 1.0])
        else:
            pole = fwd * 0.45 + np.array([0, 0, 0.35])
        M = leg_to(T, M, H, sd, i, tg, pole)
# ======================================================================= hands on the chains
P = mocap.target_fk(T, M, H)
BACKS = sorted([o for o in SW['chains'] if o not in FRONT], key=lambda o: -(o.matrix_world @ Vector((0, 0, -0.5))).x)  # (+X, -X)
GRAB = I(7.22)                 # grabs the back chains once he has turned to face -Y
SWAP = {'Right': (I(7.62), I(7.80)), 'Left': (I(7.47), I(7.63))}     # one hand at a time: back chain -> front chain
for i in range(GRAB, N):
    for k, sd in enumerate(('Left', 'Right')):
        Pf = P[i]
        cur = Pf[T.j(sd + 'Hand')]
        out = np.array([1.0 if sd == 'Left' else -1.0, 0, 0])
        z = 1.02 if i >= iE else 1.10
        g0 = chain_point(BACKS[k], z); g1 = chain_point(FRONT[k], z)
        ws = float(ease((i - SWAP[sd][0]) / (SWAP[sd][1] - SWAP[sd][0])))
        g = g0 * (1 - ws) + g1 * ws + np.array([0, 0, 0.08 * math.sin(math.pi * ws)])
        g = g - out * 0.03 * min(1.0, 4.0 * min(ws, 1.0 - ws)) + np.array([0, 0, 0.09]) * min(1.0, 4.0 * min(ws, 1.0 - ws))   # off the chain (up, a little in), across, back on
        w = float(ease((i - GRAB) / 7))
        g = g - out * 0.13 * (1.0 - w)                       # it arrives from the inside (never sweeps through the chain)
        # real grip on a vertical chain (closeups.wedged recipe): hand on the INSIDE of the chain,
        # palm facing it, fingers forward round it, elbows down and in at his sides
        fwd_h = np.array([0.0, -1.0, 0.0])
        wr = g - out * 0.034 - fwd_h * 0.025       # palm against the chain, wrist 2.5 cm behind it (+12 mm: glove triangles clear the links)
        tg = cur * (1 - w) + wr * w
        sh = Pf[T.j(sd + 'Arm')]
        latb = Pf[T.j('LeftUpLeg')] - Pf[T.j('RightUpLeg')]; latb[2] = 0; latb /= np.linalg.norm(latb)
        outb = latb if sd == 'Left' else -latb        # HIS sideways direction (he is still turning while he grabs)
        fwdb = np.cross(latb, [0, 0, 1.0])
        M[i:i + 1] = hp.reach(T, M[i:i + 1], H[i:i + 1], sd, tg[None], pole=sh + outb * (0.40 + 0.25 * math.sin(math.pi * ws)) + fwdb * 0.05 + np.array([0, 0, -0.55]))
        if i < GRAB + 7:          # approaching: palm turns to the chain early, fingers relaxed (no fingertips into the links)
            M[i:i + 1] = hp.set_hand(T, M[i:i + 1], sd, [0], fwd_h, out)
            M[i:i + 1] = hp.curl(T, M[i:i + 1], sd, [0], (14, 18, 10), thumb=(8, 10, 8))
        elif w > 0.5:
            M[i:i + 1] = hp.set_hand(T, M[i:i + 1], sd, [0], fwd_h, out)
            if 0.15 < ws < 0.85:      # moving to the other chain: relaxed open hand (never a claw)
                M[i:i + 1] = hp.curl(T, M[i:i + 1], sd, [0], (18, 22, 14), thumb=(10, 15, 10))
# ======================================================================= beat 5: arms up, takes the bill
iUp0 = N                             # owner: NO celebration - his fists stay on the chains to the end
Mchain = M.copy()
P = mocap.target_fk(T, M, H)
BILL_AT = None                       # filled in by friend1's handover point
def arms_up(M, H, i, w):
    Pf = mocap.target_fk(T, M[i:i + 1], H[i:i + 1])[0]
    for sd, sx in (('Left', 1), ('Right', -1)):
        sh = Pf[T.j(sd + 'Arm')]
        L = np.linalg.norm(T.H[T.j(sd + 'ForeArm')] - T.H[T.j(sd + 'Arm')]) + np.linalg.norm(T.H[T.j(sd + 'Hand')] - T.H[T.j(sd + 'ForeArm')])
        up = sh + np.array([sx * 0.10, -0.06, 0.0]) + np.array([0, 0, 1.0]) * L * 0.96
        cur = Pf[T.j(sd + 'Hand')]
        tg = cur * (1 - w) + up * w
        M[i:i + 1] = hp.reach(T, M[i:i + 1], H[i:i + 1], sd, tg[None], pole=sh + np.array([sx * 0.05, -0.6, -0.15]))
    return M
# small proud look: chin comes up a little as he settles (eased 0.4 s)
for i in range(I(7.95), N):
    M = hp.tilt_head_back(T, M, H, [i], 9.0 * float(ease((i - I(7.95)) / 12)))
ri.M, ri.hips = M, H


# ======================================================================= friends
def facing_heading(frm, to):
    d = np.asarray(to, float)[:2] - np.asarray(frm, float)[:2]
    return math.degrees(math.atan2(d[0], -d[1]))        # 0 = -Y, 90 = +X


IDI = np.array([0.0, 0.0])
def walker(maker, start, goal, t_walk, t_arrive, name=''):
    """idle until t_walk, a few walking steps that land on `goal` at t_arrive, idle after"""
    root, arm, meshes = maker()
    dist = float(np.linalg.norm(np.asarray(goal) - start)); clip_s = dist / 1.0
    for it in range(3):
        root.location = (start[0], start[1], 0); bpy.context.view_layer.update()
        speed = clip_s / (t_arrive - t_walk)
        seq = mocap.Sequence(FPS)
        seq.add('idle_still', start=0.5, end=0.5 + (t_walk - 6.10) + 0.2)
        seq.add('walk', start=0.3, end=0.3 + clip_s, speed=speed, blend=0.3)
        seq.add('idle_still', start=1.0, blend=0.4)
        while len(seq.build()[1]) < N + 5:
            seq.add('idle_still', start=0.8, blend=0.5)
        r = mocap.apply(arm, seq, at=tuple(start), heading=facing_heading(start, goal))
        r.M = r.M[:N].copy(); r.hips = r.hips[:N].copy()
        d_have = r.hips[-1, :2] - start; d_want = np.asarray(goal) - start
        hv = float(np.linalg.norm(d_have))
        print('WALKER', name, it, 'clip', round(clip_s, 2), 'speed', round(speed, 2), 'have', round(hv, 2), 'want', round(dist, 2))
        if abs(hv - dist) < 0.04:
            break
        clip_s *= dist / hv
    ang = math.atan2(d_want[1], d_want[0]) - math.atan2(d_have[1], d_have[0])
    for f in range(N):
        yaw_body(r.T, r.M, r.hips, f, ang, np.array([start[0], start[1], 0.0]))
    r.M = hp.upright(r.T, r.M, r.hips)
    return root, arm, meshes, r


def idler(maker, at, look, start=0.5):
    root, arm, meshes = maker()
    root.location = (at[0], at[1], 0); bpy.context.view_layer.update()
    seq = mocap.Sequence(FPS); seq.add('idle_still', start=start)
    while len(seq.build()[1]) < N + 5:
        seq.add('idle_still', start=0.8, blend=0.5)
    r = mocap.apply(arm, seq, at=tuple(at), heading=facing_heading(at, look))
    r.M = r.M[:N].copy(); r.hips = r.hips[:N].copy()
    r.M = hp.upright(r.T, r.M, r.hips)
    return root, arm, meshes, r


# at 9.10 the three friends stand side by side (~0.7 m apart) in a row facing the idiot, centred on
# friend1 near (0.9,-1.3) - where beats 6-7 start. friend1 stands a step closer to hand over the bill.
F1R = walker(lambda: chars.make_friend_teen(0), np.array([1.6, -1.6]), np.array([0.90, -1.30]), 7.05, 8.30, name='friend1')
F3R = walker(lambda: chars.make_friend_teen(1), np.array([1.9, -2.3]), np.array([0.28, -1.72]), 7.60, 8.45, name='friend3')
F2R = walker(chars.make_friend_girl, np.array([2.1, -1.0]), np.array([1.52, -0.88]), 7.95, 8.55, name='friend2')


def clap(r, t0, t1, rate=2.6):
    T_ = r.T
    for i in range(I(t0), min(N, I(t1) + 1)):
        Pf = mocap.target_fk(T_, r.M[i:i + 1], r.hips[i:i + 1])[0]
        l = Pf[T_.j('LeftUpLeg')] - Pf[T_.j('RightUpLeg')]; l[2] = 0; l /= np.linalg.norm(l)
        fwd = np.cross(l, [0, 0, 1.0])
        chest = Pf[T_.j('Spine2')] + fwd * 0.30 + np.array([0, 0, -0.02])
        tt = (i - I(t0)) / FPS
        w_in = float(ease(tt / 0.25))
        gap = 0.035 + 0.10 * (0.5 - 0.5 * math.cos(2 * math.pi * rate * tt))   # palms meet at 3.5 cm wrist gap
        for sd, s in (('Left', 1), ('Right', -1)):
            cur = Pf[T_.j(sd + 'Hand')]
            tg = cur * (1 - w_in) + (chest + l * s * gap) * w_in
            sh = Pf[T_.j(sd + 'Arm')]
            r.M[i:i + 1] = hp.reach(T_, r.M[i:i + 1], r.hips[i:i + 1], sd, tg[None], pole=sh + l * s * 0.4 + np.array([0, 0, -0.5]))
            if w_in > 0.5:
                r.M[i:i + 1] = hp.set_hand(T_, r.M[i:i + 1], sd, [0], fwd * 0.7 + np.array([0, 0, 0.7]), -l * s)
                r.M[i:i + 1] = hp.curl(T_, r.M[i:i + 1], sd, [0], (12, 16, 10), thumb=(8, 10, 8))
    return r


clap(F2R[3], 8.60, 9.10)
clap(F3R[3], 8.45, 9.10, rate=2.4)

# friends stand side by side watching him, laughing (2 and 3 clap)
r1 = F1R[3]; T1 = r1.T
def eyes(Tx, Mx, Hx):
    P_ = mocap.target_fk(Tx, Mx, Hx)
    return P_[:, Tx.j('Head')] + np.array([0, 0, 0.07])
idi_eyes = eyes(T, M, H)
for X in (F1R, F2R, F3R):
    rX = X[3]
    rX.M = hp.aim_head(rX.T, rX.M, rX.hips, idi_eyes)
f1_eyes = eyes(T1, r1.M, r1.hips)
wl = np.array([float(ease((i - I(8.20)) / 8)) for i in range(N)])
M = hp.aim_head(T, M, H, f1_eyes, weights=wl)
ri.M, ri.hips = M, H
write(ri)
for X in (F1R, F2R, F3R):
    write(X[3])

# ---------------------------------------------------------------- grips (UPDATES 2026-11-29): fingers curled
# joint by joint until they touch (hp.fit_hold, 1.5 mm), fitted on one frame, the finger pose copied to every
# frame of the same hold (hand orientation is constant during each hold)
def fit_fingers(res, side, objs, push, f_local, frames, clr=0.0012, gclr=None, move_frames=()):
    Tx = res.T
    one = type('R', (), {})(); one.T = Tx; one.M = res.M[f_local:f_local + 1].copy(); one.hips = res.hips[f_local:f_local + 1].copy()
    nm = res.action.name + '_fit'
    wr1 = lambda: mocap.write_action(Tx, fix_ctrl(Tx, one.M), one.hips, F0 + f_local, nm)
    wr1()
    if gclr is None:      # chains: palm onto it, fingers curl round it (fit_hold, 1.2 mm)
        d = hp.fit_hold(Tx, one, side, objs, push, F0 + f_local, wr1, clearance=clr)
    else:                 # bill: pinch with per-joint grip
        d = hp.fit_hold(Tx, one, side, objs, push, F0 + f_local, wr1, clearance=clr, curl_fingers=False)
        hp.grip_joints(Tx, one, side, objs, F0 + f_local, wr1, clearance=gclr)
    h = Tx.j(side + 'Hand')
    kids = [k for k in hp._subtree(Tx, h) if k != h]
    # triangle-level clearance (owner: 0 triangle overlaps): back the hand off the object 2 mm at a time,
    # then open the fingers 4 deg at a time, until no hand triangle touches it
    from mathutils.bvhtree import BVHTree as _BT
    def _tris(objs_):
        dg_ = bpy.context.evaluated_depsgraph_get(); V_ = []; F_ = []
        for o_ in objs_:
            e_ = o_.evaluated_get(dg_); me_ = e_.to_mesh(); mw_ = e_.matrix_world; off_ = len(V_)
            V_ += [mw_ @ v.co for v in me_.vertices]; F_ += [[off_ + i for i in p_.vertices] for p_ in me_.polygons]; e_.to_mesh_clear()
        return _BT.FromPolygons(V_, F_)
    def _n_over():
        scn.frame_set(F0 + f_local)
        return len(_tris(mocap.body_meshes(Tx.arm)).overlap(_tris(objs if isinstance(objs, (list, tuple)) else [objs])))
    pdir = np.asarray(push, float) / np.linalg.norm(push)
    for it_ in range(30):
        n_ = _n_over()
        if n_ == 0:
            Ph_ = mocap.target_fk(Tx, one.M, one.hips)[0][h]; Rk_ = one.M[0, h].copy()   # +4 mm margin for the frames around it
            one.M = hp.reach(Tx, one.M, one.hips, side, (Ph_ + pdir * 0.004)[None]); one.M[0, h] = Rk_; wr1()
            break
        if it_ < 12:
            Ph_ = mocap.target_fk(Tx, one.M, one.hips)[0][h]; Rk_ = one.M[0, h].copy()
            one.M = hp.reach(Tx, one.M, one.hips, side, (Ph_ + pdir * 0.002)[None]); one.M[0, h] = Rk_
        else:
            one.M = hp.curl(Tx, one.M, side, [0], (-4, -4, -4), thumb=(-3, -3, -3))
        wr1()
    print('TRIANGLE overlaps after fit', _n_over())
    # the fit may have moved the hand (pushed it off / onto the object): move it the same way on every held frame
    P_one = mocap.target_fk(Tx, one.M, one.hips)[0]; P_src = mocap.target_fk(Tx, res.M[f_local:f_local + 1], res.hips[f_local:f_local + 1])[0]
    dh = P_one[h] - P_src[h]
    if np.linalg.norm(dh) > 1e-4:
        fl = list(move_frames) + list(frames)
        Pf_all = mocap.target_fk(Tx, res.M, res.hips)
        for i in fl:
            Rh_keep = res.M[i, h].copy()
            Pq = Pf_all[i]; lq = Pq[Tx.j('LeftUpLeg')] - Pq[Tx.j('RightUpLeg')]; lq[2] = 0; lq /= np.linalg.norm(lq)
            oq = lq if side == 'Left' else -lq; fq = np.cross(lq, [0, 0, 1.0])
            win_ = (iC - 3 <= i <= iE + 1)          # dropping into the seat: elbow more forward (clears the back chains)
            poleq = Pq[Tx.j(side + "Arm")] + oq * 0.45 + fq * 0.35 + np.array([0, 0, -0.45])   # elbow out, forward, down
            res.M[i:i + 1] = hp.reach(Tx, res.M[i:i + 1], res.hips[i:i + 1], side, (Pf_all[i, h] + dh)[None], pole=poleq)
            res.M[i, h] = Rh_keep
    print('FIT moved hand mm', round(float(np.linalg.norm(dh)) * 1000, 1))
    # fingers relative to the hand: copy as hand-local rotations
    Rh0 = one.M[0, h]
    fl_ = list(frames); n_c = 3 if len(fl_) > 8 else 0
    for j_, i in enumerate(fl_):
        Rh = res.M[i, h]
        # open hand (palm leading, fingers straight) at the ends of the hold, fist in between
        wq = 1.0 if n_c == 0 else min(1.0, (j_ + 1) / (n_c + 1), (len(fl_) - j_) / (n_c + 1)) if gclr is not None else 1.0
        if wq < 1.0:
            open_ = hp.curl(Tx, res.M[i:i + 1].copy(), side, [0], (4, 4, 4), thumb=(4, 4, 4))
        for k in kids:
            fist_k = Rh @ Rh0.T @ one.M[0, k]
            res.M[i, k] = fist_k if wq >= 1.0 else mocap.slerp_mats(open_[0, k][None], fist_k[None], np.array([[wq]]))[0]
    print('GRIP', res.action.name[:20], side, 'frame', F0 + f_local, 'min clearance mm', round(float(d) * 1000, 2))
    return d


# hands on the chains: fitted on the seated frame, used whenever that hand holds a chain
ich = I(7.92)
for k, sd in enumerate(('Left', 'Right')):
    out = np.array([1.0 if sd == 'Left' else -1.0, 0, 0])
    back_fr = [i for i in range(GRAB + 7, SWAP[sd][0] + 3)]
    front_fr = [i for i in range(SWAP[sd][1] - 3, iUp0)]
    fit_fingers(ri, sd, [BACKS[k]], -out, GRAB + 6, back_fr, clr=0.009, gclr=0.007, move_frames=range(GRAB, GRAB + 7))
    fit_fingers(ri, sd, [FRONT[k]], -out, ich, front_fr, clr=0.009, gclr=0.007)
write(ri)

# ======================================================================= swing: back a little, settles
piv = SW['pivot']
mw = I_root.matrix_world.copy(); I_root.parent = piv; I_root.matrix_world = mw
for t, deg in ((6.10, 0), (7.78, 0), (8.02, 5.0), (8.30, -2.2), (8.55, 0.7), (8.75, 0.0), (9.10, 0.0)):
    piv.rotation_euler = (math.radians(deg), 0, 0); piv.keyframe_insert('rotation_euler', frame=F(t))
# the idiot's motion is in world space: keep his body unswung until he sits (7.60)

# ======================================================================= jug on the mulch, soap gel on him
jug, jms = props.detergent()
jug.location = (-0.95, -2.25, 0.0)
scn.frame_set(F0)
head_b = I_arm.pose.bones[T.bnames[T.j('Head')]]
hm = [o for o in I_meshes if o.data.materials and any(k in o.data.materials[0].name for k in ('Hair', 'Skin'))]
top = Vector(tuple(cu.crown(I_meshes)))
rng = np.random.default_rng(11)
gels = []
for k in range(12):
    a_ = rng.uniform(0, 2 * math.pi); rr = rng.uniform(0.0, 0.06)
    h = cu.head_hit(hm, top + Vector((math.cos(a_) * rr, math.sin(a_) * rr, 0.25)))
    if not h or h[0].z < top.z - 0.12:
        continue
    p, n = h
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=p + n * 0.002)
    o = bpy.context.object; o.name = 'SoapGel'; s = rng.uniform(0.012, 0.022)
    o.scale = (s, s, s * 0.35); o.rotation_euler = Vector((0, 0, 1)).rotation_difference(n).to_euler()
    o.data.materials.append(cu.soap_mat()); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    gels.append(o)
bpy.context.view_layer.update()
for o in gels:
    mwo = o.matrix_world.copy(); o.parent = I_arm; o.parent_type = 'BONE'; o.parent_bone = head_b.name
    bpy.context.view_layer.update(); o.matrix_world = mwo

# ======================================================================= confetti burst at "winning" (6.88 s new clock)
# paper pieces 1 x 2 cm, tumbling with air drag; collide (ray-cast every sub-step) with him, the bucket,
# the chains, the frame and the grass; a piece that lands stays ON that surface (moves with his bone / the
# swing it landed on), so nothing floats and nothing passes through anything.
from mathutils.bvhtree import BVHTree
CONF_T = 7.88                       # old clock (= 6.88 s)
NCONF = int(arg('--confetti', 240))
crng = np.random.default_rng(7)
CCOLS = [(0.85, 0.05, 0.10), (0.05, 0.35, 0.90), (0.98, 0.78, 0.05), (0.10, 0.70, 0.25), (0.80, 0.15, 0.75), (1.0, 0.45, 0.05), (0.05, 0.75, 0.80), (0.95, 0.95, 0.92)]
cmats = []
for k, c in enumerate(CCOLS):
    m = bpy.data.materials.new(f'Confetti{k}'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = 0.55
    b.inputs['Subsurface Weight'].default_value = 0.0
    if 'Transmission Weight' in b.inputs: b.inputs['Transmission Weight'].default_value = 0.0
    cmats.append(m)
cme = bpy.data.meshes.new('ConfettiPiece')
import bmesh
_bm = bmesh.new(); bmesh.ops.create_grid(_bm, x_segments=2, y_segments=1, size=0.5)
for v in _bm.verts:
    v.co.x *= 0.020; v.co.y *= 0.010; v.co.z = 0.0012 * math.sin(v.co.x / 0.01 * math.pi / 2)   # slightly curled paper
_bm.to_mesh(cme); _bm.free()
cme.materials.append(cmats[0])
pieces = []
for k in range(NCONF):
    o = bpy.data.objects.new(f'Confetti{k:03d}', cme); scn.collection.objects.link(o)
    o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = cmats[k % len(cmats)]
    o.rotation_mode = 'QUATERNION'
    pieces.append(o)
PIV = SW['pivot']
COLL_OBJS = list(I_meshes) + [seat] + list(SW['chains']) + list(SW['frame'])
ATTACH_BONES = [b for b in ('Head', 'Neck', 'Spine2', 'Spine1', 'Spine', 'Hips', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg',
                            'LeftArm', 'RightArm', 'LeftForeArm', 'RightForeArm', 'LeftHand', 'RightHand', 'LeftFoot', 'RightFoot') if T.j(b) is not None]
def world_bvh():
    dg = bpy.context.evaluated_depsgraph_get(); V = []; Fc = []; owner = []
    for o in COLL_OBJS:
        e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world; off = len(V)
        V += [mw @ v.co for v in me.vertices]
        for p_ in me.polygons:
            Fc.append([off + i for i in p_.vertices]); owner.append(0 if o in I_meshes else 1)
        e.to_mesh_clear()
    return BVHTree.FromPolygons(V, Fc), owner
def bone_mats():
    return {b: I_arm.matrix_world @ I_arm.pose.bones[T.bnames[T.j(b)]].matrix for b in ATTACH_BONES}
fb = F(CONF_T)
scn.frame_set(fb)
tree0, _ = world_bvh()
centre = Vector((0.0, -0.02, 1.25))
st = []
for k, o in enumerate(pieces):
    for _ in range(50):
        d = Vector(crng.normal(size=3)); d.z = abs(d.z) * 0.8 + 0.25; d.normalize()
        p0 = centre + d * crng.uniform(0.28, 0.42)
        loc, nrm, idx, dist = tree0.find_nearest(p0)
        if loc is None or dist > 0.06:
            break
    v0 = d * crng.uniform(1.2, 2.4) + Vector((0, 0, crng.uniform(0.6, 1.4)))
    q0 = Vector(crng.normal(size=3)).to_track_quat('Z', 'Y')
    w0 = Vector(crng.normal(size=3)) * crng.uniform(8, 22)
    st.append(dict(p=p0, v=v0, q=q0, w=w0, state='fly', ref=None, local=None))
for o in pieces:                     # hidden until the burst
    for f_, h_ in ((F0, True), (fb, False)):
        o.hide_render = h_; o.keyframe_insert('hide_render', frame=f_); o.hide_viewport = h_; o.keyframe_insert('hide_viewport', frame=f_)
G = Vector((0, 0, -9.81)); DRAG = 4.2; SUB = 4; dt = 1.0 / FPS / SUB
n_land = {'body': 0, 'swing': 0, 'ground': 0}
CTRAJ = os.path.join(REPO, 'swing_short/parts/confetti_traj_v1.npz')
if os.path.exists(CTRAJ) and '--resim-confetti' not in args:
    # REPLAY the exact confetti of the committed version (8d69e5b) - beats 6-12 were rendered from
    # parts/confetti_810.json, which this reproduces: flight paths identical, landed pieces keep their
    # bone- / pivot-relative offsets (so they stay on him / the swing).
    cz = np.load(CTRAJ, allow_pickle=True)
    _fixp = os.path.join(REPO, 'swing_short/parts/confetti_body_fix.json')
    CFIX = {int(k): Matrix(v['local_fix']) for k, v in json.load(open(_fixp))['pieces'].items()} if os.path.exists(_fixp) else {}
    TR, LF, STT, REF, LOC = cz['traj'], cz['land_frame'], cz['states'], cz['ref'], cz['local']
    assert int(cz['burst_frame']) == fb and len(TR) == NCONF
    CFIXS = {int(k): Matrix(v['local_fix']) for k, v in json.load(open(_fixp)).get('swing_pieces', {}).items()} if os.path.exists(_fixp) else {}
    from mathutils.bvhtree import BVHTree as _CBT
    _pv = [v.co.copy() for v in cme.vertices]; _pp = [list(p_.vertices) for p_ in cme.polygons]
    def _ctree():
        dg_ = bpy.context.evaluated_depsgraph_get(); V_ = []; F_ = []
        for o_ in list(I_meshes) + [seat] + list(SW['chains']):
            e_ = o_.evaluated_get(dg_); me_ = e_.to_mesh(); mw2 = e_.matrix_world; off_ = len(V_)
            V_ += [mw2 @ v.co for v in me_.vertices]; F_ += [[off_ + i for i in p_.vertices] for p_ in me_.polygons]; e_.to_mesh_clear()
        return _CBT.FromPolygons(V_, F_)
    def _clear(tree_, mw_):
        V_ = [mw_ @ v for v in _pv]
        return not tree_.overlap(_CBT.FromPolygons(V_, _pp)) and all((tree_.find_nearest(v)[3] or 1) >= 0.001 for v in V_)
    n_push = 0
    for f_ in range(fb, F1 + 1):
        scn.frame_set(f_); bm_ = bone_mats(); pmw = PIV.matrix_world.copy(); ctree = _ctree()
        for k, o in enumerate(pieces):
            if STT[k] == 'body' and 0 <= LF[k] <= f_:
                mw_ = bm_[str(REF[k])] @ Matrix(LOC[k].tolist()) @ CFIX.get(k, Matrix.Identity(4))
            elif STT[k] == 'swing' and 0 <= LF[k] <= f_:
                mw_ = pmw @ Matrix(LOC[k].tolist()) @ CFIXS.get(k, Matrix.Identity(4))
            else:
                mw_ = Matrix(TR[k, f_ - fb].tolist())
                if f_ < F1 and not _clear(ctree, mw_):       # in flight: slips past him / the chain (landing spot unchanged)
                    c_ = mw_.translation.copy(); h_ = ctree.find_nearest(c_)
                    nrm = (c_ - h_[0]).normalized() if h_[0] is not None and (c_ - h_[0]).length > 1e-6 else Vector((0, 0, 1))
                    for st_ in range(1, 40):
                        cand = Matrix.Translation(nrm * 0.002 * st_) @ mw_
                        if _clear(ctree, cand):
                            mw_ = cand; n_push += 1; break
            o.matrix_world = mw_
            o.keyframe_insert('location', frame=f_); o.keyframe_insert('rotation_quaternion', frame=f_)
        st = [dict(state=str(STT[k]), ref=str(REF[k]), local=Matrix(LOC[k].tolist()), v=Vector((0, 0, 0))) for k in range(NCONF)]
    n_land = {k_: int((STT == k_).sum()) for k_ in ('body', 'swing', 'ground')}
    print('CONFETTI in-flight nudges', n_push)
    print('CONFETTI REPLAYED from', CTRAJ, 'body bones', sorted(set(str(r) for r, s_ in zip(REF, STT) if s_ == 'body')))
else:
    for f_ in range(fb, F1 + 1):
        scn.frame_set(f_)
        tree, owner = world_bvh(); bm_ = bone_mats(); pmw = PIV.matrix_world.copy()
        for k, (o, s_) in enumerate(zip(pieces, st)):
            if s_['state'] == 'fly' and f_ > fb:
                for _ in range(SUB):
                    flutter = Vector((math.sin(f_ * 0.9 + k), math.cos(f_ * 0.7 + 2 * k), 0)) * 1.2
                    a = G - s_['v'] * DRAG + flutter
                    s_['v'] = s_['v'] + a * dt
                    p1 = s_['p'] + s_['v'] * dt
                    seg = p1 - s_['p']; L = seg.length
                    hit = tree.ray_cast(s_['p'], seg.normalized(), L + 0.003) if L > 1e-7 else (None,)
                    wq = s_['w'] * dt
                    if wq.length > 0:
                        s_['q'] = (Quaternion(wq.normalized(), wq.length) @ s_['q']) if False else (s_['q'] @ Quaternion(wq.normalized(), wq.length))
                    if hit[0] is not None:
                        nrm = hit[1].normalized()
                        if nrm.z < 0: nrm = -nrm
                        s_['p'] = hit[0] + hit[1].normalized() * 0.003
                        s_['q'] = hit[1].normalized().to_track_quat('Z', 'Y') @ Quaternion((0, 0, 1), crng.uniform(0, 6.28))
                        if owner[hit[2]] == 0:
                            b = min(ATTACH_BONES, key=lambda b_: (bm_[b_].translation - s_['p']).length)
                            s_['state'] = 'body'; s_['ref'] = b
                            s_['local'] = bm_[b].inverted() @ (Matrix.Translation(s_['p']) @ s_['q'].to_matrix().to_4x4())
                            n_land['body'] += 1
                        else:
                            s_['state'] = 'swing'
                            s_['local'] = pmw.inverted() @ (Matrix.Translation(s_['p']) @ s_['q'].to_matrix().to_4x4())
                            n_land['swing'] += 1
                        break
                    if p1.z < 0.002:
                        s_['p'] = Vector((p1.x, p1.y, 0.0016)); s_['state'] = 'ground'; n_land['ground'] += 1
                        s_['q'] = Quaternion((0, 0, 1), crng.uniform(0, 6.28))
                        break
                    s_['p'] = p1
            if s_['state'] == 'body':
                mw_ = bm_[s_['ref']] @ s_['local']
            elif s_['state'] == 'swing':
                mw_ = pmw @ s_['local']
            else:
                mw_ = Matrix.Translation(s_['p']) @ s_['q'].to_matrix().to_4x4()
            o.matrix_world = mw_
            o.keyframe_insert('location', frame=f_); o.keyframe_insert('rotation_quaternion', frame=f_)
    if arg('--export-confetti') and ('--resim-confetti' in args or not os.path.exists(CTRAJ)):
        # state of every piece at the last frame (8.10 s) for beats 6-7 (loader: scripts/confetti.py)
        scn.frame_set(F1)
        pmw = PIV.matrix_world.copy(); bm_ = bone_mats()
        out_ = dict(frame=F1, time_s=8.10, size_m=[0.020, 0.010], curl_m=0.0012, colors=CCOLS, pieces=[])
        for k, (o, s_) in enumerate(zip(pieces, st)):
            e = dict(id=k, color=k % len(CCOLS), state=s_['state'], world=[list(r) for r in o.matrix_world])
            if s_['state'] == 'body':
                e['bone'] = T.bnames[T.j(s_['ref'])]; e['bone_canonical'] = s_['ref']
                e['local_to_bone'] = [list(r) for r in s_['local']]          # world = arm.matrix_world @ pose_bone.matrix @ local
            elif s_['state'] == 'swing':
                e['local_to_pivot'] = [list(r) for r in s_['local']]         # world = SwingPivot.matrix_world @ local
            elif s_['state'] == 'fly':
                e['velocity'] = list(s_['v'])
            out_['pieces'].append(e)
        import json as _json
        _json.dump(out_, open(arg('--export-confetti'), 'w'), indent=0)
        print('EXPORTED', arg('--export-confetti'))
print('CONFETTI', NCONF, 'landed', n_land, 'still flying at end', sum(1 for s_ in st if s_['state'] == 'fly'))
for o in pieces:
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT' if fc.data_path.startswith('hide') else 'LINEAR'

# ======================================================================= chains give way (owner): where his sleeve/hand presses a chain,
# the chain bends outward around the contact (kink at the contact point, ends fixed at the hanger and the lug),
# 2 mm clear of him; it eases back straight over 6 frames. Shape key per frame, keyed on/off.
from mathutils.bvhtree import BVHTree as _BVT
def _body_tree():
    dg = bpy.context.evaluated_depsgraph_get(); V = []; Fc = []
    for o in I_meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world; off = len(V)
        V += [mw @ v.co for v in me.vertices]; Fc += [[off + i for i in p_.vertices] for p_ in me.polygons]; e.to_mesh_clear()
    return _BVT.FromPolygons(V, Fc)
BEND = {}
for ch in SW['chains']:
    me = ch.data; base = [v.co.copy() for v in me.vertices]; polys = [list(p_.vertices) for p_ in me.polygons]
    zs = [v.z for v in base]; zmax, zmin = max(zs), min(zs)
    tt = [(zmax - z) / (zmax - zmin) for z in zs]
    BEND[ch.name] = dict(base=base, polys=polys, t=tt, frames={})
for f_ in range(F0, F1 + 1):
    scn.frame_set(f_); bt = _body_tree()
    for ch in SW['chains']:
        B = BEND[ch.name]; mw = ch.matrix_world.copy(); mwi = mw.inverted()
        Vw = [mw @ v for v in B['base']]
        if not bt.overlap(_BVT.FromPolygons(Vw, B['polys'])):
            continue
        near = [i for i, v in enumerate(Vw) if (bt.find_nearest(v)[3] or 1) < 0.02]
        tc = float(np.clip(np.mean([B['t'][i] for i in near]), 0.05, 0.95))
        cpt = sum((Vw[i] for i in near), Vector()) / len(near)
        hips_w = Vector(tuple(ri.hips[f_ - F0]))
        outw = Vector((cpt.x - hips_w.x, cpt.y - hips_w.y, 0)).normalized()
        outl = (mwi.to_3x3() @ outw)
        hump = [min(t_ / tc, (1 - t_) / (1 - tc)) for t_ in B['t']]
        d = 0.0
        for _ in range(60):
            d += 0.002
            Vb = [mw @ (v + outl * (d * h)) for v, h in zip(B['base'], hump)]
            if not bt.overlap(_BVT.FromPolygons(Vb, B['polys'])):
                break
        B['frames'][f_] = (tc, d + 0.002, outl.copy())
nkeys = 0
for ch in SW['chains']:
    B = BEND[ch.name]
    if not B['frames']:
        continue
    fr_ = sorted(B['frames']); plan = dict(B['frames'])
    last = fr_[-1]; tc_l, d_l, o_l = plan[last]
    for j in range(1, 7):                      # ease back to straight
        if last + j <= F1 and last + j not in plan:
            plan[last + j] = (tc_l, d_l * (1 - float(ease(j / 6))), o_l)
    for a_, b_ in zip(fr_, fr_[1:]):           # fill short gaps between contact frames
        for g_ in range(a_ + 1, b_):
            if g_ not in plan and b_ - a_ <= 4:
                plan[g_] = plan[a_]
    if ch.data.shape_keys is None:
        ch.shape_key_add(name='Basis')
    for f_, (tc, d, outl) in sorted(plan.items()):
        sk = ch.shape_key_add(name=f'bend{f_}', from_mix=False)
        for i, v in enumerate(B['base']):
            h = min(B['t'][i] / tc, (1 - B['t'][i]) / (1 - tc))
            sk.data[i].co = v + outl * (d * h)
        for ff, val in ((F0, 0.0), (f_ - 1, 0.0), (f_, 1.0), (f_ + 1, 0.0)):
            if F0 <= ff <= F1 + 1:
                sk.value = val; sk.keyframe_insert('value', frame=ff)
        nkeys += 1
    for fc in ch.data.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
    print('CHAIN BEND', ch.name, {f_: round(v[1] * 1000, 1) for f_, v in sorted(plan.items())})

# ======================================================================= camera
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.sensor_fit = 'VERTICAL'
tgt = bpy.data.objects.new('CamTgt', None); scn.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
k0, k1 = CAMS['5.10'], CAMS['8.10']
KEYS = [
    (6.10, Vector(k0['loc']), Vector(k0['target']), k0['lens']),
    (6.85, Vector((0.95, -2.25, 0.78)), Vector((-0.30, -0.15, 0.85)), 26),       # low side angle opens up: he walks in
    (7.55, Vector((0.60, -2.30, 0.85)), Vector((-0.04, 0.0, 0.85)), 30),         # slow push: squeezing in
    (7.92, Vector((-1.35, -0.95, 1.75)), Vector((0.0, 0.0, 1.05)), 28),          # swings round his left: wedged, arms go up
    (8.15, Vector((-1.00, 1.15, 1.85)), Vector((0.65, -0.85, 1.15)), 32),        # over his shoulder: the friends' faces, the bill
    (8.40, Vector((-0.94, 1.08, 1.86)), Vector((0.65, -0.85, 1.15)), 33),        # slow creep while the bill changes hands
    (8.58, Vector((-0.70, 1.45, 2.55)), Vector((0.30, -0.70, 1.05)), 30),        # rises behind him, well back from the beam
    (8.76, Vector((0.30, 1.05, 3.35)), Vector((0.05, -0.30, 0.95)), 29),         # cranes over, >1 m above the beam

    (9.10, Vector(k1['loc']), Vector(k1['target']), k1['lens']),
]
for t, loc, tg, lens in KEYS:
    f = F(t)
    cam.location = loc; cam.keyframe_insert('location', frame=f)
    tgt.location = tg; tgt.keyframe_insert('location', frame=f)
    cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
for o in (cam, tgt, cam.data):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO'
        fc.update()

if arg('--export-grip'):
    # beat 11-12 handoff: seated pose + both fists on the front chains at the last frame
    il = N - 1; scn.frame_set(F1)
    hm = {sd: np.array(I_arm.matrix_world @ I_arm.pose.bones[T.bnames[T.j(sd + 'Hand')]].matrix) for sd in ('Left', 'Right')}
    cm = {sd: np.array(ch.matrix_world) for sd, ch in zip(('Left', 'Right'), FRONT)}
    hfk = {sd: {} for sd in ('Left', 'Right')}
    np.savez(arg('--export-grip'), frame=F1, M=ri.M[il], hips=ri.hips[il], bnames=np.array(T.bnames),
             pivot_mw=np.array(SW['pivot'].matrix_world), arm_mw=np.array(I_arm.matrix_world),
             hand_mw_Left=hm['Left'], hand_mw_Right=hm['Right'], chain_mw_Left=cm['Left'], chain_mw_Right=cm['Right'],
             chain_name_Left=FRONT[0].name, chain_name_Right=FRONT[1].name,
             hand_in_chain_Left=np.linalg.inv(cm['Left']) @ hm['Left'], hand_in_chain_Right=np.linalg.inv(cm['Right']) @ hm['Right'],
             note="M = world rotation per bone (mocap.Target order = bnames) of the idiot at frame 244, hips = world hips; idiot root is parented to the swing pivot (pivot rotation 0 at 244). Write with mocap.write_action(T, grip_v2.fix_ctrl(T, M[None]), hips[None], frame). hand_in_chain_* = inv(chain world) @ hand-bone world.")
    print('GRIP EXPORTED'); sys.exit(0)
# ======================================================================= render settings
scn.render.engine = 'CYCLES'; scn.cycles.samples = int(arg('--samples', 8)); scn.cycles.use_denoising = True
scn.cycles.device = 'CPU'; scn.render.use_persistent_data = True
res_y = int(arg('--res', 960)); scn.render.resolution_y = res_y; scn.render.resolution_x = res_y * 9 // 16
scn.view_settings.view_transform = 'AgX'; scn.render.use_motion_blur = False
scn.cycles.max_bounces = 4; scn.cycles.diffuse_bounces = 2; scn.cycles.glossy_bounces = 2; scn.cycles.transmission_bounces = 4
if arg('--save'):
    bpy.ops.wm.save_as_mainfile(filepath=arg('--save'))
out = arg('--out', '/tmp/claude-0/b45')
if arg('--frames'):
    os.makedirs(out, exist_ok=True)
    for f in map(int, arg('--frames').split(',')):
        scn.frame_set(f); scn.render.filepath = f'{out}/t{f:04d}.png'; bpy.ops.render.render(write_still=True)
if arg('--render'):
    s_, e_ = map(int, arg('--render', n=2)); os.makedirs(out, exist_ok=True)
    for f in range(s_, e_ + 1):
        scn.frame_set(f); scn.render.filepath = f'{out}/f{f:04d}.png'
        if not os.path.exists(scn.render.filepath):
            bpy.ops.render.render(write_still=True)

# ======================================================================= checks
from mathutils.bvhtree import BVHTree
def seat_pen(frames, objs=None, target=None):
    """body vertices inside the bucket wall (signed distance < -0.5 mm), per frame"""
    objs = objs or I_meshes
    target = target or seat
    out = {}
    for f in frames:
        scn.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        e = target.evaluated_get(dg); tree = BVHTree.FromObject(e, dg)
        mw = np.array(e.matrix_world); mwi = np.linalg.inv(mw)
        bb = np.array([mw[:3, :3] @ np.array(c) + mw[:3, 3] for c in e.bound_box])
        lo, hi = bb.min(0) - 0.01, bb.max(0) + 0.01
        P_ = cu.body_pts(objs); P_ = P_[np.all((P_ > lo) & (P_ < hi), axis=1)]
        bad = 0; worst = 0.0; where = []
        for q in P_[::2]:
            d = hp._signed(tree, mwi, mw, q)
            if d < -0.0005:
                bad += 1; worst = min(worst, d); where.append(q)
        if where and f % 20 == 0:
            print('PENAT', f, np.round(np.mean(where, 0), 3), np.round(np.min(where, 0), 3), np.round(np.max(where, 0), 3))
        out[f] = (bad, round(worst * 1000, 1))
    return out
if '--check' in args or '--pen' in args:
    step = int(arg('--pen', 3)) if '--pen' in args else 1
    r = seat_pen(range(F0, F1 + 1, step))
    print('SEATPEN', {f: v for f, v in r.items() if v[0]})
    if '--chains' in args:
        for ch in SW['chains']:
            r = seat_pen(range(F0, F1 + 1, step), target=ch)
            print('CHAINPEN', ch.name, {f: v for f, v in r.items() if v[0]})

if '--grips' in args:
    # close-up stills of every grip from 3 angles (UPDATES 2026-11-29)
    out = arg('--out', '/tmp/claude-0/grips'); os.makedirs(out, exist_ok=True)
    scn.render.resolution_y = 640; scn.render.resolution_x = 640
    for name, arm_, Tx, side, f in (('chainL', I_arm, T, 'Left', F0 + ich), ('chainR', I_arm, T, 'Right', F0 + ich),
                                    ('bill_friend', F1_arm, T1, 'Right', F0 + iHold), ('bill_idiot', I_arm, T, 'Left', F0 + iSwitch + 2)):
        scn.frame_set(f)
        hb = arm_.pose.bones[Tx.bnames[Tx.j(side + 'Hand')]]
        mwb = arm_.matrix_world @ hb.matrix
        c = mwb @ Vector((0, hb.length * 0.9, 0))
        for k, d in enumerate((Vector((0.0, -0.30, 0.05)), Vector((0.28, 0.0, 0.12)), Vector((-0.2, -0.15, 0.25)))):
            cam.constraints[0].mute = True
            cam.animation_data_clear(); cam.data.animation_data_clear(); cam.data.lens = 50
            cam.location = c + d; cam.rotation_euler = (c - (c + d)).to_track_quat('-Z', 'Y').to_euler()
            scn.render.filepath = f'{out}/{name}_{k}.png'; bpy.ops.render.render(write_still=True)
