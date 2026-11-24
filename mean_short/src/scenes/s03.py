"""Scene 3 (8.1-11.4 s) TAXI. The businessman rushes for the yellow taxi; the hero hooks
his ankle with the umbrella handle; he trips, sits down on the curb stunned, and the
taxi drives off without him."""
import math, random
from common import *

DUR = 3.3
WALL_X = 2.7
CURB_X = -1.7
MAN_Z = 7.4
T_HOOK = 0.95
T_SIT = 1.75
T_TAXI = 1.55
H_ = hero()
MAN = Person(h=400, skin=SKINS['light'], hair=(40, 30, 26), hair_style='short', jacket=(120, 124, 132), pants=(110, 114, 122),
             tie=(200, 30, 40), shoes=(40, 32, 30), build=0.95, face='long')
FOG = (238, 236, 232)


def cam_at(t):
    return Cam3(f=1550, cx=520, hy=690, X=0.0, Y=1.45, Z=0.85 * ease(t / DUR))


def man_x(t):
    """local x (cm) of the man's run toward the taxi (moving left)"""
    return 60


def man_pose(t, cam):
    local_person(MAN, 1.78)
    if t < T_HOOK:
        w = walk_side(MAN, t, 290, 0, speed=2.8, step=0.38, direction=-1, arm_swing=38)
        pose = {'view': 'L3', 'root': w['root'], 'leg_r': w['leg_r'], 'leg_l': w['leg_l'], 'lean': -14,
                'arm_r': {'sh': -w['arm_r']['sh'] * 1.2, 'el': 85, 'grip': 'fist', 'prop': briefcase_prop()},
                'arm_l': {'sh': -w['arm_l']['sh'] * 1.2, 'el': 85, 'grip': 'fist'}, 'expr': 'open', 'face_yaw': 55}
        return pose, w
    # caught by the ankle: the body pitches on, the caught foot stays back, he sits down hard
    w = walk_side(MAN, T_HOOK, 290, 0, speed=2.8, step=0.38, direction=-1, arm_swing=38)
    r0 = w['root']
    u1 = seg(t, T_HOOK, T_HOOK + 0.35)          # stumble
    u2 = seg(t, T_HOOK + 0.35, T_SIT)            # drop to sitting
    sitx = -15
    rx = lerp(r0[0], r0[0] - 55, u1)
    rx = lerp(rx, sitx, u2)
    ry = lerp(r0[1], r0[1] + 6, u1)
    ry = lerp(ry, -12, ease_in(u2) if u2 < 1 else 1)
    ry -= 6 * math.sin(math.pi * seg(t, T_SIT, T_SIT + 0.2))    # little bounce
    caught = w['leg_r']['target'] if w['leg_r'].get('foot', 0) > 10 or True else w['leg_l']['target']
    back_foot = (lerp(r0[0] + 30, rx - 42, u2), lerp(-6, 9, u2))
    front_foot = (lerp(rx - 40, rx - 64, u2), lerp(-6, 9, u2))
    lean = lerp(-14, -32, u1) * (1 - u2) + 6 * u2
    windmill = math.sin(seg(t, T_HOOK, T_SIT) * math.pi * 3) * 50 * (1 - u2)
    pose = {'view': 'L3', 'root': (rx, ry), 'lean': lean,
            'leg_r': {'target': back_foot, 'foot': -10 * u2}, 'leg_l': {'target': front_foot, 'foot': -20 * u2},
            'arm_r': {'sh': lerp(-30, -120, u1) * (1 - u2) + 25 * u2 + windmill, 'el': lerp(30, 10, u2), 'grip': 'open'},
            'arm_l': {'sh': lerp(40, 140, u1) * (1 - u2) + 35 * u2 - windmill, 'el': lerp(30, 20, u2), 'grip': 'open'},
            'expr': 'shock', 'face_yaw': 55}
    # after sitting: stares at the leaving taxi, one hand reaching after it
    v = seg(t, T_SIT + 0.25, T_SIT + 0.7)
    if v > 0:
        pose['arm_l'] = {'sh': lerp(35, 95, v), 'el': 15, 'grip': 'open'}
        pose['expr'] = 'sad' if t > 2.8 else 'shock'
    return pose, None


def briefcase_prop():
    def f(c, wr, a, p, far):
        g = add(wr, down(a, p.L('hand') * 0.7))
        s = p.h
        c.save(); c.translate(*g)
        fill(c, rect(-s * 0.012, -s * 0.01, s * 0.012, s * 0.005), (60, 40, 25), outline=None)
        cel(c, rect(-s * 0.075, 0, s * 0.075, s * 0.11, s * 0.01), (110, 72, 44), ow=p.ow)
        c.drawLine(-s * 0.07, s * 0.03, s * 0.07, s * 0.03, stroke_paint((80, 50, 30), p.ow))
        c.restore()
    return f


def background(c, cam, t):
    sky(c, (232, 232, 232), (244, 242, 238), 0, H)
    # road
    quad3(c, cam, [(-30, 0, 0.5), (CURB_X, 0, 0.5), (CURB_X, 0, 100), (-30, 0, 100)], None,
          shader=lin(cam.pt(0, 0, 1.5), cam.pt(0, 0, 40), [(170, 168, 166), FOG]))
    quad3(c, cam, [(CURB_X, 0.0, 0.5), (CURB_X, 0.15, 0.5), (CURB_X, 0.15, 100), (CURB_X, 0.0, 100)], (150, 148, 146))
    quad3(c, cam, [(CURB_X, 0.15, 0.5), (WALL_X, 0.15, 0.5), (WALL_X, 0.15, 100), (CURB_X, 0.15, 100)], None,
          shader=lin(cam.pt(0, 0, 1.5), cam.pt(0, 0, 40), [(214, 210, 204), (232, 228, 222), FOG], [0, 0.5, 1]))
    for k in range(30):
        Z = 1 + k * 1.6
        a, b = cam.pt(CURB_X, 0.15, Z), cam.pt(WALL_X, 0.15, Z)
        c.drawLine(*a, *b, stroke_paint(fogged((190, 184, 178), Z, FOG, 3, 40), 1.6))
    # classical building with columns on the right
    quad3(c, cam, [(WALL_X + 0.6, 0.15, 0.5), (WALL_X + 0.6, 14, 0.5), (WALL_X + 0.6, 14, 80), (WALL_X + 0.6, 0.15, 80)], None,
          shader=lin(cam.pt(WALL_X, 2, 1), cam.pt(WALL_X, 2, 40), [(196, 176, 160), FOG]))
    for k in range(16):
        Z = 2.5 + k * 2.4
        if Z < cam.Z + 0.6:
            continue
        colc = fogged((222, 204, 186), Z, FOG, 3, 45)
        shd = fogged((176, 156, 140), Z, FOG, 3, 45)
        # column shaft (front face + shaded side)
        quad3(c, cam, [(WALL_X, 0.9, Z), (WALL_X, 8.5, Z), (WALL_X, 8.5, Z + 0.55), (WALL_X, 0.9, Z + 0.55)], colc)
        quad3(c, cam, [(WALL_X, 0.9, Z), (WALL_X - 0.0, 8.5, Z), (WALL_X + 0.25, 8.5, Z - 0.0), (WALL_X + 0.25, 0.9, Z)], shd)
        for f in (0.15, 0.3, 0.45):
            a, b = cam.pt(WALL_X, 1.0, Z + f), cam.pt(WALL_X, 8.4, Z + f)
            c.drawLine(*a, *b, stroke_paint(shd, max(1, 60 / Z)))
        # base block
        quad3(c, cam, [(WALL_X - 0.1, 0.15, Z - 0.1), (WALL_X - 0.1, 0.9, Z - 0.1), (WALL_X - 0.1, 0.9, Z + 0.65), (WALL_X - 0.1, 0.15, Z + 0.65)],
              fogged((190, 172, 156), Z, FOG, 3, 45), outline=fogged((150, 130, 118), Z, FOG, 3, 45), ow=1.2)
    fog_band(c, cam.hy, 160, FOG, 160)


def draw_hero(c, cam, t):
    proj = lambda X, Z: cam.p(X, 0.15, Z)
    w = walk_depth(H_, t, proj, 0.45, 2.0, speed=1.7, step=0.3, dirz=1)
    pose = depth_pose(H_, w, 1.86, 'B')
    pose['face_yaw'] = 180
    # cup in the right hand (in front, hidden); umbrella in the left (screen left)
    pose['arms_front'] = ('arm_r',)
    r = pose['root']
    hh = H_.h
    pose['arm_r'] = {'target': (r[0] + hh * 0.03, r[1] - hh * 0.1), 'grip': 'cup'}
    act = seg(t, T_HOOK - 0.4, T_HOOK - 0.05) * (1 - seg(t, T_HOOK + 0.35, T_HOOK + 0.8))
    if act > 0:
        mp, _ = man_pose(min(t, T_HOOK), cam)
        mpw = map_pose(mp, cam, MAN_Z, MAN, 1.78, X0=-1.6, Y0=0.15)
        ank = mpw['leg_r']['target']
        hand = (r[0] - hh * lerp(0.1, 0.27, act), r[1] + hh * lerp(0.06, 0.0, act))
        # held by the canopy, the J handle reaches out and catches the ankle
        hook_to = (lerp(hand[0] - hh * 0.03, ank[0] + 6, act), lerp(hand[1] + hh * 0.4, ank[1] + 4, act))
        pose['arm_l'] = {'target': hand, 'grip': 'fist', 'prop': hook_prop(hook_to)}
        pose['lean'] = -3 * act
    else:
        sw = w['swing']
        pose['arm_l'] = dict(pose['arm_l'], grip='fist', prop=umb_prop(-2 + 3 * sw))
    H_.draw(c, pose)


def hook_prop(hook_to):
    """umbrella held near the tip; its handle end reaches toward hook_to"""
    def f(c, wr, a, p, far):
        g = grip_point(p, wr, a)
        ht = (-hook_to[0], hook_to[1]) if getattr(p, '_mirror', False) else hook_to
        frac = 0.78
        d = dist(g, ht)
        ang = ang_of((g[0] - ht[0], g[1] - ht[1]))     # handle -> tip direction
        ls = d / (0.5 * p.h * frac)
        umbrella(c, p.h, g, ang, frac, side=1, ow=p.ow, lscale=ls)
    return f


def draw_taxi(c, cam, t):
    u = max(0.0, t - T_TAXI)
    dx = -0.9 * u * u * 2.2                        # accelerates away to the left
    X, Z = -3.0 + dx, 8.4 - u * u * 0.6
    q = cam.p(X, 0.0, Z)
    taxi(c, q[0], q[1], q[2], wheel_rot=-u * u * 400)


def draw(c, t):
    cam = cam_at(t)
    background(c, cam, t)
    draw_taxi(c, cam, t)
    mp, _ = man_pose(t, cam)
    mpw = map_pose(mp, cam, MAN_Z, MAN, 1.78, X0=-1.6, Y0=0.15)
    # soft contact shadow
    g = cam.p(-1.6 + mp['root'][0] / 100, 0.15, MAN_Z)
    soft_shadow(c, g[0], g[1], MAN.h * 0.12, MAN.h * 0.02, a=70)
    MAN.draw(c, mpw)
    if T_SIT < t < T_SIT + 1.2:
        # cartoon daze: little birds/stars circling his head (no injury)
        hc = MAN.sk['head_c']
        hc = (-hc[0], hc[1]) if MAN.sk['mirror'] else hc
        for k in range(3):
            a = t * 6 + k * 2.1
            sx, sy = hc[0] + math.cos(a) * MAN.h * 0.08, hc[1] - MAN.h * 0.1 + math.sin(a) * MAN.h * 0.02
            star(c, sx, sy, MAN.h * 0.018, (250, 220, 80))
    draw_hero(c, cam, t)


def star(c, x, y, r, color):
    pts = []
    for k in range(10):
        rr = r if k % 2 == 0 else r * 0.45
        a = math.pi / 2 + k * math.pi / 5
        pts.append((x + rr * math.cos(a), y - rr * math.sin(a)))
    fill(c, path_poly(pts), color, outline=dark(color, 0.5), ow=1.2)
