"""swing_short 0-6 s preview scene (beats 1-3): handshake, glide to the swing,
soap pour (owner-chosen angle: low front view, head tipped back, jug over his face).
  python preview.py -- [--render START END] [--samples N] [--out DIR] [--save f.blend]
Frame 1 = 0.00 s, 30 fps."""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(HERE + '/../..')
sys.path.insert(0, HERE); sys.path.insert(0, REPO + '/mocap')
import chars, props, park, mocap, handpose as hp
import closeups as cu

FPS = 30
def F(t): return int(round(t * FPS)) + 1
NF = F(6.10)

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
    mocap.write_action(res.T, res.M, res.hips, 1, res.action.name)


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


# ------------------------------------------------------------- beat 1: the bet (0 - 2.7 s)
meet = np.array([1.7, -3.4, 1.02])
A = apply_clip(chars.make_idiot, 'idle_still', (meet[0] + 0.13, meet[1] + 0.34), 0)
B = apply_clip(lambda: chars.make_friend_teen(0), 'idle_still', (meet[0] - 0.13, meet[1] - 0.34), 180)
# friends 2 + 3 stand in a row right next to friend 1 (~0.6 m apart), all facing the idiot
idiot_xy = np.array([meet[0] + 0.13, meet[1] + 0.34])
def facing(xy):            # heading (deg) that faces the idiot: 0 = -Y, 90 = +X
    d = idiot_xy - np.asarray(xy); return math.degrees(math.atan2(d[0], -d[1]))
# semicircle round the idiot (r ~0.9 m): friend1 at -90 deg (shaking hands), friend2 at -150, friend3 at 165
g_xy = (meet[0] - 0.65, meet[1] - 0.11); c_xy = (meet[0] - 0.74, meet[1] + 0.57)
G = apply_clip(chars.make_friend_girl, 'idle_still', g_xy, facing(g_xy))
C3 = apply_clip(lambda: chars.make_friend_teen(1), 'idle_still', c_xy, facing(c_xy), start=1.0)
# handshake: wrists on a pumping meet point (2 pumps, 0.8-2.0 s), relative hand pose fixed
pump = np.zeros(len(A[3].M))
for i in range(len(pump)):
    t = (i) / FPS
    if 0.8 <= t <= 2.0:
        pump[i] = 0.035 * math.sin((t - 0.8) / 0.6 * 2 * math.pi) * ease((t - 0.8) / 0.15) * ease((2.0 - t) / 0.15)
for (root, arm, meshes, res), sy, px in ((A, 1, 1.0), (B, -1, -1.0)):
    T = res.T; Fr = range(len(res.M))
    wrist = meet + np.array([-0.026 * px, 0.062 * sy, 0.0])
    tg = np.repeat(wrist[None], len(res.M), 0); tg[:, 2] += pump
    res.M = hp.reach(T, res.M, res.hips, 'Right', tg)
    res.M = hp.set_hand(T, res.M, 'Right', Fr, np.array([0.25 * px, -1.0 * sy, -0.08]), np.array([px, 0.0, 0.0]))
    res.M = hp.curl(T, res.M, 'Right', Fr, (28, 40, 26), thumb=(5, 25, 18))
# eyes: the two shaking hands look at each other, the friends watch the handshake;
# at 2.55-3.0 s everyone turns to the swing (others ~0.2 s after the idiot)
swing_pt = np.array([0.0, 0.0, 0.8])
eyesA = mocap.target_fk(A[3].T, A[3].M, A[3].hips)[:, A[3].T.j('Head')] + np.array([0, 0, 0.07])
eyesB = mocap.target_fk(B[3].T, B[3].M, B[3].hips)[:, B[3].T.j('Head')] + np.array([0, 0, 0.07])
clasp = np.repeat(meet[None], len(A[3].M), 0) + np.array([0, 0, 0.15])
for (root, arm, meshes, res), t0, partner in ((A, 2.55, eyesB), (B, 2.75, eyesA), (G, 2.75, eyesA), (C3, 2.8, eyesA)):
    n = len(res.M); t = np.arange(n) / FPS
    k = ease((t - t0) / 0.45)                                  # 0 = partner, 1 = swing
    tg = partner[:n] * (1 - k)[:, None] + swing_pt[None] * k[:, None]
    res.M = hp.aim_head(res.T, res.M, res.hips, tg)
for X in (A, B, G, C3):
    write(X[3])
# beat-1 people leave the frame for good once the camera is on the swing
for X in (A, B, G, C3):
    hide_between(X[2] + [X[1]], F(3.25))

# ------------------------------------------------------------- beat 3: soap (3.66 - 6.1 s)
at = np.array([-0.6, -2.0])
I = apply_clip(chars.make_idiot, 'idle_still', tuple(at), -90)
root, arm, meshes, res = I
T = res.T; Fr = range(len(res.M)); fref = F(4.5) - 1
res.M = hp.tilt_head_back(T, res.M, res.hips, Fr, 35)
for sd in ('Left', 'Right'):
    res.M = hp.shrug(T, res.M, res.hips, sd, Fr, 32)
write(res); scn.frame_set(fref + 1)
top = np.array(cu.crown(meshes))
half = 0.106 / 2
fwd = np.array([-0.45, 0.0, 0.89]); fwd /= np.linalg.norm(fwd)
P0 = mocap.target_fk(T, res.M, res.hips)[fref]
L = np.linalg.norm(T.H[T.j('LeftForeArm')] - T.H[T.j('LeftArm')]) + np.linalg.norm(T.H[T.j('LeftHand')] - T.H[T.j('LeftForeArm')])
headm = [o for o in meshes if o.data.materials and any(k in o.data.materials[0].name for k in ('Skin', 'Hair'))]


def wrists(Cc):
    out = {}
    for sd, sy in (('Left', -1), ('Right', 1)):
        out[sd] = Cc + np.array([0, sy * (half + 0.001), 0]) - fwd * 0.045 + np.array([0, sy * 0.014, 0])
    return out


cap_l = np.array([0.056, 0.0, 0.29]); cen_l = np.array([-0.005, 0.0, 0.15])
Cc = None; tilt = None
for dz in np.arange(0.14, -0.10, -0.01):
    for dx in (-0.14, -0.17, -0.20, -0.23):
        Ct = top + np.array([dx, 0.0, dz]); w = wrists(Ct)
        if all(np.linalg.norm(w[sd] - P0[T.j(sd + 'Arm')]) < 0.99 * L for sd in w):
            Cc = Ct; break
    if Cc is not None:
        break
for t in range(125, 85, -5):
    Rt = np.array(Matrix.Rotation(math.radians(t), 3, 'Y'))
    cap = Cc + Rt @ (cap_l - cen_l)
    h = cu.head_hit(headm, Vector(cap) + Vector((0, 0, 0.5)))
    if h is None or cap[2] - h[0].z > 0.02:
        tilt = t; break
print('POUR C-top', np.round(Cc - top, 3), 'tilt', tilt)
for sd, sy in (('Left', -1), ('Right', 1)):
    res.M = hp.reach(T, res.M, res.hips, sd, wrists(Cc)[sd], pole=P0[T.j(sd + 'Arm')] + np.array([0.1, sy * 0.6, -0.25]))
    res.M = hp.set_hand(T, res.M, sd, Fr, fwd, np.array([0, -sy * 1.0, 0]))
pl, _ = hp.palm_point(T, res.M, res.hips, 'Left', fref); pr, _ = hp.palm_point(T, res.M, res.hips, 'Right', fref)
mid = (pl + pr) / 2
jug, jms = props.detergent()
Rj = Vector((0, 1, 0)).rotation_difference(Vector(pr - pl).normalized()).to_matrix().to_4x4() @ Matrix.Rotation(math.radians(tilt), 4, 'Y')
jug.matrix_world = Matrix.Translation(Vector(mid) - (Rj @ Vector(tuple(cen_l)))) @ Rj
bpy.context.view_layer.update()
jmesh = max(jms, key=lambda o: len(o.data.polygons))
# fit both hands on the reference frame (single-frame copy), then copy the hand pose to every frame
one = type('R', (), {})(); one.T = T; one.M = res.M[fref:fref + 1].copy(); one.hips = res.hips[fref:fref + 1].copy(); one.action = res.action
wr1 = lambda: mocap.write_action(T, one.M, one.hips, fref + 1, res.action.name + '_fit')
wr1()
for sd, push in (('Left', (0, -1, 0)), ('Right', (0, 1, 0))):
    d = hp.fit_hold(T, one, sd, jmesh, push, fref + 1, wr1, clearance=0.003)
    print('FIT', sd, round(float(d), 4))
Pone = mocap.target_fk(T, one.M, one.hips)[0]
for sd in ('Left', 'Right'):
    h = T.j(sd + 'Hand')
    tg = np.repeat(Pone[h][None], len(res.M), 0)
    res.M = hp.reach(T, res.M, res.hips, sd, tg, pole=P0[T.j(sd + 'Arm')] + np.array([0.1, (-0.6 if sd == 'Left' else 0.6), -0.25]))
    for k in hp._subtree(T, h):
        res.M[:, k] = one.M[0, k]
write(res)
# B is out of the camera's view until the glide reaches him: no pop
for o in meshes + [arm, jug] + jms:        # hidden before 3.25 s, visible after
    pass
cap_w = Vector(tuple(np.array(jug.matrix_world @ Vector(tuple(cap_l)))))
scn.frame_set(fref + 1)
soap_objs = cu.soap(cap_w, headm)
# soap starts flowing at 3.85 s: stream grows, gel appears
stream = soap_objs[0]
stream.data.bevel_factor_mapping_end = 'SPLINE'
stream.data.bevel_factor_end = 0.0; stream.data.keyframe_insert('bevel_factor_end', frame=F(3.85))
stream.data.bevel_factor_end = 1.0; stream.data.keyframe_insert('bevel_factor_end', frame=F(4.05))
for i, o in enumerate(soap_objs[1:]):
    s = o.scale.copy(); f0 = F(4.05 + 0.08 * i)
    o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=1); o.keyframe_insert('scale', frame=f0)
    o.scale = s; o.keyframe_insert('scale', frame=f0 + 6)


# ------------------------------------------------------------- camera (one continuous move)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.sensor_fit = 'VERTICAL'
tgt = bpy.data.objects.new('CamTgt', None); scn.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
face_tgt = Vector(tuple(top)) + Vector((-0.10, 0, -0.02))
seat = SW['seat'].matrix_world.translation + Vector((0, 0, 0.25))
m3 = Vector(tuple(meet))
pc = Vector(tuple(top)) + Vector((-0.05, 0, 0.0))          # owner-chosen pour angle: low front 3/4
KEYS = [  # time, cam location, target, lens
    (0.00, m3 + Vector((1.55, -0.62, 0.30)), m3 + Vector((-0.12, 0.0, 0.30)), 32),     # starts close on the clasp ...
    (1.36, m3 + Vector((2.30, -0.95, 0.40)), m3 + Vector((-0.25, 0.05, 0.30)), 27),     # ... pulls back: the whole group
    (2.55, m3 + Vector((1.75, -0.62, 0.32)), m3 + Vector((-0.10, 0.0, 0.32)), 31),     # pushes in again
    (3.15, Vector((1.05, -1.95, 0.95)), seat, 35),                                       # glide to the baby swing
    (3.40, Vector((0.92, -1.85, 0.92)), seat + Vector((0, 0, -0.03)), 37),               # creep on the swing
    (3.80, Vector((-0.30, -3.20, 1.10)), Vector((-0.40, -1.10, 1.15)), 26),              # wide arc (1.2 m clear of him): swing + him
    (4.20, pc + Vector((-1.30, -1.00, -0.22)), pc + Vector((0, 0, -0.08)), 40),          # face + jug, low front 3/4 (owner's angle)
    (5.30, pc + Vector((-1.60, -1.25, -0.28)), pc + Vector((0, 0, -0.10)), 38),          # slow pull back
    (5.75, Vector((-0.55, -3.35, 1.05)), Vector((-0.20, -0.70, 0.85)), 30),              # arc round his left side toward the swing
]
import json
_k = json.load(open(os.path.join(HERE, 'cams.json')))['6.10']
KEYS.append((6.10, Vector(_k['loc']), Vector(_k['target']), _k['lens']))      # glide to beat 4 (the swing)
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
