"""walmart_short full scene: store, cart, cast with mocap, camera. Run:
  ~/bvenv/bin/python scene.py [--save out.blend] [--render START END] [--samples N] [--res 720]
Frame 1 = 0.00 s, 30 fps, 567 frames (18.9 s)."""
import bpy, sys, math, os
import numpy as np
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(HERE + '/../..')
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
import store, props, chars, mocap

FPS = 30; NF = 567
def F(t): return int(round(t * FPS)) + 1

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
def arg(k, d=None, n=1):
    if k in args:
        i = args.index(k); return args[i + 1:i + 1 + n] if n > 1 else args[i + 1]
    return d

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = FPS; scn.frame_start = 1; scn.frame_end = NF
store.build()
cast = bpy.data.collections.new('Cast'); scn.collection.children.link(cast)


def smooth1(x, s):
    return mocap.smooth(np.asarray(x, float), s)


def key_obj(o, frames, locs, rots=None):
    for i, f in enumerate(frames):
        o.location = locs[i]; o.keyframe_insert('location', frame=f)
        if rots is not None:
            o.rotation_euler = (0, 0, rots[i]); o.keyframe_insert('rotation_euler', frame=f)


def wrist_ik(res, side, targets, weights):
    """blend the wrist toward targets[F,3] with weights[F] using mocap.arm_ik"""
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    cur = P[:, T.map[side + 'Hand']]
    w = np.clip(weights, 0, 1)[:, None]
    res.M = mocap.arm_ik(T, res.M, res.hips, side, cur * (1 - w) + targets * w, P)


def finalize(res):
    mocap.write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)


def person(kind, v, seq, at, heading, start=1):
    r = {'idiot': chars.make_idiot, 'teen': getattr(chars, 'make_cop_teen', chars.make_cop_girl), 'girl': chars.make_cop_girl, 'kid': chars.make_kid}[kind]
    root, arm, meshes = r() if kind == 'idiot' else r(v)
    res = mocap.apply(arm, seq, start_frame=start, at=at, heading=heading)
    return root, arm, meshes, res


def ease(a, b, t):
    t = np.clip(t, 0, 1); s = t * t * (3 - 2 * t); return a + (b - a) * s


# ------------------------------------------------------------------ the idiot
seq = mocap.Sequence(FPS)
seq.add('walk', start=0.5, end=2.9, speed=0.8)            # 0 - 3.0
seq.add('idle_still', start=0.0, end=7.6, blend=0.5)        # -> ~10.4
seq.add('run_start', start=0.0, end=1.7, blend=0.4)         # crouch + push off ~11.2
seq.add('run_to_stop', start=0.0, end=2.0, blend=0.3)       # stops ~13
seq.add('idle', start=0.0, end=3.6, blend=0.5)
seq.add('walk', start=0.5, end=4.0, speed=0.7, blend=0.5)
I_root, I_arm, I_meshes, I = person('idiot', 0, seq, (0.0, 2.2), 0.0)
nI = len(I.M)
if nI < NF:
    raise SystemExit(f'idiot clip too short {nI}')
P = mocap.target_fk(I.T, I.M, I.hips)
hx = smooth1(I.hips[:, 0], 4); hy = smooth1(I.hips[:, 1], 4)
# when does he stop moving (after the run)?
spd = np.r_[0, np.hypot(np.diff(hx), np.diff(hy))] * FPS
stopF = next(f for f in range(F(12.0), nI) if spd[f] < 0.15)
print('idiot stops at frame', stopF + 1, 'pos', hx[stopF], hy[stopF])
release = min(stopF + 6, F(13.3))
# cart follows him until he lets go
cart, _ = props.cart('Cart', (0, 0, 0), math.pi, cast)
cy = np.empty(NF); cx = np.empty(NF)
for f in range(NF):
    g = min(f, release)
    cx[f] = hx[g]; cy[f] = hy[g] - 0.50
cart_frames = list(range(1, NF + 1))
key_obj(cart, cart_frames, [(cx[f], cy[f], 0) for f in range(NF)])
for fc in cart.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
# what is in the cart: TV box on the rim, toy boxes in the basket
tv = props.tv_box('TVBox', cast); tv.parent = cart; tv.location = (0, 0.55, 0.99); tv.rotation_euler = (0, 0, math.radians(3))
for i, (sz, c1, c2, pos) in enumerate([((0.32, 0.22, 0.3), (0.8, 0.1, 0.1), (1, 0.8, 0.1), (-0.1, 0.35)),
                                        ((0.28, 0.2, 0.26), (0.1, 0.4, 0.8), (1, 1, 1), (0.12, 0.7)),
                                        ((0.4, 0.3, 0.14), (0.95, 0.6, 0.1), (0.2, 0.5, 0.2), (0.0, 0.42))]):
    b = props.toy_box(f'CartToy{i}', sz, c1, c2, cast); b.parent = cart
    b.location = (pos[0], pos[1], 0.57 + (0.3 if i == 2 else 0)); b.rotation_euler = (0, 0, 0.2 * i)
# hands on the grip bar (world): grip bar at cart (y + 0.0 local) -> world y = cy + 0 (cart rotated 180deg, local y=0 -> world)
w = np.zeros(NF)
for f in range(NF):
    if f <= release: w[f] = 1.0
    else: w[f] = max(0.0, 1 - (f - release) / 9.0)
w = smooth1(w, 1.5)
for side, sx in (('Left', 0.17), ('Right', -0.17)):
    tgt = np.stack([cx + sx, cy + 0.07, np.full(NF, 1.06)], 1)
    wrist_ik(I, side, tgt[:nI] if len(tgt) >= nI else np.vstack([tgt, np.repeat(tgt[-1:], nI - NF, 0)]), np.r_[w, np.zeros(max(0, nI - NF))][:nI])
# cuffed: wrists together behind his back from 14.3 s
P = mocap.target_fk(I.T, I.M, I.hips)
hipsP = P[:, I.T.map['Hips']]
wb = np.clip((np.arange(nI) - F(14.0)) / 12.0, 0, 1); wb = wb * wb * (3 - 2 * wb)
fwd = np.array([0, -1.0, 0])
for side, sx in (('Left', 0.045), ('Right', -0.045)):
    tgt = hipsP + np.array([sx, 0.17, -0.07])
    wrist_ik(I, side, tgt, wb)
T_ = I.T; Mh = I.M.copy(); Ph = mocap.target_fk(T_, Mh, I.hips)
wdn = np.clip((np.arange(nI) - F(15.6)) / 15.0, 0, 1); wdn = wdn * wdn * (3 - 2 * wdn)
for bone, share in (('Neck', 0.45), ('Head', 0.55)):
    ib = T_.j(bone)
    if ib is None: continue
    side_ax = Ph[:, T_.map['LeftUpLeg']] - Ph[:, T_.map['RightUpLeg']]
    Rr = mocap.rot_axis(side_ax, np.radians(-24 * share) * wdn)
    desc = {ib}
    for i in T_.order:
        if T_.parent[i] in desc: desc.add(i)
    for i in desc: Mh[:, i] = Rr @ Mh[:, i]
I.M = Mh
finalize(I)
P = mocap.target_fk(I.T, I.M, I.hips)
cuffs = props.handcuffs('Cuffs', cast)
lw, rw = P[:, I.T.map['LeftHand']], P[:, I.T.map['RightHand']]
cf = []
for f in range(NF):
    vis = f >= F(14.3)
    c = (lw[f] + rw[f]) / 2
    cuffs.location = c + Vector((0, 0, -0.01)) if vis else Vector((0, 0, -5))
    cuffs.keyframe_insert('location', frame=f + 1)
I_hips_end = P[:, I.T.map['Hips']]
stop_xy = (hx[stopF], hy[stopF])


def upper_arm_pt(side, frac=0.55):
    a = P[:, I.T.map[side + 'Arm']]; e = P[:, I.T.map[side + 'ForeArm']]
    return a + (e - a) * frac

# ------------------------------------------------------------------ arresting cops (beside him from the start, he runs into them)
cops = []
sx0, sy0 = stop_xy
for k, (kind, v, side) in enumerate((('teen', 1, 'Left'), ('girl', 1, 'Right'))):
    s = 1 if side == 'Left' else -1          # his left is +x (he faces -y)... facing -Y: his left = +X
    pos = (sx0 + s * 0.62, sy0 + 0.05)
    head = -90 * s                            # face him
    sq = mocap.Sequence(FPS)
    if kind == 'teen':
        sq.add('idle_still', start=0.0, end=12.3); sq.add('point', start=1.0, end=3.0, blend=0.4); sq.add('idle', start=0.0, end=2.6, blend=0.5)
    else:
        sq.add('idle_still', start=0.0, end=16.5)
    sq.add('walk', start=0.5, end=4.0, speed=0.7, blend=0.5, turn=90 * s)
    root, arm, meshes, R = person(kind, v, sq, pos, head)
    # hand nearest to him holds his upper arm 14.6 .. end
    hand = 'Right' if s > 0 else 'Left'
    tgt = upper_arm_pt(side, 0.5) + np.array([s * 0.055, 0, 0])
    n = len(R.M); tgt = tgt[:n] if len(tgt) >= n else np.vstack([tgt, np.repeat(tgt[-1:], n - len(tgt), 0)])
    wt = np.clip((np.arange(n) - F(14.4)) / 10.0, 0, 1)
    wrist_ik(R, hand, tgt, wt)
    finalize(R)
    cops.append(root)

# ------------------------------------------------------------------ the row of cops + kids between him and the doors
row = [('girl', 2, (-1.3, sy0 - 1.9), 185, [('idle_still', 0, 11.6), ('point_direct_traffic', 6.0, 10.0)]),
       ('kid', 0, (-0.6, sy0 - 2.5), 180, [('idle_still', 0, 20.0)]),
       ('kid', 1, (1.2, sy0 - 2.3), 190, [('idle_still', 0, 20.0)])]
for kind, v, pos, head, clips in row:
    sq = mocap.Sequence(FPS)
    for j, (c, a, b) in enumerate(clips):
        sq.add(c, start=a, end=b, blend=0.5)
    person(kind, v, sq, pos, head)

# ------------------------------------------------------------------ entrance: cop kneels to a kid (shot 3)
sq = mocap.Sequence(FPS); sq.add('idle', 0, 3.2); sq.add('kneel', start=0.4, end=4.4, blend=0.5); sq.add('idle_still', 0, 12, blend=0.6)
person('teen', 0, sq, (-6.0, -10.2), 30)
sq = mocap.Sequence(FPS); sq.add('idle_still', 0, 20)
person('kid', 3, sq, (-6.45, -9.55), 210)

# ------------------------------------------------------------------ aisle x=-5.2: toy box into a cart + high five (shot 5)
sq = mocap.Sequence(FPS); sq.add('idle', 0, 5.4); sq.add('place_object', start=1.6, end=5.0, blend=0.5); sq.add('idle_still', 0, 12, blend=0.5)
root, arm, meshes, R = person('girl', 0, sq, (-5.0, 3.2), 90)
PR = mocap.target_fk(R.T, R.M, R.hips)
fset = F(8.9) - 1
hand = PR[fset, R.T.map['RightHand']]
cart2, _ = props.cart('Cart2', (hand[0] + 0.35, hand[1] - 0.45, 0), math.radians(20), cast)
toy = props.toy_box('ToyLift', (0.3, 0.2, 0.26), (0.85, 0.15, 0.5), (0.2, 0.7, 0.9), cast)
for f in range(NF):
    if f < F(7.7) - 1:   # sitting on the shelf
        toy.location = (-5.0 - 1.0, 3.2, 0.66);
    elif f <= fset:
        h = PR[min(f, len(PR) - 1), R.T.map['RightHand']]; toy.location = (h[0], h[1], h[2] - 0.2)
    else:
        toy.location = (hand[0], hand[1], hand[2] - 0.2)
    toy.keyframe_insert('location', frame=f + 1)
sq = mocap.Sequence(FPS); sq.add('idle', 0, 7.6); sq.add('high_five', start=0.3, end=4.0, blend=0.4); sq.add('idle_still', 0, 12, blend=0.5)
person('teen', 2, sq, (5.4, 3.2), 180)
person('kid', 4, mocap.Sequence(FPS).add('idle', 0, 7.6).add('high_five', start=0.3, end=4.0, blend=0.4).add('idle_still', 0, 12, blend=0.5), (5.5, 2.3), 0)

# ------------------------------------------------------------------ crowd: cops with kids spread around (shot 4)
crowd = [('kid', 5, (-5.6, 2.6), 300), ('girl', 3, (6.0, -7.2), 200), ('kid', 3, (5.4, -6.8), 220)]
for kind, v, pos, head in crowd:
    person(kind, v, mocap.Sequence(FPS).add('idle_still', 0, 20.0), pos, head)

# ------------------------------------------------------------------ camera (sampled per frame from eased keys)
from scipy.interpolate import PchipInterpolator
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.sensor_width = 36; cam.rotation_mode = 'QUATERNION'
headP = P[:, I.T.map['Head']] + np.array([0, 0, 0.08])
def hp(t): return Vector(headP[min(F(t) - 1, nI - 1)])
def ip(t): return Vector(I_hips_end[min(F(t) - 1, nI - 1)])
s0 = Vector((sx0, sy0, 0))
V = Vector
K = [  # time, cam, target, lens, roll(deg)
    (0.00, hp(0.0) + V((0.12, -0.62, 0.02)), hp(0.0), 40, 0),                      # 1 tight on his face
    (0.40, hp(0.4) + V((0.16, -0.80, 0.03)), hp(0.4), 40, 0),
    (1.75, hp(1.75) + V((0.9, -2.9, 0.15)), ip(1.75) + V((0, -0.35, 0.25)), 30, 0),  #   pull back: him + loaded cart
    (2.35, hp(2.35) + V((0.75, -2.2, -0.85)), hp(2.35) + V((0, 0, -0.15)), 30, 0),  # 2 low angle
    (4.25, hp(4.25) + V((0.28, -0.85, -0.32)), hp(4.25), 38, -10),                 #   push to his face, roll
    (5.05, V((-1.4, -4.2, 1.45)), V((-3.4, -8.6, 0.9)), 28, -3),                    # 3 side track along the front aisle
    (6.55, V((-4.1, -7.7, 1.25)), V((-6.1, -9.9, 0.65)), 32, 0),                    #   lands on cop kneeling by a kid
    (7.70, V((-2.2, -12.0, 4.6)), V((-1.0, -1.0, 0.4)), 18, 0),                      # 4 pull back + rise: 3-4 pairs
    (9.05, V((-0.4, -12.7, 6.2)), V((0.0, 0.0, 0.3)), 17, 0),
    (9.55, V((-0.2, -12.7, 6.25)), V((0.1, 0.0, 0.3)), 17, 0),                       #   hold creep
    (10.45, ip(10.45) + V((0.45, 1.35, 0.75)), ip(10.45) + V((0, -5.0, 0.2)), 26, 0),  # 5 OTS behind him
    (11.25, ip(11.25) + V((0.38, 0.95, 0.65)), ip(11.25) + V((0, -5.0, 0.1)), 28, 0),
    (12.35, ip(12.35) + V((-1.6, 0.8, 0.85)), s0 + V((-0.4, -2.0, 1.1)), 24, 0),      # 6 follow his run
    (13.40, s0 + V((2.6, 0.9, 1.45)), s0 + V((-0.7, -2.0, 1.0)), 24, 0),              #   reveal pan along cops + kids
    (14.25, s0 + V((2.4, 0.1, 1.35)), s0 + V((0.3, -1.6, 1.0)), 26, 0),
    (14.85, ip(14.85) + V((0.12, 0.60, -0.04)), ip(14.85) + V((0, 0.16, -0.06)), 40, 0),  # 7 macro: cuffs
    (15.35, ip(15.35) + V((0.14, 0.70, 0.0)), ip(15.35) + V((0, 0.16, -0.04)), 40, 0),
    (16.25, ip(16.25) + V((1.2, 2.6, 0.7)), ip(16.25) + V((0, 0, 0.35)), 26, 0),        #   creep out: two cops hold his arms
    (16.85, hp(16.85) + V((1.4, -1.6, 0.0)), hp(16.85) + V((0, 0, -0.1)), 32, 0),       # 8 swing to his front
    (18.90, hp(18.9) + V((0.35, -1.0, -0.05)), hp(18.9) + V((0, 0, -0.08)), 40, 0),     #   slow push in on his face
]
tk = np.array([k[0] for k in K])
def interp(vals):
    return PchipInterpolator(tk, np.array(vals), axis=0)
iL = interp([list(k[1]) for k in K]); iT = interp([list(k[2]) for k in K])
iF = interp([k[3] for k in K]); iR = interp([k[4] for k in K])
for f in range(1, NF + 1):
    t = (f - 1) / FPS
    loc = V(iL(t)); tg = V(iT(t))
    q = (tg - loc).to_track_quat('-Z', 'Y')
    q = q @ Euler((0, 0, math.radians(float(iR(t))))).to_quaternion()
    cam.location = loc; cam.rotation_quaternion = q; cam.data.lens = float(iF(t))
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); cam.data.keyframe_insert('lens', frame=f)

# ------------------------------------------------------------------ render settings
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'
scn.cycles.samples = int(arg('--samples', 16)); scn.cycles.use_adaptive_sampling = True
scn.cycles.use_denoising = True; scn.cycles.denoiser = 'OPENIMAGEDENOISE'
scn.cycles.max_bounces = 4; scn.cycles.diffuse_bounces = 2; scn.cycles.glossy_bounces = 2; scn.cycles.transmission_bounces = 4
scn.render.use_motion_blur = False
rx = int(arg('--res', 720)); scn.render.resolution_x, scn.render.resolution_y = rx, rx * 16 // 9
scn.view_settings.view_transform = 'AgX'; scn.view_settings.look = 'AgX - Medium High Contrast'; scn.view_settings.exposure = -0.6
scn.render.image_settings.file_format = 'PNG'
if arg('--save'):
    bpy.ops.wm.save_as_mainfile(filepath=arg('--save'))
if arg('--render'):
    a, b = arg('--render', n=2)
    out = arg('--out', REPO + '/walmart_short/frames/')
    os.makedirs(out, exist_ok=True)
    step = int(arg('--step', 1))
    for f in range(int(a), int(b) + 1, step):
        fp = f'{out}/f{f:04d}.png'
        if os.path.exists(fp): continue
        scn.frame_set(f); scn.render.filepath = fp
        bpy.ops.render.render(write_still=True)
