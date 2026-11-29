"""swing_short 0-6 s preview scene (beats 1-3): handshake, glide to the swing,
soap pour (owner-chosen angle: low front view, head tipped back, jug over his face).
  python preview.py -- [--render START END] [--samples N] [--out DIR] [--save f.blend]
Frame 1 = 0.00 s, 30 fps."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(HERE + '/../..')
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
import chars, props, park, mocap, handpose as hp
import closeups as cu

FPS = 30
def F(t): return int(round(t * FPS)) + 1
NF = F(5.10)

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None, n=1):
    if k in args:
        i = args.index(k); return args[i + 1:i + 1 + n] if n > 1 else args[i + 1]
    return d

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = FPS; scn.frame_start = 1; scn.frame_end = NF
info = park.build(light='evening', ambulance=False)
SW = info['swing']
# beat45 v2 bucket (exact same seat as the helper beats, for continuity) - parts/bucket_v2.json
_BV = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'parts', 'bucket_v2.json')))
props.BUCKET.update(_BV['BUCKET'])
props.hang_seat(SW, props.bucket_seat(color=_BV['color'], w=_BV['w'], d=_BV['d'], holes=[tuple(h) for h in _BV['holes']], leg_r=_BV['leg_r']), _BV['hang_z'])
bpy.context.view_layer.update()


def ease(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def apply_clip(maker, clip, at, heading, n=NF + 10, start=0.0):
    root, arm, meshes = maker()
    root.location = (at[0], at[1], 0); bpy.context.view_layer.update()
    seq = mocap.Sequence(FPS)
    while True:
        seq.add(clip, start=start, blend=0.5)
        b = seq.build()[1]
        if len(b) >= n:
            break
    res = mocap.apply(arm, seq, at=at, heading=heading)
    res.M = res.M[:n].copy(); res.hips = res.hips[:n].copy()
    res.M = hp.upright(res.T, res.M, res.hips)        # owner rule: never a sideways lean
    return root, arm, meshes, res


def write(res):
    e = hp.write_exact(res, 1)
    if e > 0.002:
        print('WARN posed hips off by', round(e, 4))


def hide_between(objs, f_hide, f_show=None):
    """visible before f_hide (and from f_show on, if given)"""
    for o in objs:
        for f, v in ((1, True), (f_hide, False)) + (((f_show, True),) if f_show else ()):
            o.hide_render = not v; o.keyframe_insert('hide_render', frame=f)
            o.hide_viewport = not v; o.keyframe_insert('hide_viewport', frame=f)


def look_turn(res, f0, f1, target, max_deg=60):
    """eyes-lead head turn toward a world point: neck+head yaw eased in over f0..f1, held after"""
    T = res.T
    P = mocap.target_fk(T, res.M[f0:f0 + 1], res.hips[f0:f0 + 1])[0]
    h = P[T.j('Head')]; fwd = np.cross(P[T.j('LeftUpLeg')] - P[T.j('RightUpLeg')], [0, 0, 1.0]); fwd[2] = 0
    fwd /= np.linalg.norm(fwd); d = np.asarray(target, float) - h; d[2] = 0; d /= np.linalg.norm(d)
    ang = math.atan2(np.cross(fwd, d)[2], fwd @ d)
    ang = float(np.clip(ang, -math.radians(max_deg), math.radians(max_deg)))
    for f in range(f0, len(res.M)):
        w = float(ease((f - f0) / max(1, f1 - f0)))
        for b, share in (('Neck', 0.4), ('Head', 0.6)):
            Rk = mocap.rot_axis(np.array([0, 0, 1.0]), ang * share * w)
            for k in hp._subtree(T, T.j(b)):
                res.M[f, k] = Rk @ res.M[f, k]
    return res


# ------------------------------------------------------------- beat 1: the bet (0 - 2.2 s) - FULL OF MOVEMENT
meet = np.array([1.7, -3.4, 1.02])
idiot_xy = np.array([meet[0] + 0.13, meet[1] + 0.34]); f1_xy = np.array([meet[0] - 0.13, meet[1] - 0.34])


def apply_walk_in(maker, end_xy, heading, walk_end_t=0.75):
    """a few real walking steps (mocap) that end at end_xy by ~walk_end_t, then idle"""
    def build(start_xy):
        root, arm, meshes = maker()
        root.location = (start_xy[0], start_xy[1], 0); bpy.context.view_layer.update()
        seq = mocap.Sequence(FPS)
        seq.add('walk', start=0.55, end=1.05, speed=0.8)
        while len(seq.build()[1]) < NF + 10:
            seq.add('idle_still', blend=0.35)
        res = mocap.apply(arm, seq, at=tuple(start_xy), heading=heading)
        return root, arm, meshes, res
    hd = math.radians(heading); fwd = np.array([math.sin(hd) * -1 if False else -math.sin(-hd), -math.cos(hd)])
    fwd = np.array([math.sin(hd), -math.cos(hd)])            # heading 0 -> -Y, 90 -> +X
    start = np.asarray(end_xy) - fwd * 0.25
    before = set(bpy.data.objects)
    X = build(start)
    fe = F(walk_end_t) - 1
    moved = X[3].hips[min(fe + 12, len(X[3].hips) - 1), :2] - X[3].hips[0, :2]
    for o in [o for o in bpy.data.objects if o not in before]:
        bpy.data.objects.remove(o, do_unlink=True)
    X = build(np.asarray(end_xy) - moved)
    X[3].M = X[3].M[:NF + 10].copy(); X[3].hips = X[3].hips[:NF + 10].copy()
    X[3].M = hp.upright(X[3].T, X[3].M, X[3].hips)
    return X


A = apply_walk_in(chars.make_idiot, idiot_xy, 0)
B = apply_walk_in(lambda: chars.make_friend_teen(0), f1_xy, 180)
def facing(xy):            # heading (deg) that faces the idiot: 0 = -Y, 90 = +X
    d = idiot_xy - np.asarray(xy); return math.degrees(math.atan2(d[0], -d[1]))
# friends 2 + 3 right next to friend 1, a semicircle round the idiot, all facing him
g_xy = (meet[0] - 0.65, meet[1] - 0.11); c_xy = (meet[0] - 0.74, meet[1] + 0.57)
G = apply_clip(chars.make_friend_girl, 'idle_still', g_xy, facing(g_xy))
C3 = apply_clip(lambda: chars.make_friend_teen(1), 'idle_still', c_xy, facing(c_xy), start=1.0)
nF = len(A[3].M); tt = np.arange(nF) / FPS
# handshake: hands come together 0.80-1.04 (slap), 3 big pumps 1.04-1.62 (whole forearm), release 1.62-1.76
pump = np.where((tt >= 1.04) & (tt <= 1.62), 0.055 * np.sin((tt - 1.04) / 0.58 * 3 * 2 * np.pi) * ease((tt - 1.04) / 0.08) * ease((1.62 - tt) / 0.08), 0.0)
w_shake = ease((tt - 0.80) / 0.24) * (1 - ease((tt - 1.62) / 0.14))
for (root, arm, meshes, res), sy, px in ((A, 1, 1.0), (B, -1, -1.0)):
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    wrist = meet + np.array([-0.026 * px, 0.062 * sy, 0.0])
    tg = P[:, T.j('RightHand')] * (1 - w_shake)[:, None] + (np.repeat(wrist[None], nF, 0) + np.c_[np.zeros(nF), np.zeros(nF), pump]) * w_shake[:, None]
    res.M = mocap.arm_ik(T, res.M, res.hips, 'Right', tg, P)
    for f in range(nF):
        res.M = hp.set_hand_w(T, res.M, 'Right', f, np.array([0.25 * px, -1.0 * sy, -0.08]), np.array([px, 0.0, 0.0]), float(w_shake[f]))
# friend 2 claps once (1.05-1.35), friend 3 points at the idiot laughing (0.45-1.70)
T = G[3].T
wc = np.clip(1 - np.abs(tt - 1.18) / 0.17, 0, 1) ** 0.7
G[3].M = hp.clap_pose(T, G[3].M, G[3].hips, range(nF), wc)
T = C3[3].T
wp = ease((tt - 0.45) / 0.25) * (1 - ease((tt - 1.70) / 0.25))
C3[3].M = hp.point_pose(T, C3[3].M, C3[3].hips, 'Right', range(nF), wp, np.array([idiot_xy[0], idiot_xy[1], 1.45]))
# at "fit" (1.82) the idiot points at the baby swing (right hand, just released) and holds it
swing_pt = np.array([0.0, 0.0, 0.75])
wpt = ease((tt - 1.74) / 0.18) * (1 - ease((tt - 2.75) / 0.25))
A[3].M = hp.point_pose(A[3].T, A[3].M, A[3].hips, 'Right', range(nF), wpt, swing_pt)
# eyes: shakers look at each other, friends at the idiot; at 1.82 every head snaps to the swing
# (idiot first, the others 0.1 s later; eyes -> head -> shoulders is in aim_head's neck/head split)
eyesA = mocap.target_fk(A[3].T, A[3].M, A[3].hips)[:, A[3].T.j('Head')] + np.array([0, 0, 0.07])
eyesB = mocap.target_fk(B[3].T, B[3].M, B[3].hips)[:, B[3].T.j('Head')] + np.array([0, 0, 0.07])
for (root, arm, meshes, res), t0, partner in ((A, 1.80, eyesB), (B, 1.90, eyesA), (G, 1.90, eyesA), (C3, 1.92, eyesA)):
    n = len(res.M); t = np.arange(n) / FPS
    k = ease((t - t0) / 0.22)
    tg = partner[:n] * (1 - k)[:, None] + swing_pt[None] * k[:, None]
    res.M = hp.aim_head(res.T, res.M, res.hips, tg)
for X in (A, B, G, C3):
    write(X[3])
# ---- grip on one frame (pump = 0), then held through the pumps:
# 1) palms flat against each other on the contact plane x = meet.x (A from -x, B from +x)
# 2) each hand's fingers curl until they touch the OTHER hand's surface (hand-only mesh)
fr0 = F(1.04) - 1
singles = {}
for X in (A, B):
    o_ = type('R', (), {})(); o_.T = X[3].T; o_.M = X[3].M[fr0:fr0 + 1].copy(); o_.hips = X[3].hips[fr0:fr0 + 1].copy(); o_.action = X[3].action
    singles[id(X)] = o_
def wr_(X):
    o_ = singles[id(X)]; hp.write_exact(o_, fr0 + 1)
for X in (A, B):
    wr_(X)
scn.frame_set(fr0 + 1)
for it in range(4):                                  # palms onto the plane (iterate: IK + skinning)
    moved = 0.0
    for X, sgn in ((A, 1), (B, -1)):
        o_ = singles[id(X)]; T = o_.T
        ext = hp.palm_extent(T, 'Right', 0, sgn)      # A: max x of its palm, B: min x
        dx = (meet[0] - sgn * 0.0018) - ext
        P = mocap.target_fk(T, o_.M, o_.hips)
        o_.M = hp.reach(T, o_.M, o_.hips, 'Right', P[:, T.j('RightHand')] + np.array([dx, 0, 0]))
        wr_(X); scn.frame_set(fr0 + 1); moved = max(moved, abs(dx))
    print('PALM plane iter', it, 'max move', round(moved, 4))
    if moved < 0.0007:
        break
for X, other in ((A, B), (B, A), (A, B), (B, A)):    # fingers wrap round the other hand (settle both)
    o_ = singles[id(X)]; T = o_.T
    scn.frame_set(fr0 + 1)
    tr = hp.hand_tree(singles[id(other)].T, 'Right')
    d = hp.grip_joints(T, o_, 'Right', {'trees': [tr]}, fr0 + 1, lambda X=X: wr_(X), clearance=0.002)
    d = min(v for k, v in d.items() if isinstance(v, float) and len(k) > 1 and not k[-1].isdigit())
    d2 = hp.clear_thumb(T, o_, 'Right', [tr], fr0 + 1, lambda X=X: wr_(X))
    print('GRIP', X[0].name, 'min clearance to the other hand', round(float(d), 4), 'thumb', round(float(d2), 4))
scn.frame_set(fr0 + 1)
for X, other in ((A, B), (B, A)):
    tr = hp.hand_tree(singles[id(other)].T, 'Right')
    for o, sets in hp._finger_vertex_sets(mocap.body_meshes(singles[id(X)].T.arm), 'Right'):
        for k, v in sets.items():
            print('PART', X[0].name, o.name, k, round(float(hp._depth_all([tr], hp._eval_verts(o, v))), 4))
for X in (A, B):                                     # apply to every frame
    o_ = singles[id(X)]; T = o_.T; h = T.j('RightHand')
    P_ref = mocap.target_fk(T, X[3].M[fr0:fr0 + 1], X[3].hips[fr0:fr0 + 1])[0]
    P_fit = mocap.target_fk(T, o_.M, o_.hips)[0]
    Pall = mocap.target_fk(T, X[3].M, X[3].hips)
    on = w_shake > 0.999
    tgt = Pall[:, h] + (P_fit[h] - P_ref[h]) * w_shake[:, None]
    X[3].M = mocap.arm_ik(T, X[3].M, X[3].hips, 'Right', tgt, Pall)
    for k in hp._subtree(T, h):
        X[3].M[on, k] = o_.M[0, k]
    write(X[3])
# beat-1 people leave the frame for good once the camera is on the swing
for X in (A, B, G, C3):
    hide_between(X[2] + [X[1]], F(2.95))

# ------------------------------------------------------------- beat 3: soap (3.66 - 6.1 s)
# UPDATES 2026-11-29 "HOW TO MAKE HANDS ACTUALLY HOLD THINGS": jug WITH A HANDLE held by the
# handle (right hand wrapped round the bar), left hand flat under the base, jug ABOVE his head
# tipped so the spout points DOWN at the top of his head, head bowed forward, stream hits his hair.
at = np.array([1.45, -0.95])           # right of the swing frame, off-frame until the swing shot pulls back
I = apply_clip(chars.make_idiot, 'idle_still', tuple(at), 0)       # faces -Y
root, arm, meshes, res = I
T = res.T; Fr = range(len(res.M)); fref = F(4.0) - 1
res.M = hp.tilt_head_back(T, res.M, res.hips, Fr, -40)             # head bowed forward (neck limit 45)
for sd in ('Left', 'Right'):
    res.M = hp.shrug(T, res.M, res.hips, sd, Fr, 30)
write(res); scn.frame_set(fref + 1)
top = np.array(cu.crown(meshes))
hairm = [o for o in meshes if o.data.materials and 'Hair' in o.data.materials[0].name]
skinm = [o for o in meshes if o.data.materials and 'Skin' in o.data.materials[0].name]
jackm = [o for o in meshes if o.data.materials and o.data.materials[0].name.startswith('IdiotJacket')]
headm = hairm + skinm
P0 = mocap.target_fk(T, res.M, res.hips)[fref]
L = np.linalg.norm(T.H[T.j('LeftForeArm')] - T.H[T.j('LeftArm')]) + np.linalg.norm(T.H[T.j('LeftHand')] - T.H[T.j('LeftForeArm')])
JS = 0.60                                              # 1-litre jug with handle (18 cm)
cap_l = np.array([0.056, 0.0, 0.29]) * JS              # spout
bar_l = np.array([-0.097, 0.0, 0.255]) * JS            # handle bar centre (vertical bar)
base_l = np.array([-0.005, 0.0, 0.0]) * JS
BLO = np.array([-0.115, -0.053, 0.0]) * JS; BHI = np.array([0.105, 0.053, 0.30]) * JS
obst = cu.body_pts(headm)
jp = cu.body_pts(jackm); obst = np.concatenate([obst, jp[jp[:, 2] > P0[T.j('Spine2')][2]]])
def grip_targets(O, Rj):
    JLc = lambda v: Rj @ np.asarray(v, float)
    rp = JLc([1.0, 0, 0])
    rf = JLc([0, 1.0, 0]) if (JLc([0, 1.0, 0]) @ (P0[T.j('Hips')] - O)) < 0 else JLc([0, -1.0, 0])
    hw_ = O + JLc(bar_l) - rp * (0.0125 * JS / 0.72 + 0.016)
    lp = JLc([0, 0, 1.0]); lf = JLc([1.0, 0, 0])
    bw_ = O + JLc(base_l) - lp * 0.016
    return hw_ - rf * 0.045, bw_ - lf * 0.045
best = None; cnt = {}; minr = [9.0]
for yaw in (0, 90, 180, 270):
    for t in range(100, 181, 10):
        Rj = np.array(Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(t), 3, 'Y'))
        spout = Rj @ np.array([0, 0, 1.0])
        if spout[2] > -0.5:                                 # spout must point DOWN
            continue
        for dx in np.arange(-0.10, 0.11, 0.025):
            for dy in np.arange(-0.06, 0.07, 0.03):
                for dz in (0.03, 0.045, 0.06):
                    land = top + np.array([dx, dy, 0.0])
                    hh = cu.head_hit(hairm, Vector(land) + Vector((0, 0, 0.4)))
                    if hh is None:
                        cnt['nohair'] = cnt.get('nohair', 0) + 1; continue
                    hs = cu.head_hit(skinm, Vector(land) + Vector((0, 0, 0.4)))
                    if hs is not None and hs[0].z > hh[0].z:
                        continue
                    cap = np.array(hh[0]) + np.array([0, 0, dz])
                    O = cap - Rj @ cap_l                       # jug origin
                    loc = (obst - O) @ Rj
                    if np.any(np.all((loc > BLO - 0.012) & (loc < BHI + 0.012), axis=1)):
                        cnt['hit'] = cnt.get('hit', 0) + 1; continue
                    wr_r, wr_l = grip_targets(O, Rj)
                    rr = np.linalg.norm(wr_r - P0[T.j('RightArm')]); rl = np.linalg.norm(wr_l - P0[T.j('LeftArm')])
                    one_ok = rr <= 0.985 * L
                    if one_ok:
                        cnt['one_hand_ok'] = cnt.get('one_hand_ok', 0) + 1
                    if rr > 0.97 * L:                       # owner choice: ONE-hand pour by the handle
                        cnt['reach'] = cnt.get('reach', 0) + 1; minr[0] = min(minr[0], rr); continue
                    sc = rr
                    if best is None or sc < best[0]:
                        best = (sc, yaw, t, O, Rj, cap)
print('POURCNT', cnt, 'best reach', round(minr[0], 3), 'limit', round(0.95 * L + 0.06, 3))
print('POUR', None if best is None else (round(best[0], 3), best[1], best[2], np.round(best[3] - top, 3)))
_, yaw, tilt, O, Rj, cap = best
J4 = Matrix.Translation(Vector(O)) @ Matrix(Rj.tolist()).to_4x4() @ Matrix.Scale(JS, 4)
jug, jms = props.detergent(); jug.matrix_world = J4; bpy.context.view_layer.update()
jmesh = max(jms, key=lambda o: len(o.data.polygons))
JL = lambda v: Rj @ np.asarray(v, float)                # jug-local direction -> world
# right hand: palm on the OUTER side of the vertical handle bar (local -x side), fingers across it (local y)
r_palm = JL([1.0, 0, 0])                                # palm faces into the bar
# fingers run across the bar's HEIGHT (jug z) and curl into the hole behind it
r_fwd = JL([0, 0, float(os.environ.get('FZ', -1.0))])
hw = O + JL(bar_l) - r_palm * (0.0125 * JS / 0.72 + 0.016)
# left hand: flat under the base (palm faces into the base, i.e. jug +z), fingers along jug x
l_palm = JL([0, 0, 1.0]); l_fwd = JL([1.0, 0, 0])
bw = O + JL(base_l) - l_palm * 0.016
res.M = hp.reach(T, res.M, res.hips, 'Right', hw - r_fwd * 0.045, pole=P0[T.j('RightArm')] + np.array([0.1, 0.6, -0.3]))
res.M = hp.set_hand(T, res.M, 'Right', Fr, r_fwd, r_palm)
# left arm: owner choice - hangs relaxed (the idle mocap arm, no grip)
# auto-grip on the reference frame (posed exactly via write_exact): palm onto the surface, then
# each finger curls joint by joint until it touches the jug (<= 1.5 mm), never through it
one = type('R', (), {})(); one.T = T; one.M = res.M[fref:fref + 1].copy(); one.hips = res.hips[fref:fref + 1].copy(); one.action = res.action
wr1 = lambda: hp.write_exact(one, fref + 1)
e1 = wr1()
Pq = mocap.target_fk(T, one.M, one.hips)[0]
scn.frame_set(fref + 1); bpy.context.view_layer.update()
ph = np.array(T.arm.matrix_world @ T.arm.pose.bones[T.bnames[T.j('RightHand')]].head)
print('DBGJ write err', round(e1, 4), 'fk Rhand', np.round(Pq[T.j('RightHand')], 3), 'target', np.round(hw - r_fwd * 0.045, 3), 'posed', np.round(ph, 3), 'jug', np.round(np.array(jug.matrix_world.translation), 3))
# open the hand flat first (fingers straight, thumb out) so only the palm meets the handle
for fg in ('Index', 'Middle', 'Ring', 'Pinky'):
    for k in range(3):
        one.M = hp._curl_one(T, one.M, 'Right', 0, fg, k, -12.0)
wr1()
for sd, push in (('Right', -r_palm),):
    d = hp.fit_hold(T, one, sd, jmesh, push, fref + 1, wr1, clearance=0.003, curl_fingers=False)
    r = hp.grip_joints(T, one, sd, jmesh, fref + 1, wr1, clearance=0.002)
    print('GRIPJUG', sd, round(float(d), 4), {k: v for k, v in r.items() if not k[-1].isdigit()})
for sd, tgt, pn in (('Right', O + JL(bar_l), r_palm),):
    pp, nn = hp.palm_point(T, one.M, one.hips, sd, 0)
    print('PALMDBG', sd, 'palm->target', np.round(tgt - pp, 3), 'dist', round(float(np.linalg.norm(tgt - pp)), 3), 'palm normal . wanted', round(float(nn @ pn), 3))
# body pose above the chest is the fitted one on every frame (moves with the breathing chest);
# the jug is CHILD OF the right hand bone (fixed offset from the fitted frame)
res.M[fref] = one.M[0]
res.M = hp.lock_to(T, res.M, res.hips, 'Spine2', fref, ['Neck', 'LeftShoulder', 'RightShoulder'])
write(res)
H_ref = hp.bone_world(T, res.M, res.hips, 'RightHand', fref)
J_ref = np.array(jug.matrix_world)
for f in range(len(res.M)):
    Hf = hp.bone_world(T, res.M, res.hips, 'RightHand', f)
    jug.matrix_world = Matrix((Hf @ np.linalg.inv(H_ref) @ J_ref).tolist())
    jug.keyframe_insert('location', frame=f + 1); jug.keyframe_insert('rotation_euler', frame=f + 1); jug.keyframe_insert('scale', frame=f + 1)
scn.frame_set(fref + 1); bpy.context.view_layer.update()
cap_w = Vector(tuple(np.array(jug.matrix_world @ Vector(tuple(cap_l / JS)))))
soap_objs = cu.soap(cap_w, hairm)
bpy.context.view_layer.update()
for o in soap_objs:                                     # soap moves with the jug/head unit
    mw = o.matrix_world.copy(); o.parent = jug; o.matrix_parent_inverse = jug.matrix_world.inverted(); o.matrix_world = mw
stream = soap_objs[0]
stream.data.bevel_factor_mapping_end = 'SPLINE'
stream.data.bevel_factor_end = 0.0; stream.data.keyframe_insert('bevel_factor_end', frame=F(3.45))
stream.data.bevel_factor_end = 1.0; stream.data.keyframe_insert('bevel_factor_end', frame=F(3.65))
for i, o in enumerate(soap_objs[1:]):
    s = o.scale.copy(); f0 = F(3.65 + 0.08 * i)
    o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=1); o.keyframe_insert('scale', frame=f0)
    o.scale = s; o.keyframe_insert('scale', frame=f0 + 6)


hide_between(meshes + [arm] + [jug] + list(jug.children_recursive) + soap_objs, 1, F(2.72))

# the empty baby swing sways gently (pendulum ~2.4 s, +-4 deg, easing out)
piv = SW['pivot']
for f in range(1, NF + 11, 2):
    t = (f - 1) / FPS
    piv.rotation_euler.x = math.radians(4.0 * math.sin(2 * math.pi * t / 2.4) * max(0.35, 1 - t / 8))
    piv.keyframe_insert('rotation_euler', index=0, frame=f)

# ------------------------------------------------------------- camera (one continuous move)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.sensor_fit = 'VERTICAL'
tgt = bpy.data.objects.new('CamTgt', None); scn.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
face_tgt = Vector(tuple(top)) + Vector((-0.10, 0, -0.02))
seat = SW['seat'].matrix_world.translation + Vector((0, 0, 0.25))
m3 = Vector(tuple(meet))
U = Vector((0.447, -0.894, 0.0)); PP = Vector((0.894, 0.447, 0.0))   # swing->men line, its right side
pc = Vector(tuple(top)) + Vector((-0.05, 0, 0.0))          # owner-chosen pour angle: low front 3/4
KEYS = [  # time, cam location, target, lens
    # beat 1: LOW 3/4 view from the far side of the men; the baby swing is behind them on the same line
    # of sight (U = from the swing towards the men, PP = image right), the camera path stays >= 0.8 m
    # to the right of them. Moving on frame 0: small pull back to reveal the friends, then push in.
    (0.00, m3 + U*2.60 + PP*1.20 + Vector((0, 0, -0.45)), m3 + PP*0.12 + Vector((0, 0, -0.15)), 24),
    (0.80, m3 + U*2.95 + PP*1.30 + Vector((0, 0, -0.42)), m3 - PP*0.12 + Vector((0, 0, -0.15)), 24),
    (1.65, m3 + U*2.30 + PP*1.20 + Vector((0, 0, -0.38)), m3 - PP*0.22 + Vector((0, 0, -0.12)), 26),
    # beat 2: at 'fit' the camera turns with his pointing arm and glides round the men's right side to
    # the baby swing (path stays >= 0.7 m from them and in front of the swing frame's leg)
    (2.40, Vector((2.95, -2.60, 0.95)), seat + Vector((0, 0, -0.30)), 22),
    (2.82, Vector((0.90, -2.20, seat.z + 0.15)), seat + Vector((-0.05, 0, -0.38)), 30),
    # pulls back: the soap man comes into frame at the right, standing beside the swing
    (3.25, Vector((1.45, -2.80, 1.05)), seat + Vector((0.0, 0, -0.38)), 24),
    # beat 3: pan + push onto the pour (front-left 3/4, the owner's angle), then slow pull back
    (4.25, pc + Vector((0.55, -1.55, -0.22)), pc + Vector((0, 0, -0.30)), 34),
    (4.60, pc + Vector((0.70, -1.95, -0.28)), pc + Vector((0, 0, -0.32)), 32),
    (4.85, Vector((1.60, -2.40, 1.00)), Vector((0.40, -0.50, 0.70)), 32),
]
import json
_k = json.load(open(os.path.join(HERE, 'cams.json')))['5.10']
KEYS = [(t, l, (g - Vector((0, 0, 0.10))) if t < 3.5 else g, ln) for t, l, g, ln in KEYS]   # subject a bit higher in frame (reference stats)
KEYS.append((5.10, Vector(_k['loc']), Vector(_k['target']), _k['lens']))      # glide to beat 4 (the swing)
for t, loc, tg, lens in KEYS:
    f = F(t)
    cam.location = loc; cam.keyframe_insert('location', frame=f)
    tgt.location = tg; tgt.keyframe_insert('location', frame=f)
    cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
for o in (cam, tgt, cam.data):
    ad = o.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
# first frame must already move: nudge the first key's handles (AUTO_CLAMPED gives zero slope) -> linear start
for o in (cam, tgt):
    for fc in o.animation_data.action.fcurves:
        fc.keyframe_points[0].interpolation = 'LINEAR'

# ------------------------------------------------------------- render
scn.render.engine = 'CYCLES'; scn.cycles.samples = int(arg('--samples', 8)); scn.cycles.use_denoising = True
scn.cycles.device = 'CPU'; scn.render.use_persistent_data = True
res_y = int(arg('--res', 960)); scn.render.resolution_y = res_y; scn.render.resolution_x = res_y * 9 // 16
scn.view_settings.view_transform = 'AgX'; scn.render.use_motion_blur = False
scn.cycles.max_bounces = 4; scn.cycles.diffuse_bounces = 2; scn.cycles.glossy_bounces = 2; scn.cycles.transmission_bounces = 4
if arg('--save'):
    bpy.ops.wm.save_as_mainfile(filepath=arg('--save'))
# IDIOT arrow target: screen position of the idiot's head at frame 10
from bpy_extras.object_utils import world_to_camera_view
scn.frame_set(10)
hpos = Vector(tuple(mocap.target_fk(A[3].T, A[3].M[9:10], A[3].hips[9:10])[0][A[3].T.j('Head')])) + Vector((0, 0, 0.08))
v = world_to_camera_view(scn, cam, hpos)
open(os.path.join(arg('--out', '/tmp/sw_prev'), 'idiot_head.txt') if os.path.isdir(arg('--out', '/tmp/sw_prev')) else '/tmp/idiot_head.txt', 'w').write(f'{v.x} {v.y}\n')
print('IDIOT head screen', v)
if arg('--frames'):
    out = arg('--out', '/tmp/sw_prev'); os.makedirs(out, exist_ok=True)
    for f in map(int, arg('--frames').split(',')):
        scn.frame_set(f); scn.render.filepath = f'{out}/t{f:04d}.png'; bpy.ops.render.render(write_still=True)
if arg('--render'):
    s, e = map(int, arg('--render', n=2))
    out = arg('--out', '/tmp/sw_prev'); os.makedirs(out, exist_ok=True)
    for f in range(s, e + 1):
        scn.frame_set(f)
        scn.render.filepath = f'{out}/f{f:04d}.png'
        if not os.path.exists(scn.render.filepath):
            bpy.ops.render.render(write_still=True)
if arg('--dbg'):
    for f in (130, 160):
        scn.frame_set(f)
        print('DBGJ', f, 'jug', [round(x, 3) for x in jug.matrix_world.translation], 'cam', [round(x, 3) for x in cam.matrix_world.translation])
        for o in soap_objs:
            print('DBGS', f, o.name, [round(x, 3) for x in o.matrix_world.translation], [round(x, 3) for x in o.dimensions])
if arg('--handcam'):
    scn.frame_set(16)
    for nm, off in (('hc1', Vector((0.35, -0.25, 0.10))), ('hc2', Vector((-0.30, 0.30, 0.15))), ('hc3', Vector((0.0, 0.0, 0.45)))):
        cam.constraints.clear(); cam.animation_data_clear(); cam.data.animation_data_clear()
        cam.location = Vector(tuple(meet)) + off; cam.data.lens = 50
        cam.rotation_euler = (Vector(tuple(meet)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scn.render.resolution_y = 640; scn.render.resolution_x = 640
        scn.render.filepath = f"{arg('--out')}/{nm}.png"; bpy.ops.render.render(write_still=True)
if arg('--pourcheck'):
    out = []
    for f in range(F(3.66), NF + 1, 4):
        scn.frame_set(f)
        trs = [hp._bvh(jmesh)]
        row = [f]
        for sd in ('Left', 'Right'):
            sets = hp._finger_vertex_sets(mocap.body_meshes(T.arm), sd)
            pal = [hp._eval_verts(o, s.get('palm', [])) for o, s in sets if s.get('palm')]
            allv = [hp._eval_verts(o, sum(s.values(), [])) for o, s in sets]
            row += [round(float(min(hp._depth_all(trs, p) for p in pal)), 4), round(float(min(hp._depth_all(trs, p) for p in allv)), 4)]
        print('POURCHK frame', row[0], 'L palm/min', row[1:3], 'R palm/min', row[3:5])
if arg('--lockcheck'):
    for f in (fref, fref + 20, fref + 50):
        Sf = hp.bone_world(T, res.M, res.hips, 'Spine2', f)
        P = mocap.target_fk(T, res.M[f:f + 1], res.hips[f:f + 1])[0]
        hl = np.linalg.inv(Sf) @ np.append(P[T.j('LeftHand')], 1)
        scn.frame_set(f + 1)
        jl = np.linalg.inv(Sf) @ np.append(np.array(jug.matrix_world.translation), 1)
        print('LOCK', f, 'hand in chest', np.round(hl[:3], 3), 'jug in chest', np.round(jl[:3], 3), 'spine2 idx', T.j('Spine2'), T.bnames[T.j('Spine2')])
if arg('--meshcheck'):
    sets = hp._finger_vertex_sets(mocap.body_meshes(T.arm), 'Left')
    o0, s0 = [x for x in sets if x[1].get('palm')][0]
    for f in (fref, fref + 20, fref + 45):
        scn.frame_set(f + 1)
        mv = hp._eval_verts(o0, s0['palm']).mean(0)
        P = mocap.target_fk(T, res.M[f:f + 1], res.hips[f:f + 1])[0]
        print('MESH', f, 'mesh palm', np.round(mv, 3), 'fk hand', np.round(P[T.j('LeftHand')], 3), 'jug', np.round(np.array(jug.matrix_world.translation), 3), 'act', T.arm.animation_data.action.name)
if arg('--posecheck'):
    for f in (fref, fref + 20, fref + 45):
        scn.frame_set(f + 1); bpy.context.view_layer.update()
        pb = T.arm.pose.bones[T.bnames[T.j('LeftHand')]]
        w = T.arm.matrix_world @ pb.head
        P = mocap.target_fk(T, res.M[f:f + 1], res.hips[f:f + 1])[0]
        sp = T.arm.matrix_world @ T.arm.pose.bones[T.bnames[T.j('Spine2')]].head
        print('POSE', f, 'posed hand', np.round(np.array(w), 3), 'fk', np.round(P[T.j('LeftHand')], 3), 'posed spine2', np.round(np.array(sp), 3), 'fk', np.round(P[T.j('Spine2')], 3))

if arg('--gripcams'):
    out = arg('--out'); os.makedirs(out, exist_ok=True)
    cam.constraints.clear(); cam.animation_data_clear(); cam.data.animation_data_clear()
    scn.render.resolution_x = 1080; scn.render.resolution_y = 1080; scn.cycles.samples = 24
    def shot(name, frame, ctr, offs, lens=55):
        scn.frame_set(frame)
        for i, off in enumerate(offs):
            cam.location = ctr + off; cam.data.lens = lens
            cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
            scn.render.filepath = f"{out}/{name}_{i + 1}.png"; bpy.ops.render.render(write_still=True)
    shot('handshake', 16, Vector(tuple(meet)), [Vector((0.40, -0.30, 0.12)), Vector((-0.35, 0.35, 0.15)), Vector((0.05, 0.02, 0.50))])
    scn.frame_set(fref + 1)
    jc = Vector(tuple(np.array(jug.matrix_world.translation))) + Vector((0, 0, -0.06))
    shot('jug', fref + 1, jc, [Vector((-0.75, -0.55, -0.05)), Vector((0.10, -0.85, 0.10)), Vector((-0.85, 0.30, 0.20))], lens=45)
