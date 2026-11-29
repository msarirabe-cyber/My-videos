"""swing_short beats 4-5 (6.10-9.10 s = frames 184-274).
4  6.10-7.80  the idiot walks to the swing, holds the chains, steps his right leg then
              his left leg into the leg holes and pushes his hips down into the bucket;
              the swing swings back a little and settles. Ends exactly like closeups.wedged().
5  7.80-9.10  wedged, both arms straight up (fists), friend1 steps in and holds out the
              bill at chest height, the idiot takes it with his right hand; friends 2+3 clap.
  python beat_45.py -- [--render START END] [--out DIR] [--check] [--samples N]"""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(HERE + '/../..')
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
import chars, props, park, mocap, handpose as hp
import closeups as cu

FPS = 30
def F(t): return int(round(t * FPS)) + 1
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
w_b = hw + 2 * 0.014 + 0.034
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
seat = props.bucket_seat(color=SW['color'], w=w_b, d=d_b, holes=holes, leg_r=0.12)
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
PATH = [np.array(p) for p in ((-0.6, -2.0), (-0.76, -0.75), (-0.72, 0.22), (-0.38, 0.56), (0.0, 0.50))]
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
    lift = np.array([hole[0], BACK_Y + 0.16, 0.66])           # knee comes up behind the wall
    over = np.array([hole[0] * 0.6, BACK_Y - 0.01, 0.90])           # ankle over the back wall top (sole clears it)
    inn = np.array([hole[0] * 0.6, TOP.y + 0.02, 0.74])     # boots stay in the middle of the tub              # inside the tub, above the hole
    thru = np.array([hole[0] * 0.6, hole[1] - 0.13, hole[2] - 0.08])   # through the inner half of the hole                  # out through the hole, toes first
    ground = np.array([hole[0], hole[1] - 0.26, f_start[2]])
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
        M = leg_to(T, M, H, sd, i, tg, fwd * 0.6 + np.array([0, 0, 0.35]))
# ======================================================================= hands on the chains
P = mocap.target_fk(T, M, H)
BACKS = sorted([o for o in SW['chains'] if o not in FRONT], key=lambda o: -(o.matrix_world @ Vector((0, 0, -0.5))).x)  # (+X, -X)
GRAB = I(7.02)
SWAP = {'Right': (I(7.62), I(7.80)), 'Left': (I(7.68), I(7.86))}     # one hand at a time: back chain -> front chain
for i in range(GRAB, N):
    for k, sd in enumerate(('Left', 'Right')):
        Pf = P[i]
        cur = Pf[T.j(sd + 'Hand')]
        out = np.array([1.0 if sd == 'Left' else -1.0, 0, 0])
        z = 1.02 if i >= iE else 1.10
        g0 = chain_point(BACKS[k], z); g1 = chain_point(FRONT[k], z)
        ws = float(ease((i - SWAP[sd][0]) / (SWAP[sd][1] - SWAP[sd][0])))
        g = g0 * (1 - ws) + g1 * ws + np.array([0, 0, 0.08 * math.sin(math.pi * ws)])
        g = g - out * 0.07 * math.sin(math.pi * ws)          # the hand comes off the chain (inward) while it moves across
        w = float(ease((i - GRAB) / 7))
        # real grip on a vertical chain (closeups.wedged recipe): hand on the INSIDE of the chain,
        # palm facing it, fingers forward round it, elbows down and in at his sides
        fwd_h = np.array([0.0, -1.0, 0.0])
        wr = g - out * 0.034 - fwd_h * 0.025       # palm against the chain, wrist 2.5 cm behind it (+12 mm: glove triangles clear the links)
        tg = cur * (1 - w) + wr * w
        sh = Pf[T.j(sd + 'Arm')]
        M[i:i + 1] = hp.reach(T, M[i:i + 1], H[i:i + 1], sd, tg[None], pole=sh - out * 0.45 + np.array([0, -0.05, -0.55]))
        if w > 0.5:
            M[i:i + 1] = hp.set_hand(T, M[i:i + 1], sd, [0], fwd_h, out)
            if 0.15 < ws < 0.85:      # moving to the other chain: relaxed open hand (never a claw)
                M[i:i + 1] = hp.curl(T, M[i:i + 1], sd, [0], (18, 22, 14), thumb=(10, 15, 10))
# ======================================================================= beat 5: arms up, takes the bill
iUp0, iUp1 = I(7.97), I(8.17)        # hands leave the chains -> arms straight up
iTake0, iTake1 = I(8.33), I(8.50)    # left hand comes down to the bill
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
for i in range(iUp0, N):
    w = float(ease((i - iUp0 - 5) / (iUp1 - iUp0 - 5)))
    M = arms_up(M, H, i, w)
    # shoulders lift with the arms (shoulder blade), fists closed
    for sd in ('Left', 'Right'):
        M = hp.shrug(T, M, H, sd, [i], 18 * w)
        if w > 0.4:
            pv = mocap.target_fk(T, M[i:i + 1], H[i:i + 1])[0]
            M[i:i + 1] = hp.set_hand(T, M[i:i + 1], sd, [0], np.array([0, 0, 1.0]), np.array([0, 1.0, 0]))
            M[i:i + 1] = hp.curl(T, M[i:i + 1], sd, [0], (95, 100, 80), thumb=(30, 50, 40))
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
F1R = walker(lambda: chars.make_friend_teen(0), np.array([1.6, -1.6]), np.array([0.68, -0.93]), 7.05, 8.30, name='friend1')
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

# friend1 holds out the bill (right hand, chest height) 8.50-8.95, the idiot's left hand takes it at 8.80
r1 = F1R[3]; T1 = r1.T
P1 = mocap.target_fk(T1, r1.M, r1.hips)
ia = I(8.40)
chest1 = P1[ia, T1.j('Spine2')]
toward = np.array([0.0, 0.0, chest1[2]]) - chest1; toward[2] = 0; toward /= np.linalg.norm(toward)
Pi = mocap.target_fk(T, M[ia:ia + 1], H[ia:ia + 1])[0]
ish = Pi[T.j('LeftArm')]; fsh = P1[ia, T1.j('RightArm')]
dd = fsh - ish
BILL_AT = np.array([0.31, -0.45, 1.10])     # in front of / inside the +X front chain: his arm never crosses it
print('HANDOVER shoulders apart', round(float(np.linalg.norm(dd)), 3), 'bill', np.round(BILL_AT, 3))
hand_off = None
for i in range(I(8.22), N):
    w = float(ease((i - I(8.22)) / (I(8.38) - I(8.22)))) * (1 - float(ease((i - I(8.60)) / 6)))
    Pf = mocap.target_fk(T1, r1.M[i:i + 1], r1.hips[i:i + 1])[0]
    sh = Pf[T1.j('RightArm')]; cur = Pf[T1.j('RightHand')]
    tg = cur * (1 - w) + (BILL_AT - toward * 0.05) * w
    r1.M[i:i + 1] = hp.reach(T1, r1.M[i:i + 1], r1.hips[i:i + 1], 'Right', tg[None], pole=sh + np.array([0, 0, -0.5]) + toward * 0.2)
    if w > 0.3:
        side = np.cross([0, 0, 1.0], toward)
        r1.M[i:i + 1] = hp.set_hand(T1, r1.M[i:i + 1], 'Right', [0], toward, -side * 0.3 + np.array([0, 0, -1.0]))
        r1.M[i:i + 1] = hp.curl(T1, r1.M[i:i + 1], 'Right', [0], (35, 40, 30), thumb=(25, 30, 25))
# idiot's left arm comes down from the cheer to the bill
for i in range(iTake0, N):
    w = float(ease((i - iTake0) / (iTake1 - iTake0)))
    Pf = mocap.target_fk(T, M[i:i + 1], H[i:i + 1])[0]
    sh = Pf[T.j('LeftArm')]; cur = Pf[T.j('LeftHand')]
    tg = cur * (1 - w) + (BILL_AT + toward * 0.05) * w
    M[i:i + 1] = hp.reach(T, M[i:i + 1], H[i:i + 1], 'Left', tg[None], pole=sh + np.array([0.5, 0.1, -0.4]))
    M[i:i + 1] = hp.set_hand(T, M[i:i + 1], 'Left', [0], -toward, np.array([0, 0, -1.0]) * 0.3 + np.cross(toward, [0, 0, 1.0]))
    M[i:i + 1] = hp.curl(T, M[i:i + 1], 'Left', [0], (35 + 10 * w, 40, 30), thumb=(25, 30, 25))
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
def fit_fingers(res, side, objs, push, f_local, frames, clr=0.0012, gclr=None):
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
    # the fit may have moved the hand (pushed it off / onto the object): move it the same way on every held frame
    P_one = mocap.target_fk(Tx, one.M, one.hips)[0]; P_src = mocap.target_fk(Tx, res.M[f_local:f_local + 1], res.hips[f_local:f_local + 1])[0]
    dh = P_one[h] - P_src[h]
    if np.linalg.norm(dh) > 1e-4:
        fl = list(frames)
        Pf_all = mocap.target_fk(Tx, res.M, res.hips)
        for i in fl:
            Rh_keep = res.M[i, h].copy()
            res.M[i:i + 1] = hp.reach(Tx, res.M[i:i + 1], res.hips[i:i + 1], side, (Pf_all[i, h] + dh)[None])
            res.M[i, h] = Rh_keep
    print('FIT moved hand mm', round(float(np.linalg.norm(dh)) * 1000, 1))
    # fingers relative to the hand: copy as hand-local rotations
    Rh0 = one.M[0, h]
    for i in frames:
        Rh = res.M[i, h]
        for k in kids:
            res.M[i, k] = Rh @ Rh0.T @ one.M[0, k]
    print('GRIP', res.action.name[:20], side, 'frame', F0 + f_local, 'min clearance mm', round(float(d) * 1000, 2))
    return d


# hands on the chains: fitted on the seated frame, used whenever that hand holds a chain
ich = I(7.92)
for k, sd in enumerate(('Left', 'Right')):
    out = np.array([1.0 if sd == 'Left' else -1.0, 0, 0])
    back_fr = [i for i in range(GRAB + 4, SWAP[sd][0] - 1)]
    front_fr = [i for i in range(SWAP[sd][1] + 2, iUp0)]
    fit_fingers(ri, sd, [BACKS[k]], -out, I(7.30), back_fr, clr=0.012)
    fit_fingers(ri, sd, [FRONT[k]], -out, ich, front_fr, clr=0.012)
    Pl = mocap.target_fk(T, ri.M, ri.hips)
    for n_, i in enumerate(range(iUp0 - 1, iUp0 + 5)):   # lets go: hand opens and comes off the chain (inward) before the arm rises
        sh_ = Pl[i, T.j(sd + 'Arm')]
        ri.M[i:i + 1] = hp.reach(T, ri.M[i:i + 1], ri.hips[i:i + 1], sd, (Pl[iUp0 - 2, T.j(sd + 'Hand')] - out * 0.06 * float(ease(n_ / 4)))[None], pole=sh_ - out * 0.45 + np.array([0, -0.05, -0.55]))
        ri.M[i:i + 1] = hp.set_hand(T, ri.M[i:i + 1], sd, [0], np.array([0.0, -1.0, 0.0]), out)
        ri.M[i:i + 1] = hp.curl(T, ri.M[i:i + 1], sd, [0], (18, 22, 14), thumb=(10, 15, 10))
write(ri)

# bill: Child Of friend1's right hand, then (at 8.85) Child Of the idiot's left hand
bill = props.bill()
def pinch(Tx, Mx, Hx, side, f):
    p, n = hp.palm_point(Tx, Mx, Hx, side, f, depth=0.085, skin=0.006)
    Pf = mocap.target_fk(Tx, Mx[f:f + 1], Hx[f:f + 1])[0]
    d = p - Pf[Tx.j(side + 'Hand')]; d /= np.linalg.norm(d)
    x = d; z = n - x * (n @ x); z /= np.linalg.norm(z); y = np.cross(z, x)
    R = Matrix(np.column_stack([x, y, z]).tolist()).to_4x4()
    return Matrix.Translation(Vector(p + x * 0.05)) @ R
iHold, iSwitch = I(8.40), I(8.50)
def bone_mw(arm, side, f):
    scn.frame_set(f); bpy.context.view_layer.update()
    Tx = ri.T if arm == I_arm else T1
    return arm.matrix_world @ arm.pose.bones[Tx.bnames[Tx.j(side + 'Hand')]].matrix
F1_arm = F1R[1]
M0 = pinch(T1, r1.M, r1.hips, 'Right', iHold)
bill.matrix_world = M0
cA = bill.constraints.new('CHILD_OF'); cA.target = F1_arm; cA.subtarget = T1.bnames[T1.j('RightHand')]
cA.inverse_matrix = bone_mw(F1_arm, 'Right', F0 + iHold).inverted()
desired_b = bone_mw(F1_arm, 'Right', F0 + iSwitch) @ cA.inverse_matrix @ M0       # where friend1 has it at the switch
# the idiot's left hand comes to the near end of the bill: fingers along it toward friend1, palm onto it
bx = np.array(desired_b.to_3x3().col[0]); bz = np.array(desired_b.to_3x3().col[2]); bc = np.array(desired_b.translation)
wr_take = bc + bx * 0.135 + bz * 0.025
for i in range(iTake0, N):
    w = float(ease((i - iTake0) / (iTake1 - iTake0)))
    Pf = mocap.target_fk(T, M[i:i + 1], H[i:i + 1])[0]
    sh = Pf[T.j('LeftArm')]; cur = Pf[T.j('LeftHand')]
    M[i:i + 1] = hp.reach(T, M[i:i + 1], H[i:i + 1], 'Left', (cur * (1 - w) + wr_take * w)[None], pole=sh + np.array([0.5, 0.1, -0.4]))
    if w > 0.3:
        M[i:i + 1] = hp.set_hand(T, M[i:i + 1], 'Left', [0], -bx, -bz)
        M[i:i + 1] = hp.curl(T, M[i:i + 1], 'Left', [0], (15, 18, 12), thumb=(10, 15, 10))
ri.M = M
write(ri)
cB = bill.constraints.new('CHILD_OF'); cB.target = I_arm; cB.subtarget = T.bnames[T.j('LeftHand')]
cB.inverse_matrix = bone_mw(I_arm, 'Left', F0 + iSwitch).inverted() @ desired_b @ M0.inverted()
for f, a_, b_ in ((F0, 1, 0), (F0 + iSwitch - 1, 1, 0), (F0 + iSwitch, 0, 1)):
    cA.influence = a_; cA.keyframe_insert('influence', frame=f)
    cB.influence = b_; cB.keyframe_insert('influence', frame=f)
for f, v in ((F0, True), (F0 + I(8.25), False)):
    bill.hide_render = v; bill.keyframe_insert('hide_render', frame=f)
    bill.hide_viewport = v; bill.keyframe_insert('hide_viewport', frame=f)
for fc in bill.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'CONSTANT'
# fingers close on the bill: friend1 from 8.47 to the switch, the idiot from the switch on
fit_fingers(r1, 'Right', [bill], np.array(M0.to_3x3().col[2]), iHold, range(I(8.25), I(8.62)), clr=0.0015, gclr=0.002)
write(r1)
fit_fingers(ri, 'Left', [bill], bz, iSwitch, range(iSwitch, N), clr=0.0015, gclr=0.002)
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

# ======================================================================= camera
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.sensor_fit = 'VERTICAL'
tgt = bpy.data.objects.new('CamTgt', None); scn.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
k0, k1 = CAMS['6.10'], CAMS['9.10']
KEYS = [
    (6.10, Vector(k0['loc']), Vector(k0['target']), k0['lens']),
    (6.85, Vector((0.95, -2.25, 0.78)), Vector((-0.30, -0.15, 0.85)), 26),       # low side angle opens up: he walks in
    (7.55, Vector((0.60, -2.30, 0.85)), Vector((-0.04, 0.0, 0.85)), 30),         # slow push: squeezing in
    (7.92, Vector((-1.35, -0.95, 1.75)), Vector((0.0, 0.0, 1.05)), 28),          # swings round his left: wedged, arms go up
    (8.15, Vector((-1.00, 1.15, 1.85)), Vector((0.65, -0.85, 1.15)), 32),        # over his shoulder: the friends' faces, the bill
    (8.40, Vector((-0.94, 1.08, 1.86)), Vector((0.65, -0.85, 1.15)), 33),        # slow creep while the bill changes hands
    (8.72, Vector((0.25, 0.70, 3.05)), Vector((0.45, -0.85, 1.05)), 29),         # cranes up, well clear above the beam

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
