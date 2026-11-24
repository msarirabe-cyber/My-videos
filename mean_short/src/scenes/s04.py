"""Scene 4 (11.4-14.9 s) TOURISTS. Foggy street. The hero sips his coffee in the close
foreground and points his umbrella down a dead-end alley; the two tourists with the huge
map nod, march confidently into it and bump into the brick wall at the end."""
import math, random
from common import *

DUR = 3.5
FOG = (196, 204, 214)
FACADE_Z = 4.3
END_Z = 5.9
AL_X0, AL_X1 = 2.0, 3.7
TZ = 3.3
TA_X, TB_X = 0.35, 1.25
DX = 1.75 / (5.6 - 3.3)
T_POINT = 0.75
T_NOD = 1.35
T_TURN = 1.7
T_GO = 1.85
T_BUMP = 3.15
H_ = hero()
TA = Person(h=600, skin=SKINS['brown'], hair=(20, 16, 16), hair_style='quiff', shirt=(236, 226, 206), tie=(60, 44, 36),
            suspenders=(70, 50, 40), pants=(60, 64, 76), shoes=(50, 36, 30), build=1.05, face='long')
TB = Person(h=600, skin=SKINS['fair'], hair=(176, 92, 52), hair_style='short', shirt=(240, 236, 222), tie=(110, 80, 40),
            suspenders=(60, 50, 50), pants=(92, 70, 52), shoes=(60, 40, 30), build=1.0, face='round')


def cam_at(t):
    cx = 720 - 420 * seg(t, 0.5, 1.6) - 420 * seg(t, 1.85, 3.0)
    c = Cam3(f=1350, cx=cx, hy=860, X=0.0, Y=1.75, Z=0.0)
    return c


def background(c, cam, t):
    sky(c, (178, 190, 206), (206, 212, 220), 0, H)
    # far street receding at the left, foggy buildings
    for k in range(8):
        Z = 9 + k * 5
        col_ = fogged((120, 128, 142), Z, FOG, 0, 40)
        quad3(c, cam, [(-3.0 - k * 0.3, 0, Z), (-3.0 - k * 0.3, 14 - k, Z), (-9, 14 - k, Z), (-9, 0, Z)], col_)
    # street / sidewalk
    quad3(c, cam, [(-30, 0, 0.5), (30, 0, 0.5), (30, 0, 80), (-30, 0, 80)], None,
          shader=lin(cam.pt(0, 0, 1.0), cam.pt(0, 0, 30), [(140, 146, 156), FOG]))
    for k in range(10):
        Z = 1.2 + k * 1.5
        a, b = cam.pt(-30, 0, Z), cam.pt(30, 0, Z)
        c.drawLine(*a, *b, stroke_paint(fogged((120, 126, 136), Z, FOG, 1, 20), 1.5, 150))
    # the alley: side walls, floor, end wall (brick)
    floor = quad3(c, cam, [(AL_X0, 0, FACADE_Z), (AL_X1, 0, FACADE_Z), (AL_X1, 0, END_Z), (AL_X0, 0, END_Z)], (104, 104, 110))
    endw = [cam.pt(AL_X0, 0, END_Z), cam.pt(AL_X1, 0, END_Z), cam.pt(AL_X1, 9, END_Z), cam.pt(AL_X0, 9, END_Z)]
    brick_wall(c, endw[0][0], endw[2][1], endw[1][0], endw[0][1], base=(128, 74, 64), bh=cam.p(0, 0, END_Z)[2] * 0.075, seed=3)
    c.drawRect(skia.Rect(endw[0][0], endw[2][1], endw[1][0], endw[0][1]), paint((80, 90, 110), 70))
    quad3(c, cam, [(AL_X0, 0, FACADE_Z), (AL_X0, 16, FACADE_Z), (AL_X0, 16, END_Z), (AL_X0, 0, END_Z)], (78, 82, 96))
    quad3(c, cam, [(AL_X1, 0, FACADE_Z), (AL_X1, 16, FACADE_Z), (AL_X1, 16, END_Z), (AL_X1, 0, END_Z)], (60, 64, 80))
    # shadowy inside of the alley
    al = path_poly([cam.pt(AL_X0, 0, FACADE_Z), cam.pt(AL_X1, 0, FACADE_Z), cam.pt(AL_X1, 16, FACADE_Z), cam.pt(AL_X0, 16, FACADE_Z)])
    c.save(); c.clipPath(al, skia.ClipOp.kIntersect, True)
    c.drawRect(skia.Rect(0, 0, W, H), shader_paint(lin((0, cam.pt(0, 6, END_Z)[1]), (0, cam.pt(0, 0, FACADE_Z)[1]), [colA((30, 32, 46), 120), colA((30, 32, 46), 190)])))
    # a hanging lamp over the end wall
    lp = cam.pt((AL_X0 + AL_X1) / 2, 3.1, END_Z - 0.1)
    glow(c, lp[0], lp[1] + 10, 120, (255, 220, 150), 120)
    fill(c, oval(lp[0], lp[1], 12, 7), (255, 230, 170), outline=(60, 50, 40), ow=1.5)
    c.restore()
    # trash can + pipe in the alley for depth
    p = cam.p(AL_X1 - 0.4, 0, END_Z - 0.4)
    fill(c, rect(p[0] - p[2] * 0.25, p[1] - p[2] * 0.75, p[0] + p[2] * 0.25, p[1], p[2] * 0.05), (90, 96, 100), ow=1.5)
    a, b = cam.pt(AL_X0 + 0.05, 0, END_Z - 0.3), cam.pt(AL_X0 + 0.05, 8, END_Z - 0.3)
    c.drawLine(*a, *b, stroke_paint((60, 62, 70), 4))
    # main facade with the alley gap
    fac = (150, 158, 172)
    for x0, x1 in ((-6.0, AL_X0), (AL_X1, 12.0)):
        quad3(c, cam, [(x0, 0, FACADE_Z), (x1, 0, FACADE_Z), (x1, 16, FACADE_Z), (x0, 16, FACADE_Z)], fac)
        quad3(c, cam, [(x0, 0, FACADE_Z), (x1, 0, FACADE_Z), (x1, 0.9, FACADE_Z), (x0, 0.9, FACADE_Z)], dark(fac, 0.15))
        for yy in (1.0, 3.6, 6.2, 8.8, 11.4):
            for xx in [x0 + 0.4 + k * 1.3 for k in range(int((x1 - x0 - 0.4) / 1.3))]:
                if xx + 0.8 > x1:
                    continue
                q0, q1 = cam.pt(xx, yy + 1.6, FACADE_Z), cam.pt(xx + 0.8, yy, FACADE_Z)
                window(c, q0[0], q0[1], q1[0], q1[1], frame=(84, 90, 104), glass=(150, 162, 180), sill=False)
    fog_band(c, cam.hy - 60, 260, FOG, 150)
    c.drawRect(skia.Rect(0, 0, W, H), paint(FOG, 40))


def map_corners(t, Z, xa, xb, Y=1.18):
    return [(xa - 0.15, Y + 0.38, Z - 0.28), (xb + 0.2, Y + 0.42, Z - 0.28), (xb + 0.22, Y - 0.25, Z - 0.3), (xa - 0.17, Y - 0.27, Z - 0.3)]


def draw_map(c, cam, cs, crumple=0.0):
    pts = [cam.pt(*q) for q in cs]
    mid_top = cam.pt((cs[0][0] + cs[1][0]) / 2, cs[0][1] + 0.05, cs[0][2])
    mid_bot = cam.pt((cs[2][0] + cs[3][0]) / 2, cs[3][1] - 0.03 - crumple * 0.2, cs[3][2])
    p = path_smooth([pts[0], mid_top, pts[1], pts[2], mid_bot, pts[3]], tension=0.25)
    cel(c, p, (236, 224, 190), ow=2.4, off=10)
    c.save(); c.clipPath(p, skia.ClipOp.kIntersect, True)
    for k in range(1, 4):
        a = (lerp(pts[0][0], pts[1][0], k / 4), lerp(pts[0][1], pts[1][1], k / 4))
        b = (lerp(pts[3][0], pts[2][0], k / 4), lerp(pts[3][1], pts[2][1], k / 4))
        c.drawLine(*a, *b, stroke_paint((196, 180, 140), 2))
    a = ((pts[0][0] + pts[3][0]) / 2, (pts[0][1] + pts[3][1]) / 2)
    b = ((pts[1][0] + pts[2][0]) / 2, (pts[1][1] + pts[2][1]) / 2)
    c.drawLine(*a, *b, stroke_paint((196, 180, 140), 2))
    # roads drawn on the map (lines only, no text)
    rnd = random.Random(2)
    for k in range(6):
        u0, v0, u1, v1 = rnd.random(), rnd.random(), rnd.random(), rnd.random()
        def P(u, v):
            top = (lerp(pts[0][0], pts[1][0], u), lerp(pts[0][1], pts[1][1], u))
            bot = (lerp(pts[3][0], pts[2][0], u), lerp(pts[3][1], pts[2][1], u))
            return (lerp(top[0], bot[0], v), lerp(top[1], bot[1], v))
        c.drawLine(*P(u0, v0), *P(u1, v1), stroke_paint((170, 140, 110), 2.5))
    c.restore()


def tourist_poses(t, cam):
    """returns list of (Z, person, pose, map_hold_points)"""
    out = []
    going = t >= T_GO
    tw = max(0.0, min(t, T_BUMP) - T_GO)
    bump = seg(t, T_BUMP, T_BUMP + 0.12) * (1 - 0.5 * seg(t, T_BUMP + 0.12, T_BUMP + 0.4))
    for P, X, hgt, seed in ((TA, TA_X, 1.82, 0), (TB, TB_X, 1.78, 1)):
        proj = lambda XX, ZZ: cam.p(XX, 0, ZZ)
        if not going:
            Zp = TZ
            s = cam.p(X, 0, Zp)[2]
            P.h = hgt * s
            gx, gy = cam.pt(X, 0, Zp)
            view = 'F' if t < T_TURN else 'B'
            pose = stand(P, gx, gy, view, spread=0.035)
            nod = math.sin(seg(t, T_NOD, T_NOD + 0.5) * math.pi * 2) * 10 if T_NOD < t < T_NOD + 0.5 else 0
            pose['head_tilt'] = nod + (6 if t < T_NOD else 0)
            pose['expr'] = 'smile' if t > T_NOD else 'neutral'
            pose['face_yaw'] = -15 if (P is TA) else 15
            if t > T_POINT + 0.3 and t < T_TURN:
                pose['face_yaw'] = -40          # look where the umbrella points
            out.append((Zp, P, pose, X))
        else:
            w = walk_depth(P, tw, proj, X, TZ, speed=2.9, step=0.4, dirz=1, dx=DX)
            Zp = w['Z'] - bump * 0.18
            if t >= T_BUMP:
                w = walk_depth(P, T_BUMP - T_GO, proj, X, TZ, speed=2.9, step=0.4, dirz=1, dx=DX)
                Zp = w['Z'] - bump * 0.18
                s = cam.p(X, 0, Zp)[2]
                P.h = hgt * s
                gx, gy = cam.pt(X + DX * (Zp - TZ), 0, Zp)
                pose = stand(P, gx, gy, 'B', spread=0.03)
                pose['head_tilt'] = -14 * bump
            else:
                pose = depth_pose(P, w, hgt, 'B')
            out.append((Zp, P, pose, X + DX * (Zp - TZ)))
    return out


def draw(c, t):
    cam = cam_at(t)
    background(c, cam, t)
    tp = tourist_poses(t, cam)
    Zm = min(z for z, *_ in tp)
    crum = seg(t, T_BUMP, T_BUMP + 0.15)
    xs = sorted(q[3] for q in tp)
    mc = map_corners(t, Zm, xs[0], xs[1])
    if t >= T_GO:
        # map now in front of them (hidden by their bodies except the edges)
        mc = [(x, y, z + 0.5 - crum * 0.05) for x, y, z in mc]
        draw_map(c, cam, mc, crum)
    for Zp, P, pose, X in sorted(tp, key=lambda q: -q[0]):
        # hands on the map corners
        if t < T_GO:
            side_l = cam.pt(*(mc[0] if P is TA else mc[1]))
            lo = cam.pt(*(mc[3] if P is TA else mc[2]))
            mid = ((side_l[0] + lo[0]) / 2, (side_l[1] + lo[1]) / 2)
            inner = cam.pt(X + (0.25 if P is TA else -0.25), 1.15, Zp - 0.3)
            pose['arm_r'] = {'target': mid if P is TA else inner, 'grip': 'fist'}
            pose['arm_l'] = {'target': inner if P is TA else mid, 'grip': 'fist'}
        else:
            r = pose['root']
            pose['arms_front'] = ('arm_r', 'arm_l')
            pose['arm_r'] = {'target': (r[0] + P.h * 0.12, r[1] - P.h * 0.15), 'grip': 'fist'}
            pose['arm_l'] = {'target': (r[0] - P.h * 0.12, r[1] - P.h * 0.15), 'grip': 'fist'}
        g = cam.pt(X, 0, Zp)
        soft_shadow(c, g[0], g[1], P.h * 0.12, P.h * 0.02, a=60)
        P.draw(c, pose)
    if t < T_GO:
        draw_map(c, cam, mc)
    if t > T_BUMP:
        hc = cam.pt(sum(xs) / 2, 1.95, END_Z - 0.3)
        for k in range(4):
            a = t * 5 + k * 1.6
            from s03 import star
            star(c, hc[0] + math.cos(a) * 70, hc[1] + math.sin(a) * 14, 12, (250, 220, 80))
    draw_hero(c, cam, t)
    c.drawRect(skia.Rect(0, 0, W, H), paint(FOG, 22))


def draw_hero(c, cam, t):
    # close foreground, three-quarter view toward the right, slowly drifting right
    X, Z = -0.55 + 0.3 * ease(t / DUR), 1.3
    s = cam.p(X, 0, Z)[2]
    H_.h = 1.86 * s
    gx, gy = cam.pt(X, 0, Z)
    w = walk_side(H_, t, gx, gy, speed=1.4, step=0.12)
    pose = {'view': 'R3', 'root': (gx + (w['root'][0] - gx) * 0.0 + 0, w['root'][1]), 'leg_r': w['leg_r'], 'leg_l': w['leg_l'],
            'coat_swing': w['coat_swing'] * 0.5}
    r = pose['root']
    hh = H_.h
    # sip from the cup (left hand, far side)
    sip = seg(t, 0.1, 0.45) * (1 - seg(t, 0.9, 1.2)) + seg(t, 2.3, 2.6) * (1 - seg(t, 3.0, 3.4))
    mouth = (r[0] + hh * 0.13, r[1] - hh * 0.31)
    rest = (r[0] + hh * 0.11, r[1] - hh * 0.16)
    pose['arm_l'] = {'target': (lerp(rest[0], mouth[0], sip), lerp(rest[1], mouth[1], sip)), 'grip': 'cup',
                     'prop': cup_prop(lerp(0, -35, sip)), 'wr': -150}
    pose['head_tilt'] = lerp(0, -10, sip)
    pose['expr'] = 'sly'
    act = seg(t, T_POINT - 0.3, T_POINT + 0.1) * (1 - seg(t, T_GO + 0.2, T_GO + 0.6))
    al = cam.pt((AL_X0 + AL_X1) / 2, 1.0, FACADE_Z + 0.5)
    if act > 0:
        hand = (lerp(r[0] - hh * 0.02, r[0] + hh * 0.16, act), lerp(r[1] + hh * 0.02, r[1] - hh * 0.17, act))
        d = (al[0] - hand[0], al[1] - hand[1]); dl = math.hypot(*d)
        aim = (hand[0] + d[0] / dl * hh * 0.42, hand[1] + d[1] / dl * hh * 0.42)
        tip = (lerp(hand[0] + 10, aim[0], act), lerp(hand[1] + hh * 0.45, aim[1], act))
        pose['arm_r'] = {'target': hand, 'grip': 'fist', 'prop': umb_prop(0, tip_to=tip)}
    else:
        pose['arm_r'] = {'sh': -4, 'el': 12, 'grip': 'fist', 'prop': umb_prop(-2)}
    H_.draw(c, pose)
