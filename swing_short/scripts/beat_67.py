"""swing_short beats 6-7 (9.10-12.20 s = frames 274-367): the 3 friends walk away
on the path (one looks back over his shoulder and waves), then the idiot alone,
wedged in the bucket swing: shoulders drop, head lowers, he wiggles (the swing
jiggles), gives up; slow push in. One continuous camera from the cams.json 9.10
key to the 12.20 key.
  python beat_67.py -- [--render START END] [--frames a,b] [--samples N] [--out DIR] [--check] [--save f.blend]
Frame = round(t*30)+1, 30 fps."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(HERE + '/../..')
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
import chars, props, park, mocap, handpose as hp
import closeups as cu

FPS = 30
# RE-TIME 2026-11-29: the owner-approved staging was authored on the old 9.10-12.20 s timeline.
# It now plays in 8.10-10.90 s (frames 244-328): every story time below is on the OLD timeline
# and F() maps it to the new frame (uniform speed-up S = 3.1/2.8; mocap clips play at speed S).
S_OLD0, S_NEW0, S = 9.10, 8.10, 3.1 / 2.8
def F(t): return int(round(S_NEW0 * FPS)) + 1 + int(round((t - S_OLD0) / S * FPS))
def TOLD(i): return S_OLD0 + i * S / FPS        # old-timeline time of local frame index i
F0, F1 = F(9.10), F(12.20)          # 244 .. 328
N = F1 - F0 + 1

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None, n=1):
    if k in args:
        i = args.index(k); return args[i + 1:i + 1 + n] if n > 1 else args[i + 1]
    return d

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = FPS; scn.frame_start = F0; scn.frame_end = F1
info = park.build(light='evening', ambulance=False)
SW = info['swing']
CAMS = json.load(open(os.path.join(HERE, 'cams.json')))


def ease(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def li(t):           # local index of a time
    return F(t) - F0


def write(res):
    """turned rigs: posed hips must equal res.hips (mocap.apply quirk) -> write_exact"""
    e = hp.write_exact(res, F0)
    if e > 0.002:
        print('WARN posed hips off by', round(e, 4))


def lateral(T, P, f):
    l = P[f, T.j('LeftUpLeg')] - P[f, T.j('RightUpLeg')]; l[2] = 0
    return l / (np.linalg.norm(l) + 1e-9)


def rot_sub(T, M, bone, f, R):
    for k in hp._subtree(T, T.j(bone)):
        M[f, k] = R @ M[f, k]


# =========================================================== the idiot, wedged (as closeups.wedged)
def build_wedged():
    a = chars.make_idiot()
    root, arm, meshes = a
    root.location = (0, 0, 0); bpy.context.view_layer.update()
    seq = mocap.Sequence(fps=30); seq.add('get_up_from_chair', end=0.8)
    res = mocap.apply(arm, seq, at=(0, 0), heading=0, plant_feet=False, start_frame=F0)
    T = res.T
    res.M = hp.upright(T, res.M, res.hips)
    mocap.write_action(T, res.M, res.hips, F0, res.action.name)
    P = mocap.target_fk(T, res.M, res.hips)
    f = int(np.argmin(res.hips[:, 2]))
    scn.frame_set(F0 + f)
    hip = P[f, T.j('Hips')]
    jeans = [o for o in meshes if o.data.materials and o.data.materials[0].name == 'IdiotJeans']
    jp = cu.body_pts(jeans)
    near = jp[(jp[:, 2] < hip[2] + 0.02) & (jp[:, 1] > hip[1] - 0.10)]
    butt_z = near[:, 2].min(); hw = near[:, 0].max() - near[:, 0].min()
    d_b = 0.44                                  # beat 4-5 v2 seat (continuity at 8.10)
    holes = [(P[f, T.j(sd + 'UpLeg')], P[f, T.j(sd + 'Leg')]) for sd in ('Left', 'Right')]
    w = hw + 2 * 0.014 + 0.064
    seat_bottom = butt_z - 0.014 - 0.002 - 0.008
    top = SW['top']
    dx, dy = top.x - hip[0], top.y - 0.02 - hip[1]
    off = np.array([dx, dy, 0.42 - seat_bottom])
    hl = []
    for h0, k0 in holes:
        h0 = h0 + off; k0 = k0 + off
        y_wall = top.y - d_b * 0.42
        t = (y_wall - h0[1]) / (k0[1] - h0[1]); p = h0 + t * (k0 - h0)
        v = k0 - h0; tilt = math.degrees(math.atan2(-v[1], -v[2]))
        hl.append((p[0] - top.x, p[2] - 0.42, tilt))
    props.BUCKET['h_back'] = 0.32; props.BUCKET['h_front'] = 0.15
    print('SEATARGS', w, d_b, hl)
    seat = props.bucket_seat(color=SW['color'], w=w, d=d_b, holes=hl, leg_r=0.13)
    props.hang_seat(SW, seat, 0.42)
    bpy.context.view_layer.update()
    # static seated pose on every frame of the segment
    Mf = res.M[f].copy()
    _Rl = mocap.rot_axis(np.array([1.0, 0, 0]), math.radians(8))     # sits 8 deg forward (as beat 4-5)
    for _k in hp._subtree(T, T.j('Spine')):
        Mf[_k] = _Rl @ Mf[_k]
    M = np.repeat(Mf[None], N, 0).copy()
    hips = np.repeat((res.hips[f] + off)[None], N, 0).copy()
    res.M, res.hips = M, hips
    res.frames = (F0, F1)
    # grips on the two front chains (as wedged())
    grips = []
    for sd, ch in zip(('Left', 'Right'), cu._front_chains(SW)):
        p0 = np.array(ch.matrix_world.translation); d = np.array(ch.matrix_world.to_3x3() @ Vector((0, 0, -1)))
        tz = 1.02; t = (p0[2] - tz) / max(-d[2], 1e-6); g = p0 + d * t
        out = np.array([np.sign(g[0] - hips[0, 0]), 0, 0])
        grips.append((sd, g - out * 0.036 - np.array([0, -1.0, 0.15]) / np.linalg.norm([0, -1.0, 0.15]) * 0.075, out))   # chain across the palm at the finger roots (link half-width 1.2 cm + skin 1.4 cm)
    return root, arm, meshes, res, grips, seat


root_i, arm_i, mesh_i, RI, GRIPS, SEAT = build_wedged()
T = RI.T
# ---- acting on top of the seated mocap pose
t_sad0, t_sad1 = 10.55, 11.05          # shoulders drop + head lowers (after the camera is back on him)
t_wig0, t_wig1 = 11.15, 11.85          # wiggle (tries to get out)
t_give = 11.95                         # gives up: settles lower
for i in range(N):
    t = TOLD(i)
    P = mocap.target_fk(T, RI.M[i:i + 1], RI.hips[i:i + 1])
    l = lateral(T, P, 0)
    sad = float(ease((t - t_sad0) / (t_sad1 - t_sad0)))
    give = float(ease((t - t_give) / 0.25))
    breath = math.sin(2 * math.pi * (t - 9.1) / 3.6)               # slow breathing, ~3.6 s
    wig = float(ease((t - t_wig0) / 0.15) * ease((t_wig1 - t) / 0.15))
    # spine: slump forward a little when sad (chest down), small extra on giving up
    fw = 5.0 * sad + 2.0 * give
    for b, sh in (('Spine1', 0.5), ('Spine2', 0.5)):
        rot_sub(T, RI.M, b, i, mocap.rot_axis(l, math.radians(fw * sh)))
    # wiggle: torso twists left/right (hips are locked in the bucket), 2.2 Hz
    tw = 4.5 * wig * math.sin(2 * math.pi * 2.2 * (t - t_wig0))
    for b, sh in (('Spine', 0.3), ('Spine1', 0.35), ('Spine2', 0.35)):
        rot_sub(T, RI.M, b, i, mocap.rot_axis(np.array([0, 0, 1.0]), math.radians(tw * sh)))
    RI.M[i:i + 1] = hp.shrug(T, RI.M[i:i + 1], RI.hips[i:i + 1], 'Left', [0], -7.0 * sad + 0.8 * breath + 1.0 * wig * abs(math.sin(2 * math.pi * 2.2 * (t - t_wig0))))
    RI.M[i:i + 1] = hp.shrug(T, RI.M[i:i + 1], RI.hips[i:i + 1], 'Right', [0], -7.0 * sad + 0.8 * breath + 1.0 * wig * abs(math.sin(2 * math.pi * 2.2 * (t - t_wig0))))
    # head: lowers slightly (never hangs, never sideways); looks after the friends while they leave
    RI.M[i:i + 1] = hp.tilt_head_back(T, RI.M[i:i + 1], RI.hips[i:i + 1], [0], -(10.0 * sad + 4.0 * give) + 4.0 * wig)
# boots clear the mulch (seated in the swing the feet hang just above the ground)
Pl = mocap.target_fk(T, RI.M, RI.hips)
for sd in ('Left', 'Right'):
    RI.M = mocap.leg_ik(T, RI.M, RI.hips, sd, Pl[:, T.j(sd + 'Foot')] + np.array([0, 0, 0.035]))
# hands stay wrapped around the chains on every frame
Fr = range(N)
P0 = mocap.target_fk(T, RI.M, RI.hips)
for sd, wrist, out in GRIPS:
    sh = P0[:, T.j(sd + 'Arm')]
    RI.M = hp.reach(T, RI.M, RI.hips, sd, wrist, pole=sh + out * (0.65 if sd == 'Left' else 0.50) + np.array([0, -0.15, -0.55]))
    RI.M = hp.set_hand(T, RI.M, sd, Fr, np.array([0, -1.0, 0.15]), out)   # fingers forward around the chain, palm onto it, thumb up
    RI.M = hp.curl(T, RI.M, sd, Fr, (60, 70, 50), thumb=(20, 40, 30))
mocap.write_action(T, RI.M, RI.hips, F0, RI.action.name)
root_i.location = (0, 0, 0)
# the whole swing (chains, bucket, him) hangs from the pivot: he moves with it
piv = SW['pivot']
PIV_REST_INV = piv.matrix_world.inverted()
root_i.parent = piv; root_i.matrix_parent_inverse = piv.matrix_world.inverted()
# swing jiggles with the wiggle (small pendulum about the beam), then settles
for i in range(-2, N + 3):
    t = TOLD(i)
    a = 0.0
    if t > t_wig0:
        dt = t - t_wig0
        drive = float(ease(dt / 0.2)) * (1.0 if t < t_wig1 else math.exp(-(t - t_wig1) / 0.35))
        a = 2.6 * drive * math.sin(2 * math.pi * 1.1 * dt)       # pendulum ~1.1 Hz for 1.76 m chains
    piv.rotation_euler = (math.radians(a), 0, 0); piv.keyframe_insert('rotation_euler', frame=F0 + i)

# =========================================================== the friends walk away
WALK_DIR = np.array([-0.86, -0.51]); WALK_DIR /= np.linalg.norm(WALK_DIR)
def heading_of(d):
    return math.degrees(math.atan2(d[0], -d[1]))


def friend(maker, at, face_pt, delay, end_pt, name):
    root, arm, meshes = maker()
    root.location = (at[0], at[1], 0); bpy.context.view_layer.update()
    h0 = heading_of(np.asarray(face_pt[:2]) - np.asarray(at))
    d = np.asarray(end_pt) - np.asarray(at); h1 = heading_of(d)
    turn = ((h1 - h0 + 180) % 360) - 180
    seq = mocap.Sequence(FPS)
    seq.add('idle_still', start=2.0, end=2.0 + 0.25 + delay, speed=S)
    seq.add('walk_casual', start=0.0, blend=0.5, turn=turn, speed=S)
    seq.add('walk_casual', start=0.5, blend=0.4, speed=S)
    res = mocap.apply(arm, seq, at=tuple(at), heading=h0, start_frame=F0)
    res.M = res.M[:N].copy(); res.hips = res.hips[:N].copy()
    res.M = hp.upright(res.T, res.M, res.hips)
    res.frames = (F0, F1)
    return root, arm, meshes, res


face = np.array([0.0, -0.1, 1.0])
# owner rule: the 3 friends stay side by side (~0.65 m apart), all face the idiot first, then
# turn and walk away on parallel lanes toward the path (never crossing). Row centred on
# friend 1's spot (0.9,-1.3); the brief's friend-3 spot (1.9,-2.3) is inside the 9.10 camera.
WD = np.array([-0.45, -0.89]); WD /= np.linalg.norm(WD); NR = np.array([WD[1] * -1, WD[0]])   # row axis
NR = np.array([0.89, -0.45]); NR /= np.linalg.norm(NR)
P1 = np.array([0.90, -1.30]); P3 = P1 - 1.10 * NR + 0.40 * WD; P2 = P1 + 0.75 * NR      # f3 a step ahead: clear of the idiot's boots
FR1 = friend(lambda: chars.make_friend_teen(0), tuple(P1), face, 0.00, tuple(P1 + 4.5 * WD), 'f1')
FR2 = friend(chars.make_friend_girl, tuple(P2), face, 0.10, tuple(P2 + 4.5 * WD), 'f2')
FR3 = friend(lambda: chars.make_friend_teen(1), tuple(P3), face, 0.05, tuple(P3 + 4.5 * WD), 'f3')

# friend 1 looks back over his right shoulder and waves (wave mocap layered on the right arm)
R1 = FR1[3]; T1 = R1.T
wseq = mocap.Sequence(FPS); wseq.add('wave', start=0.0)
tmp_root, tmp_arm, tmp_meshes = chars.make_friend_teen(0)
tmp_root.location = (30, 30, 0); bpy.context.view_layer.update()
RW = mocap.apply(tmp_arm, wseq, at=(30, 30), heading=0, plant_feet=False)
for o in [tmp_root, tmp_arm] + list(tmp_meshes):
    o.hide_render = True; o.hide_viewport = True
PW = mocap.target_fk(RW.T, RW.M, RW.hips)
hz = PW[:, RW.T.j('RightHand'), 2] - PW[:, RW.T.j('Head'), 2]
up = np.nonzero(hz > -0.05)[0]
w0 = int(up[0]) if len(up) else 40
print('WAVE hand-up frames', len(up), 'first', w0)
tl0, tl1 = 9.70, 10.55          # look back + wave window
# which shoulder does he look back over? the side the idiot is on (+1 = his left)
_P1 = mocap.target_fk(T1, R1.M, R1.hips); _im = li(10.1)
_fw = np.cross(_P1[_im, T1.j('LeftUpLeg')] - _P1[_im, T1.j('RightUpLeg')], [0, 0, 1.0]); _fw[2] = 0
_d = np.array([0, -0.1, 1.0]) - _P1[_im, T1.j('Head')]; _d[2] = 0
LSIDE = 1.0 if np.cross(_fw, _d)[2] > 0 else -1.0
print('LOOK side', LSIDE)
s2 = T1.j('Spine2')
for i in range(N):
    t = TOLD(i)
    wgt = float(ease((t - tl0) / 0.3) * ease((tl1 - t) / 0.3))
    if wgt <= 0:
        continue
    # eyes -> head -> shoulders: chest twists 25 deg, neck+head 65 deg toward the swing (to his right)
    for b, deg in (('Spine1', 12), ('Spine2', 18)):
        rot_sub(T1, R1.M, b, i, mocap.rot_axis(np.array([0, 0, 1.0]), math.radians(LSIDE * deg * wgt)))
    k = min(w0 + int((t - tl0) * FPS), len(RW.M) - 1)
    # the wave clip waves to the front: turn it 30 deg to his right so he waves back toward the swing
    Rrel = mocap.rot_axis(np.array([0, 0, 1.0]), math.radians(LSIDE * 30 * wgt)) @ R1.M[i, s2] @ RW.M[k, RW.T.j('Spine2')].T
    for b in hp._subtree(T1, T1.j('RightShoulder')):
        tgt = Rrel @ RW.M[k, b]
        R1.M[i, b] = mocap.slerp_mats(R1.M[i:i + 1, b], tgt[None], np.array([[wgt]]))[0]
# friend 1 looks back at the idiot's eyes while he waves (owner rule: people look at each other)
Pid = mocap.target_fk(T, RI.M, RI.hips)
eyes_i = Pid[:, T.j('Head')] + np.array([0, 0, 0.07])
wl = np.array([float(ease((TOLD(i) - tl0 + 0.05) / 0.3) * ease((tl1 - TOLD(i)) / 0.3)) for i in range(N)])
for _ in range(1):
    R1.M = hp.aim_head(T1, R1.M, R1.hips, eyes_i, weights=wl, max_yaw=75)
# the idiot watches his friends leave (eyes on the group), then looks down again
heads = np.mean([mocap.target_fk(X[3].T, X[3].M, X[3].hips)[:, X[3].T.j('Head')] for X in (FR1, FR2, FR3)], 0) + np.array([0, 0, 0.07])
wi = np.array([float(ease((TOLD(i) - 9.30) / 0.4) * (1 - ease((TOLD(i) - 10.35) / 0.45))) for i in range(N)])
for _ in range(1):
    RI.M = hp.aim_head(T, RI.M, RI.hips, heads, weights=wi, max_yaw=70)
for sd, wrist, out in GRIPS:          # hands back on the chains after the head/neck change
    shp = mocap.target_fk(T, RI.M, RI.hips)[:, T.j(sd + 'Arm')]
    RI.M = hp.reach(T, RI.M, RI.hips, sd, wrist, pole=shp + out * (0.65 if sd == 'Left' else 0.50) + np.array([0, -0.15, -0.55]))
    RI.M = hp.set_hand(T, RI.M, sd, Fr, np.array([0, -1.0, 0.15]), out)   # fingers forward around the chain, palm onto it, thumb up
    RI.M = hp.curl(T, RI.M, sd, Fr, (12, 15, 10), thumb=(10, 15, 10))     # open, then auto-grip
# AUTO-GRIP (UPDATES 2026-11-29): on the first frame (swing at rest) the palm goes onto the chain,
# then every finger curls joint by joint until it touches the chain (<= 1.5 mm), never through it.
# The fitted hand (wrist + fingers) is used on every frame; the swing/chains move him rigidly.
mocap.write_action(T, RI.M, RI.hips, F0, RI.action.name)
piv.rotation_euler = (0, 0, 0); scn.frame_set(F0); bpy.context.view_layer.update()
OPEN = {sd: RI.M[0].copy() for sd in ('Left', 'Right')}
one = type('R', (), {})(); one.T = T; one.M = RI.M[0:1].copy(); one.hips = RI.hips[0:1].copy(); one.action = RI.action
wr1 = lambda: mocap.write_action(T, one.M, one.hips, F0, RI.action.name)
CHN = dict(zip(('Left', 'Right'), cu._front_chains(SW)))
GRIPFIT = {}
for sd, wrist, out in GRIPS:
    d = hp.fit_hold(T, one, sd, CHN[sd], -out, F0, wr1, max_iter=4, clearance=0.0015)
    # real power grip: knuckle / middle / tip joints close in ratio ~0.75 : 1.0 : 0.6 (not equal),
    # each finger stops the step before it would touch the chain (<= 1.5 mm, never inside)
    # restore the open fingers (fit_hold's equal-step curl left them hooked), then close them
    # with a fixed bend axis (the hand's knuckle line) in real power-grip proportions
    hidx = T.j(sd + 'Hand')
    for k in hp._subtree(T, hidx):
        if k != hidx:
            one.M[0, k] = OPEN[sd][k]
    wr1()
    _tr = [hp._bvh(CHN[sd])]
    _sets = hp._finger_vertex_sets(mocap.body_meshes(T.arm), sd)
    d0, n0 = hp.rest_palm(T, sd)
    Rh = one.M[0, hidx] @ T.R[hidx].T
    ax_w = Rh @ np.cross(d0, n0); ax_w /= np.linalg.norm(ax_w)      # rotating d0 about it by + moves it toward n0
    for fg, rat in (('Index', (3.0, 4.0, 2.4)), ('Middle', (3.0, 4.0, 2.4)), ('Ring', (3.0, 4.0, 2.4)), ('Pinky', (3.0, 4.0, 2.4))):
        tot = 0
        while tot < 25:
            old_ = one.M.copy()
            for k in range(3):
                b_ = T.j(f'{sd}Hand{fg}{k + 1}')
                if b_ is None:
                    continue
                Rk = mocap.rot_axis(ax_w, math.radians(rat[k]))
                for q in hp._subtree(T, b_):
                    one.M[0, q] = Rk @ one.M[0, q]
            wr1(); scn.frame_set(F0)
            pts = [hp._eval_verts(o, sv.get(fg, [])) for o, sv in _sets if sv.get(fg)]
            dd = min((hp._depth_all(_tr, q) for q in pts), default=1.0)
            if dd < 0.005:
                one.M = old_; wr1(); break
            tot += 1
        print('  curl', sd, fg, 'steps', int(tot))
    # any part still touching inside (thumb / palm edge): open that finger, or move the hand out
    for it_ in range(30):
        scn.frame_set(F0)
        parts = {}
        for o, sv in _sets:
            for key, idx in sv.items():
                if idx:
                    parts[key] = min(parts.get(key, 1.0), hp._depth_all(_tr, hp._eval_verts(o, idx)))
        bad = {k: v for k, v in parts.items() if v < 0.004}
        if not bad:
            break
        if it_ == 0:
            print('  inside before fix', sd, {k: round(v * 1000, 2) for k, v in bad.items()})
        for key in bad:
            if key in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb'):
                for k in range(3):
                    b_ = T.j(f'{sd}Hand{key}{k + 1}')
                    if b_ is not None:
                        Rk = mocap.rot_axis(ax_w, math.radians(-2.0))
                        for q in hp._subtree(T, b_):
                            one.M[0, q] = Rk @ one.M[0, q]
            else:
                Pq_ = mocap.target_fk(T, one.M, one.hips)[0]
                one.M = hp.reach(T, one.M, one.hips, sd, Pq_[hidx] - out * 0.001)
        wr1()
    # triangle-exact: open the thumb (and any finger) until NO glove triangle overlaps the chain
    from mathutils.bvhtree import BVHTree as _BT
    def _tris(o):
        dg_ = bpy.context.evaluated_depsgraph_get(); eo = o.evaluated_get(dg_); me = eo.to_mesh(); mw = eo.matrix_world
        vs = [mw @ v.co for v in me.vertices]; ps = [tuple(pl.vertices) for pl in me.polygons]; eo.to_mesh_clear()
        return _BT.FromPolygons(vs, ps)
    for it2 in range(40):
        scn.frame_set(F0)
        ct_ = _tris(CHN[sd]); hit = set()
        for o in mocap.body_meshes(T.arm):
            for i_, _ in _tris(o).overlap(ct_):
                v_ = o.data.vertices[o.data.polygons[i_].vertices[0]]
                if len(v_.groups):
                    hit.add(mocap.canonical(o.vertex_groups[max(v_.groups, key=lambda e: e.weight).group].name))
        if not hit:
            break
        if it2 == 0:
            print('  tri-overlap', sd, sorted(hit))
        moved = False
        for fg in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky'):
            if any(h_.startswith(sd + 'Hand' + fg) for h_ in hit):
                for k in range(3):
                    b_ = T.j(f'{sd}Hand{fg}{k + 1}')
                    if b_ is not None:
                        Rk = mocap.rot_axis(ax_w, math.radians(-3.0))
                        for q in hp._subtree(T, b_):
                            one.M[0, q] = Rk @ one.M[0, q]
                moved = True
        if not moved:
            Pq_ = mocap.target_fk(T, one.M, one.hips)[0]
            one.M = hp.reach(T, one.M, one.hips, sd, Pq_[hidx] - out * 0.002)
        wr1()
    scn.frame_set(F0)
    allidx = [(o, sum(sv.values(), [])) for o, sv in _sets]
    d = min(hp._depth_all(_tr, hp._eval_verts(o, idx)) for o, idx in allidx if idx)
    GRIPFIT[sd] = round(float(d), 4); print('GRIPCHAIN', sd, GRIPFIT[sd])
    if '--gripdbg' in args:
        Pq = mocap.target_fk(T, one.M, one.hips)[0]; h_ = T.j(sd + 'Hand')
        pp, pn = hp.palm_point(T, one.M, one.hips, sd, 0)
        from mathutils.bvhtree import BVHTree
        tr, mwi, mw = hp._bvh(CHN[sd]); loc = tr.find_nearest(Vector(tuple(mwi[:3, :3] @ pp + mwi[:3, 3])))[0]
        cpt = mw[:3, :3] @ np.array(loc) + mw[:3, 3]
        hd = one.M[0, h_] @ T.R[h_].T @ hp.rest_palm(T, sd)[0]
        print('  palm pt', np.round(pp, 3), 'palm n', np.round(pn, 2), 'chain nearest', np.round(cpt, 3), 'rel', np.round(cpt - Pq[h_], 3), 'along fingers', round(float((cpt - Pq[h_]) @ hd), 3))
        for fg in ('Index', 'Middle', 'Pinky', 'Thumb'):
            ks = [T.j(f'{sd}Hand{fg}{i}') for i in (1, 2, 3)]
            ang = [round(math.degrees(math.acos(np.clip((one.M[0, k] @ T.R[k].T @ (T.H[T.j(f'{sd}Hand{fg}{i+1}') if i < 3 else T.H[k]] - T.H[k] if i < 3 else hd)) @ hd / (np.linalg.norm(T.H[T.j(f'{sd}Hand{fg}{i+1}')] - T.H[k]) if i < 3 else 1), -1, 1))), 0) for i, k in zip((1, 2, 3), ks)]
            print('  ', fg, 'seg angle vs hand dir', ang)
Pone = mocap.target_fk(T, one.M, one.hips)[0]
for sd, wrist, out in GRIPS:
    h = T.j(sd + 'Hand')
    shp = mocap.target_fk(T, RI.M, RI.hips)[:, T.j(sd + 'Arm')]
    _wg = np.array([float(ease((TOLD(i) - t_wig0 + 0.15) / 0.2) * ease((t_wig1 + 0.25 - TOLD(i)) / 0.2)) for i in range(N)])
    _fac = (0.65 + 0.25 * _wg if sd == 'Left' else 0.50 + 0.0 * _wg)[:, None]      # left elbow eases out during the wiggle
    RI.M = hp.reach(T, RI.M, RI.hips, sd, np.repeat(Pone[h][None], N, 0), pole=shp + out * _fac + np.array([0, -0.15, -0.55]))
    for k in hp._subtree(T, h):
        RI.M[:, k] = one.M[0, k]
mocap.write_action(T, RI.M, RI.hips, F0, RI.action.name)     # heading 0: not turned, posed == FK
# bucket fits around HIM (his hips/legs never move relative to it): every bucket vertex closer than
# 8 mm to (or inside) his jeans/jacket is pushed out along their surface normal, and the push is
# spread smoothly over 3 cm so the 1.4 cm wall keeps its thickness (leg holes widen, back/floor give way)
piv.rotation_euler = (0, 0, 0); scn.frame_set(F0); bpy.context.view_layer.update()
def _fit_seat(seat, bodies, clear=0.008, spread=0.03, passes=4):
    from mathutils.kdtree import KDTree
    mw = seat.matrix_world; mwi = mw.inverted()
    for ps in range(passes):
        trs = [hp._bvh(o) for o in bodies]
        V = np.array([tuple(mw @ v.co) for v in seat.data.vertices])
        disp = np.zeros_like(V); need = 0
        for i, p_ in enumerate(V):
            best = None
            for tree, a_, b_ in trs:
                lp = a_[:3, :3] @ p_ + a_[:3, 3]
                loc, nrm, _, dist = tree.find_nearest(Vector(tuple(lp)))
                if loc is None or dist > clear + 0.01:
                    continue
                wl = b_[:3, :3] @ np.array(loc) + b_[:3, 3]; wn = b_[:3, :3] @ np.array(nrm); wn /= np.linalg.norm(wn) + 1e-9
                sd = float((p_ - wl) @ wn)
                if sd < clear and (best is None or sd < best[0]):
                    best = (sd, wn)
            if best is not None:
                disp[i] = best[1] * (clear - best[0] + 0.001); need += 1
        if need == 0:
            return ps
        kd = KDTree(len(V))
        for i, p_ in enumerate(V):
            kd.insert(p_, i)
        kd.balance()
        out = np.zeros_like(V); idx = np.nonzero(np.linalg.norm(disp, axis=1) > 0)[0]
        for i in idx:
            for co, j, dd in kd.find_range(V[i], spread):
                w_ = 1.0 - dd / spread
                cand = disp[i] * w_
                if np.linalg.norm(cand) > np.linalg.norm(out[j]):
                    out[j] = cand
        for j, v in enumerate(seat.data.vertices):
            v.co = mwi @ Vector(tuple(V[j] + out[j]))
        seat.data.update(); bpy.context.view_layer.update()
        print('  FITSEAT pass', ps, 'vertices pushed', need, 'max push mm', round(float(np.linalg.norm(disp, axis=1).max() * 1000), 1))
    return passes
def _seat_tri_fix(seat, bodies, step=0.006, spread=0.025, iters=45):
    """triangle-exact: while any bucket triangle overlaps his jeans/jacket, push the vertices of those
    bucket triangles away from the body (along the body normal at the nearest point), spread smoothly"""
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    for it in range(iters):
        dg = bpy.context.evaluated_depsgraph_get()
        mw = seat.matrix_world; mwi = mw.inverted()
        V = np.array([tuple(mw @ v.co) for v in seat.data.vertices])
        st = BVHTree.FromPolygons([Vector(tuple(p_)) for p_ in V], [tuple(pl.vertices) for pl in seat.data.polygons])
        hitv = set(); n_ov = 0
        trees = []
        for o in bodies:
            eo = o.evaluated_get(dg); me = eo.to_mesh(); m2 = eo.matrix_world
            vs = [m2 @ v.co for v in me.vertices]; ps = [tuple(pl.vertices) for pl in me.polygons]; eo.to_mesh_clear()
            bt = BVHTree.FromPolygons(vs, ps); trees.append(bt)
            ov = st.overlap(bt); n_ov += len(ov)
            for si, _ in ov:
                hitv.update(seat.data.polygons[si].vertices)
        print('  SEATTRI iter', it, 'overlaps', n_ov)
        if n_ov == 0:
            return 0
        disp = np.zeros_like(V)
        for i in hitv:
            best = None
            for bt in trees:
                loc, nrm, _, dist = bt.find_nearest(Vector(tuple(V[i])))
                if loc is not None and (best is None or dist < best[2]):
                    best = (np.array(loc), np.array(nrm), dist)
            n_ = best[1] / (np.linalg.norm(best[1]) + 1e-9)
            disp[i] = n_ * step
        kd = KDTree(len(V))
        for i, p_ in enumerate(V):
            kd.insert(p_, i)
        kd.balance()
        out = np.zeros_like(V)
        for i in hitv:
            for co, j, dd in kd.find_range(V[i], spread):
                cand = disp[i] * (1.0 - dd / spread)
                if np.linalg.norm(cand) > np.linalg.norm(out[j]):
                    out[j] = cand
        for j, v in enumerate(seat.data.vertices):
            v.co = mwi @ Vector(tuple(V[j] + out[j]))
        seat.data.update(); bpy.context.view_layer.update()
    return n_ov
_seat_tri_fix(SEAT, [o for o in mesh_i if o.name in ('Object_13', 'Object_17')])
# wedged recipe (closeups.wedged): jacket hem tucked into the bucket + Shrinkwrap OUTSIDE on jeans/jacket
# (Shrinkwrap keep_outside dropped: the bucket is fitted to him instead, it fought the fitted rim)
# confetti continuity from beats 4-5 (frame 244): grass pieces stay put, pieces on him follow his bones
import confetti
piv.rotation_euler = (0, 0, 0); scn.frame_set(F0); bpy.context.view_layer.update()
CONF = confetti.load(os.path.join(REPO, 'swing_short/parts/confetti_810.json'), arm_i, pivot=piv)
print('CONFETTI loaded', len(CONF) if CONF is not None else None)
# pieces on his curved body: lift each one along the body normal until its lowest corner is >= 1 mm off
# every surface (checked on the first frame here, on every frame in --confscan; extra lift from that scan)
def _conf_lift(pieces, frames, clear=0.001, cap=0.015):
    """triangle-exact: on each listed frame, a body piece that overlaps (or is within 1 mm of) his meshes
    is moved out along the body normal at its centre (normal oriented toward the piece's side), 0.5 mm
    steps, never more than 1.5 cm in total; bone-parented, so the lift stays with him"""
    from mathutils.bvhtree import BVHTree
    lifted = {}
    for f in frames:
        scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        bts = []
        for o in mesh_i:
            eo = o.evaluated_get(dg); me = eo.to_mesh(); m2 = eo.matrix_world
            bts.append(BVHTree.FromPolygons([m2 @ v.co for v in me.vertices], [tuple(pl.vertices) for pl in me.polygons])); eo.to_mesh_clear()
        for c in pieces:
            for it in range(int(cap / 0.0005)):
                m2 = c.matrix_world
                vs = [m2 @ v.co for v in c.data.vertices]
                ct = BVHTree.FromPolygons(vs, [tuple(pl.vertices) for pl in c.data.polygons])
                hit = any(ct.overlap(bt) for bt in bts)
                cen = sum(vs, Vector()) / len(vs)
                near = None
                for bt in bts:
                    r = bt.find_nearest(cen)
                    if r[0] is not None and (near is None or r[3] < near[3]):
                        near = r
                mind = min(min((bt.find_nearest(v)[3] for v in vs if bt.find_nearest(v)[0] is not None), default=1) for bt in bts)
                if not hit and mind >= clear:
                    break
                if lifted.get(c.name, 0) >= cap:
                    break
                n_ = (cen - near[0]).normalized() if (cen - near[0]).length > 1e-5 else near[1].normalized()
                c.matrix_world = Matrix.Translation(n_ * 0.0005) @ c.matrix_world
                bpy.context.view_layer.update()
                lifted[c.name] = lifted.get(c.name, 0) + 0.0005
    return lifted
BODYCONF = [o for o in CONF if o.parent is arm_i]
# pieces resting on the swing (chains/bucket): snap so the closest corner is 1.0 mm off the surface
def _swing_snap(pieces, gap=0.001):
    scn.frame_set(F0); bpy.context.view_layer.update()
    trs = [hp._bvh(o) for o in [SEAT] + list(SW['chains'])]
    out = {}
    for c in pieces:
        for it in range(10):
            mw = np.array(c.matrix_world); V = np.array([tuple(v.co) for v in c.data.vertices]) @ mw[:3, :3].T + mw[:3, 3]
            best = None
            for q in V:
                for t, a_, b_ in trs:
                    r = t.find_nearest(Vector(tuple(a_[:3, :3] @ q + a_[:3, 3])))
                    if r[0] is not None:
                        wl = b_[:3, :3] @ np.array(r[0]) + b_[:3, 3]; d = float(np.linalg.norm(q - wl))
                        if best is None or d < best[0]:
                            best = (d, q, wl)
            if abs(best[0] - gap) < 0.0003:
                break
            mv = (best[2] - best[1]) / (best[0] + 1e-9) * (best[0] - gap)
            c.matrix_world = Matrix.Translation(Vector(tuple(mv))) @ c.matrix_world; bpy.context.view_layer.update()
            out[c.name] = out.get(c.name, 0) + float(np.linalg.norm(mv))
    return out
print('SWINGSNAP', {k: round(v * 1000, 2) for k, v in _swing_snap([o for o in CONF if o.parent is piv]).items()})
def _conf_settle(pieces, gap=0.0015):
    """re-attach each body piece to the bone that drives the surface under it, and set it down so its
    lowest corner sits 1.5 mm off that surface (no floating, no cutting in)"""
    scn.frame_set(F0); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    from mathutils.kdtree import KDTree
    meshes = mocap.body_meshes(arm_i); data = []
    for o in meshes:
        eo = o.evaluated_get(dg); me = eo.to_mesh(); m2 = eo.matrix_world
        g = {x.index: x.name for x in o.vertex_groups}
        for v, ev in zip(o.data.vertices, me.vertices):
            bn = g.get(max(v.groups, key=lambda e: e.weight).group) if len(v.groups) else None
            data.append((m2 @ ev.co, bn))
        eo.to_mesh_clear()
    kd = KDTree(len(data))
    for i, (co, _) in enumerate(data):
        kd.insert(co, i)
    kd.balance()
    trs = [hp._bvh(o) for o in meshes]
    moved = 0
    for c in pieces:
        mwc = c.matrix_world.copy()
        cen = mwc @ (sum((v.co for v in c.data.vertices), Vector()) / len(c.data.vertices))
        co, i, _ = kd.find(cen)
        bn = data[i][1]
        if bn and bn in arm_i.pose.bones and bn != c.parent_bone:
            c.parent_bone = bn; bpy.context.view_layer.update(); c.matrix_world = mwc; bpy.context.view_layer.update()
        for it in range(40):
            mw = np.array(c.matrix_world); V = np.array([tuple(v.co) for v in c.data.vertices]) @ mw[:3, :3].T + mw[:3, 3]
            near = None
            for tree, a_, b_ in trs:
                r = tree.find_nearest(Vector(tuple(a_[:3, :3] @ V.mean(0) + a_[:3, 3])))
                if r[0] is not None and (near is None or r[3] < near[0]):
                    wl = b_[:3, :3] @ np.array(r[0]) + b_[:3, 3]; near = (r[3], wl)
            n_ = V.mean(0) - near[1]; n_ /= np.linalg.norm(n_) + 1e-9
            low = float(min((V - near[1]) @ n_))          # lowest corner height above the surface point along n
            if abs(low - gap) < 0.0005:
                break
            c.matrix_world = Matrix.Translation(Vector(tuple(n_ * (gap - low)))) @ c.matrix_world
            bpy.context.view_layer.update(); moved += 1
    return moved
print('CONFSETTLE moves', _conf_settle(BODYCONF))
_lf = _conf_lift(BODYCONF, list(range(F0, F1 + 1, 2)))
print('CONFLIFT pieces lifted', len(_lf), 'max mm', round(max(_lf.values()) * 1000, 2) if _lf else 0, {k: round(v * 1000, 1) for k, v in _lf.items()})
piv.rotation_euler = (0, 0, 0); scn.frame_set(F0); bpy.context.view_layer.update()
for X in (FR1, FR2, FR3):
    write(X[3])
    mocap.fix_floor(X[1], X[3])
    write(X[3])

# =========================================================== camera
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.sensor_fit = 'VERTICAL'
tgt = bpy.data.objects.new('CamTgt', None); scn.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'


def group_c(t):
    i = min(max(li(t), 0), N - 1)
    return np.mean([X[3].hips[i] for X in (FR1, FR2, FR3)], 0)


Pf = mocap.target_fk(T, RI.M, RI.hips)
face_pt = Vector(tuple(Pf[li(11.3), T.j('Head')])) + Vector((0, -0.04, 0.05))
k9, k12 = CAMS['8.10'], CAMS['10.90']
_fc = np.array(face_pt); _dk = np.array(k12['loc']) - _fc; _dk /= np.linalg.norm(_dk)   # face -> 12.20 key direction
LOC_KEYS = [
    (9.10, Vector(k9['loc']), k9['lens']),
    (9.75, Vector((2.55, -1.55, 1.85)), 26),      # moves up beside the swing, pans with the friends
    (10.40, Vector((3.20, -0.90, 2.20)), 22),     # right behind them, by the swing: the waving friend looks back toward us
    (10.50, Vector((2.85, -1.90, 2.05)), 16),     # wide for an instant while panning: friends and him both in frame
    (10.90, Vector(tuple(_fc + 2.2 * _dk)), 34),  # glide down to him (swing frame + him in frame)
    (11.75, Vector(tuple(_fc + 1.75 * _dk)), 38), # slow push in, tight on his face
    (12.20, Vector(k12['loc']), k12['lens']),     # quick smooth ease out to the boundary key
]
pre = (9.10 - 0.65, LOC_KEYS[0][1] + (LOC_KEYS[0][1] - LOC_KEYS[1][1]) * 0.01, LOC_KEYS[0][2])
post = (12.20 + 1.25, LOC_KEYS[-1][1] + (LOC_KEYS[-1][1] - LOC_KEYS[-2][1]) * 0.04, LOC_KEYS[-1][2])   # eases into the locked time-lapse key
for t, loc, lens in [pre] + LOC_KEYS + [post]:
    f = F(t)
    cam.location = loc; cam.keyframe_insert('location', frame=f)
    cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
for o in (cam, cam.data):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO'
        fc.update()
# land softly on the 12.20 key (the time-lapse after it is a locked camera): flat handles there
for o in (cam, cam.data):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) == F1:
                kp.handle_left_type = kp.handle_right_type = 'FREE'
                kp.handle_left = (kp.co.x - 4, kp.co.y); kp.handle_right = (kp.co.x + 4, kp.co.y)
        fc.update()
# aim: 9.10 key target -> follows the group (smoothed centroid) -> his face -> 12.20 key target
gc = np.array([group_c(TOLD(i)) for i in range(N)])
from mocap import smooth
gc = smooth(gc, 4.0)
t9, t12 = np.array(k9['target']), np.array(k12['target'])
fp = np.array(face_pt) + np.array([0, 0, -0.10])
for i in range(-3, N + 4):
    t = TOLD(i)
    g = gc[min(max(i, 0), N - 1)] + np.array([0, 0, 0.05])
    w1 = float(ease((t - 9.10) / 0.55)); w2 = float(ease((t - 10.22) / 0.36))
    x3 = float(np.clip((t - 11.75) / 0.45, 0, 1)); w3 = x3 * x3 * (3 - 2 * x3) * 0.6 + x3 * 0.4   # still moving at 12.20
    p = t9 * (1 - w1) + g * w1
    p = p * (1 - w2) + fp * w2
    p = p * (1 - w3) + t12 * w3
    if t < 9.10:
        p = t9 + (t9 - (t9 * 0.97 + gc[0] * 0.03)) * 0      # before the segment: hold the key
    tgt.location = tuple(p); tgt.keyframe_insert('location', frame=F0 + i)
for fc in tgt.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'LINEAR'

# =========================================================== render settings
scn.render.engine = 'CYCLES'; scn.cycles.samples = int(arg('--samples', 8)); scn.cycles.use_denoising = True
scn.cycles.device = 'CPU'; scn.render.use_persistent_data = True
res_y = int(arg('--res', 960)); scn.render.resolution_y = res_y; scn.render.resolution_x = res_y * 9 // 16
scn.view_settings.view_transform = 'AgX'; scn.render.use_motion_blur = False
scn.cycles.max_bounces = 4; scn.cycles.diffuse_bounces = 2; scn.cycles.glossy_bounces = 2; scn.cycles.transmission_bounces = 4
if arg('--save'):
    bpy.ops.wm.save_as_mainfile(filepath=arg('--save'))

# =========================================================== checks
if '--check' in args:
    from bpy_extras.object_utils import world_to_camera_view
    print('CAM key check 9.10 / 12.20:')
    for t in (9.10, 12.20):
        scn.frame_set(F(t)); k = CAMS[{9.10: '8.10', 12.20: '10.90'}[t]]
        print('  ', t, np.round(np.array(cam.matrix_world.translation) - k['loc'], 4), np.round(np.array(tgt.matrix_world.translation) - k['target'], 4), round(cam.data.lens - k['lens'], 3))
    sp = []
    for f in (F0, F0 + 1, F1 - 1, F1):
        scn.frame_set(f); sp.append(np.array(cam.matrix_world.translation))
    print('  cam speed m/frame at start / end:', round(float(np.linalg.norm(sp[1] - sp[0])), 4), round(float(np.linalg.norm(sp[3] - sp[2])), 4))
    frame_objs = list(SW['frame'])
    for nm, X in (('friend1', FR1), ('friend2', FR2), ('friend3', FR3)):
        print('CHECK', nm); mocap.check(X[1], X[3], obstacles=frame_objs + [SEAT] + list(SW['chains']), every=2)
    print('CHECK idiot'); rep = mocap.check(arm_i, RI, obstacles=list(SW['chains']), every=2)
    # people-to-people distance (joint capsules) every frame
    Ps = {nm: mocap.target_fk(X[3].T, X[3].M, X[3].hips) for nm, X in (('f1', FR1), ('f2', FR2), ('f3', FR3))}
    Ps['idiot'] = Pf
    names = list(Ps); worst = {}
    for i in range(N):
        for a_ in range(len(names)):
            for b_ in range(a_ + 1, len(names)):
                A_, B_ = Ps[names[a_]][i], Ps[names[b_]][i]
                d = np.linalg.norm(A_[:, None] - B_[None], axis=2).min()
                key = names[a_] + '-' + names[b_]
                if d < worst.get(key, (9, 0))[0]:
                    worst[key] = (d, F0 + i)
    cd = 9
    for i in range(N):
        scn.frame_set(F0 + i); cp = np.array(cam.matrix_world.translation)
        for nm in ('f1', 'f2', 'f3'):
            cd = min(cd, float(np.linalg.norm(Ps[nm][i] - cp, axis=1).min()))
    print('MIN camera-to-friend distance (m):', round(cd, 2))
    print('MIN joint distance between people (m):', {k: (round(float(v[0]), 2), v[1]) for k, v in worst.items()})
    # hands on chains: wrist-to-grip distance with the swing moving
    for sd, wrist, out in GRIPS:
        dmax = 0
        for f in range(F0, F1 + 1, 3):
            scn.frame_set(f)
            pb = arm_i.pose.bones[[b.name for b in arm_i.pose.bones if mocap.canonical(b.name) == sd + 'Hand'][0]]
            wpos = np.array(arm_i.matrix_world @ pb.head)
            gw = np.array(piv.matrix_world @ PIV_REST_INV @ Vector(tuple(wrist)))
            dmax = max(dmax, float(np.linalg.norm(wpos - gw)))
        print('HAND', sd, 'max wrist offset from chain grip (m)', round(dmax, 4))
    for f in (F0, F(9.7), F(10.3), F(10.9), F(11.5), F1):
        scn.frame_set(f)
        vis = []
        for nm, X in (('f1', FR1), ('f2', FR2), ('f3', FR3)):
            hpw = Vector(tuple(X[3].hips[f - F0]))
            v = world_to_camera_view(scn, cam, hpw)
            vis.append((nm, round(v.x, 2), round(v.y, 2), round(v.z, 1)))
        print('SCREEN', f, vis)

if arg('--frames'):
    out = arg('--out', '/tmp/b67'); os.makedirs(out, exist_ok=True)
    for f in map(int, arg('--frames').split(',')):
        scn.frame_set(f); scn.render.filepath = f'{out}/t{f:04d}.png'; bpy.ops.render.render(write_still=True)
if arg('--render'):
    s, e = map(int, arg('--render', n=2))
    out = arg('--out', '/tmp/b67'); os.makedirs(out, exist_ok=True)
    for f in range(s, e + 1):
        scn.frame_set(f)
        scn.render.filepath = f'{out}/f{f:04d}.png'
        if not os.path.exists(scn.render.filepath):
            bpy.ops.render.render(write_still=True)
if '--paths' in args:
    print('FACE', [round(heading_of(np.asarray(face[:2]) - p), 0) for p in (P1, P2, P3)])
    for nm, X in (('f1', FR1), ('f2', FR2), ('f3', FR3)):
        print('PATH', nm, [tuple(np.round(X[3].hips[i, :2], 2)) for i in range(0, N, 10)])
    co = []
    for o in SW['frame']:
        dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
        c = np.array([e.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear(); co.append(c)
    co = np.concatenate(co); s = co[(co[:, 2] < 0.15)]
    print('FRAME feet xy', np.unique(np.round(s[:, :2], 1), axis=0).tolist())
if '--clear' in args:
    # unsigned clearance between each friend's skinned mesh and the swing-frame meshes
    from mathutils.bvhtree import BVHTree
    for nm, X in (('f1', FR1), ('f2', FR2), ('f3', FR3)):
        meshes = mocap.body_meshes(X[1]); dmin = (9, 0)
        for f in range(F0, F0 + 40, 2):
            scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            pts = mocap._eval_points(meshes, dg, step=4)
            for o in SW['frame']:
                tr = BVHTree.FromObject(o.evaluated_get(dg), dg); mwi = o.matrix_world.inverted()
                for q in pts[::3]:
                    r = tr.find_nearest(mwi @ Vector(tuple(q)))
                    if r[0] is not None and r[3] < dmin[0]:
                        dmin = (r[3], f)
        print('CLEAR', nm, 'min distance to swing frame (m)', round(dmin[0], 3), 'at frame', dmin[1])
if '--who' in args:
    PA = {nm: (X[3].T, mocap.target_fk(X[3].T, X[3].M, X[3].hips)) for nm, X in (('f1', FR1), ('f2', FR2), ('f3', FR3))}
    for a_, b_, f in (('f1', 'f3', 296), ('f1', 'f2', 291)):
        (Ta, A_), (Tb, B_) = PA[a_], PA[b_]; i = f - F0
        D = np.linalg.norm(A_[i][:, None] - B_[i][None], axis=2); ia, ib = np.unravel_index(D.argmin(), D.shape)
        print('WHO', a_, Ta.bnames[ia], b_, Tb.bnames[ib], round(float(D.min()), 3), 'hips', round(float(np.linalg.norm(A_[i, Ta.j('Hips')] - B_[i, Tb.j('Hips')])), 2))

if '--meshcheck' in args:
    # every check on the EVALUATED (skinned, posed) meshes
    from mathutils.kdtree import KDTree
    people = {'idiot': arm_i, 'f1': FR1[1], 'f2': FR2[1], 'f3': FR3[1]}
    pm = {k: mocap.body_meshes(a) for k, a in people.items()}
    worst = {}; hips_err = {}
    for nm, X in (('f1', FR1), ('f2', FR2), ('f3', FR3)):
        hb = X[1].pose.bones[X[3].T.bnames[X[3].T.j('Hips')]]; e = 0
        for f in range(F0, F1 + 1, 5):
            scn.frame_set(f); e = max(e, float(np.linalg.norm(np.array(X[1].matrix_world @ hb.head) - X[3].hips[f - F0])))
        hips_err[nm] = round(e * 100, 2)
    print('MESH posed-vs-planned hips max (cm):', hips_err)
    gap = {'Left': [9, -9], 'Right': [9, -9]}
    sets = {sd: hp._finger_vertex_sets(pm['idiot'], sd) for sd in ('Left', 'Right')}
    for f in range(F0, F1 + 1, 2):
        scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        P = {k: mocap._eval_points(v, dg, step=3) for k, v in pm.items()}
        trees = {}
        for k, pts in P.items():
            kd = KDTree(len(pts))
            for i, q in enumerate(pts): kd.insert(q, i)
            kd.balance(); trees[k] = kd
        ks = list(P)
        for a_ in range(len(ks)):
            for b_ in range(a_ + 1, len(ks)):
                A_, B_ = ks[a_], ks[b_]
                d = min(trees[B_].find(tuple(q))[2] for q in P[A_][::2])
                key = A_ + '-' + B_
                if d < worst.get(key, (9, 0))[0]: worst[key] = (d, f)
        for sd in ('Left', 'Right'):
            tr = [hp._bvh(CHN[sd])]
            allidx = [(o, sum(sv.values(), [])) for o, sv in sets[sd]]
            d = min(hp._depth_all(tr, hp._eval_verts(o, idx)) for o, idx in allidx if idx)
            gap[sd][0] = min(gap[sd][0], d); gap[sd][1] = max(gap[sd][1], d)
    from mathutils.bvhtree import BVHTree
    def _wt(o, dg):
        eo = o.evaluated_get(dg); me = eo.to_mesh(); mw = eo.matrix_world
        vs = [mw @ v.co for v in me.vertices]; ps = [tuple(pl.vertices) for pl in me.polygons]; eo.to_mesh_clear()
        return BVHTree.FromPolygons(vs, ps)
    ovl = {}
    for f in range(F0, F1 + 1):
        scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        bt = [(o.name, _wt(o, dg)) for o in pm['idiot']]
        for ch in SW['chains'] + [SEAT]:
            ct = _wt(ch, dg)
            for n_, t_ in bt:
                ol_ = t_.overlap(ct); k_ = len(ol_)
                if k_ and f == F0:
                    ob_ = [o for o in pm['idiot'] if o.name == n_][0]
                    mats = {}
                    for i_, _ in ol_:
                        pl_ = ob_.data.polygons[i_]
                        vv_ = ob_.data.vertices[pl_.vertices[0]]
                        gi_ = max(vv_.groups, key=lambda e: e.weight).group if len(vv_.groups) else -1
                        mn_ = ob_.vertex_groups[gi_].name if gi_ >= 0 else '?'
                        mats[mn_] = mats.get(mn_, 0) + 1
                    print('  OVL', ch.name, n_, mats)
                if k_:
                    e_ = ovl.setdefault(ch.name + ' x ' + n_, [0, 0, []]); e_[0] += 1; e_[1] = max(e_[1], k_); e_[2].append(f)
    print('MESH chain-vs-idiot overlapping frames (frames, max tris):', {k: (v[0], v[1], v[2][:6]) for k, v in ovl.items()} or 'NONE')
    print('MESH min body-to-body distance (cm, frame):', {k: (round(v[0] * 100, 1), v[1]) for k, v in worst.items()})
    print('MESH hand-to-chain closest point per frame (cm; <0 = inside): min', {k: round(v[0] * 100, 2) for k, v in gap.items()}, 'max', {k: round(v[1] * 100, 2) for k, v in gap.items()})
if '--gripstills' in args:
    out = arg('--out', '/tmp/b67'); os.makedirs(out, exist_ok=True)
    scn.camera = None
    gc_ = bpy.data.objects.new('GripCam', bpy.data.cameras.new('GripCam')); scn.collection.objects.link(gc_); scn.camera = gc_
    gc_.data.lens = 50
    scn.frame_set(F(11.0))
    for sd in ('Left', 'Right'):
        pb = arm_i.pose.bones[[b.name for b in arm_i.pose.bones if mocap.canonical(b.name) == sd + 'Hand'][0]]
        c = arm_i.matrix_world @ pb.head
        for nm_, off in (('front', Vector((0, -0.45, 0.05))), ('side', Vector((0.45 if sd == 'Left' else -0.45, -0.05, 0.05))), ('top', Vector((0.0, -0.15, 0.45)))):
            gc_.location = c + off
            gc_.rotation_euler = (c - gc_.location).to_track_quat('-Z', 'Y').to_euler()
            scn.render.filepath = f'{out}/grip_{sd}_{nm_}.png'; bpy.ops.render.render(write_still=True)
if '--bonedbg' in args:
    scn.frame_set(F0)
    for sd in ('Left',):
        for b in ('Hand', 'HandMiddle1', 'HandMiddle2', 'HandMiddle3', 'HandIndex1', 'HandPinky1', 'HandThumb1', 'HandThumb3'):
            pb = [x for x in arm_i.pose.bones if mocap.canonical(x.name) == sd + b][0]
            print('BONE', b, np.round(np.array(arm_i.matrix_world @ pb.head), 3), 'tail', np.round(np.array(arm_i.matrix_world @ pb.tail), 3))
    print('CHAIN pt', GRIPS[0])
if '--confcheck' in args:
    from mathutils.bvhtree import BVHTree
    for f in (F0, F(10.5), F1):
        scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        trs = [hp._bvh(o) for o in mocap.body_meshes(arm_i)]
        ds = []
        for o in CONF:
            if o.parent is arm_i:
                p = np.array(o.matrix_world.translation)
                ds.append(min(abs(hp._signed(t, a, b, p)) for t, a, b in trs))
        print('CONF body pieces', len(ds), 'frame', f, 'dist to body surface cm: max', round(max(ds) * 100, 2), 'mean', round(float(np.mean(ds)) * 100, 2))

if '--screen' in args:
    from bpy_extras.object_utils import world_to_camera_view
    hb = [b for b in arm_i.pose.bones if mocap.canonical(b.name) == 'Head'][0]
    for f in range(F0, F0 + 50):
        scn.frame_set(f)
        v = world_to_camera_view(scn, cam, arm_i.matrix_world @ hb.head)
        g = world_to_camera_view(scn, cam, Vector(tuple(np.mean([X[3].hips[f - F0] for X in (FR1, FR2, FR3)], 0))))
        print('SCR', f, 'idiot', round(v.x, 2), round(v.y, 2), 'group', round(g.x, 2), round(g.y, 2))
    sp = []
    for f in range(F0, F0 + 6):
        scn.frame_set(f); sp.append(np.array(cam.matrix_world.translation))
    print('SPEED first frames m/frame', [round(float(np.linalg.norm(sp[i + 1] - sp[i])), 4) for i in range(5)])
if '--seatdbg' in args:
    from mathutils.bvhtree import BVHTree
    scn.frame_set(F0); dg = bpy.context.evaluated_depsgraph_get()
    def _wt2(o):
        eo = o.evaluated_get(dg); me = eo.to_mesh(); mw = eo.matrix_world
        vs = [mw @ v.co for v in me.vertices]; ps = [tuple(pl.vertices) for pl in me.polygons]
        cs = [mw @ pl.center for pl in me.polygons]; eo.to_mesh_clear()
        return BVHTree.FromPolygons(vs, ps), cs
    st, sc = _wt2(SEAT)
    for o in mesh_i:
        if o.name not in ('Object_13', 'Object_17'):
            continue
        bt, bc = _wt2(o)
        ov = bt.overlap(st)
        if ov:
            P = np.array([tuple(bc[i]) for i, _ in ov]); Q = np.array([tuple(sc[j]) for _, j in ov])
            print('SEATOV', o.name, len(ov), 'body pts x', np.round(P[:, 0].min(), 3), np.round(P[:, 0].max(), 3), 'y', np.round(P[:, 1].min(), 3), np.round(P[:, 1].max(), 3), 'z', np.round(P[:, 2].min(), 3), np.round(P[:, 2].max(), 3))
            reg = {}
            for q in Q:
                r_ = 'floor' if q[2] < 0.445 else ('front' if q[1] < -0.11 else ('back' if q[1] > 0.11 else ('side' if abs(q[0]) > 0.15 else 'mid')))
                reg[r_] = reg.get(r_, 0) + 1
            print('   regions', reg)
            print('   seat pts y', np.round(Q[:, 1].min(), 3), np.round(Q[:, 1].max(), 3), 'z', np.round(Q[:, 2].min(), 3), np.round(Q[:, 2].max(), 3))
    sp = np.array([tuple(SEAT.matrix_world @ v.co) for v in SEAT.data.vertices]); print('SEAT bbox', np.round(sp.min(0), 3), np.round(sp.max(0), 3))
if '--armcheck' in args:
    # mesh-level: forearm/hand faces vs Spine* faces of the idiot (all his meshes), BVHTree.overlap
    from mathutils.bvhtree import BVHTree
    lab = {}
    for o in mesh_i:
        g = {x.index: mocap.canonical(x.name) for x in o.vertex_groups}
        vl = [g.get(max(v.groups, key=lambda e: e.weight).group, '?') if len(v.groups) else '?' for v in o.data.vertices]
        lab[o.name] = vl
    def part(n):
        if 'ForeArm' in n or ('Hand' in n): return 'arm' + ('L' if n.startswith('Left') else 'R')
        if n.startswith('Spine'): return 'spine'
        return None
    bad = {}
    step = int(arg('--every', 1))
    for f in range(F0, F1 + 1, step):
        scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        A_v, A_p, S_v, S_p, A_key, S_key = [], [], [], [], [], []
        for o in mesh_i:
            eo = o.evaluated_get(dg); me = eo.to_mesh(); mw = eo.matrix_world
            co = [mw @ v.co for v in me.vertices]
            vl = lab[o.name]
            for pl in me.polygons:
                vs = list(pl.vertices)
                cnt = {}
                for vi in vs:
                    k = part(vl[vi]) if vi < len(vl) else None
                    cnt[k] = cnt.get(k, 0) + 1
                k = max(cnt, key=cnt.get)
                if k and k.startswith('arm'):
                    A_p.append([len(A_v) + i for i in range(len(vs))]); A_v += [co[vi] for vi in vs]; A_key.append((o.name, set(vs), k))
                elif k == 'spine':
                    S_p.append([len(S_v) + i for i in range(len(vs))]); S_v += [co[vi] for vi in vs]; S_key.append((o.name, set(vs)))
            eo.to_mesh_clear()
        ta = BVHTree.FromPolygons(A_v, A_p); ts = BVHTree.FromPolygons(S_v, S_p)
        n = 0
        for i, j in ta.overlap(ts):
            if A_key[i][0] == S_key[j][0] and (A_key[i][1] & S_key[j][1]):
                continue
            n += 1; bad.setdefault(f, {}); bad[f][A_key[i][2]] = bad[f].get(A_key[i][2], 0) + 1
    print('ARMCHECK forearm/hand vs spine face pairs:', bad if bad else 'NONE', 'frames checked', len(range(F0, F1 + 1, step)))

if '--confscan' in args:
    from mathutils.bvhtree import BVHTree
    bad = {}
    for f in range(F0, F1 + 1):
        scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        bts = []
        for o in mesh_i:
            eo = o.evaluated_get(dg); me = eo.to_mesh(); m2 = eo.matrix_world
            bts.append(BVHTree.FromPolygons([m2 @ v.co for v in me.vertices], [tuple(pl.vertices) for pl in me.polygons])); eo.to_mesh_clear()
        n = 0
        for c in CONF:
            eo = c.evaluated_get(dg); me = eo.to_mesh(); m2 = eo.matrix_world
            ct = BVHTree.FromPolygons([m2 @ v.co for v in me.vertices], [tuple(pl.vertices) for pl in me.polygons]); eo.to_mesh_clear()
            if any(ct.overlap(b) for b in bts):
                n += 1
        if n:
            bad[f] = n
    print('CONFSCAN confetti pieces overlapping his body per frame:', bad if bad else 'NONE', 'frames', F1 - F0 + 1)
if '--confgap' in args:
    for f in (F0, F(10.5), F1):
        scn.frame_set(f); trs = [hp._bvh(o) for o in mocap.body_meshes(arm_i)]
        out = {}
        for c in BODYCONF:
            mw = np.array(c.matrix_world); V = np.array([tuple(v.co) for v in c.data.vertices]) @ mw[:3, :3].T + mw[:3, 3]
            d = min(min(abs(hp._signed(t, a, b, q)) for t, a, b in trs) for q in V)
            if d > 0.004:
                out[c.name] = round(d * 1000, 1)
        print('CONFGAP frame', f, 'pieces with lowest corner > 4 mm off the body:', out)
if '--swingconf' in args:
    scn.frame_set(F0); bpy.context.view_layer.update()
    trs = [hp._bvh(o) for o in [SEAT] + list(SW['chains'])]
    for c in [o for o in CONF if o.parent is piv]:
        mw = np.array(c.matrix_world); V = np.array([tuple(v.co) for v in c.data.vertices]) @ mw[:3, :3].T + mw[:3, 3]
        sd = min(min(hp._signed(t, a, b, q) for t, a, b in trs) for q in V)
        dmin = min(min(abs(hp._signed(t, a, b, q)) for t, a, b in trs) for q in V)
        print('SWINGCONF', c.name, 'closest corner mm', round(dmin * 1000, 1), 'min signed mm', round(sd * 1000, 1), 'z', round(float(V[:, 2].mean()), 3))
if '--swingvis' in args:
    from bpy_extras.object_utils import world_to_camera_view
    vis = []
    for f in range(F0, F1 + 1):
        scn.frame_set(f)
        for c in [o for o in CONF if o.parent is piv]:
            p = c.matrix_world.translation; v = world_to_camera_view(scn, cam, p)
            if 0 <= v.x <= 1 and 0 <= v.y <= 1 and v.z > 0:
                # pixel size of 1 mm at that distance (1280 px tall, vertical sensor 24 mm)
                px = 1280 * (0.001 / v.z) * cam.data.lens / cam.data.sensor_height
                if px > 0.5:
                    vis.append(f); break
    print('SWINGVIS frames where a swing piece is in view and 1 mm >= 0.5 px:', vis)
