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
    r = {'idiot': chars.make_idiot, 'teen': chars.make_cop_teen, 'girl': chars.make_cop_girl, 'kid': chars.make_kid}[kind]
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
seq.add('walk', start=0.5, end=4.0, speed=0.7, blend=0.5, turn=-90)   # walked out to his right, cops beside/behind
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
import cart_load
cart_load.build(cart, cast)
# hands on the grip bar (world): grip bar at cart (y + 0.0 local) -> world y = cy + 0 (cart rotated 180deg, local y=0 -> world)
w = np.zeros(NF)
for f in range(NF):
    if f <= release: w[f] = 1.0
    else: w[f] = max(0.0, 1 - (f - release) / 9.0)
w = smooth1(w, 1.5)
for side, sx in (('Left', 0.17), ('Right', -0.17)):
    tgt = np.stack([cx + sx, cy + 0.07, np.full(NF, 1.06)], 1)
    wrist_ik(I, side, tgt[:nI] if len(tgt) >= nI else np.vstack([tgt, np.repeat(tgt[-1:], nI - NF, 0)]), np.r_[w, np.zeros(max(0, nI - NF))][:nI])
# hands up (13.15-14.35): he freezes, lets go, slowly raises both hands, palms forward
P = mocap.target_fk(I.T, I.M, I.hips)
fr = np.arange(nI)
def ramp(t0, t1): x = np.clip((fr - F(t0)) / max(1, F(t1) - F(t0)), 0, 1); return x * x * (3 - 2 * x)
wu = ramp(13.15, 13.85) * (1 - ramp(14.35, 14.75))
for side, s in (('Left', 1), ('Right', -1)):
    sh = P[:, I.T.map[side + 'Arm']]
    wrist_ik(I, side, sh + np.array([s * 0.30, -0.12, 0.16]), wu)
# hands behind his back from 14.55 s (wrists 14 cm apart, cuffs close ~14.95/15.2)
P = mocap.target_fk(I.T, I.M, I.hips)
hipsP = P[:, I.T.map['Hips']]
wb = ramp(14.45, 14.9)
for side, sx in (('Left', 0.095), ('Right', -0.095)):
    tgt = hipsP + np.array([sx, 0.21, -0.03])
    if nI > F(16.3):   # walking out (turned to -X): keep the offset in his own frame
        pass
    wrist_ik(I, side, tgt, wb * (1 - ramp(16.3, 16.5)))
# walking out: wrists behind his back in his own heading frame
P = mocap.target_fk(I.T, I.M, I.hips)
hipsP = P[:, I.T.map['Hips']]
lu, ru = P[:, I.T.map['LeftUpLeg']], P[:, I.T.map['RightUpLeg']]
lft = lu - ru; lft[:, 2] = 0; lft /= np.linalg.norm(lft, axis=1, keepdims=True)
back = np.cross([0, 0, 1.0], lft)   # up x left = backwards
for side, s in (('Left', 1), ('Right', -1)):
    tgt = hipsP + lft * (s * 0.095) + back * 0.21 + np.array([0, 0, -0.03])
    wrist_ik(I, side, tgt, ramp(16.3, 16.5))
T_ = I.T; Mh = I.M.copy(); Ph = mocap.target_fk(T_, Mh, I.hips)
wdn = ramp(15.6, 16.1)
for bone, share in (('Neck', 0.45), ('Head', 0.55)):
    ib = T_.j(bone)
    if ib is None: continue
    side_ax = Ph[:, T_.map['LeftUpLeg']] - Ph[:, T_.map['RightUpLeg']]
    Rr = mocap.rot_axis(side_ax, np.radians(22 * share) * wdn)
    desc = {ib}
    for i in T_.order:
        if T_.parent[i] in desc: desc.add(i)
    for i in desc: Mh[:, i] = Rr @ Mh[:, i]
I.M = Mh
finalize(I)
P = mocap.target_fk(I.T, I.M, I.hips)
# handcuffs: one ring AROUND each wrist (centred on the wrist joint, axis along the forearm, sized to clear the
# wrist mesh), chain links between them. The ring set from props.handcuffs is re-used.
cuffs = props.handcuffs('Cuffs', cast)
kids = list(cuffs.children)
rings = [o for o in kids if o.name.startswith('CuffRing')]
locks = [o for o in kids if o.name.startswith('CuffLock')]
links = [o for o in kids if o.name.startswith('CuffLink') or o.name.startswith('CuffSwivel')]
for o in kids:
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
rings.sort(key=lambda o: o.location.x)
for l in locks:                     # lock boxes left off: the rings alone close around the wrists
    l.location = (0, 0, -5)
link_rest = [o.location.copy() for o in links]
CUFF_T = {'Right': 14.95, 'Left': 15.2}
dg = bpy.context.evaluated_depsgraph_get()
def wrist_frame(side, f):
    e = P[f, I.T.map[side + 'ForeArm']]; w = P[f, I.T.map[side + 'Hand']]
    ax = (w - e) / np.linalg.norm(w - e)
    return w - ax * 0.025, ax
# size the rings from the real wrist mesh at a cuffed frame
scn.frame_set(F(15.6)); dg = bpy.context.evaluated_depsgraph_get()
need = 0.0
for side in ('Left', 'Right'):
    c, ax = wrist_frame(side, F(15.6) - 1)
    gn = {I.T.bnames[I.T.map[side + 'Hand']], I.T.bnames[I.T.map[side + 'ForeArm']]}
    for m in I_meshes:
        if m.type != 'MESH': continue
        gi = {g.index for g in m.vertex_groups if g.name in gn}
        if not gi: continue
        ev = m.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world
        for v, vo in zip(me.vertices, m.data.vertices):
            if sum(g.weight for g in vo.groups if g.group in gi) < 0.5: continue
            d = np.array(mw @ v.co) - c; a_ = d @ ax
            if abs(a_) < 0.02: need = max(need, float(np.linalg.norm(d - a_ * ax)))
        ev.to_mesh_clear()
need = min(need or 0.03, 0.047)   # sleeve-cuff verts inflate the measure; checked per frame below
ring_scale = (need + 0.006 + 0.0055) / 0.036
print('wrist radius', round(need, 4), 'ring scale', round(ring_scale, 3))
CUFF_RING_SCALE = ring_scale
for f in range(NF):
    fi = min(f, nI - 1)
    for r, side in zip(rings, ('Right', 'Left')):     # ring at -x = his right wrist
        on = f >= F(CUFF_T[side]) - 1
        c, ax = wrist_frame(side, fi)
        q = Vector((0, 0, 1)).rotation_difference(Vector(ax))
        sc = ring_scale if on else 0.001
        r.matrix_world = Matrix.Translation(Vector(c) if on else Vector((0, 0, -5))) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((sc, sc, 1.6 if on else 0.001, 1))
        r.keyframe_insert('location', frame=f + 1); r.keyframe_insert('rotation_euler', frame=f + 1); r.keyframe_insert('scale', frame=f + 1)
    both = f >= F(CUFF_T['Left']) - 1
    cR, _ = wrist_frame('Right', fi); cL, _ = wrist_frame('Left', fi)
    mid = (cR + cL) / 2; span = cL - cR
    for o, rest in zip(links, link_rest):
        p = mid + span * (rest.x / 0.15) + np.array([0, 0, -0.012])
        o.location = Vector(p) if both else Vector((0, 0, -5))
        o.keyframe_insert('location', frame=f + 1)
cuffs.location = (0, 0, -5)
I_hips_end = P[:, I.T.map['Hips']]
stop_xy = (hx[stopF], hy[stopF])


def upper_arm_pt(side, frac=0.55):
    a = P[:, I.T.map[side + 'Arm']]; e = P[:, I.T.map[side + 'ForeArm']]
    return a + (e - a) * frac

# ------------------------------------------------------------------ beats (one module each, built by parallel sessions)
from types import SimpleNamespace
ctx = SimpleNamespace(F=F, FPS=FPS, NF=NF, person=person, wrist_ik=wrist_ik, finalize=finalize, smooth1=smooth1,
                      key_obj=key_obj, ease=ease, I=I, I_arm=I_arm, P=P, nI=nI, hx=hx, hy=hy, stopF=stopF, release=release,
                      stop_xy=stop_xy, cart=cart, cuffs=cuffs, cast=cast, mocap=mocap, chars=chars, props=props,
                      upper_arm_pt=upper_arm_pt, chars_built=[])
sx0, sy0 = stop_xy
import beat_shop, beat_arrest
beat_shop.build(ctx)       # shots 3-4: cops WITH kids at the shelves
beat_arrest.build(ctx)     # shots 6-8: stop, arrest from behind, walk out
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
    (1.75, hp(1.75) + V((1.5, -2.3, 0.3)), ip(1.75) + V((0, -0.35, 0.25)), 30, 0),  #   pull back: him + loaded cart
    (2.35, hp(2.35) + V((1.55, -1.35, -0.75)), hp(2.35) + V((0, 0, -0.15)), 30, 0),  # 2 low angle
    (4.25, hp(4.25) + V((0.62, -0.62, -0.3)), hp(4.25), 38, -10),                 #   push to his face, roll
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
    (14.85, ip(14.85) + V((0.38, 0.62, -0.02)), ip(14.85) + V((0, 0.22, -0.04)), 40, 0),  # 7 macro: cuffs
    (15.35, ip(15.35) + V((0.42, 0.74, 0.02)), ip(15.35) + V((0, 0.22, -0.03)), 40, 0),
    (16.25, ip(16.25) + V((1.2, 2.6, 0.7)), ip(16.25) + V((0, 0, 0.35)), 26, 0),        #   creep out: two cops hold his arms
    (16.85, hp(16.85) + V((0.5, -2.0, 0.0)), hp(16.85) + V((0, 0, -0.1)), 32, 0),       # 8 swing to his front
    (18.90, hp(18.9) + V((0.08, -1.05, -0.12)), hp(18.9) + V((0, 0, -0.08)), 40, 0),     #   slow push in on his face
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
scn.view_settings.view_transform = 'AgX'; scn.view_settings.look = 'AgX - Medium High Contrast'; scn.view_settings.exposure = -1.3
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
