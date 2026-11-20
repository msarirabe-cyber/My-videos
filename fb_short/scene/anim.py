"""The Facebook Burglar - full timeline.
Usage: python3 -I anim.py -- OUTDIR W H SAMPLES FRAME_START FRAME_END [--no-render]
Frames are 1-based at 24 fps: t = (f-1)/24."""
import sys, os, math, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix, Quaternion
from bpy_extras.object_utils import world_to_camera_view
import chars, poses, world, sets, actors, motion
from actors import Frame, yaw_facing
from poses import smooth

FPS = 24
NFR = 920                      # 38.3 s
args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]
W, H, SMP = int(args[1]), int(args[2]), int(args[3])
F0, F1 = int(args[4]), int(args[5])
RENDER = '--no-render' not in args
ONLY = None
for a_ in args:
    if a_.startswith('--only='):
        ONLY = set(int(x) for x in a_[7:].split(','))
os.makedirs(OUT, exist_ok=True)


def T(f):
    return (f - 1) / FPS


def fr(t):
    return int(round(t * FPS)) + 1


def ease(u):
    return smooth(u)


def ease_out(u):
    u = max(0, min(1, u))
    return 1 - (1 - u) ** 3


def ease_in_out_fast(u):
    """Quick start, quick finish - camera starts moving at full speed on the cut."""
    u = max(0, min(1, u))
    return 0.35 * u + 0.65 * smooth(u)


def catmull(pts, u):
    """Catmull-Rom through pts for u in [0,1]."""
    pts = [Vector(p) for p in pts]
    n = len(pts) - 1
    x = max(0, min(0.99999, u)) * n
    i = int(x)
    t = x - i
    p0 = pts[max(i - 1, 0)]
    p1 = pts[i]
    p2 = pts[min(i + 1, n)]
    p3 = pts[min(i + 2, n)]
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)


# =========================================================================== build
bpy.ops.wm.read_factory_settings(use_empty=True)
world.render_setup(W, H, SMP)
S = bpy.context.scene
S.frame_start, S.frame_end = 1, NFR
H_ = world.build_sets()
P, pm, pacts = chars.load_parker()
CAST = {k: chars.load_mrman(k, k) for k in ('dad', 'mom', 'son', 'cop1', 'cop2')}
sack = chars.make_sack('sack')
cam = world.cam('cam', 28)
FAR = Vector((300, 300, -60))
D = sets.DESK
W1 = sets.W1
JB = sets.JBOX
sash = H_['sash']
SASH_UP = (W1['z0'] + W1['z1']) / 2 - W1['z0'] - 0.02

# office chair: seat height from the sit action
_p = P.sample(pacts['sit'], 100)
_F = Frame(P, _p, (0, 0, 0), yaw_facing(-1, 0))
SIT_HIP0 = _F.head_w('Hips')
SIT_LOC = Vector((D['x'] + 1.17, D['y'], 0)) - Vector((SIT_HIP0.x, SIT_HIP0.y, 0))
SEAT_Z = 0.41
CHAIR = Vector((D['x'] + 1.2, D['y'], 0))
sets.office_chair(SEAT_Z, CHAIR.x, CHAIR.y)

# =========================================================================== per-frame state
class St:
    def __init__(self):
        self.parker = None          # (pose, loc, yaw) or None (hidden)
        self.cast = {}              # name -> (pose, loc, yaw)
        self.sack = None            # world matrix or None
        self.cam = None             # (loc, target, lens, roll)
        self.state = 'night'
        self.screen = (6, 0.0)
        self.sash = 1.0             # 0 closed .. 1 open
        self.anchors = {}           # name -> world point


SHOTS = []


def shot(t0, t1):
    def deco(fn):
        SHOTS.append((t0, t1, fn))
        return fn
    return deco


# --------------------------------------------------------------------------- A1 0.00-1.10
# Camera flies over the roof and dives to the window; Parker climbs out with the sack.
def climb_out_pose(u):
    """u 0..1: kneeling on the sill (right knee), left leg over and reaching down outside."""
    yaw = 0.0                                    # facing -Y (out of the house)
    p = poses.stand(P.rest_pose())
    hips = motion.lerpv((-3.97, 0.26, 0.98), (-3.97, 0.10, 0.86), ease(u))
    loc = motion.place_hips(P, p, yaw, hips)
    F = Frame(P, p, loc, yaw)
    # lean the body out through the opening
    p.rot_world('Hips', F.da(F.left), 0.0)
    poses.spine_bend(p, fwd=0.55 + 0.1 * u)
    poses.look(p, pitch=0.25 - 0.3 * u, yaw=0.1)
    F = Frame(P, p, loc, yaw)
    # right knee on the sill, shin lying back on the stool
    F.foot('Right', Vector((-4.14, 0.47, 0.50)), F.fwd * 1 + Vector((0, 0, -0.6)), F.fwd * -1 + Vector((0, 0, -0.3)))
    # left leg over the sill, foot lowering to the ground outside
    F.foot('Left', motion.lerpv((-3.82, -0.32, 0.30), (-3.82, -0.40, 0.11), ease(u)),
           F.fwd + Vector((0, 0, 0.3)), F.fwd * 0.6 + Vector((0, 0, -0.4)))
    # left hand grips the window jamb, right hand holds the sack over the shoulder
    F.hand('Left', Vector((-3.40, 0.05, 1.02 - 0.06 * u)), -F.fwd * 0.3 + Vector((0, 0, -1)) + F.left,
           Vector((0.6, -0.8, -0.1)), Vector((1, 0.1, 0)), curl=1.15, thumb=0.6)
    M = actors.carry_sack_pose(F, 'Right')
    return p, loc, yaw, M, F


@shot(0.0, 1.1)
def A1(t, st):
    u = t / 1.1
    p, loc, yaw, M, F = climb_out_pose(u)
    st.parker = (p, loc, yaw)
    st.sack = M
    st.sash = 1.0
    path = [(-2.3, 3.6, 9.2), (-2.9, -2.2, 6.6), (-3.4, -2.9, 3.4), (-3.5, -2.55, 1.55)]
    tg = [(-3.3, -4.5, 1.0), (-3.85, -0.4, 0.9), (-3.95, -0.2, 1.05), (-3.97, -0.1, 1.15)]
    v = ease_in_out_fast(u)
    st.cam = (catmull(path, v), catmull(tg, v), 24, 0.0)
    st.anchors['parker_head'] = F.head_w('Head') + Vector((0, 0, 0.22))


# --------------------------------------------------------------------------- A2 1.10-2.20
# Fast swing through the window into the living room, ending on the glowing screen.
SCREEN_C = Vector((D['x'] + 0.23, D['y'], D['top'] + 0.38))


@shot(1.1, 2.2)
def A2(t, st):
    u = (t - 1.1) / 1.1
    v = ease_in_out_fast(u)
    loc = catmull([(-3.9, 0.45, 1.5), (-4.0, 1.4, 1.42), (-4.2, 2.35, 1.3)], v)
    a0 = math.atan2(5.5 - 0.45, -3.6 + 3.9)               # into the room: lamp + couch
    a1 = math.atan2(SCREEN_C.y - 2.35, SCREEN_C.x + 4.2)  # toward the screen
    a = a0 + ((a1 - a0 + math.pi) % (2 * math.pi) - math.pi) * v
    tgt = loc + Vector((math.cos(a), math.sin(a), -0.2 - 0.05 * v))
    st.cam = (loc, tgt, 22, 0.0)
    st.sash = 1.0
    st.screen = (6, 0.0)
    st.anchors['screen'] = SCREEN_C


# --------------------------------------------------------------------------- A3 2.20-3.375
@shot(2.2, 3.375)
def A3(t, st):
    u = (t - 2.2) / 1.175
    v = ease_out(u * 1.15)
    loc = motion.lerpv((-4.2, 2.35, 1.3), (SCREEN_C.x + 0.78, D['y'] + 0.01, SCREEN_C.z + 0.02), v)
    st.cam = (loc, SCREEN_C + Vector((0, 0, -0.01)), motion.lerpv((22, 0, 0), (33, 0, 0), v).x, 0.0)
    st.sash = 1.0
    st.screen = (6, 0.0)
    st.anchors['screen'] = SCREEN_C
    st.anchors['logout'] = screen_point(854 + 78, 32)


def screen_point(px, py, scroll_fixed=True):
    """World point on the monitor for a page pixel (1024x794 visible)."""
    sw, shh = 0.40, 0.31
    y = D['y'] + (px / 1024 - 0.5) * sw
    z = SCREEN_C.z + (0.5 - py / 794) * shh
    return Vector((SCREEN_C.x + 0.001, y, z))


# --------------------------------------------------------------------------- B 3.375-5.22
@shot(3.375, 5.22)
def B(t, st):
    u = (t - 3.375) / (5.22 - 3.375)
    v = ease_in_out_fast(u)
    loc = catmull([(-16.0, -12.0, 1.2), (-13.0, -15.5, 5.0), (-9.0, -21.0, 13.0)], v)
    tgt = catmull([(-4.0, -11.5, 1.6), (-3.0, -6.0, 2.0), (-2.0, -1.0, 2.5)], v)
    st.cam = (loc, tgt, 26, 0.0)
    st.sash = 0.0


# --------------------------------------------------------------------------- C 5.22-8.48
C_PATH = [(-2.55, -3.75), (-3.9, -1.25)]


def parker_tiptoe(t):
    pose, loc, yaw, done = motion.walk_frame(P, pacts, 'parker', t, C_PATH, rate=0.55)
    F = Frame(P, pose, loc, yaw)
    motion.tiptoe(F, t)
    F = Frame(P, pose, loc, yaw)
    M = actors.carry_sack_pose(F, 'Right')
    return pose, loc, yaw, M, F


@shot(5.22, 6.8)
def C1(t, st):
    tt = t - 5.22
    p, loc, yaw, M, F = parker_tiptoe(tt)
    st.parker = (p, loc, yaw)
    st.sack = M
    u = tt / 1.58
    # side tracking: camera keeps pace on his right, slightly ahead
    hips = F.head_w('Hips')
    right = -F.left
    cl = hips + right * motion.lerpv((2.6, 0, 0), (2.2, 0, 0), u).x + F.fwd * (0.9 - 0.5 * u) + Vector((0, 0, 0.25))
    st.cam = (cl, hips + Vector((0, 0, 0.15)) + F.fwd * 0.2, 28, 0.0)
    st.sash = 0.0
    st.anchors['parker_head'] = F.head_w('Head') + Vector((0, 0, 0.3))


# =========================================================================== evaluate timeline
def state_at(f):
    t = T(f)
    st = St()
    for t0, t1, fn in SHOTS:
        if t0 - 1e-9 <= t < t1 - 1e-9:
            fn(t, st)
            st.shot = fn.__name__
            return st
    return None


frames = list(range(F0, F1 + 1))
anchors = {}
t_bake = time.time()
DAY = {'M', 'N', 'O', 'P', 'Q'}
for f in frames:
    st = state_at(f)
    if st is None:
        raise SystemExit('no shot defined for frame %d (t=%.2f)' % (f, T(f)))
    # Parker
    if st.parker:
        P.store(f, *st.parker)
    else:
        P.store(f, poses.stand(P.rest_pose()), FAR, 0, hide=True)
    for k, (r, m, a) in CAST.items():
        if k in st.cast:
            r.store(f, *st.cast[k])
        else:
            r.store(f, poses.stand(r.rest_pose()), FAR, 0, hide=True)
    actors.key_obj(sack, f, st.sack if st.sack is not None else Matrix.Translation(FAR), hide=st.sack is None)
    # camera
    loc, tgt, lens, roll = st.cam
    cam.location = loc
    world.look_at(cam, tgt, roll)
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_quaternion', frame=f)
    cam.data.lens = lens
    cam.data.keyframe_insert('lens', frame=f)
    world.set_state('day' if st.shot[0] in DAY else 'night', f)
    world.set_screen(st.screen[0], st.screen[1], f)
    sash.location.z = SASH_UP * st.sash
    sash.keyframe_insert('location', frame=f)
    anchors[f] = {'shot': st.shot, 'pts': {k: list(v) for k, v in st.anchors.items()}}

P.bake([])
for k, (r, m, a) in CAST.items():
    r.bake()
world.constant_interp_all()
print('BAKED', len(frames), 'frames in', round(time.time() - t_bake, 1), 's', flush=True)

# project anchors to screen space
for f in frames:
    S.frame_set(f)
    pts = {}
    for k, v in anchors[f]['pts'].items():
        c = world_to_camera_view(S, cam, Vector(v))
        # occluded anchors (something solid between camera and point) are reported as behind
        dg = bpy.context.evaluated_depsgraph_get()
        o = cam.matrix_world.translation
        dv = Vector(v) - o
        hit = S.ray_cast(dg, o, dv.normalized(), distance=max(0.0, dv.length - 0.35))
        z = c.z if not (hit[0] and not hit[4].name.startswith(('parker', 'sack', 'screen', 'glass', 'w1_'))) else -1
        pts[k] = [c.x, 1 - c.y, z]
    anchors[f]['px'] = pts
json.dump(anchors, open(os.path.join(OUT, 'anchors_%d_%d.json' % (F0, F1)), 'w'))

if RENDER:
    times = []
    for f in frames:
        path = os.path.join(OUT, 'f%04d.png' % f)
        if os.path.exists(path) or (ONLY and f not in ONLY):
            continue
        S.frame_set(f)
        S.render.filepath = path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        times.append(time.time() - t0)
        print('FRAME', f, round(times[-1], 1), flush=True)
    if times:
        print('RENDER_AVG', sum(times) / len(times), 'TOTAL', sum(times))
