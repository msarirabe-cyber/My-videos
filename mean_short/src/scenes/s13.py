"""Scene 13 (42.6-47.3 s) RED CARPET - the twist. The hero walks up the red carpet smiling;
the bouncer crosses his arms and blocks him, then lifts the rope for the soaking-wet little
girl from scene 2, who walks in. The hero backs away and steps backward into an open
manhole, dropping out of sight - his coffee cup lands upright on the carpet. Slow push-in
on the cup to the end."""
import math, random
from common import *
from s02 import GIRL

DUR = 4.7
CAM = Cam3(f=1250, cx=470, hy=330, X=0.4, Y=3.4, Z=0.0)
DOOR_Z = 7.7
ROPE_Z = 6.9
BZ, BX = 7.15, 1.25
MH = (-0.45, 5.25)
MH_R = 0.3
T_BLOCK = 1.15
T_STOP = 1.5
T_ROPE = 2.15
T_BACK = 2.95
T_FALL = 3.55
T_CUP = 3.75
T_LAND = 4.15
H_ = hero()
BOUNCER = Person(h=600, skin=SKINS['tan'], hair=(20, 18, 18), hair_style='short', jacket=(22, 22, 26), pants=(22, 22, 26),
                 tie=(10, 10, 12), shoes=(14, 14, 16), build=1.55, belly=0.3, glasses='sun', face='wide')
QUEUE = []
_qc = [((60, 64, 74), (70, 50, 40), 'short', None), ((120, 100, 70), (190, 120, 60), 'bob', None), ((40, 44, 60), (30, 24, 20), 'short', ('fedora', (60, 50, 40))),
       ((140, 70, 60), (200, 160, 90), 'long', None), ((70, 80, 70), (50, 36, 30), 'short', None), ((150, 130, 110), (30, 24, 24), 'bun', None),
       ((50, 50, 56), (120, 80, 50), 'short', ('cap', (120, 40, 40)))]
for colr, hair, st, hat in _qc:
    QUEUE.append(Person(h=500, skin=SKINS['light'], hair=hair, hair_style=st, coat=colr, coat_len=0.22, coat_open=False, coat_gap=0,
                        cuff_flare=1.1, pants=(40, 40, 46), hat=hat, build=1.05))


def cam_push(c, t):
    """wide, slightly high framing with a gentle creep; slow push-in on the cup at the end"""
    u = seg(t, 0, T_LAND, lambda v: v)
    cp = CAM.pt(0.32, 0.05, 5.55)
    p = seg(t, T_LAND - 0.25, DUR, ease_out)
    z = lerp(1.55 + 0.06 * u, 3.0, p)
    fx, fy = lerp(500, cp[0], p), lerp(720, cp[1], p)
    c.translate(540, lerp(1000, 1150, p))
    c.scale(z, z)
    c.translate(-fx, -fy)


def background(c, t):
    sky(c, (120, 96, 90), (160, 120, 100), 0, H)
    # facade (stone, dusk-warm), pillars, dark doorway
    quad3(c, CAM, [(-8, 0, DOOR_Z + 0.4), (8, 0, DOOR_Z + 0.4), (8, 12, DOOR_Z + 0.4), (-8, 12, DOOR_Z + 0.4)], (214, 196, 176))
    for x in (-3.2, -1.3, 2.4, 4.2):
        quad3(c, CAM, [(x, 0, DOOR_Z + 0.3), (x + 0.6, 0, DOOR_Z + 0.3), (x + 0.6, 12, DOOR_Z + 0.3), (x, 12, DOOR_Z + 0.3)], (196, 176, 156))
    for x in (-5.5, -2.4):
        q0, q1 = CAM.pt(x, 4.5, DOOR_Z + 0.39), CAM.pt(x + 1.2, 1.6, DOOR_Z + 0.39)
        window(c, q0[0], q0[1], q1[0], q1[1], frame=(120, 100, 86), glass=(150, 140, 140), sill=False)
    door = [(0.25, 0, DOOR_Z + 0.38), (1.95, 0, DOOR_Z + 0.38), (1.95, 3.0, DOOR_Z + 0.38), (0.25, 3.0, DOOR_Z + 0.38)]
    quad3(c, CAM, door, (24, 22, 26))
    op = seg(t, T_ROPE + 0.05, T_ROPE + 0.4) * (1 - seg(t, 3.05, 3.4))
    if op > 0:
        # golden light from inside while the door is open for the girl
        quad3(c, CAM, [(0.5, 0, DOOR_Z + 0.37), (1.7, 0, DOOR_Z + 0.37), (1.7, 2.7, DOOR_Z + 0.37), (0.5, 2.7, DOOR_Z + 0.37)], (255, 200, 110), a=int(255 * op))
        pth = path_poly([CAM.pt(0.5, 0.01, DOOR_Z + 0.35), CAM.pt(1.7, 0.01, DOOR_Z + 0.35), CAM.pt(2.2, 0.01, 4.5), CAM.pt(0.2, 0.01, 4.5)])
        c.drawPath(pth, shader_paint(lin(CAM.pt(0, 0, DOOR_Z), CAM.pt(0, 0, 4.5), [colA((255, 210, 120), int(150 * op)), colA((255, 210, 120), 0)])))
    # sidewalk
    quad3(c, CAM, [(-9, 0, 1.0), (9, 0, 1.0), (9, 0, DOOR_Z + 0.4), (-9, 0, DOOR_Z + 0.4)], (176, 168, 164))
    for k in range(10):
        Z = 2 + k * 0.7
        a, b = CAM.pt(-9, 0, Z), CAM.pt(9, 0, Z)
        c.drawLine(*a, *b, stroke_paint((150, 142, 138), 2, 150))
    # red carpet
    quad3(c, CAM, [(0.0, 0.01, 1.0), (1.6, 0.01, 1.0), (1.6, 0.01, DOOR_Z + 0.38), (0.0, 0.01, DOOR_Z + 0.38)], None,
          shader=lin(CAM.pt(0, 0, 1.0), CAM.pt(0, 0, DOOR_Z), [(200, 30, 36), (170, 20, 30)]))
    for X in (0.0, 1.6):
        a, b = CAM.pt(X, 0.012, 1.0), CAM.pt(X, 0.012, DOOR_Z + 0.38)
        c.drawLine(*a, *b, stroke_paint((120, 14, 20), 3))
    # warm dusk tint
    c.drawRect(skia.Rect(0, 0, W, H), paint((255, 170, 90), 26))


def stanchion(c, X, Z):
    s = CAM.p(X, 0, Z)[2]
    b, tp = CAM.pt(X, 0, Z), CAM.pt(X, 1.0, Z)
    fill(c, oval(b[0], b[1], s * 0.14, s * 0.05), (200, 160, 60), outline=(120, 90, 30), ow=1.5)
    c.drawLine(*b, *tp, stroke_paint((120, 90, 30), s * 0.05 + 2))
    c.drawLine(*b, *tp, stroke_paint((230, 190, 80), s * 0.05))
    fill(c, oval(tp[0], tp[1], s * 0.05, s * 0.05), (240, 200, 90), outline=(120, 90, 30), ow=1.5)
    return tp


def velvet(c, a, b, sag=0.25):
    s = abs(b[0] - a[0]) * 0.0 + 1
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + abs(b[0] - a[0]) * sag + 20)
    line(c, [a, mid, b], (100, 10, 20), w=12, smooth=True)
    line(c, [a, mid, b], (180, 30, 40), w=8, smooth=True)


def queue_rope(c):
    tops = [stanchion(c, -0.9, Z) for Z in (2.6, 4.2, 5.8, 7.2)]
    for a, b in zip(tops, tops[1:]):
        velvet(c, a, b, 0.05)


def draw_queue(c, t):
    for i, P in enumerate(QUEUE):
        Z = 2.3 + i * 0.75
        X = -1.45 - 0.12 * (i % 2)
        s = CAM.p(X, 0, Z)[2]
        P.h = 1.72 * s
        g = CAM.pt(X, 0, Z)
        pose = stand(P, g[0], g[1], 'B', spread=0.03)
        pose['arms_front'] = ('arm_r', 'arm_l')
        if i in (1, 4) and t > T_ROPE:
            pose['head_tilt'] = 5
        P.draw(c, pose)


def door_rope(c, t):
    """rope across the carpet in front of the door; the bouncer unhooks the right end for the girl"""
    a = stanchion(c, 0.05, ROPE_Z)
    b = stanchion(c, 1.55, ROPE_Z)
    open_ = seg(t, T_ROPE - 0.15, T_ROPE + 0.15) * (1 - seg(t, 3.0, 3.3))
    if open_ < 0.05:
        velvet(c, a, b)
    else:
        # right end held up by the bouncer's hand, then hanging
        end = BHAND.get('l', b)
        velvet(c, a, (lerp(b[0], end[0], open_), lerp(b[1], end[1], open_)), 0.1)


BHAND = {}


def draw_bouncer(c, t):
    s = CAM.p(BX, 0, BZ)[2]
    BOUNCER.h = 1.95 * s
    g = CAM.pt(BX, 0, BZ)
    pose = stand(BOUNCER, g[0], g[1], 'F', spread=0.05)
    r = pose['root']
    hh = BOUNCER.h
    cross = seg(t, T_BLOCK, T_BLOCK + 0.35) * (1 - seg(t, T_ROPE - 0.4, T_ROPE - 0.15)) + seg(t, 3.1, 3.4)
    rope = seg(t, T_ROPE - 0.4, T_ROPE - 0.1) * (1 - seg(t, 3.0, 3.25))
    rest_r, rest_l = (r[0] - hh * 0.16, r[1] + hh * 0.02), (r[0] + hh * 0.16, r[1] + hh * 0.02)
    cr_r, cr_l = (r[0] + hh * 0.05, r[1] - hh * 0.2), (r[0] - hh * 0.05, r[1] - hh * 0.19)
    pose['arm_r'] = {'target': (lerp(rest_r[0], cr_r[0], cross), lerp(rest_r[1], cr_r[1], cross)), 'grip': 'fist', 'wr': 70 * cross}
    pose['arm_l'] = {'target': (lerp(rest_l[0], cr_l[0], cross), lerp(rest_l[1], cr_l[1], cross)), 'grip': 'fist', 'wr': -70 * cross}
    if rope > 0:
        b = CAM.pt(1.55, 1.0, ROPE_Z)
        up = (b[0] + 30, b[1] - 60)
        pose['arm_l'] = {'target': (lerp(rest_l[0], up[0], rope), lerp(rest_l[1], up[1], rope)), 'grip': 'fist'}
        BHAND['l'] = (up[0], up[1] + 10)
    pose['expr'] = 'neutral' if t < T_ROPE - 0.5 else ('smile' if t < 3.1 else 'neutral')
    pose['face_yaw'] = 0 if t < T_ROPE - 0.4 or t > 3.1 else -25
    BOUNCER.draw(c, pose)


def girl_state(t):
    """the soaked girl walks up the carpet (from behind the hero) and in through the door"""
    t0, t1 = 0.6, 3.05
    if t < t0:
        return None
    Z0 = 3.4
    proj = lambda X, Z: CAM.p(X, 0, Z)
    tw = t - t0
    w = walk_depth(GIRL, tw, proj, 1.05, Z0, speed=2.4, step=0.32, dirz=1, dx=0.0)
    if t < T_ROPE and w['Z'] > ROPE_Z - 0.45:
        # waits at the rope until the bouncer lifts it
        tw_stop = None
        w = walk_depth(GIRL, max(0, (ROPE_Z - 0.45 - Z0) / (0.32 * 1.1 * 2.4)), proj, 1.05, Z0, speed=2.4, step=0.32, dirz=1)
    return w


def draw_girl(c, t):
    w = girl_state(t)
    if w is None:
        return None
    if w['Z'] > DOOR_Z + 0.25:
        return w['Z']
    GIRL.wet = 1.0
    GIRL.hair = (12, 10, 14)
    GIRL.top = (40, 85, 140)
    pose = depth_pose(GIRL, w, 1.1, 'B')
    pose['arms_front'] = ()
    c.save()
    if w['Z'] > DOOR_Z - 0.2:
        # walking into the dark doorway
        c.clipPath(path_poly([CAM.pt(0.2, -1, DOOR_Z - 0.2), CAM.pt(2.0, -1, DOOR_Z - 0.2), CAM.pt(2.0, 6, DOOR_Z - 0.2), CAM.pt(0.2, 6, DOOR_Z - 0.2)]),
                   skia.ClipOp.kDifference, True)
    GIRL.draw(c, pose)
    r = pose['root']
    drips(c, r[0], r[1] - GIRL.h * 0.35, GIRL.h * 0.4, GIRL.h * 0.6, t, n=8)
    c.restore()
    return w['Z']


def hero_state(t):
    proj = lambda X, Z: CAM.p(X, 0, Z)
    if t < T_STOP:
        w = walk_depth(H_, t, proj, 0.45, 4.55, speed=1.9, step=0.26, dirz=1)
        return w, 'walk'
    if t < T_BACK:
        w = walk_depth(H_, T_STOP - 0.001, proj, 0.45, 4.55, speed=1.9, step=0.26, dirz=1)
        return w, 'stand'
    # backing away toward the camera, drifting left onto the manhole
    w0 = walk_depth(H_, T_STOP - 0.001, proj, 0.45, 4.55, speed=1.9, step=0.26, dirz=1)
    Zs = w0['Z']
    dz = Zs - MH[1]
    dxs = (MH[0] - 0.45) / dz
    tb = min(t, T_FALL) - T_BACK
    w = walk_depth(H_, tb, proj, 0.45, Zs, speed=2.4, step=dz / 1.86 / (2.4 * (T_FALL - T_BACK)) , dirz=-1, dx=-dxs)
    return w, 'back'


def draw_hole(c):
    pts = [CAM.pt(MH[0] + MH_R * math.cos(a), 0.012, MH[1] + MH_R * math.sin(a)) for a in [k * math.pi / 20 for k in range(40)]]
    hole = path_poly(pts)
    c.drawPath(hole, paint((20, 16, 18)))
    c.drawPath(hole, stroke_paint((110, 100, 92), 4))
    # cover lying beside it
    cpts = [CAM.pt(MH[0] - 0.55 + MH_R * math.cos(a), 0.02, MH[1] - 0.25 + MH_R * math.sin(a)) for a in [k * math.pi / 20 for k in range(40)]]
    fill(c, path_poly(cpts), (110, 90, 70), outline=(50, 40, 32), ow=2)
    return hole


T_TURN0 = T_BACK - 0.35


def draw_hero(c, t, hole):
    w, mode = hero_state(t)
    if mode == 'back':
        # turned around: walks forward toward the camera, head down, sulking - and straight into the hole
        pose = depth_pose(H_, w, 1.86, 'F')
        r = pose['root']
        hh = H_.h
        pose['arm_l'] = {'target': (r[0] + hh * 0.08, r[1] - hh * 0.14), 'grip': 'cup', 'prop': cup_prop(), 'wr': -170}
        pose['expr'] = 'sad'
        pose['head_tilt'] = 10
    else:
        pose = depth_pose(H_, w, 1.86, 'B')
        pose['face_yaw'] = 180
        r = pose['root']
        hh = H_.h
        pose['arms_front'] = ('arm_l',)
        pose['arm_l'] = {'target': (r[0] - hh * 0.03, r[1] - hh * 0.1), 'grip': 'cup'}
    if mode == 'stand' and t >= T_TURN0:
        # turning round on the spot (side view in between)
        g = max(pose['leg_r']['target'][1], pose['leg_l']['target'][1]) + H_.L('ank')
        view = 'L3' if t < T_TURN0 + 0.18 else 'F'
        pose = stand(H_, r[0], g, view, spread=0.035)
        r = pose['root']
        pose['arm_l'] = {'target': (r[0] + hh * 0.08, r[1] - hh * 0.14), 'grip': 'cup', 'prop': cup_prop(), 'wr': -170} if view == 'F' \
            else {'sh': 4, 'el': 125, 'grip': 'cup', 'prop': cup_prop()}
        pose['expr'] = 'sad'
        pose['head_tilt'] = 8
        pose['face_yaw'] = 0 if view == 'F' else 55
    elif mode == 'stand':
        g = (r[0], max(pose['leg_r']['target'][1], pose['leg_l']['target'][1]) + H_.L('ank'))
        if True:
            pose = stand(H_, r[0], g[1], 'B', spread=0.035)
            pose['face_yaw'] = 180
            pose['arms_front'] = ('arm_l',)
            r = pose['root']
            pose['arm_l'] = {'target': (r[0] - hh * 0.03, r[1] - hh * 0.1), 'grip': 'cup'}
            # turns his head away (sulking) just before backing off
            pose['head_tilt'] = -6 * seg(t, 2.5, 2.8)
    pose['arm_r'] = dict(pose.get('arm_r', {}), grip='fist', prop=umb_prop(0))
    fall = max(0.0, t - T_FALL)
    c.save()
    if fall > 0:
        drop = 0.5 * 9.8 * fall * fall * 1.3
        s = w['scale']
        pose['root'] = (pose['root'][0], pose['root'][1] + drop * s)
        for k in ('leg_r', 'leg_l'):
            tx, ty = pose[k]['target']
            pose[k]['target'] = (tx, ty + drop * s)
        u = seg(fall, 0, 0.15)
        pose['arm_r'] = {'sh': lerp(-10, -160, u), 'el': 20, 'grip': 'fist', 'prop': umb_prop(170)}
        pose['arm_l'] = {'sh': lerp(10, 160, u), 'el': 20, 'grip': 'open'}
        pose['arms_front'] = ()
        pose['expr'] = 'shock'
        pose['head_tilt'] = 0
        hc = CAM.pt(MH[0], 0, MH[1])
        clip = skia.Path(hole)
        top = skia.Path(); top.addRect(skia.Rect(-2000, -2000, 4000, hc[1]))
        c.clipPath(skia.Op(clip, top, skia.PathOp.kUnion_PathOp), skia.ClipOp.kIntersect, True)
    if fall < 0.5:
        H_.draw(c, pose)
    c.restore()


def draw_cup(c, t):
    if t < T_CUP:
        return
    u = seg(t, T_CUP, T_LAND, lambda v: v)
    X = lerp(MH[0], 0.32, u)
    Z = lerp(MH[1], 5.55, u)
    Y = 0.04 + math.sin(math.pi * u) * 1.1
    p = CAM.p(X, Y, Z)
    g = CAM.pt(X, 0.01, Z)
    soft_shadow(c, g[0], g[1], p[2] * 0.07, p[2] * 0.025, a=int(110 * u))
    ang = (1 - u) * 540 if u < 1 else 0
    settle = math.sin(seg(t, T_LAND, T_LAND + 0.3) * math.pi * 3) * 6 * (1 - seg(t, T_LAND, T_LAND + 0.3))
    cup(c, 1.86 * p[2], (p[0], p[1] - 1.86 * p[2] * 0.075 * 0.5), ang + settle)


def draw(c, t):
    c.save()
    cam_push(c, t)
    background(c, t)
    queue_rope(c)
    hole = draw_hole(c)
    # depth-sorted actors
    hw, _ = hero_state(t)
    gw = girl_state(t)
    actors = [(BZ, 'b'), (hw['Z'], 'h')]
    if gw is not None:
        actors.append((gw['Z'], 'g'))
    actors.append((ROPE_Z - 0.01, 'r'))
    for z, who in sorted(actors, key=lambda q: -q[0]):
        if who == 'b':
            draw_bouncer(c, t)
        elif who == 'h':
            draw_hero(c, t, hole)
        elif who == 'g':
            draw_girl(c, t)
        else:
            door_rope(c, t)
    draw_queue(c, t)
    draw_cup(c, t)
    c.restore()
