"""Scene 9 (28.4-31.5 s) STILTS. Worm's-eye view up between skyscrapers. The hero taps one
tall wooden pole; the poles wobble and the man on top tips out of view - a moment later he
bounces back into view off a stretchy shop awning, unhurt and shocked."""
import math, random
from common import *

DUR = 3.1
VP = (540, -900)
T_TAP = 0.8
T_TIP = 1.5
T_HIT = 2.05
H_ = hero(1600)
STILT = Person(h=300, skin=SKINS['light'], hair=(40, 30, 26), hair_style='short', top=(30, 30, 36), sleeve='none',
               pants=(36, 36, 42), shoes=(30, 26, 26), build=0.9)
AWN = (800, 1180, 1090, 1260)     # awning: x0, y_wall, x1, y_front-edge


def tower(c, xs_bottom, colr, side, seed):
    """building face converging to VP. xs_bottom: (x_inner, x_outer) at the bottom of the frame"""
    yb = H + 40
    xi, xo = xs_bottom
    def toward(x, y, u):
        return (lerp(x, VP[0], u), lerp(y, VP[1], u))
    u_top = 0.7
    pts = [(xi, yb), (xo, yb), toward(xo, yb, u_top), toward(xi, yb, u_top)]
    path = path_poly(pts)
    c.drawPath(path, shader_paint(lin(pts[0], pts[1], [colr, dark(colr, 0.25)])))
    c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
    rnd = random.Random(seed)
    # window grid: floors as lines converging to VP, columns as rays
    n = 7
    for k in range(1, n):
        x = lerp(xi, xo, k / n)
        a, b = (x, yb), toward(x, yb, u_top)
        c.drawLine(*a, *b, stroke_paint(dark(colr, 0.35), 3))
    u = 0.0
    while u < u_top:
        y0 = toward(xi, yb, u)
        y1 = toward(xo, yb, u)
        c.drawLine(*y0, *y1, stroke_paint(dark(colr, 0.35), 3))
        nu = u + 0.035 * (1 - u) * 1.2
        for k in range(n):
            if rnd.random() < 0.85:
                xa, xb = lerp(xi, xo, (k + 0.18) / n), lerp(xi, xo, (k + 0.82) / n)
                q = [toward(xa, yb, u + (nu - u) * 0.2), toward(xb, yb, u + (nu - u) * 0.2), toward(xb, yb, nu - (nu - u) * 0.2), toward(xa, yb, nu - (nu - u) * 0.2)]
                c.drawPath(path_poly(q), paint(mix((150, 170, 196), (220, 226, 236), rnd.random() * 0.5)))
        u = nu
    c.restore()
    c.drawPath(path, stroke_paint(dark(colr, 0.5), 3))


def background(c, t):
    sky(c, (206, 220, 236), (236, 240, 244), 0, H)
    # far towers in the haze
    tower(c, (360, 150), (176, 190, 206), -1, 3)
    tower(c, (730, 930), (170, 184, 202), 1, 4)
    fog_band(c, 300, 420, (236, 240, 244), 200)
    # near towers
    tower(c, (230, -330), (120, 108, 112), -1, 5)
    tower(c, (860, 1400), (130, 114, 110), 1, 6)


def awning(c, t):
    x0, yw, x1, yf = AWN
    dip = 0.0
    if t > T_HIT:
        v = t - T_HIT
        dip = math.sin(min(v, 0.6) / 0.6 * math.pi) * 90 * math.exp(-v * 1.2) + (seg(t, 2.8, 3.0) * 20 if t > 2.8 else 0)
    # underside of the awning seen from below, striped
    mid = (x0 + x1) / 2
    p = path_smooth([(x0, yf), (mid, yf + dip), (x1, yf), (x1, yw), (x0 + 30, yw)], tension=0.25)
    c.drawPath(p, paint((230, 70, 60)))
    c.save(); c.clipPath(p, skia.ClipOp.kIntersect, True)
    for k in range(8):
        x = x0 + k * 40
        c.drawPath(path_poly([(x, yf + dip), (x + 20, yf + dip), (x + 30, yw), (x + 10, yw)]), paint((250, 240, 230)))
    c.restore()
    c.drawPath(p, stroke_paint((120, 30, 30), 3))
    # scalloped valance
    for k in range(7):
        x = x0 + 20 + k * 42
        yy = yf + dip * math.sin(math.pi * (x - x0) / (x1 - x0))
        fill(c, oval(x, yy + 10, 21, 14), (230, 70, 60), outline=(120, 30, 30), ow=2)
    return dip


def pole_tops(t):
    wob = 0.0
    if t > T_TAP:
        v = t - T_TAP
        wob = math.sin(v * 7) * (18 + 50 * seg(t, T_TAP, T_TIP)) * (1 if t < T_TIP + 0.3 else math.exp(-(t - T_TIP - 0.3) * 2))
    return (500 + wob, 720), (600 + wob * 1.1, 708)


def poles(c, t):
    (ax, ay), (bx, by) = pole_tops(t)
    for top, base in (((ax, ay), (470, H + 40)), ((bx, by), (640, H + 40))):
        p = capsule(top, base, 9, 22)
        cel(c, p, (196, 140, 74), ow=3, off=8)
        line(c, [(top[0] - 2, top[1] + 40), (base[0] - 8, base[1] - 60)], (226, 180, 110), w=3)
        # foot blocks at the top
        fill(c, rect(top[0] - 18, top[1] - 6, top[0] + 18, top[1] + 8, 3), (120, 84, 50), ow=2)


def draw_stilt_man(c, t):
    (ax, ay), (bx, by) = pole_tops(t)
    if t < T_TIP:
        gx = (ax + bx) / 2
        gy = min(ay, by) - 6
        pose = {'view': 'F', 'root': (gx, gy - STILT.h * 0.5), 'lean': (ax - 500) * 0.15,
                'leg_r': {'target': (ax, ay - 6 - STILT.L('ank'))}, 'leg_l': {'target': (bx, by - 6 - STILT.L('ank'))},
                'arm_r': {'sh': -80 - math.sin(t * 5) * 10, 'el': 10, 'grip': 'open'},
                'arm_l': {'sh': 80 + math.sin(t * 5) * 10, 'el': 10, 'grip': 'open'},
                'expr': 'neutral' if t < T_TAP + 0.2 else 'shock'}
        STILT.draw(c, pose)
        return
    if t < T_HIT:
        # tips over and falls toward the awning (leaves the top of the frame first? no: arcs right & down)
        u = (t - T_TIP) / (T_HIT - T_TIP)
        x = lerp(550, (AWN[0] + AWN[2]) / 2, u)
        y = lerp(560, AWN[3] - 60, u * u) - math.sin(math.pi * u) * 120
        c.save(); c.translate(x, y); c.rotate(60 + 200 * u)
        pose = {'view': 'F', 'root': (0, 0), 'lean': 0, 'leg_r': {'target': (-30, STILT.h * 0.45)}, 'leg_l': {'target': (40, STILT.h * 0.4)},
                'arm_r': {'sh': -150, 'el': 20, 'grip': 'open'}, 'arm_l': {'sh': 150, 'el': 20, 'grip': 'open'}, 'expr': 'shock'}
        STILT.draw(c, pose)
        c.restore()
        return
    # bounced off the stretchy awning: up into view, back down, sitting on it
    v = t - T_HIT
    mx = (AWN[0] + AWN[2]) / 2
    if v < 0.75:
        y = AWN[3] - 40 - math.sin(math.pi * v / 0.75) * 330
        rotd = v * 380
        c.save(); c.translate(mx - 40 * math.sin(v * 4), y); c.rotate(rotd)
        pose = {'view': 'F', 'root': (0, 0), 'lean': 0, 'leg_r': {'target': (-50, STILT.h * 0.4)}, 'leg_l': {'target': (50, STILT.h * 0.42)},
                'arm_r': {'sh': -140, 'el': 20, 'grip': 'open'}, 'arm_l': {'sh': 140, 'el': 20, 'grip': 'open'}, 'expr': 'shock'}
        STILT.draw(c, pose)
        c.restore()
    else:
        sy = AWN[3] - 22 + 20 * seg(t, 2.8, 3.0)
        pose = {'view': 'F', 'root': (mx, sy - STILT.h * 0.08), 'lean': 0,
                'leg_r': {'target': (mx - 40, sy + STILT.h * 0.2)}, 'leg_l': {'target': (mx + 40, sy + STILT.h * 0.2)},
                'arm_r': {'sh': -40, 'el': 20, 'grip': 'open'}, 'arm_l': {'sh': 40, 'el': 20, 'grip': 'open'}, 'expr': 'shock'}
        STILT.draw(c, pose)


def draw_hero(c, t):
    pose = stand(H_, 190, 3050, 'F')
    r = pose['root']
    hh = H_.h
    pose['expr'] = 'sly'
    pose['head_tilt'] = -10
    pose['face_yaw'] = 25
    pose['arm_l'] = {'target': (r[0] - hh * 0.01, r[1] - hh * 0.17), 'grip': 'cup', 'prop': cup_prop(), 'wr': -170}
    reach = seg(t, 0.15, 0.65) * (1 - seg(t, T_TAP + 0.3, T_TAP + 0.8))
    tap = math.sin(seg(t, T_TAP - 0.1, T_TAP + 0.1) * math.pi) * 30
    pole = (486 + tap * 0.3, 1430)
    hand = (lerp(r[0] - hh * 0.1, r[0] + hh * 0.12, reach), lerp(r[1] + hh * 0.05, r[1] - hh * 0.22, reach))
    tip = (lerp(hand[0], pole[0] - 20 + tap, reach), lerp(hand[1] + hh * 0.4, pole[1], reach))
    pose['arm_r'] = {'target': hand, 'grip': 'fist', 'prop': umb_prop(0, tip_to=tip)}
    H_.draw(c, pose)


def draw(c, t):
    c.save()
    c.translate(540, 1000); c.rotate(2 - 3 * ease(t / DUR)); c.scale(1.05, 1.05); c.translate(-540, -1000)
    background(c, t)
    poles(c, t)
    dip = awning(c, t)
    draw_stilt_man(c, t)
    draw_hero(c, t)
    c.restore()
