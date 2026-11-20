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
SIT_LOC = Vector((D['x'] + 1.0, D['y'], 0)) - Vector((SIT_HIP0.x, SIT_HIP0.y, 0))
SEAT_Z = 0.365
CHAIR = Vector((D['x'] + 1.03, D['y'], 0))
chair = sets.office_chair(SEAT_Z, CHAIR.x, CHAIR.y)
CHAIR_BACK = 0.4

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
        self.lid = 0.0              # jewelry box lid 0 closed .. 1 open
        self.loot = 'box'           # 'box' | world matrix | None (gone)
        self.door = 0.0             # front door 0 closed .. 1 open
        self.face = 0.0             # blue screen-glow on Parker's face (energy W)
        self.jaw = 0.0
        self.chair = 0.0            # chair rolled back from the desk (m)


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
    hips = motion.lerpv((-3.97, 0.24, 1.02), (-3.97, 0.10, 0.92), ease(u))
    loc = motion.place_hips(P, p, yaw, hips)
    F = Frame(P, p, loc, yaw)
    # lean the body out through the opening
    p.rot_world('Hips', F.da(F.left), 0.0)
    poses.spine_bend(p, fwd=0.55 + 0.1 * u)
    poses.look(p, pitch=0.25 - 0.3 * u, yaw=0.1)
    F = Frame(P, p, loc, yaw)
    # right knee on the sill, shin lying back on the stool
    F.foot('Right', Vector((-4.14, 0.5, 0.645)), F.fwd * 1 + Vector((0, 0, -0.6)), F.fwd * -1 + Vector((0, 0, -0.3)))
    # left leg over the sill, foot lowering to the ground outside
    F.foot('Left', motion.lerpv((-3.82, -0.32, 0.30), (-3.82, -0.40, 0.11), ease(u)),
           F.fwd + Vector((0, 0, 0.3)), F.fwd * 0.6 + Vector((0, 0, -0.4)))
    # left hand grips the window jamb, right hand holds the sack over the shoulder
    F.hand('Left', Vector((-3.405, 0.07, 1.05 - 0.06 * u)), -F.fwd * 0.3 + Vector((0, 0, -1)) + F.left,
           Vector((0.0, -0.25, 1.0)), Vector((1, 0, 0)), curl=0.25, thumb=0.2)
    M = actors.carry_sack_pose(F, 'Right')
    return p, loc, yaw, M, F


@shot(0.0, 1.1)
def A1(t, st):
    st.chair = CHAIR_BACK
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
    st.chair = CHAIR_BACK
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
    st.chair = CHAIR_BACK
    u = (t - 2.2) / 1.175
    v = 0.88 * ease_out(u * 1.1) + 0.12 * u
    loc = motion.lerpv((-4.2, 2.35, 1.3), (SCREEN_C.x + 0.72, D['y'] + 0.01, SCREEN_C.z + 0.02), v)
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
    v = 0.8 * ease_in_out_fast(u) + 0.2 * u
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



# --------------------------------------------------------------------------- C2 6.80-8.48  arc around him
@shot(6.8, 8.48)
def C2(t, st):
    tt = t - 5.22
    p, loc, yaw, M, F = parker_tiptoe(tt)
    st.parker = (p, loc, yaw)
    st.sack = M
    u = (t - 6.8) / 1.68
    hips = F.head_w('Hips')
    # fast orbit from his right side round to his front-left
    a0 = math.atan2(-F.left.y, -F.left.x)
    a = a0 - math.radians(150) * ease_in_out_fast(u)
    r = 2.3
    cl = hips + Vector((math.cos(a) * r, math.sin(a) * r, 0.45))
    st.cam = (cl, hips + Vector((0, 0, 0.35)), 28, 0.0)
    st.anchors['parker_head'] = F.head_w('Head') + Vector((0, 0, 0.3))


# --------------------------------------------------------------------------- D 8.48-10.24  phone pop-up + shrug
D_SPOT = Vector((-3.75, -1.55, 0))


def shrug_pose(u):
    yaw = yaw_facing(0.25, -1)
    p = poses.stand(P.rest_pose())
    k = smooth(min(1, u * 3)) * (1 - smooth(max(0, (u - 0.8) * 5)))   # up fast, hold, relax
    for side in ('Left', 'Right'):
        sg = 1 if side == 'Left' else -1
        p.rot_world(side + 'Shoulder', poses.FWD, sg * 0.28 * k)
        up = Vector((sg * (0.12 + 0.3 * k), -0.05 * k, -1))
        p.aim(side + 'Arm', up)
        fa = Vector((sg * (0.15 + 0.55 * k), -0.25 - 0.5 * k, -1 + 1.1 * k))
        p.aim(side + 'ForeArm', fa)
        p.aim(side + 'Hand', fa, up=Vector((-sg * (1 - k), 0, k)) + Vector((0, -0.1, 0)))
        p.curl(side, 0.35 - 0.25 * k, thumb=0.15)
    poses.look(p, pitch=-0.05, yaw=0.0)
    p.rot_world('Head', poses.FWD, 0.18 * k)
    p.rot_world('Neck', poses.FWD, 0.1 * k)
    return p, D_SPOT, yaw


@shot(8.48, 10.24)
def Dshot(t, st):
    u = (t - 8.48) / 1.76
    p, loc, yaw = shrug_pose(u)
    st.parker = (p, loc, yaw)
    F = Frame(P, p, loc, yaw)
    st.sack = actors.sack_on_floor(loc + F.left * 0.45 + F.fwd * 0.05, tilt=0.12)
    head = F.head_w('Head')
    # fast pull-back from a medium shot to a wide shot of him by the house
    v = ease_out(u * 1.3)
    dist = 1.6 + 3.2 * v
    d = (F.fwd * 1.0 + F.left * 0.15).normalized()
    cl = head + d * dist + Vector((0, 0, -0.25 + 0.9 * v))
    st.cam = (cl, head + Vector((0, 0, 0.35 + 0.15 * v)), 30, 0.0)
    st.anchors['parker_head'] = head + Vector((0, 0, 0.25))


# --------------------------------------------------------------------------- E 10.24-11.50  push the window up, climb in
def climb_in_pose(u):
    """u 0..1: hands on the inside stool, right knee onto the sill, left foot still outside."""
    yaw = math.pi                                         # facing +Y (into the house)
    p = poses.stand(P.rest_pose())
    hips = motion.lerpv((-3.98, -0.55, 0.86), (-3.98, -0.14, 0.86), ease(u))
    loc = motion.place_hips(P, p, yaw, hips)
    F = Frame(P, p, loc, yaw)
    poses.spine_bend(p, fwd=0.35 + 0.45 * ease(u))
    poses.look(p, pitch=-0.25)
    F = Frame(P, p, loc, yaw)
    # left foot stays on the ground outside
    F.foot('Left', Vector((-4.12, -0.62 + 0.18 * u, 0.155)), F.fwd + Vector((0, 0, 0.2)), F.fwd)
    # right knee comes up and onto the sill
    k = ease(min(1, u * 1.4))
    F.foot('Right', motion.lerpv((-3.84, -0.75, 0.12), (-3.84, -0.38, 0.645), k), F.fwd + Vector((0, 0, 0.4)),
           F.fwd * -1 + Vector((0, 0, -0.2)))
    # both hands grip the inside stool/sill
    for side, x in (('Left', -4.34), ('Right', -3.62)):
        sg = 1 if side == 'Left' else -1
        F.hand(side, Vector((x, 0.12 + 0.06 * u, 0.52)), -F.fwd * 0.4 + Vector((0, 0, -1)) + F.left * sg,
               F.fwd + Vector((0, 0, -0.6)), Vector((0, 0, -1)), curl=0.9, thumb=0.5)
    return p, loc, yaw, F


def lift_sash_pose(u):
    yaw = math.pi
    p = poses.stand(P.rest_pose())
    loc = Vector((-3.98, -0.62, 0))
    poses.spine_bend(p, fwd=0.35 - 0.15 * u)
    poses.look(p, pitch=0.25)
    F = Frame(P, p, loc, yaw)
    rail_z = W1['z0'] + SASH_UP * ease(u)
    for side, x in (('Left', -4.28), ('Right', -3.68)):
        sg = 1 if side == 'Left' else -1
        F.hand(side, Vector((x, 0.0, rail_z - 0.04)), -F.fwd * 0.4 + Vector((0, 0, -1)) + F.left * sg,
               F.fwd + Vector((0, 0, 0.3)), Vector((0, 0, 1)) + F.fwd * 0.2, curl=0.7, thumb=0.4)
    return p, loc, yaw, F


@shot(10.24, 11.5)
def E(t, st):
    u = (t - 10.24) / 1.26
    if u < 0.38:
        p, loc, yaw, F = lift_sash_pose(u / 0.38)
        st.sash = ease(u / 0.38)
    else:
        p, loc, yaw, F = climb_in_pose((u - 0.38) / 0.62)
        st.sash = 1.0
    st.parker = (p, loc, yaw)
    # the sack already went in first: it rests on the floor just inside
    st.sack = actors.sack_on_floor((-4.3, 0.75, 0.0), tilt=0.2)
    # low side angle that rises fast
    v = ease_in_out_fast(u)
    st.cam = (motion.lerpv((-5.75, -1.55, 0.55), (-5.55, -1.95, 1.75), v), Vector((-3.95, -0.2, 0.95 + 0.1 * v)), 26, 0.0)
    st.anchors['parker_head'] = F.head_w('Head') + Vector((0, 0, 0.25))


# --------------------------------------------------------------------------- F1 11.50-12.60  macro: grab the jewelry
JB_C = None


def jb():
    return bpy.data.objects['jb_lid_pivot'], bpy.data.objects['loot']


F_SPOT = Vector((1.38, 6.0, 0))


def dresser_pose(u):
    """u 0..1 over the grab: open lid -> grab loot -> drop into sack held in left hand."""
    yaw = yaw_facing(0, 1)                               # facing the dresser (+Y)
    p = poses.stand(P.rest_pose())
    poses.spine_bend(p, fwd=0.22)
    poses.look(p, pitch=0.5)
    F = Frame(P, p, F_SPOT, yaw)
    c = sets.JBOX['center']
    h = sets.JBOX['h']
    d = sets.JBOX['d']
    # left hand holds the sack by the neck, low at his left side, a bit forward
    sh = F.head_w('LeftArm')
    F.hand('Left', sh + F.fwd * 0.28 + F.left * 0.3 + Vector((0, 0, -0.38)), -F.fwd + Vector((0, 0, -1)) + F.left,
           F.fwd * 0.3 + Vector((0, 0, -1)), -F.left, curl=1.15, thumb=0.7)
    sackM = actors.sack_hanging(F, 'Left')
    lid = 0.0
    loot = 'box'
    if u < 0.32:                                          # lift the lid by its front edge
        k = ease(u / 0.32)
        lid = k
        ang = -math.radians(105) * k
        hinge = Vector((c.x, c.y + d / 2, c.z + h))
        edge = hinge + Matrix.Rotation(ang, 3, 'X') @ Vector((0, -d - 0.004, 0.012))
        lipdir = (Matrix.Rotation(ang, 3, 'X') @ Vector((0, -1, 0))).normalized()
        F.hand('Right', edge + lipdir * 0.085 + Vector((0, 0, -0.025)), -F.fwd * 0.3 + Vector((0, 0, -1)) - F.left * 0.6,
               -lipdir + Vector((0, 0, 0.15)), Vector((0, 0, 1)) - lipdir * 0.3, curl=0.55, thumb=0.35)
    elif u < 0.62:                                        # reach in and close the fist on the rings + necklace
        lid = 1.0
        k = ease((u - 0.32) / 0.3)
        tgt = Vector((c.x - 0.03, c.y - 0.02, c.z + h + 0.1 - 0.06 * min(1, k * 1.5)))
        F.hand('Right', tgt + Vector((0, -0.07, 0.03)), -F.fwd * 0.3 + Vector((0, 0, -1)) - F.left * 0.6,
               F.fwd + Vector((0, 0, -1.2)), Vector((0, 0.5, -1)), curl=0.25 + 0.95 * k, thumb=0.3 + 0.5 * k)
        if k > 0.7:
            loot = 'hand'
    else:                                                 # carry to the sack mouth, drop it in
        lid = 1.0
        k = ease((u - 0.62) / 0.38)
        start = Vector((c.x - 0.03, c.y - 0.09, c.z + h + 0.07))
        mouth = actors.palm_neck_top(F, 'Left') if hasattr(actors, 'palm_neck_top') else F.palm_center('Left') + Vector((0, 0, 0.1))
        tgt = start.lerp(mouth + Vector((0, 0, 0.1)), k)
        F.hand('Right', tgt, -F.fwd * 0.3 + Vector((0, 0, -1)) - F.left * 0.6, F.fwd * 0.5 + Vector((0, 0, -1)),
               Vector((0, 0.2, -1)), curl=1.2 - 0.6 * max(0, (k - 0.85) / 0.15), thumb=0.8)
        loot = 'hand' if k < 0.9 else None
    return p, F_SPOT, yaw, F, sackM, lid, loot


@shot(11.5, 12.6)
def Fa(t, st):
    u = (t - 11.5) / 1.1
    p, loc, yaw, F, sackM, lid, loot = dresser_pose(u)
    st.parker = (p, loc, yaw)
    st.sack = sackM
    st.lid = lid
    if loot == 'hand':
        pc = F.palm_center('Right')
        st.loot = Matrix.Translation(pc - Vector((0, 0, 0.015)) - sets.JBOX['center'] - Vector((0, 0, sets.JBOX['h'] - 0.035))) @ Matrix.Translation(sets.JBOX['center'] + Vector((0, 0, sets.JBOX['h'] - 0.035)))
    else:
        st.loot = loot
    c = sets.JBOX['center']
    v = ease_out(u)
    st.cam = (motion.lerpv((c.x + 0.55, c.y - 0.7, c.z + 0.42), (c.x + 0.4, c.y - 0.52, c.z + 0.32), v), c + Vector((-0.08, 0.0, 0.08)), 35, 0.0)
    st.state = 'night'


# --------------------------------------------------------------------------- F2 12.60-13.95  turns and tiptoes off
F2_PATH = [(0.75, 4.55), (0.3, 3.5), (-0.5, 3.45), (-2.4, 1.8)]


def tiptoe_path(t, path, rate=0.62):
    pose, loc, yaw, done = motion.walk_frame(P, pacts, 'parker', t, path, rate=rate)
    F = Frame(P, pose, loc, yaw)
    motion.tiptoe(F, t)
    F = Frame(P, pose, loc, yaw)
    M = actors.carry_sack_pose(F, 'Right')
    return pose, loc, yaw, M, F


@shot(12.6, 13.95)
def Fb(t, st):
    tt = t - 12.6
    p, loc, yaw, M, F = tiptoe_path(tt, F2_PATH)
    st.parker = (p, loc, yaw)
    st.sack = M
    st.lid = 1.0
    st.loot = None
    hips = F.head_w('Hips')
    v = ease(tt / 1.35)
    st.cam = (motion.lerpv((1.75, 2.75, 1.45), (1.1, 2.45, 1.35), v), hips + Vector((0, 0, 0.25)), 24, 0.0)
    st.screen = (0, 0.0)


# --------------------------------------------------------------------------- G 13.95-15.95  freeze, sees the computer
G_T = 12.6 + 1.35   # time into the F2 walk where he freezes


def swing(d0, d1, u):
    """Direction rotating level (about Z) from d0 to d1, pitch blended - a whip pan that never dips."""
    a0, a1 = math.atan2(d0.y, d0.x), math.atan2(d1.y, d1.x)
    da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    a = a0 + da * u
    p0 = math.atan2(d0.z, Vector((d0.x, d0.y)).length)
    p1 = math.atan2(d1.z, Vector((d1.x, d1.y)).length)
    p = p0 + (p1 - p0) * u
    return Vector((math.cos(a) * math.cos(p), math.sin(a) * math.cos(p), math.sin(p)))


def frozen_pose(t):
    p, loc, yaw, M, F = tiptoe_path(G_T - 12.6, F2_PATH)
    # head turns slowly toward the computer
    u = ease(min(1, max(0, (t - 13.95) / 0.65)))
    comp = SCREEN_C - F.head_w('Head')
    ang = math.atan2(comp.y, comp.x) - math.atan2(F.fwd.y, F.fwd.x)
    ang = (ang + math.pi) % (2 * math.pi) - math.pi
    poses.look(p, yaw=ang * 0.85 * u, pitch=0.05)
    F = Frame(P, p, loc, yaw)
    M = actors.carry_sack_pose(F, 'Right')
    return p, loc, yaw, M, F


@shot(13.95, 15.95)
def G(t, st):
    p, loc, yaw, M, F = frozen_pose(t)
    st.parker = (p, loc, yaw)
    st.sack = M
    st.loot = None
    st.lid = 1.0
    st.screen = (0, 0.0)
    st.face = 60.0
    head = F.head_w('Head') + Vector((0, 0, 0.08))
    to_scr = (SCREEN_C - head)
    to_scr.z = 0
    to_scr.normalize()
    if t < 14.6:            # front 3/4 on him, he turns his head
        st.cam = (head + to_scr * 1.6 - to_scr.cross(Vector((0, 0, 1))) * 0.7 + Vector((0, 0, 0.05)), head + Vector((0, 0, -0.15)), 32, 0.0)
    elif t < 15.0:          # whip-pan (level yaw swing) from his face round to the glowing screen
        u = ease((t - 14.6) / 0.4)
        cl = head + to_scr * 1.6
        st.cam = (cl, cl + swing(head - cl, SCREEN_C - cl, u), motion.lerpv((32, 0, 0), (40, 0, 0), u).x, 0.0)
    else:                   # cut back to his face, lit blue by the screen; quick push in
        u = ease_out((t - 15.0) / 0.95)
        cl = head + to_scr * (1.25 - 0.3 * u) + Vector((0, 0, -0.04))
        st.cam = (cl, head, 45, 0.0)
    st.anchors['parker_head'] = head + Vector((0, 0, 0.22))


# --------------------------------------------------------------------------- H 15.95-17.95  knuckles, sack down, sits
STAND_LOC = None


def standing_at_desk(x=0.95):
    yaw = yaw_facing(-1, 0)
    p = poses.stand(P.rest_pose())
    h = Frame(P, p, (0, 0, 0), yaw).head_w('Hips')
    loc = Vector((D['x'] + x - h.x, D['y'] - h.y, 0))
    return p, loc, yaw


def sit_at_desk(af=100):
    yaw = yaw_facing(-1, 0)
    p = P.sample(pacts['sit'], af)
    return p, SIT_LOC.copy(), yaw


SACK_FLOOR = Vector((D['x'] + 1.0, D['y'] + 0.62, 0))


@shot(15.95, 17.95)
def Hshot(t, st):
    u = t - 15.95
    st.screen = (0, 0.0)
    st.loot = None
    st.lid = 1.0
    st.face = 25.0
    p0, loc0, yaw = standing_at_desk()
    F0 = Frame(P, p0, loc0, yaw)
    st.chair = CHAIR_BACK
    if u < 0.35:            # sets the sack down beside the chair
        k = ease(u / 0.35)
        p = p0
        poses.spine_bend(p, fwd=0.35 * math.sin(k * math.pi))
        F = Frame(P, p, loc0, yaw)
        top = SACK_FLOOR + Vector((0, 0, 0.21 * 0.97 + 0.21 * 1.45))
        start = F.head_w('RightArm') + F.fwd * 0.1 - F.left * 0.27 + Vector((0, 0, -0.45))
        tgt = start.lerp(top + Vector((0, 0, 0.05)), k)
        F.hand('Right', tgt, -F.fwd * 0.3 + Vector((0, 0, -1)) - F.left * 0.6, Vector((0, 0, -1)), -F.left, curl=1.1 - 0.6 * max(0, k - 0.8) / 0.2, thumb=0.6)
        st.sack = actors.sack_matrix(F.palm_center('Right'), F.palm_center('Right') + Vector((0, 0, -1))) if k < 0.95 else actors.sack_on_floor(SACK_FLOOR)
        poses.relax_arm(p, 'Left')
        st.parker = (p, loc0, yaw)
    elif u < 0.9:           # cracks his knuckles: fingers laced, arms push out
        k = (u - 0.35) / 0.55
        p = p0
        F = Frame(P, p, loc0, yaw)
        ext = ease(min(1, max(0, (k - 0.35) / 0.3))) * (1 - ease(max(0, (k - 0.8) / 0.2)))
        chest = F.head_w('Spine2') + F.fwd * (0.26 + 0.2 * ext) + Vector((0, 0, 0.02))
        for side in ('Left', 'Right'):
            sg = 1 if side == 'Left' else -1
            F.hand(side, chest + F.left * sg * 0.07, -F.fwd * 0.2 + Vector((0, 0, -1)) + F.left * sg,
                   -F.left * sg + F.fwd * 0.3, F.fwd, curl=0.95, thumb=0.4)
        poses.look(p, pitch=-0.1)
        st.sack = actors.sack_on_floor(SACK_FLOOR)
        st.parker = (p, loc0, yaw)
    else:                   # sits back onto the pulled-out chair, then rolls in to the desk
        k = min(1, (u - 0.9) / 0.85)
        p1, loc1, _ = sit_at_desk()
        p0r, loc0r, _ = standing_at_desk()
        for side in ('Left', 'Right'):
            poses.relax_arm(p0r, side)
        ks = ease(min(1, k / 0.7))
        kr = ease(max(0, (k - 0.7) / 0.3))
        p = poses.lerp_pose(p0r, p1, ks)
        seat_back = loc1 + Vector((CHAIR_BACK, 0, 0))
        loc = loc0r.lerp(seat_back, ks).lerp(loc1, kr)
        loc = motion.ground(P, p, loc, yaw)
        F = Frame(P, p, loc, yaw)
        grab = ease(min(1, k / 0.5))
        for side in ('Left', 'Right'):
            sg = 1 if side == 'Left' else -1
            edge = Vector((D['x'] + 0.725, D['y'] + F.left.y * sg * 0.24, D['top'] + 0.058))
            rest = F.head_w(side + 'Arm') + F.left * sg * 0.12 + F.fwd * 0.15 + Vector((0, 0, -0.35))
            F.hand(side, rest.lerp(edge, grab), -F.fwd * 0.3 + Vector((0, 0, -1)) + F.left * sg * 0.7,
                   F.fwd + Vector((0, 0, -0.4)), Vector((0, 0, -1)), curl=0.4 + 0.5 * grab, thumb=0.4)
        st.parker = (p, loc, yaw)
        st.sack = actors.sack_on_floor(SACK_FLOOR)
        st.chair = CHAIR_BACK * (1 - kr)
    # wide side dolly across the room
    v = ease_in_out_fast(u / 2.0)
    st.cam = (motion.lerpv((D['x'] + 0.55, D['y'] - 2.1, 1.45), (D['x'] + 1.0, D['y'] - 1.75, 1.3), v), Vector((D['x'] + 1.05, D['y'] + 0.05, 0.95)), 22, 0.0)
    F = Frame(P, st.parker[0], st.parker[1], st.parker[2])
    st.anchors['parker_head'] = F.head_w('Head') + Vector((0, 0, 0.25))


# --------------------------------------------------------------------------- I 17.95-19.70  logs in
def login_state(t):
    k = int((t - 18.05) / 0.19)
    return max(0, min(5, k)) if t < 19.12 else 6


@shot(17.95, 19.70)
def I(t, st):
    p, loc, yaw = sit_at_desk()
    F = Frame(P, p, loc, yaw)
    poses.look(p, pitch=0.12)
    F = Frame(P, p, loc, yaw)
    actors.type_pose(F, t=(t if 18.05 < t < 19.15 else 0))
    st.parker = (p, loc, yaw)
    st.sack = actors.sack_on_floor(SACK_FLOOR)
    st.loot = None
    st.lid = 1.0
    st.face = 25.0
    st.screen = (login_state(t), 0.0)
    u = (t - 17.95) / 1.75
    head = F.head_w('Head')
    # over the shoulder, slow drift in
    c0 = head + Vector((0.55, -0.42, 0.2))
    c1 = head + Vector((0.4, -0.3, 0.12))
    st.cam = (c0.lerp(c1, ease(u)), SCREEN_C + Vector((0.0, 0.03, -0.05)), 28, 0.0)


# --------------------------------------------------------------------------- J 19.70-20.80  scrolls, chuckles
@shot(19.70, 20.80)
def J(t, st):
    u = (t - 19.70) / 1.1
    p, loc, yaw = sit_at_desk()
    F = Frame(P, p, loc, yaw)
    # chuckle: little shoulder/head bounces
    bob = math.sin(u * 2 * math.pi * 4) * 0.035 * smooth(min(1, u * 3))
    p.rot_world('Spine2', poses.LEFT, bob)
    poses.look(p, pitch=0.12 - bob)
    F = Frame(P, p, loc, yaw)
    actors.type_pose(F)
    mouse = bpy.data.objects['mouse']
    actors.mouse_pose(F, 'Right', mouse, scroll=u * 14)
    st.parker = (p, loc, yaw)
    st.sack = actors.sack_on_floor(SACK_FLOOR)
    st.loot = None
    st.lid = 1.0
    st.face = 25.0
    st.screen = (6, 520 * ease(u))
    st.jaw = 0.25 * max(0, math.sin(u * 2 * math.pi * 4))
    mp = mouse.matrix_world.translation
    # macro on the mouse hand, tilting up to the scrolling screen
    v = ease_in_out_fast(u)
    st.cam = (mp + Vector((0.32, -0.42, 0.18 + 0.12 * v)), mp.lerp(SCREEN_C, 0.15 + 0.6 * v), 30, 0.0)


# --------------------------------------------------------------------------- K 20.80-22.42  runs off with the jewelry
K_PATH = [(D['x'] + 1.07, D['y'] - 0.3), (-4.35, 1.45), (-3.98, 0.88)]


@shot(20.80, 22.42)
def K(t, st):
    u = t - 20.80
    st.screen = (6, 0.0)
    st.loot = None
    st.lid = 1.0
    st.face = 15.0
    yaw = yaw_facing(-1, 0)
    if u < 0.35:            # pops up out of the chair, grabbing the sack
        k = ease(u / 0.35)
        p1, loc1, _ = sit_at_desk()
        p0, loc0, _ = standing_at_desk()
        for side in ('Left', 'Right'):
            poses.relax_arm(p0, side)
        p = poses.lerp_pose(p1, p0, k)
        st.chair = CHAIR_BACK * ease(min(1, k * 1.6))
        loc = (loc1 + Vector((st.chair, 0, 0))).lerp(loc0 + Vector((0.12, 0, 0)), ease(max(0, (k - 0.3) / 0.7)))
        loc = motion.ground(P, p, loc, yaw)
        F = Frame(P, p, loc, yaw)
        top = SACK_FLOOR + Vector((0, 0, 0.21 * 0.97 + 0.21 * 1.45))
        F.hand('Right', top.lerp(F.head_w('RightArm') - F.left * 0.24 + Vector((0, 0, -0.5)), k), -F.fwd * 0.3 + Vector((0, 0, -1)) - F.left * 0.6,
               Vector((0, 0, -1)), -F.left, curl=1.1, thumb=0.6)
        st.parker = (p, loc, yaw)
        st.sack = actors.sack_matrix(F.palm_center('Right'), F.palm_center('Right') + Vector((0, 0, -1))) if k > 0.15 else actors.sack_on_floor(SACK_FLOOR)
    elif u < 1.3:           # runs for the window, sack swinging in his hand
        tt = u - 0.35
        st.chair = CHAIR_BACK
        p, loc, yaw, done = motion.walk_frame(P, pacts, 'parker', tt, K_PATH, rate=1.85)
        F = Frame(P, p, loc, yaw)
        poses.spine_bend(p, fwd=0.22)
        F = Frame(P, p, loc, yaw)
        F.hand('Right', F.head_w('RightArm') + F.fwd * 0.1 - F.left * 0.27 + Vector((0, 0, -0.45)), -F.fwd * 0.3 + Vector((0, 0, -1)) - F.left * 0.6,
               Vector((0, 0, -1)), -F.left, curl=1.1, thumb=0.6)
        st.parker = (p, loc, yaw)
        st.sack = actors.sack_hanging(F, 'Right')
    else:                   # out the window
        k = (u - 1.3) / 0.32
        st.chair = CHAIR_BACK
        p, loc, yaw, M, F = climb_out_pose(min(1, 0.2 + k))
        # sack carried in the hand, hanging outside the window (reads clearly from inside)
        F = Frame(P, p, loc, yaw)
        F.hand('Right', F.head_w('RightArm') + F.fwd * 0.3 - F.left * 0.22 + Vector((0, 0, -0.42)),
               -F.fwd * 0.3 + Vector((0, 0, -1)) - F.left * 0.6, Vector((0, 0, -1)) + F.fwd * 0.3, -F.left, curl=1.1, thumb=0.6)
        st.parker = (p, loc, yaw)
        st.sack = actors.sack_hanging(F, 'Right')
    # camera holds on the computer, profile still open; he runs in the background
    v = ease(u / 1.62)
    st.cam = (motion.lerpv((-4.15, 4.75, 1.4), (-4.35, 4.55, 1.32), v), Vector((-5.1, 1.6, 1.0)), 21, 0.0)
    F = Frame(P, st.parker[0], st.parker[1], st.parker[2])
    st.anchors['parker_head'] = F.head_w('Head') + Vector((0, 0, 0.22))


# --------------------------------------------------------------------------- L 22.42-25.59  creeping push-in to LOG OUT
@shot(22.42, 25.59)
def L(t, st):
    st.chair = CHAIR_BACK
    u = (t - 22.42) / 3.17
    st.screen = (6, 0.0)
    st.loot = None
    st.lid = 1.0
    lo = screen_point(932, 32)
    c0 = Vector((-4.3, 2.55, 1.3))
    c1 = lo + Vector((0.55, -0.12, 0.03))
    st.cam = (c0.lerp(c1, ease(u) * 0.85 + 0.15 * u), SCREEN_C.lerp(lo, ease(min(1, u * 1.3))), motion.lerpv((24, 0, 0), (40, 0, 0), ease(u)).x, 0.0)
    st.anchors['logout'] = lo


# --------------------------------------------------------------------------- M 25.59-28.18  family comes home (day)
FAM_PATH = [(-1.25, -5.0), (-1.25, 0.6), (-1.7, 1.5)]


def fam_walk(k, t, delay, path=FAM_PATH, rate=0.8):
    r, m, a = CAST[k]
    p, loc, yaw, done = motion.walk_frame(r, a, 'mrman', t - delay, path, rate=rate)
    return p, loc, yaw


@shot(25.59, 26.9)
def M1(t, st):
    st.chair = CHAIR_BACK
    u = t - 25.59
    st.door = ease(min(1, u / 0.3))
    st.screen = (6, 0.0)
    st.loot = None
    st.lid = 0.0
    for k, dl in (('dad', -3.55), ('mom', -2.77), ('son', -1.99)):
        st.cast[k] = fam_walk(k, u, dl)
    # camera inside, pulls back as they come in
    v = ease_in_out_fast(u / 1.31)
    st.cam = (motion.lerpv((-2.6, 3.9, 1.6), (-3.1, 4.8, 1.75), v), Vector((-1.35, 0.2, 1.25)), 26, 0.0)


def shocked(r, kind, k):
    p = poses.stand(r.rest_pose())
    if kind == 'dad':
        poses.spine_bend(p, fwd=-0.12 * k)
        poses.look(p, pitch=0.2 - 0.15 * k)
    elif kind == 'mom':      # hands up to her cheeks
        poses.look(p, pitch=0.1)
    else:                    # son: hands on his head
        poses.look(p, pitch=0.05)
    return p


@shot(26.9, 28.18)
def M2(t, st):
    st.chair = CHAIR_BACK
    u = (t - 26.9) / 1.28
    st.screen = (6, 0.0)
    st.loot = None
    st.door = 1.0
    c = sets.JBOX['center']
    k_open = ease(min(1, u / 0.3))
    st.lid = k_open
    shock = ease(min(1, max(0, (u - 0.32) / 0.2)))
    # dad at the dresser opens the lid
    r = CAST['dad'][0]
    yaw = yaw_facing(0, 1)
    loc = Vector((c.x + 0.05, c.y - 0.62, 0))
    p = poses.stand(r.rest_pose())
    poses.spine_bend(p, fwd=0.25 - 0.35 * shock)
    poses.look(p, pitch=0.45 - 0.35 * shock)
    F = Frame(r, p, loc, yaw)
    if shock < 0.5:
        ang = -math.radians(105) * k_open
        hinge = Vector((c.x, c.y + sets.JBOX['d'] / 2, c.z + sets.JBOX['h']))
        edge = hinge + Matrix.Rotation(ang, 3, 'X') @ Vector((0, -sets.JBOX['d'] - 0.004, 0.012))
        F.hand('Right', edge + Vector((0, -0.07, 0.02)), -F.fwd * 0.3 + Vector((0, 0, -1)) - F.left * 0.6,
               F.fwd + Vector((0, 0, -0.3)), Vector((0, 0.3, 1)), curl=0.75, thumb=0.6)
    else:                    # both hands fly up, palms out
        for side in ('Left', 'Right'):
            sg = 1 if side == 'Left' else -1
            sh = F.head_w(side + 'Arm')
            F.hand(side, sh + F.fwd * 0.25 + F.left * sg * 0.18 + Vector((0, 0, 0.05)), -F.fwd * 0.2 + Vector((0, 0, -1)) + F.left * sg,
                   Vector((0, 0, 1)) + F.left * sg * 0.3, F.fwd, curl=0.15, thumb=0.1)
    st.cast['dad'] = (p, loc, yaw)
    # mom: hands to her cheeks
    r = CAST['mom'][0]
    loc = Vector((c.x + 0.62, c.y - 1.05, 0))
    yaw = yaw_facing(-0.45, 1)
    p = poses.stand(r.rest_pose())
    poses.look(p, pitch=0.15 - 0.2 * shock)
    F = Frame(r, p, loc, yaw)
    if shock > 0:
        hd = F.head_w('Head')
        for side in ('Left', 'Right'):
            sg = 1 if side == 'Left' else -1
            cheek = hd + F.fwd * 0.08 + F.left * sg * 0.085 + Vector((0, 0, 0.05))
            rest = F.head_w(side + 'Arm') + F.fwd * 0.05 + Vector((0, 0, -0.55))
            F.hand(side, rest.lerp(cheek + F.fwd * 0.02 + Vector((0, 0, -0.1)), shock), -F.fwd * 0.2 + Vector((0, 0, -1)) + F.left * sg,
                   Vector((0, 0, 1)), -F.left * sg, curl=0.2, thumb=0.2)
    st.cast['mom'] = (p, loc, yaw)
    # son: both hands on top of his head
    r = CAST['son'][0]
    loc = Vector((c.x - 0.62, c.y - 1.05, 0))
    yaw = yaw_facing(0.45, 1)
    p = poses.stand(r.rest_pose())
    poses.look(p, pitch=0.1 - 0.25 * shock)
    F = Frame(r, p, loc, yaw)
    if shock > 0:
        hd = F.head_w('Head')
        for side in ('Left', 'Right'):
            sg = 1 if side == 'Left' else -1
            top = hd + F.left * sg * 0.07 + Vector((0, 0, 0.13)) - F.fwd * 0.02
            rest = F.head_w(side + 'Arm') + F.left * sg * 0.12 + Vector((0, 0, -0.5))
            F.hand(side, rest.lerp(top + F.left * sg * 0.14 + Vector((0, 0, -0.02)), shock), -F.fwd * 0.4 + Vector((0, 0, -0.3)) + F.left * sg * 1.2,
                   -F.left * sg + Vector((0, 0, 0.3)), Vector((0, 0, -1)), curl=0.4, thumb=0.3)
    st.cast['son'] = (p, loc, yaw)
    # camera: from beside the mirror, looking back at the faces over the open box
    v = ease_out(u)
    st.cam = (motion.lerpv((c.x + 0.08, c.y + 0.15, 1.78), (c.x + 0.02, c.y + 0.16, 1.7), v), Vector((c.x - 0.02, c.y - 0.85, 0.95)), 18, 0.0)


# --------------------------------------------------------------------------- N 28.18-30.62  son points, they lean in
N_SPOTS = {'dad': (Vector((D['x'] + 1.98, D['y'] + 0.05, 0)), 0.0), 'mom': (Vector((D['x'] + 1.2, D['y'] + 0.66, 0)), 0.0),
           'son': (Vector((D['x'] + 1.1, D['y'] - 0.64, 0)), 0.0)}


def family_at_screen(t, lean_k, point_k):
    for k, (loc, _) in N_SPOTS.items():
        r = CAST[k][0]
        d = SCREEN_C - loc
        yaw = yaw_facing(d.x, d.y)
        p = poses.stand(r.rest_pose())
        poses.spine_bend(p, fwd=0.42 * lean_k)
        poses.look(p, pitch=0.25 * lean_k)
        F = Frame(r, p, loc, yaw)
        if k == 'son' and point_k > 0:
            sh = F.head_w('RightArm')
            to = (SCREEN_C - sh).normalized()
            tgt = sh + to * (0.5 * point_k + 0.15) + Vector((0, 0, -0.3 * (1 - point_k)))
            F.hand('Right', tgt, Vector((0, 0, -1)) - F.left * 0.5, to, Vector((0, 0, -1)), curl=None)
            p.curl('Right', {'Thumb': 0.5, 'Index': 0.0, 'Middle': 1.3, 'Ring': 1.35, 'Pinky': 1.35}, thumb=0.6)
        if k == 'mom':      # hand on dad's shoulder? keep it to herself: hand over mouth
            hd = F.head_w('Head')
            F.hand('Left', hd + F.fwd * 0.07 + Vector((0, 0, -0.14)), -F.fwd * 0.2 + Vector((0, 0, -1)) + F.left,
                   Vector((0, 0, 1)) - F.left * 0.4, -F.fwd, curl=0.25, thumb=0.2)
        st_cast = (p, loc, yaw)
        yield k, st_cast


@shot(28.18, 30.62)
def N(t, st):
    st.chair = CHAIR_BACK
    u = (t - 28.18) / 2.44
    st.screen = (6, 0.0)
    st.loot = None
    st.lid = 1.0
    st.door = 1.0
    point_k = ease(min(1, u / 0.25))
    lean_k = ease(min(1, max(0, (u - 0.2) / 0.4)))
    for k, cst in family_at_screen(t, lean_k, point_k):
        st.cast[k] = cst
    v = ease_in_out_fast(u)
    st.cam = (motion.lerpv((D['x'] + 2.55, D['y'] + 0.95, 1.55), (D['x'] + 2.4, D['y'] + 0.25, 2.3), v), SCREEN_C.lerp(SCREEN_C + Vector((0.6, 0, -0.25)), 1 - v), 24, 0.0)
    st.anchors['screen'] = SCREEN_C


# --------------------------------------------------------------------------- O 30.62-33.30  name / face / friends
BOX = json.load(open(os.path.join(world.SCREEN_DIR, 'boxes.json')))


def box_pts(key):
    x0, y0, x1, y1 = BOX[key]
    c = screen_point((x0 + x1) / 2, (y0 + y1) / 2)
    e = screen_point(x1, (y0 + y1) / 2)
    return c, e


@shot(30.62, 33.30)
def O(t, st):
    st.chair = CHAIR_BACK
    st.screen = (6, 0.0)
    st.loot = None
    st.lid = 1.0
    st.door = 1.0
    for k, cst in family_at_screen(t, 1.0, 0.0):
        st.cast[k] = cst
    nm, nme = box_pts('name')
    ph, phe = box_pts('photo')
    fr_, fre = box_pts('friends')
    n = Vector((1, 0, 0))
    if t < 31.55:            # fast push-in on the name
        u = ease_out((t - 30.62) / 0.5)
        st.cam = ((nm + n * 1.1).lerp(nm + n * 0.42, u), nm, 40, 0.0)
    elif t < 32.28:          # whip-pan left to the photo
        u = ease((t - 31.55) / 0.3)
        cl = (nm + n * 0.42).lerp(ph + n * 0.45, u)
        st.cam = (cl, nm.lerp(ph, u), 40, 0.0)
    else:                    # drop down to the friends list, then keep creeping in
        u = ease((t - 32.28) / 0.35)
        cl = (ph + n * 0.45).lerp(fr_ + n * 0.5, u) - n * 0.12 * max(0, (t - 32.63) / 0.67)
        st.cam = (cl, ph.lerp(fr_, u), 40, 0.0)
    for key, (c_, e_) in (('name', (nm, nme)), ('photo', (ph, phe)), ('friends', (fr_, fre))):
        st.anchors[key] = c_
        st.anchors[key + '_edge'] = e_


# --------------------------------------------------------------------------- P 33.30-35.10  police at Parker's door
OX, OY = sets.APT['ox'], sets.APT['oy']
COUCH = Vector((OX - 0.3, OY + 1.6, 0))


def parker_on_couch(t, look_k):
    yaw = yaw_facing(0, -1)
    p = P.sample(pacts['sit'], 60)
    F0 = Frame(P, p, (0, 0, 0), yaw)
    hip = F0.head_w('Hips')
    loc = Vector((COUCH.x + 0.35, COUCH.y - 0.14, 0)) - Vector((hip.x, hip.y, 0))
    poses.look(p, pitch=-0.25 * look_k, yaw=-0.3 * look_k)
    return p, loc, yaw


def cops(t, look_each=0.0):
    out = {}
    for k, x in (('cop1', OX + 0.76), ('cop2', OX + 1.45)):
        r = CAST[k][0]
        p = poses.stand(r.rest_pose(), curl=0.4)
        sg = 1 if k == 'cop1' else -1
        loc = Vector((x, OY - 2.95, 0))
        yaw = yaw_facing(0, 1)
        # turn toward each other: chest a little, head most of the way
        poses.spine_bend(p, twist=-sg * 0.35 * look_each)
        poses.look(p, yaw=-sg * 0.95 * look_each, pitch=0.12 + 0.05 * look_each)
        F = Frame(r, p, loc, yaw)
        if k == 'cop2':     # hands on hips
            for side in ('Left', 'Right'):
                s_ = 1 if side == 'Left' else -1
                hip = F.head_w(side + 'UpLeg') + F.left * s_ * 0.1 + Vector((0, 0, 0.12))
                F.hand(side, hip, F.left * s_ + -F.fwd * 0.3, Vector((0, 0, -1)) - F.fwd * 0.6, F.left * -s_, curl=0.6, thumb=0.3)
        out[k] = (p, loc, yaw)
    return out


@shot(33.30, 35.10)
def Pshot(t, st):
    u = (t - 33.30) / 1.8
    look_k = ease(min(1, max(0, (u - 0.15) / 0.2)))
    st.parker = parker_on_couch(t, look_k)
    st.jaw = look_k
    st.cast.update(cops(t))
    # sack + loot on the couch next to him
    st.sack = actors.sack_on_floor((COUCH.x - 0.45, COUCH.y - 0.15, 0.44), tilt=0.25)
    st.loot = None
    if t < 34.15:           # over the officers' caps, through the open door, onto Parker on his couch
        v = ease_out((t - 33.30) / 0.85)
        F_ = Frame(P, *st.parker)
        st.cam = (motion.lerpv((OX + 1.52, OY - 4.7, 2.3), (OX + 1.38, OY - 4.1, 2.22), v), F_.head_w('Spine2'), 30, 0.0)
    else:                   # quick push onto his face: he looks up, mouth open
        v = ease_out((t - 34.15) / 0.5)
        F_ = Frame(P, *st.parker)
        hd = F_.head_w('Head') + Vector((0, 0, 0.06))
        d = (Vector((OX + 1.1, OY - 2.9, 1.5)) - hd).normalized()
        st.cam = (hd + d * (1.9 - 0.8 * v), hd, 32, 0.0)
    F = Frame(P, *st.parker)
    st.anchors['parker_head'] = F.head_w('Head') + Vector((0, 0, 0.25))


# --------------------------------------------------------------------------- Q 35.10-38.30  "Bruh."
@shot(35.10, 38.34)
def Q(t, st):
    u = (t - 35.10) / 3.2
    each = ease(min(1, max(0, (t - 35.25) / 0.3))) * (1 - ease(min(1, max(0, (t - 35.95) / 0.25))))
    st.cast.update(cops(t, each))
    st.parker = parker_on_couch(t, 1.0)
    st.jaw = 1.0
    st.sack = actors.sack_on_floor((COUCH.x - 0.45, COUCH.y - 0.15, 0.44), tilt=0.25)
    st.loot = None
    # slow push-in on the two officers, from Parker's side of the room; never stops
    mid = Vector((OX + 1.11, OY - 2.95, 1.6))
    st.cam = (motion.lerpv((OX + 0.55, OY + 0.4, 1.35), (OX + 0.95, OY - 1.25, 1.5), 0.6 * u + 0.4 * ease(u)), mid, 30, 0.0)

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


LOOT0 = bpy.data.objects['loot'].matrix_world.translation.copy()
facel = world.light('facefill', 'POINT', (0, 0, 0), 0.0, (0.45, 0.62, 1.0), size=0.3)
facel.location = (-3.0, 3.1, 1.55)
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
    lidp, loot = jb()
    lidp.rotation_mode = 'XYZ'
    lidp.rotation_euler = (-math.radians(105) * st.lid, 0, 0)
    lidp.keyframe_insert('rotation_euler', frame=f)
    if isinstance(st.loot, str):
        actors.key_obj(loot, f, Matrix.Translation(LOOT0), hide=False)
    elif st.loot is None:
        actors.key_obj(loot, f, Matrix.Translation(LOOT0), hide=True)
    else:
        actors.key_obj(loot, f, st.loot, hide=False)
    chair.location = CHAIR + Vector((st.chair, 0, 0))
    chair.keyframe_insert('location', frame=f)
    doorp = bpy.data.objects['front_door_pivot']
    doorp.rotation_euler = (0, 0, math.radians(100) * st.door)
    doorp.keyframe_insert('rotation_euler', frame=f)
    facel.data.energy = st.face
    facel.data.keyframe_insert('energy', frame=f)
    for m_ in pm:
        if m_.data.shape_keys and 'jaw' in m_.data.shape_keys.key_blocks:
            kb = m_.data.shape_keys.key_blocks['jaw']
            kb.value = st.jaw
            kb.keyframe_insert('value', frame=f)
    anchors[f] = {'shot': st.shot, 'pts': {k: list(v) for k, v in st.anchors.items()}}

P.bake([])
for k, (r, m, a) in CAST.items():
    r.bake()
world.constant_interp_all()
print('BAKED', len(frames), 'frames in', round(time.time() - t_bake, 1), 's', flush=True)

if '--check' in args:
    import check
    t_ck = time.time()
    check.run(S, P, pm, CAST, frames, sack, os.path.join(OUT, 'check_%d_%d.json' % (F0, F1)), FAR)
    print('CHECK took', round(time.time() - t_ck, 1), 's', flush=True)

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
