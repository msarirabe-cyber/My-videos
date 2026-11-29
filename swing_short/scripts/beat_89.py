"""swing_short beats 8-9 (12.20-15.80 s = scene frames 367-475).
 8  12.20-13.50  TIME-LAPSE, camera locked on the cams.json 12.20 key; light evening ->
                 night (moon + lamps on) -> sunrise -> bright morning; the idiot (wedged in
                 the bucket, soap gel on his hair) changes pose in jumps: sad, asleep (head
                 resting on the left front chain), awake, rubbing his eye.  Swing hangs still.
 9  13.50-15.80  morning: the park worker walks up (mocap walk -> idle), stops ~0.9 m from
                 him, right hand raised calmly palm toward him, left hand on her hip, leans
                 in; he SCREAMS (head back, arms waving in front of him, between the chains);
                 she pulls back ~0.2 s later.  Camera eases out of the lock -> cams.json 15.80.
  python beat_89.py -- [--render START END] [--samples N] [--out DIR] [--check] [--save f.blend]
"""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(HERE + '/../..')
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
import chars, props, park, mocap, handpose as hp
import closeups as cu

FPS = 30
def F(t): return int(round(t * FPS)) + 1
F0, F1 = F(12.20), F(15.80)          # 367 .. 475
N = F1 - F0 + 1
def L(t): return F(t) - F0           # local index

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None, n=1):
    if k in args:
        i = args.index(k); return args[i + 1:i + 1 + n] if n > 1 else args[i + 1]
    return d

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = FPS; scn.frame_start = F0; scn.frame_end = F1
info = park.build(light='morning', ambulance=False)
SW = info['swing']
CAMS = json.load(open(os.path.join(HERE, 'cams.json')))


def ease(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def ramp(i, a, b):
    """0 before local index a, eased to 1 at b"""
    return float(ease((i - a) / max(1, b - a)))


def slerp_bones(Ma, Mb, w, bones):
    """per-bone slerp of global rotations Ma -> Mb (w in 0..1)"""
    out = Ma.copy()
    for k in bones:
        qa = Matrix(Ma[k].tolist()).to_quaternion(); qb = Matrix(Mb[k].tolist()).to_quaternion()
        out[k] = np.array(qa.slerp(qb, w).to_matrix())
    return out


def lateral(T, P):
    l = P[T.j('LeftUpLeg')] - P[T.j('RightUpLeg')]; l[2] = 0
    return l / np.linalg.norm(l)


def rot_chain(T, M, hips, f, bones_share, axis_fn, deg):
    """rotate bone chains (name, share) about a world axis computed from the pose"""
    P = mocap.target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
    ax = axis_fn(P)
    for b, share in bones_share:
        i = T.j(b)
        if i is None:
            continue
        Rk = mocap.rot_axis(ax, math.radians(deg * share))
        for k in hp._subtree(T, i):
            M[f, k] = Rk @ M[f, k]


def head_yaw(T, M, hips, f, deg):
    rot_chain(T, M, hips, f, (('Neck', 0.4), ('Head', 0.6)), lambda P: np.array([0, 0, 1.0]), deg)


def head_pitch(T, M, hips, f, deg):          # + = look up / head back
    rot_chain(T, M, hips, f, (('Neck', 0.4), ('Head', 0.6)), lambda P: lateral(T, P), -deg)


def spine_pitch(T, M, hips, f, deg):         # + = lean forward
    rot_chain(T, M, hips, f, (('Spine', 0.34), ('Spine1', 0.33), ('Spine2', 0.33)), lambda P: lateral(T, P), deg)


def spine_side(T, M, hips, f, deg, bones=(('Spine', 0.34), ('Spine1', 0.33), ('Spine2', 0.33))):
    """side bend toward the character's LEFT for + deg (about the body's forward axis)"""
    def fwd(P):
        l = lateral(T, P); return np.cross(l, [0, 0, 1.0]) * -1     # forward = z x l ... sign fixed below
    rot_chain(T, M, hips, f, bones, lambda P: np.cross([0, 0, 1.0], lateral(T, P)), deg)


def write(TT, M, hips, name, start=None):
    """handpose.write_exact: the POSED hips match the FK arrays (turned-rig drift fix)"""
    o = type('R', (), {})(); o.T = TT; o.M = M; o.hips = hips
    o.action = bpy.data.actions[name]
    return hp.write_exact(o, F0 if start is None else start)


def mesh_pts(objs):
    return cu.body_pts(objs)


def min_dist(objs_a, obj_b):
    """min distance from vertices of objs_a to the surface of obj_b (+ signed inside test)"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    e = obj_b.evaluated_get(dg); tree = BVHTree.FromObject(e, dg)
    mw = np.array(e.matrix_world); mwi = np.linalg.inv(mw)
    P = mesh_pts(objs_a)
    lo, hi = props._world_pts(obj_b).min(0) - 0.08, props._world_pts(obj_b).max(0) + 0.08
    P = P[np.all((P > lo) & (P < hi), axis=1)]
    if not len(P):
        return 9.0
    return min(hp._signed(tree, mwi, mw, q) for q in P)


# ============================================================ the idiot, wedged (closeups.wedged)
ID = chars.make_idiot()
iroot, iarm, imeshes = ID
iroot.location = (0, 0, 0); bpy.context.view_layer.update()
seq = mocap.Sequence(fps=30); seq.add('get_up_from_chair', end=0.8)
res = mocap.apply(iarm, seq, at=(0, 0), heading=0, plant_feet=False)
T = res.T
res.M = hp.upright(T, res.M, res.hips)
f = int(np.argmin(res.hips[:, 2]))
M0 = res.M[f:f + 1].copy(); H0 = res.hips[f:f + 1].copy()
write(T, M0, H0, res.action.name); scn.frame_set(F0)
P = mocap.target_fk(T, M0, H0)
hip = P[0, T.j('Hips')]
jeans = [o for o in imeshes if o.data.materials and o.data.materials[0].name == 'IdiotJeans']
jp = mesh_pts(jeans)
near = jp[(jp[:, 2] < hip[2] + 0.02) & (jp[:, 1] > hip[1] - 0.10)]
butt_z = near[:, 2].min(); hw = near[:, 0].max() - near[:, 0].min()
d_b = 0.30
holes = [(P[0, T.j(sd + 'UpLeg')], P[0, T.j(sd + 'Leg')]) for sd in ('Left', 'Right')]
w_b = hw + 2 * 0.014 + 0.004
seat_bottom = butt_z - 0.014 - 0.002
top = SW['top']
off = np.array([top.x - hip[0], top.y + 0.02 - hip[1], 0.42 - seat_bottom])
hl = []
for h0, k0 in holes:
    h0 = h0 + off; k0 = k0 + off
    y_wall = top.y - d_b * 0.42
    t = (y_wall - h0[1]) / (k0[1] - h0[1]); p = h0 + t * (k0 - h0)
    v = k0 - h0; tilt = math.degrees(math.atan2(-v[1], -v[2]))
    hl.append((p[0] - top.x, p[2] - 0.42, tilt))
seat = props.bucket_seat(color=SW['color'], w=w_b, d=d_b, holes=hl, leg_r=0.085)
props.hang_seat(SW, seat, 0.42)
SW['seat'] = seat
bpy.context.view_layer.update()
H0 = H0 + off + np.array([0, -float(arg('--fwd', 0.0)), 0])      # tiny shift forward in the bucket: jacket back clear of the back chains
Mi = np.repeat(M0, N, 0); Hi = np.repeat(H0, N, 0)
chainsF = cu._front_chains(SW)          # (left = +X, right = -X)
SW['chains'] = [o for o in bpy.data.objects if o.name.startswith('SwingChain')]
P0 = mocap.target_fk(T, Mi[:1], Hi[:1])[0]
GRIP_BACK = float(arg('--gb', 0.025)); GRIP_OUT = float(arg('--go', 0.02))
grip = {}
for sd, ch in zip(('Left', 'Right'), chainsF):
    p0 = np.array(ch.matrix_world.translation); d = np.array(ch.matrix_world.to_3x3() @ Vector((0, 0, -1)))
    tz = 1.02; tt = (p0[2] - tz) / max(-d[2], 1e-6); g = p0 + d * tt
    out = np.array([np.sign(g[0] - hip[0] - off[0]), 0, 0])
    grip[sd] = (g + np.array([0, GRIP_BACK, 0]) + out * GRIP_OUT, out)      # fist around the chain: wrist behind it, fingers forward


def hands_on_chains(M, hips, frames, sides=('Left', 'Right'), cr=(20, 25, 20)):
    P = mocap.target_fk(T, M[:1], hips[:1])[0]
    fr = list(frames)
    for sd in sides:
        wrist, out = grip[sd]
        sh = P[T.j(sd + 'Arm')]
        sub = M[fr].copy()
        sub = hp.reach(T, sub, hips[fr], sd, wrist, pole=sh + out * 0.5 + np.array([0, 0.3, -0.3]))
        sub = hp.set_hand(T, sub, sd, range(len(fr)), np.array([0, -1.0, 0.05]), -out)
        sub = hp.curl(T, sub, sd, range(len(fr)), cr, thumb=(10, 20, 15))
        M[fr] = sub
    return M


ALL = range(N)
Mi = hands_on_chains(Mi, Hi, ALL)
# boots rest ON the mulch (z 0.004): the wedged pose sinks them ~2 cm -> point the toes / heels
boots = [o for o in imeshes if o.data.materials and 'Footwear' in o.data.materials[0].name]


def foot_rot(M, deg):
    M = M.copy(); P = mocap.target_fk(T, M[:1], Hi[:1])[0]; l = lateral(T, P)
    for sd in ('Left', 'Right'):
        Rk = mocap.rot_axis(l, math.radians(deg))
        for k in hp._subtree(T, T.j(sd + 'Foot')):
            M[:, k] = Rk @ M[:, k]
    return M


def thigh_lift(M, deg):
    M = M.copy(); P = mocap.target_fk(T, M[:1], Hi[:1])[0]; l = lateral(T, P)
    for sd in ('Left', 'Right'):
        i = T.j(sd + 'UpLeg'); Rk = mocap.rot_axis(l, math.radians(-deg))        # knee up
        Rb = mocap.rot_axis(l, math.radians(deg))                                 # keep the shin angle
        for k in hp._subtree(T, i):
            M[:, k] = Rk @ M[:, k]
    return M


lift_deg = 0.0
for a in np.arange(0.0, 6.01, 0.5):
    Mt = thigh_lift(Mi[:1], a); write(T, Mt, Hi[:1], res.action.name); scn.frame_set(F0)
    mz = mesh_pts(boots)[:, 2].min()
    print('THIGH', a, round(float(mz), 4))
    if mz >= 0.004:
        lift_deg = a; break
Mi = thigh_lift(Mi, lift_deg)


def fit_grip(Mf):
    """mesh-exact grip on the two front chains (no finger inside a link), one frame"""
    one = type('R', (), {})(); one.M = Mf[None].copy(); one.hips = Hi[:1].copy()
    wr1 = lambda: write(T, one.M, one.hips, res.action.name)
    wr1()
    for sd, ch in zip(('Left', 'Right'), chainsF):
        d = hp.fit_hold(T, one, sd, ch, grip[sd][1], F0, wr1, max_iter=24, clearance=0.0012)
        print('GRIP FIT', sd, round(float(d), 4))
    return one.M[0]


Mi[0] = fit_grip(Mi[0]); Mi[:] = Mi[0]
BASE = Mi[0].copy()                     # awake, upright, both hands on the chains (fitted)
iroot.location = (0, 0, 0)

# ---- phase layout (local indices)
I_SLEEP, I_AWAKE, I_RUB, I_MORN = L(12.50), L(13.00), L(13.25), L(13.50)
WS = F(12.70); I_WS = WS - F0          # worker starts walking (off-frame) so she is on screen by 13.55
I_LOOK0, I_LOOK1 = L(13.62), L(13.95)          # he turns his head to the worker
I_SCR = L(14.66)                               # SCREAM
for i in range(0, I_SLEEP):                    # sad: head lowered a little
    head_pitch(T, Mi, Hi, i, -14)

# ---- asleep: slumped, leaning left onto the left front chain, head resting on it
hairskin = [o for o in imeshes if o.data.materials and any(k in o.data.materials[0].name for k in ('Hair', 'Skin'))]
chL = chainsF[0]


def sleep_pose(lean, nod):
    M = np.repeat(BASE[None], 1, 0); Hh = Hi[:1]
    spine_side(T, M, Hh, 0, lean)
    rot_chain(T, M, Hh, 0, (('Neck', 0.5), ('Head', 0.5)), lambda P: np.cross([0, 0, 1.0], lateral(T, P)), lean * 0.45)
    head_pitch(T, M, Hh, 0, -nod)
    spine_pitch(T, M, Hh, 0, 6)
    return hands_on_chains(M, Hh, [0])


lean_ok = None
for lean in np.arange(6, 30, 1.0):
    Ms = sleep_pose(lean, 18)
    write(T, Ms, Hi[:1], res.action.name); scn.frame_set(F0)
    d = min_dist(hairskin, chL)
    print('SLEEP lean', lean, 'head-chain', round(float(d), 4))
    if d < 0.006:
        lean_ok = lean if d > 0.0005 else lean - 0.5
        break
Ms = sleep_pose(lean_ok, 18)
Ms[0] = fit_grip(Ms[0])
write(T, Ms, Hi[:1], res.action.name); scn.frame_set(F0)
print('SLEEP final lean', lean_ok, 'head-chain', round(float(min_dist(hairskin, chL)), 4))
for i in range(I_SLEEP, I_AWAKE):
    Mi[i] = Ms[0]

# ---- rubbing his left eye with the left hand (knuckles at the eye, small circles)
skinm = [o for o in imeshes if o.data.materials and 'Skin' in o.data.materials[0].name]
Mr = np.repeat(BASE[None], 1, 0)
head_pitch(T, Mr, Hi[:1], 0, -6)
Pr = mocap.target_fk(T, Mr, Hi[:1])[0]
hd = Pr[T.j('Head')]
fwdv = np.cross([0, 0, 1.0], lateral(T, Pr)) * -1
if fwdv[1] > 0:
    fwdv = -fwdv                                 # he faces -Y
lat = lateral(T, Pr)                             # toward his left (+X)
eye = hd + np.array([0, 0, 0.065]) + fwdv * 0.085 + lat * 0.033


def rub_pose(gap, phase):
    M = Mr.copy()
    c = eye + fwdv * gap + lat * 0.012 * math.cos(phase) + np.array([0, 0, 0.008 * math.sin(phase)])
    wr = c + fwdv * 0.05 + np.array([0, 0, -0.07])            # wrist below/in front of the knuckles
    sh = Pr[T.j('LeftArm')]
    M = hp.reach(T, M, Hi[:1], 'Left', wr, pole=sh + lat * 0.25 + fwdv * 0.2 + np.array([0, 0, -0.5]))
    M = hp.set_hand(T, M, 'Left', [0], (c - wr) / np.linalg.norm(c - wr), -fwdv * 0.3 + np.array([0, 0, 0.0]) - lat * 1.0)
    M = hp.curl(T, M, 'Left', [0], (80, 90, 70), thumb=(25, 40, 30))
    return M


gap_ok = 0.0
for gap in np.arange(0.0, 0.08, 0.005):
    Mt = rub_pose(gap, 0.0)
    write(T, Mt, Hi[:1], res.action.name); scn.frame_set(F0)
    glove = [o for o in imeshes if o.data.materials and o.data.materials[0].name == 'IdiotGloves']
    hand_objs = glove if glove else [o for o in imeshes if 'Body' in (o.data.materials[0].name if o.data.materials else '')]
    dmin = min(min_dist([o], s) for o in hand_objs for s in skinm)
    if dmin > 0.003:
        gap_ok = gap; break
print('RUB gap', gap_ok)
for j, i in enumerate(range(I_RUB, I_MORN)):
    Mi[i] = rub_pose(gap_ok + 0.004, j * 2 * math.pi / 8)[0]

# ---- morning: awake, he turns his head toward the worker
WORK_D = np.array([-1.04, -0.72])               # where the worker stops
ih = mocap.target_fk(T, BASE[None], Hi[:1])[0][T.j('Head')]
dw = np.array([WORK_D[0] - ih[0], WORK_D[1] - ih[1]])
yaw_w = math.degrees(math.atan2(np.cross([0, -1.0, 0], np.append(dw / np.linalg.norm(dw), 0))[2], np.dot([0, -1.0], dw / np.linalg.norm(dw))))
yaw_w = float(np.clip(yaw_w * 0.75, -50, 50))   # head 75 %, the eyes would do the rest
print('IDIOT yaw to worker', round(yaw_w, 1))
# (his head turn to the worker is done with hp.aim_head after she is built - owner rule: they look at each other)

# ---- SCREAM: head back a little, shoulders up, both hands leave the chains and wave in front
Pb = mocap.target_fk(T, BASE[None], Hi[:1])[0]
latb = lateral(T, Pb); fwdb = np.array([0, -1.0, 0])
Mscr = Mi.copy()
for i in range(I_SCR, N):
    k = i - I_SCR
    a = ramp(i, I_SCR, I_SCR + 5)
    head_pitch(T, Mscr, Hi, i, 16 * a)
    spine_pitch(T, Mscr, Hi, i, float(arg('--lean', 11)) * ramp(i, I_SCR - 2, I_SCR + 3))               # leans toward her as he screams (back clear of the back chains)
    for sd, sg in (('Left', 1), ('Right', -1)):
        pass
HAND_SUB = {sd: hp._subtree(T, T.j(sd + 'Hand')) for sd in ('Left', 'Right')}
FING_SUB = {sd: [k for k in HAND_SUB[sd] if k != T.j(sd + 'Hand')] for sd in ('Left', 'Right')}
for i in range(I_SCR, N):
    k = i - I_SCR
    o = ramp(i, I_SCR, I_SCR + 3)              # 1) fingers open, hand stays on the chain
    a = ramp(i, I_SCR + 4, I_SCR + 10)         # 2) hands come off forward/outward, then up and waving
    Pi = mocap.target_fk(T, Mscr[i:i + 1], Hi[i:i + 1])[0]
    sub = Mscr[i:i + 1].copy()
    for sd, sg, ph in (('Left', 1, 0.0), ('Right', -1, math.pi * 0.8)):
        sh = Pi[T.j(sd + 'Arm')]; out = grip[sd][1]
        wave = 2 * math.pi * 3.0 * k / FPS + ph
        tgt_up = sh + fwdb * 0.46 + latb * sg * (-0.065 + (0.035 if sd == 'Left' else 0.015) * math.sin(wave)) + np.array([0, 0, 0.05 + 0.07 * math.cos(wave)])
        cur = mocap.target_fk(T, Mi[i:i + 1], Hi[i:i + 1])[0][T.j(sd + 'Hand')]
        tgt = cur + (tgt_up - cur) * a + (fwdb * 0.14 * a + out * 0.07) * math.sin(math.pi * a)      # off the chain sideways first, then forward
        pole0 = sh + out * 0.5 + np.array([0, 0.3, -0.3])
        pole1 = sh + fwdb * 0.32 - latb * sg * 0.05 + np.array([0, 0, -0.6])
        g = sub.copy()
        g = hp.reach(T, g, Hi[i:i + 1], sd, tgt, pole=pole0 + (pole1 - pole0) * a)
        # open fingers in the grip orientation
        flat = hp.set_hand(T, g.copy(), sd, [0], np.array([0, -1.0, 0.05]), -out)
        flat = hp.curl(T, flat, sd, [0], (12, 16, 12), thumb=(10, 15, 10))
        g[0] = slerp_bones(g[0], flat[0], o, FING_SUB[sd])
        # hand turns to the raised/open orientation as it travels
        up = hp.set_hand(T, g.copy(), sd, [0], np.array([0, 0, 1.0]) + fwdb * 0.3, fwdb * 1.0)
        up = hp.curl(T, up, sd, [0], (12, 16, 12), thumb=(10, 15, 10))
        g[0] = slerp_bones(g[0], up[0], a, HAND_SUB[sd])
        sub = g
    Mscr[i] = sub[0]
Mi[I_SCR:] = Mscr[I_SCR:]
# ---- zero tolerance vs the chains: cloth/skin collision. Shrinkwrap (OUTSIDE mode) on his
#      meshes against the 4 chains pushes out ONLY vertices that would be inside a chain
#      (the jacket hem brushing a back chain while he flails); untouched everywhere else.
for o in imeshes:
    for c in SW['chains']:
        m = o.modifiers.new('ChainCollide', 'SHRINKWRAP')
        m.target = c; m.wrap_method = 'NEAREST_SURFACEPOINT'; m.wrap_mode = 'OUTSIDE'; m.offset = 0.0008
ires = res; ires.M = Mi; ires.hips = Hi; ires.frames = (F0, F1)
write(T, Mi, Hi, res.action.name)

# ---- soap gel on his hair (blobs sit ON the hair, follow the head)
scn.frame_set(F0 + I_AWAKE)
crown = Vector(tuple(cu.crown(imeshes)))
hairm = [o for o in imeshes if o.data.materials and 'Hair' in o.data.materials[0].name]
gel = cu.soap(crown + Vector((-0.01, -0.02, 0.10)), hairm)
bpy.data.objects.remove(gel[0], do_unlink=True); gel = gel[1:]
hb = T.bnames[T.j('Head')]
for o in gel:
    mw = o.matrix_world.copy()
    o.parent = iarm; o.parent_type = 'BONE'; o.parent_bone = hb
    bpy.context.view_layer.update()
    o.matrix_world = mw
print('GEL blobs', len(gel))

# ============================================================ the park worker
WK = chars.make_worker()
wroot, warm, wmeshes = WK
HEAD_W = 122.0                                  # faces him (128 deg) turned ~6 deg toward camera; path clears the A-frame leg
NW = N
wseq = mocap.Sequence(FPS)
wseq.add('walk', start=0.0, end=1.20, blend=0.3)
wseq.add('idle_still', start=0.5, blend=0.45)
wseq.add('idle_still', start=0.5, blend=0.45)
wroot.location = (0, 0, 0); bpy.context.view_layer.update()
wres = mocap.apply(warm, wseq, start_frame=WS, at=(0, 0), heading=HEAD_W)
disp = wres.hips[-1, :2] - wres.hips[0, :2]
start = WORK_D - (wres.hips[F1 - WS, :2] - wres.hips[0, :2])
wroot.location = (start[0], start[1], 0); bpy.context.view_layer.update()
wres = mocap.apply(warm, wseq, start_frame=WS, at=tuple(start), heading=HEAD_W)
WT = wres.T
nw = F1 - WS + 1
wres.M = wres.M[:nw].copy(); wres.hips = wres.hips[:nw].copy()
wres.M = hp.upright(WT, wres.M, wres.hips)
print('WORKER start', np.round(start, 2), 'end', np.round(wres.hips[-1, :2], 2), 'frames', len(wres.M))
WI = lambda t: F(t) - WS
W_RAISE0, W_RAISE1 = WI(14.25), WI(14.62)
W_FL0, W_FL1 = WI(14.66) + 6, WI(14.66) + 12    # flinch ~0.2 s after the scream
Mw = wres.M; Hw = wres.hips
# look at him (head turn + slightly down) once she is close
idh = mocap.target_fk(T, BASE[None], Hi[:1])[0][T.j('Head')]
Mraised = Mw.copy()
for i in range(len(Mw)):
    Pw = mocap.target_fk(WT, Mw[i:i + 1], Hw[i:i + 1])[0]
    lw = lateral(WT, Pw); fw = np.cross([0, 0, 1.0], lw) * -1
    hdir = np.array([math.sin(math.radians(HEAD_W)), -math.cos(math.radians(HEAD_W)), 0])
    if fw @ hdir < 0:
        fw = -fw
    # lean in a little toward him
    spine_pitch(WT, Mraised, Hw, i, 7)
    Pw = mocap.target_fk(WT, Mraised[i:i + 1], Hw[i:i + 1])[0]
    to_him = idh - Pw[WT.j('Head')]; to_him /= np.linalg.norm(to_him)
    Pw = mocap.target_fk(WT, Mraised[i:i + 1], Hw[i:i + 1])[0]
    # right hand: raised calmly at chest height, palm toward him, fingers up
    chest = Pw[WT.j('Spine2')]
    shR = Pw[WT.j('RightArm')]
    wr = chest + fw * 0.30 - lw * 0.12 + np.array([0, 0, -0.10])
    sub = hp.reach(WT, Mraised[i:i + 1], Hw[i:i + 1], 'Right', wr, pole=shR - lw * 0.4 + np.array([0, 0, -0.5]))
    sub = hp.set_hand(WT, sub, 'Right', [0], np.array([0, 0, 1.0]) + to_him * 0.15, to_him)
    sub = hp.curl(WT, sub, 'Right', [0], (8, 12, 8), thumb=(8, 10, 8))
    # left hand on her hip: back of the wrist out, fingers forward-down on the hip
    Pw = mocap.target_fk(WT, sub, Hw[i:i + 1])[0]
    hipL = Pw[WT.j('LeftUpLeg')]
    shL = Pw[WT.j('LeftArm')]
    wl = hipL + lw * 0.075 + np.array([0, 0, 0.085]) - fw * 0.02
    sub = hp.reach(WT, sub, Hw[i:i + 1], 'Left', wl, pole=shL + lw * 0.5 - fw * 0.25 + np.array([0, 0, -0.2]))
    sub = hp.set_hand(WT, sub, 'Left', [0], fw * 0.5 + np.array([0, 0, -1.0]), -lw)
    sub = hp.curl(WT, sub, 'Left', [0], (25, 35, 25), thumb=(15, 20, 15))
    Mraised[i] = sub[0]
up_bones = sorted(set(hp._subtree(WT, WT.j('Spine'))))
Mout = Mw.copy()
for i in range(len(Mw)):
    w = ramp(i, W_RAISE0, W_RAISE1)
    if w > 0:
        Mout[i] = slerp_bones(Mw[i], Mraised[i], w, up_bones)
# flinch: pulls back (upper body back, head back, quick shoulder jump), raised hand pulls in a bit
for i in range(W_FL0, len(Mw)):
    a = ramp(i, W_FL0, W_FL1)
    jump = math.sin(min(1.0, (i - W_FL0) / 8.0) * math.pi)
    spine_pitch(WT, Mout, Hw, i, -10 * a)
    for sd in ('Left', 'Right'):
        hp.shrug(WT, Mout, Hw, sd, [i], 9 * jump)
wres.M = Mout
print('WORKER posed-hips error m', round(float(hp.write_exact(wres, WS)), 4))
wres.frames = (WS, F1)
# feet ON the ground every frame: lowest point of her body = mulch top (+1 mm), smoothed
wbody = mocap.body_meshes(warm)
for it in range(3):
    dz = np.zeros(len(wres.hips))
    for k in range(len(dz)):
        scn.frame_set(WS + k)
        dz[k] = 0.005 - mesh_pts(wbody)[:, 2].min()
    dzs = np.convolve(np.pad(dz, 1, mode='edge'), [0.25, 0.5, 0.25], 'valid')
    wres.hips[:, 2] += dzs
    print('WORKER posed-hips error m', round(float(hp.write_exact(wres, WS)), 4))
    print('WORKER ground fix', it, round(float(np.abs(dz).max()), 4))
# ---- owner rule: they LOOK AT EACH OTHER (eyes = head bone + 7 cm), handpose.aim_head
Pw_all = mocap.target_fk(WT, wres.M, wres.hips)
w_eyes = Pw_all[:, WT.j('Head')] + np.array([0, 0, 0.07])
tg = np.repeat(w_eyes[:1], N, 0); tg[I_WS:] = w_eyes[:N - I_WS]
wts = np.array([ramp(i, I_LOOK0, I_LOOK1) if i >= I_MORN else 0.0 for i in range(N)])
Mi = hp.aim_head(T, Mi, Hi, tg, weights=wts)
res.M = Mi; ires.M = Mi
write(T, Mi, Hi, res.action.name)
i_eyes = mocap.target_fk(T, Mi, Hi)[I_WS:, T.j('Head')] + np.array([0, 0, 0.07])
wres.M = hp.aim_head(WT, wres.M, wres.hips, i_eyes[:len(wres.M)], weights=np.array([ramp(k, 0, 8) for k in range(len(wres.M))]))
print('WORKER posed-hips error m', round(float(hp.write_exact(wres, WS)), 4))


def face_err(TT, M, hips, f, target):
    P = mocap.target_fk(TT, M[f:f + 1], hips[f:f + 1])[0]; hb = TT.j('Head')
    f0 = np.cross(TT.H[TT.j('LeftUpLeg')] - TT.H[TT.j('RightUpLeg')], [0, 0, 1.0]); f0[2] = 0; f0 /= np.linalg.norm(f0)
    face = (M[f, hb] @ TT.R[hb].T) @ f0; d = target - (P[hb] + [0, 0, 0.07]); d /= np.linalg.norm(d)
    return round(math.degrees(math.acos(np.clip(face @ d, -1, 1))), 1)


for t in (14.0, 14.4, 14.7, 15.0, 15.5):
    i = L(t); k = i - I_WS
    print('GAZE', t, 'idiot->worker err deg', face_err(T, Mi, Hi, i, w_eyes[k]), 'worker->idiot err deg', face_err(WT, wres.M, wres.hips, k, i_eyes[k]))
# hidden during the time-lapse
for o in [warm] + wmeshes + [c for c in bpy.data.objects if c.name.startswith('Cap')]:
    for fr, v in ((F0, False), (WS, True)):
        o.hide_render = not v; o.keyframe_insert('hide_render', frame=fr)
        o.hide_viewport = not v; o.keyframe_insert('hide_viewport', frame=fr)

# ============================================================ light: evening -> night -> sunrise -> morning
w = bpy.data.worlds.new('SkyTL'); scn.world = w; w.use_nodes = True
nt = w.node_tree; Nn = nt.nodes; Ln = nt.links
for n in list(Nn):
    Nn.remove(n)
out = Nn.new('ShaderNodeOutputWorld')
e1 = Nn.new('ShaderNodeTexEnvironment'); e1.image = bpy.data.images.load(os.path.join(props.PH, 'evening_road_01_puresky.exr'), check_existing=True)
e2 = Nn.new('ShaderNodeTexEnvironment'); e2.image = bpy.data.images.load(os.path.join(props.PH, 'kloofendal_48d_partly_cloudy_puresky.exr'), check_existing=True)
b1 = Nn.new('ShaderNodeBackground'); b2 = Nn.new('ShaderNodeBackground'); mx = Nn.new('ShaderNodeMixShader')
Ln.new(e1.outputs['Color'], b1.inputs['Color']); Ln.new(e2.outputs['Color'], b2.inputs['Color'])
Ln.new(b1.outputs[0], mx.inputs[1]); Ln.new(b2.outputs[0], mx.inputs[2]); Ln.new(mx.outputs[0], out.inputs['Surface'])
sun = info['sun']
lamp_lights = []
for Lp in info['lamps']:
    p = Vector(Lp.location) + Vector((0, 0, 3.55))
    ld = bpy.data.lights.new('Lamp', 'POINT'); ld.color = (1.0, 0.72, 0.42); ld.shadow_soft_size = 0.15
    lo = bpy.data.objects.new('LampLight', ld); scn.collection.objects.link(lo); lo.location = p
    lamp_lights.append(ld)
D = math.radians
LIGHT = [  # time, sky1 str, sky2 str, mix, sun energy, sun color, sun rot, lamp energy
    (12.20, 0.90, 0.0, 0.0, 2.2, (1.0, 0.72, 0.45), (D(76), 0, D(-120)), 0),
    (12.32, 0.90, 0.0, 0.0, 2.2, (1.0, 0.72, 0.45), (D(76), 0, D(-120)), 0),
    (12.50, 0.07, 0.0, 0.0, 0.45, (0.55, 0.68, 1.0), (D(50), 0, D(30)), 320),
    (12.80, 0.07, 0.0, 0.0, 0.45, (0.55, 0.68, 1.0), (D(50), 0, D(30)), 320),
    (12.95, 0.40, 0.0, 0.0, 1.4, (1.0, 0.62, 0.38), (D(80), 0, D(-150)), 0),
    (13.08, 0.40, 0.3, 0.3, 2.2, (1.0, 0.80, 0.62), (D(66), 0, D(-147)), 0),
    (13.20, 0.0, 1.0, 1.0, 3.6, (1.0, 0.95, 0.88), (D(48), 0, D(-140)), 0),
]
for t, s1, s2, m, se, sc, sr, le in LIGHT:
    fr = F(t)
    b1.inputs['Strength'].default_value = s1; b1.inputs['Strength'].keyframe_insert('default_value', frame=fr)
    b2.inputs['Strength'].default_value = s2; b2.inputs['Strength'].keyframe_insert('default_value', frame=fr)
    mx.inputs[0].default_value = m; mx.inputs[0].keyframe_insert('default_value', frame=fr)
    sun.data.energy = se; sun.data.keyframe_insert('energy', frame=fr)
    sun.data.color = sc; sun.data.keyframe_insert('color', frame=fr)
    sun.rotation_euler = sr; sun.keyframe_insert('rotation_euler', frame=fr)
    for ld in lamp_lights:
        ld.energy = le; ld.keyframe_insert('energy', frame=fr)

# ============================================================ camera
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.sensor_fit = 'VERTICAL'
tgt = bpy.data.objects.new('CamTgt', None); scn.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
k12, k15, k18 = CAMS['12.20'], CAMS['15.80'], CAMS['18.50']
KEYS = [
    (12.20, Vector(k12['loc']), Vector(k12['target']), k12['lens']),
    (13.20, Vector(k12['loc']), Vector(k12['target']), k12['lens']),          # locked (time-lapse is in full morning light by 13.20)
    (13.85, Vector((2.00, -3.70, 1.45)), Vector((-0.55, -0.40, 1.00)), 24),    # glide left/out: reveals the worker walking in    # eases out: both of them
    (15.80, Vector(k15['loc']), Vector(k15['target']), k15['lens']),
    (18.50, Vector(k18['loc']), Vector(k18['target']), k18['lens']),          # beyond the range: keeps moving at 15.80
]
for t, loc, tg, lens in KEYS:
    fr = F(t)
    cam.location = loc; cam.keyframe_insert('location', frame=fr)
    tgt.location = tg; tgt.keyframe_insert('location', frame=fr)
    cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=fr)
for o in (cam, tgt, cam.data):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
        fc.keyframe_points[0].interpolation = 'CONSTANT'            # locked 12.20 -> 13.50
        kp = fc.keyframe_points[3]                                   # 15.80: smooth through, not clamped
        kp.handle_left_type = kp.handle_right_type = 'AUTO'

# worker on screen when the voice says "park worker" (13.60)?
from bpy_extras.object_utils import world_to_camera_view
scn.render.resolution_y = int(arg('--res', 960)); scn.render.resolution_x = scn.render.resolution_y * 9 // 16
for fr in range(F(13.30), F(13.70)):
    scn.frame_set(fr)
    Pw = mocap.target_fk(WT, wres.M[fr - WS:fr - WS + 1], wres.hips[fr - WS:fr - WS + 1])[0]
    vs = [world_to_camera_view(scn, cam, Vector(tuple(Pw[WT.j(b)]))) for b in ('Head', 'Hips', 'LeftArm', 'RightArm')]
    print('WORKER SCREEN', fr, [(round(v.x, 2), round(v.y, 2)) for v in vs])
# ============================================================ checks
if '--check' in args:
    obst = [SW['seat']] + SW['chains']
    print('CHECK idiot')
    rep = mocap.check(iarm, ires, obstacles=obst, verbose=False)
    print('IDIOT', {k: v for k, v in rep.items() if v})
    print('CHECK worker')
    repw = mocap.check(warm, wres, obstacles=obst + list(SW['frame']), verbose=False)
    print('WORKER', {k: v for k, v in repw.items() if v})
    # body-to-body clearance + idiot arms vs chains, every frame
    from mathutils.bvhtree import BVHTree
    worst_cw = 9; worst_ii = 9; worst_ch = 9; wfl = []; badch = {}
    ibody = [o for o in imeshes]
    for fr in range(F0, F1 + 1):
        scn.frame_set(fr)
        if fr >= WS:
            A = mesh_pts(ibody); B = mesh_pts(wmeshes)
            from scipy.spatial import cKDTree as KD
            dd, ii = KD(A).query(B); j = int(dd.argmin()); dmin = dd[j]
            if dmin < worst_cw:
                worst_cw = dmin; wcf = (fr, np.round(A[ii[j]], 3), np.round(B[j], 3))
        Pf = mocap.target_fk(T, Mi[fr - F0:fr - F0 + 1], Hi[fr - F0:fr - F0 + 1])[0]
        Ab = mesh_pts(imeshes)
        gripping = False          # grips are fitted (>= 0); hands are checked too
        hands = [Pf[T.j('LeftHand')], Pf[T.j('RightHand')]]
        if gripping:
            keep = np.all([np.linalg.norm(Ab - h, axis=1) > 0.13 for h in hands], axis=0); Ab = Ab[keep]
        if fr == F0 + I_RUB:
            keep = np.linalg.norm(Ab - hands[0], axis=1) > 0.13
        for c in SW['chains']:
            dg = bpy.context.evaluated_depsgraph_get(); e = c.evaluated_get(dg); tree = BVHTree.FromObject(e, dg)
            mw = np.array(e.matrix_world); mwi = np.linalg.inv(mw)
            lo, hi = props._world_pts(c).min(0) - 0.03, props._world_pts(c).max(0) + 0.03
            Q = Ab[np.all((Ab > lo) & (Ab < hi), axis=1)]
            for q in Q:
                dd = hp._signed(tree, mwi, mw, q)
                if dd < -0.0003:
                    badch.setdefault(fr, []).append((c.name[-3:], np.round(q, 3).tolist(), round(dd * 1000, 1)))
                if dd < worst_ch:
                    worst_ch = dd; wf = (fr, c.name, np.round(q, 3))
        if fr >= WS:
            wz = mesh_pts(wmeshes)[:, 2].min()
            wfl.append(round(float(wz) * 100, 1))
    fr_tr = []
    for o in SW['frame']:
        dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg)
        fr_tr.append((BVHTree.FromObject(e, dg), np.linalg.inv(np.array(e.matrix_world)), np.array(e.matrix_world)))
    wmin = 9
    for fr in range(WS, F1 + 1, 2):
        scn.frame_set(fr); Bp = mesh_pts(wmeshes)[::3]
        for tr, mi, mw in fr_tr:
            for q in Bp:
                ql = mi[:3, :3] @ q + mi[:3, 3]
                hit = tr.find_nearest(Vector(ql), 0.3)
                if hit[0] is not None:
                    wmin = min(wmin, (Vector(ql) - hit[0]).length * np.linalg.norm(mw[:3, 0]))
    print('WORKER vs swing frame min unsigned distance m', round(float(wmin), 3))
    print('WORKER-IDIOT min distance m', round(float(worst_cw), 3), 'at', wcf)
    print('WORKER lowest point per frame (cm)', wfl)
    for k_, v_ in badch.items():
        print('CHAINPEN', k_, len(v_), sorted(v_, key=lambda x: x[2])[:2])
    print('IDIOT body (not gripping hands) vs chains worst signed m', round(float(worst_ch), 4), 'at', wf if worst_ch < 9 else None)

# ============================================================ render
scn.render.engine = 'CYCLES'; scn.cycles.samples = int(arg('--samples', 8)); scn.cycles.use_denoising = True
scn.cycles.device = 'CPU'; scn.render.use_persistent_data = True
res_y = int(arg('--res', 960)); scn.render.resolution_y = res_y; scn.render.resolution_x = res_y * 9 // 16
scn.view_settings.view_transform = 'AgX'; scn.render.use_motion_blur = False
scn.cycles.max_bounces = 4; scn.cycles.diffuse_bounces = 2; scn.cycles.glossy_bounces = 2; scn.cycles.transmission_bounces = 4
if arg('--save'):
    bpy.ops.wm.save_as_mainfile(filepath=arg('--save'))
if arg('--gripcams'):          # UPDATES 2026-11-29 #6: close-ups of the chain grip, 3 angles
    outd = arg('--out', '/tmp/b89'); os.makedirs(outd, exist_ok=True)
    fr = int(arg('--gripcams')); scn.frame_set(fr)
    for o in (cam, tgt):
        o.animation_data_clear()
    cam.data.animation_data_clear(); cam.data.lens = 50
    hp_ = mocap.target_fk(T, Mi[fr - F0:fr - F0 + 1], Hi[fr - F0:fr - F0 + 1])[0]
    for sd in ('Left', 'Right'):
        c = Vector(tuple(grip[sd][0])) + Vector((0, -0.07, 0.0))
        sx = 1 if sd == 'Left' else -1
        for nm, off in (('front', (0.12 * sx, -0.45, 0.06)), ('side', (0.45 * sx, -0.05, 0.08)), ('inside', (-0.30 * sx, -0.30, 0.15))):
            cam.location = c + Vector(off); tgt.location = c
            scn.render.filepath = f'{outd}/grip_{sd}_{nm}_{fr}.png'; bpy.ops.render.render(write_still=True)
if arg('--frames'):
    outd = arg('--out', '/tmp/b89'); os.makedirs(outd, exist_ok=True)
    for fr in map(int, arg('--frames').split(',')):
        scn.frame_set(fr); scn.render.filepath = f'{outd}/t{fr:04d}.png'; bpy.ops.render.render(write_still=True)
if arg('--render'):
    s, e = map(int, arg('--render', n=2))
    outd = arg('--out', '/tmp/b89'); os.makedirs(outd, exist_ok=True)
    for fr in range(s, e + 1):
        scn.frame_set(fr)
        scn.render.filepath = f'{outd}/f{fr:04d}.png'
        if not os.path.exists(scn.render.filepath):
            bpy.ops.render.render(write_still=True)
