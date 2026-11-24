"""Shared scene helpers: 3D-ish ground-plane camera, painterly city pieces."""
import math, random
from gfx import *
from person import Person, cel, walk_side, walk_depth, SKINS
from props import *

OX, OY, OS = 0.0, 557.0, 1.875     # original-frame (576x430) -> our 1080x1920 frame


def O(x, y):
    """position measured on the original 576x430 still -> our frame"""
    return (OX + x * OS, OY + y * OS)


class Cam3:
    """pinhole camera looking down +Z. World: X right, Y up (metres), Z forward."""
    def __init__(self, f=1200, cx=540, hy=670, X=0.0, Y=1.6, Z=0.0, roll=0.0):
        self.f, self.cx, self.hy, self.X, self.Y, self.Z = f, cx, hy, X, Y, Z

    def p(self, X, Y, Z):
        z = max(Z - self.Z, 0.05)
        s = self.f / z
        return (self.cx + (X - self.X) * s, self.hy - (Y - self.Y) * s, s)

    def pt(self, X, Y, Z):
        q = self.p(X, Y, Z)
        return (q[0], q[1])


def quad3(c, cam, pts, color, outline=None, ow=1.5, a=255, shader=None):
    pp = [cam.pt(*q) for q in pts]
    path = path_poly(pp)
    if shader is not None:
        c.drawPath(path, shader_paint(shader, a))
    else:
        c.drawPath(path, paint(color, a))
    if outline is not None:
        c.drawPath(path, stroke_paint(outline, ow, a))
    return path


def fogged(color, z, fog=(232, 228, 222), z0=4.0, z1=40.0):
    return mix(color, fog, clamp((z - z0) / (z1 - z0)) ** 0.8)


def sky(c, top, bottom, y0=0, y1=H):
    c.drawRect(skia.Rect(0, y0, W, y1), shader_paint(lin((0, y0), (0, y1), [top, bottom])))


def fog_band(c, y, h, color=(240, 238, 234), a=200):
    c.drawRect(skia.Rect(-100, y - h, W + 100, y + h),
               shader_paint(lin((0, y - h), (0, y + h), [colA(color, 0), colA(color, a), colA(color, 0)], [0, 0.5, 1])))


def soft_rect(c, x0, y0, x1, y1, color, a=255, sigma=4):
    p = blur_paint(color, sigma, a)
    c.drawRect(skia.Rect(x0, y0, x1, y1), p)


def brick_wall(c, x0, y0, x1, y1, base=(150, 78, 60), bh=14, seed=1, mortar=None, a=255, skew=0.0):
    """flat brick wall rectangle (screen space) with per-brick colour variation"""
    rnd = random.Random(seed)
    c.save()
    c.clipRect(skia.Rect(x0, y0, x1, y1), skia.ClipOp.kIntersect, True)
    c.drawRect(skia.Rect(x0, y0, x1, y1), paint(mortar or dark(base, 0.25), a))
    bw = bh * 2.3
    row = 0
    y = y0
    while y < y1:
        x = x0 - (bw / 2 if row % 2 else 0)
        while x < x1:
            col_ = mix(base, (rnd.choice([(190, 100, 70), (120, 60, 50), (170, 95, 75), (140, 72, 55)])), rnd.random() * 0.35)
            c.drawRect(skia.Rect(x + 1, y + 1, x + bw - 1, y + bh - 1), paint(col_, a))
            x += bw
        y += bh
        row += 1
    c.restore()


def window(c, x0, y0, x1, y1, frame=(60, 50, 50), glass=(120, 140, 160), lit=None, sash=True, ow=2.0, sill=True):
    fill(c, rect(x0 - 4, y0 - 4, x1 + 4, y1 + 4), frame, outline=None)
    if lit:
        c.drawRect(skia.Rect(x0, y0, x1, y1), shader_paint(lin((x0, y0), (x0, y1), [light(lit, 0.2), lit])))
    else:
        c.drawRect(skia.Rect(x0, y0, x1, y1), shader_paint(lin((x0, y0), (x1, y1), [light(glass, 0.35), glass, dark(glass, 0.2)])))
        # reflection streak
        c.drawPath(path_poly([(x0 + (x1 - x0) * 0.15, y0), (x0 + (x1 - x0) * 0.35, y0), (x0, y0 + (y1 - y0) * 0.5), (x0, y0 + (y1 - y0) * 0.3)]),
                   paint((255, 255, 255), 50))
    if sash:
        ym = (y0 + y1) / 2
        c.drawLine(x0, ym, x1, ym, stroke_paint(frame, ow * 1.5))
        xm = (x0 + x1) / 2
        c.drawLine(xm, y0, xm, y1, stroke_paint(frame, ow))
    if sill:
        fill(c, rect(x0 - 7, y1 + 2, x1 + 7, y1 + 8), light(frame, 0.3), outline=None)


def fire_escape(c, x0, y0, w, levels, dy, col=(35, 30, 32), lw=2.5, rail=26):
    """frontal iron fire escape: landings with railings + diagonal ladders"""
    for i in range(levels):
        y = y0 + i * dy
        c.drawRect(skia.Rect(x0, y, x0 + w, y + 5), paint(col))
        c.drawLine(x0, y - rail, x0 + w, y - rail, stroke_paint(col, lw))
        for k in range(0, int(w) + 1, 9):
            c.drawLine(x0 + k, y - rail, x0 + k, y, stroke_paint(col, lw * 0.6))
        if i < levels - 1:
            # ladder going down to next landing
            a, b = (x0 + w * 0.15, y + 5), (x0 + w * 0.7, y + dy)
            c.drawLine(*a, *b, stroke_paint(col, lw))
            c.drawLine(a[0] + 10, a[1], b[0] + 10, b[1], stroke_paint(col, lw))
            n = 8
            for k in range(1, n):
                u = k / n
                c.drawLine(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[0] + (b[0] - a[0]) * u + 10, a[1] + (b[1] - a[1]) * u,
                           stroke_paint(col, lw * 0.6))


def tree(c, x, y, s, col=(150, 160, 90), trunk=(95, 80, 65), seed=3, a=255):
    rnd = random.Random(seed)
    c.drawPath(path_poly([(x - s * 0.04, y), (x + s * 0.04, y), (x + s * 0.02, y - s * 0.5), (x - s * 0.02, y - s * 0.5)]), paint(trunk, a))
    for k in range(5):
        bx = x + (rnd.random() - 0.5) * s * 0.3
        line(c, [(x, y - s * 0.4), (bx, y - s * (0.6 + rnd.random() * 0.3))], trunk, w=s * 0.015, a=a)
    for k in range(14):
        bx = x + (rnd.random() - 0.5) * s * 0.7
        by = y - s * (0.55 + rnd.random() * 0.45)
        r = s * (0.1 + rnd.random() * 0.1)
        cc = mix(col, (255, 250, 220) if by < y - s * 0.8 else (90, 100, 60), rnd.random() * 0.4)
        c.drawCircle(bx, by, r, paint(cc, int(a * 0.85)))


def depth_pose(p, w, h_m, view, extra=None, bob=True):
    """pose for a walk_depth() result: person height in metres h_m"""
    sc = w['scale']
    p.h = h_m * sc
    fr, fl = w['foot_r'], w['foot_l']
    ank = p.L('ank')
    gy = (fr[1] + fl[1]) / 2
    # pelvis above the midpoint of the feet
    mx = (fr[0] + fl[0]) / 2
    root_y = min(fr[1], fl[1]) - (p.L('th') + p.L('sh') + ank) * 0.96 + w['bob'] * p.h * (1 if bob else 0)
    lift_px = lambda f: f[3] * p.h * 0.05
    pose = {'view': view, 'root': (mx, root_y),
            'leg_r': {'target': (fr[0], fr[1] - ank - lift_px(fr)), 'lift': fr[3]},
            'leg_l': {'target': (fl[0], fl[1] - ank - lift_px(fl)), 'lift': fl[3]},
            'coat_swing': w['coat_swing']}
    sw = w['swing']
    sgn = 1 if view == 'F' else -1
    pose['arm_r'] = {'sh': -6 * sgn - 3 * sw, 'el': 10 + 8 * max(0, sw)}
    pose['arm_l'] = {'sh': 6 * sgn + 3 * sw, 'el': 10 + 8 * max(0, -sw)}
    if extra:
        pose.update(extra)
    return pose


# ------------------------------------------------------------ cast
def hero(h=700):
    return Person(h=h, hair_style='spiky', coat=(24, 24, 30), coat_len=0.25, coat_gap=0.04, shirt_tails=True,
                  cuff_flare=1.3, face='long', head_r=0.118, build=0.85, tie=(20, 20, 24), pants=(28, 28, 34),
                  shoes=(84, 52, 36), socks=(235, 235, 230), skin=(244, 212, 190))


def stand(p, x, ground, view='F', lean=0.0, spread=0.045, **extra):
    """standing pose with weight on one leg (feet planted on the ground line)"""
    ry = p.stand_root_y(ground) + p.h * 0.004
    ank = p.L('ank')
    if view in ('F', 'B'):
        pose = {'view': view, 'root': (x, ry), 'lean': lean,
                'leg_r': {'target': (x - p.h * spread * (1 if view == 'F' else -1), ground - ank)},
                'leg_l': {'target': (x + p.h * spread * (1 if view == 'F' else -1), ground - ank)}}
        pose['arm_r'] = {'sh': -6 if view == 'F' else 6, 'el': 12}
        pose['arm_l'] = {'sh': 6 if view == 'F' else -6, 'el': 12}
    else:
        m = -1 if view in ('L', 'L3') else 1
        pose = {'view': view, 'root': (x, ry), 'lean': lean,
                'leg_r': {'target': (x + m * p.h * 0.05, ground - ank), 'foot': 0},
                'leg_l': {'target': (x - m * p.h * 0.03, ground - ank), 'foot': 0}}
        pose['arm_r'] = {'sh': -4, 'el': 14}
        pose['arm_l'] = {'sh': 4, 'el': 14}
    pose.update(extra)
    return pose


def merge(pose, **kw):
    for k, v in kw.items():
        if isinstance(v, dict) and isinstance(pose.get(k), dict):
            d = dict(pose[k]); d.update(v); pose[k] = d
        else:
            pose[k] = v
    return pose


def dog(c, x, y, s, color=(150, 90, 50), facing=1, phase=0.0, kind='lab', run=0.0, ow=2.0, spot=None, collar=(200, 40, 40), tilt=0.0):
    """side-view cartoon dog standing on ground line y. s = body length (px).
    phase drives the trot when run>0. returns collar point (leash attach)."""
    c.save()
    c.translate(x, y)
    c.rotate(tilt)
    c.scale(facing, 1)
    leg_h = s * (0.42 if kind != 'dachs' else 0.18)
    body_h = s * (0.36 if kind != 'bull' else 0.44)
    bx0, bx1 = -s * 0.45, s * 0.42
    by = -leg_h - body_h * 0.5
    dk = dark(color, 0.3)
    # legs (far pair darker)
    for i, (lx, ph) in enumerate([(bx0 + s * 0.12, 0.5), (bx1 - s * 0.1, 0.0), (bx0 + s * 0.18, 0.0), (bx1 - s * 0.04, 0.5)]):
        sw = math.sin(2 * math.pi * (phase + ph)) * 25 * run
        top = (lx, by + body_h * 0.2)
        foot = add(top, down(sw, -by - body_h * 0.2))
        lift = max(0, math.cos(2 * math.pi * (phase + ph))) * leg_h * 0.25 * run
        foot = (foot[0], min(foot[1], 0) - lift)
        cc = dark(color, 0.25) if i < 2 else color
        fill(c, capsule(top, foot, s * 0.065, s * 0.05), cc, outline=dark(color, 0.6), ow=ow)
    # tail
    wag = math.sin(phase * 2 * math.pi * 2) * 15
    tail = [(bx0 + s * 0.02, by - body_h * 0.2), add((bx0 - s * 0.1, by - body_h * 0.45), rot((0, -s * 0.05), wag)),
            add((bx0 - s * 0.18, by - body_h * 0.7), rot((0, -s * 0.12), wag))]
    line(c, tail, dark(color, 0.6), w=s * 0.07 + ow, smooth=True)
    line(c, tail, color, w=s * 0.07, smooth=True)
    body = path_smooth([(bx0, by - body_h * 0.4), (0, by - body_h * 0.55), (bx1, by - body_h * 0.5), (bx1 + s * 0.05, by + body_h * 0.1),
                        (bx1 - s * 0.05, by + body_h * 0.5), (0, by + body_h * 0.45), (bx0, by + body_h * 0.4), (bx0 - s * 0.04, by)], tension=0.45)
    cel(c, body, color, ow=ow, off=s * 0.04)
    if spot:
        c.save(); c.clipPath(body, skia.ClipOp.kIntersect, True)
        c.drawCircle(-s * 0.1, by - body_h * 0.2, s * 0.15, paint(spot)); c.restore()
    # head
    hx, hy = bx1 + s * 0.06, by - body_h * 0.75
    hr = s * (0.2 if kind != 'bull' else 0.24)
    head = path_smooth([(hx - hr, hy), (hx - hr * 0.6, hy - hr * 0.9), (hx + hr * 0.5, hy - hr * 0.8), (hx + hr * 0.8, hy - hr * 0.1),
                        (hx + hr * 1.6, hy + hr * 0.05), (hx + hr * 1.65, hy + hr * 0.55), (hx + hr * 0.4, hy + hr * 0.75), (hx - hr * 0.8, hy + hr * 0.6)], tension=0.4)
    cel(c, head, color, ow=ow, off=s * 0.03)
    fill(c, oval(hx + hr * 1.55, hy + hr * 0.15, hr * 0.17, hr * 0.13), (25, 20, 20), outline=None)
    fill(c, oval(hx + hr * 0.45, hy - hr * 0.2, hr * 0.12, hr * 0.15), (25, 20, 20), outline=None)
    # ear
    if kind in ('lab', 'dachs', 'bull'):
        ear = path_smooth([(hx - hr * 0.3, hy - hr * 0.7), (hx + hr * 0.15, hy - hr * 0.6), (hx - hr * 0.05, hy + hr * 0.5), (hx - hr * 0.45, hy + hr * 0.3)])
        cel(c, ear, dark(color, 0.25), ow=ow)
    else:
        ear = path_poly([(hx - hr * 0.4, hy - hr * 0.6), (hx - hr * 0.2, hy - hr * 1.6), (hx + hr * 0.15, hy - hr * 0.65)])
        cel(c, ear, color, ow=ow)
    # collar
    cp = (hx - hr * 0.6, hy + hr * 0.5)
    line(c, [(hx - hr * 0.9, hy + hr * 0.1), (hx - hr * 0.35, hy + hr * 0.75)], collar, w=s * 0.05)
    c.restore()
    cx_, cy_ = rot((cp[0] * facing, cp[1]), tilt)
    return (x + cx_, y + cy_)


def splash(c, x, y, s, u, color=(200, 230, 245), seed=1, a=230):
    """water splash at progress u (0..1): column + flying droplets"""
    if u <= 0 or u >= 1:
        return
    rnd = random.Random(seed)
    hgt = s * math.sin(math.pi * min(1, u * 1.3)) * 1.0
    al = int(a * (1 - max(0, u - 0.7) / 0.3))
    col_ = path_smooth([(x - s * 0.15, y), (x - s * 0.08, y - hgt * 0.6), (x - s * 0.18, y - hgt), (x, y - hgt * 1.1),
                        (x + s * 0.2, y - hgt), (x + s * 0.08, y - hgt * 0.6), (x + s * 0.15, y)], tension=0.4)
    c.drawPath(col_, paint(color, int(al * 0.8)))
    c.drawPath(col_, stroke_paint(light(color, 0.4), 2, al))
    for i in range(26):
        ang = rnd.uniform(-70, 70)
        sp = rnd.uniform(0.6, 1.4) * s * 1.6
        tt = u * 1.2
        dx = math.sin(math.radians(ang)) * sp * tt
        dy = -math.cos(math.radians(ang)) * sp * tt + 2.2 * s * tt * tt
        r = s * rnd.uniform(0.02, 0.05)
        c.drawCircle(x + dx, y + dy - hgt * 0.3, r, paint(light(color, 0.2), al))
    fill(c, oval(x, y, s * 0.35 * (0.5 + u), s * 0.06 * (0.5 + u)), light(color, 0.3), outline=None, a=int(al * 0.7))


def drips(c, x, y, w, h, t, n=8, seed=3, a=220):
    """water drops falling off a wet character (loop over time)"""
    rnd = random.Random(seed)
    for i in range(n):
        ox = rnd.uniform(-w / 2, w / 2)
        per = rnd.uniform(0.5, 0.9)
        ph = ((t + rnd.random()) % per) / per
        yy = y + rnd.uniform(0, h * 0.5) + ph * h * 0.6
        fill(c, path_smooth([(x + ox, yy - 6), (x + ox + 3, yy + 1), (x + ox, yy + 4), (x + ox - 3, yy + 1)]), (180, 220, 245), outline=None, a=int(a * (1 - ph)))


def cam2d(c, t, dur, z0=1.0, z1=1.05, px0=0.0, px1=0.0, py0=0.0, py1=0.0, cx=W / 2, cy=H / 2, f=None):
    """slow camera creep for flat scenes: zoom about (cx,cy) + pan. Applies to canvas."""
    u = (f or ease)(clamp(t / dur))
    z = lerp(z0, z1, u)
    c.translate(cx + lerp(px0, px1, u), cy + lerp(py0, py1, u))
    c.scale(z, z)
    c.translate(-cx, -cy)


def far_city(c, y_base, color=(210, 200, 192), seed=2, a=255, hmin=80, hmax=300, wmin=50, wmax=160):
    rnd = random.Random(seed)
    x = -40
    while x < W + 40:
        w = rnd.uniform(wmin, wmax)
        h = rnd.uniform(hmin, hmax)
        c.drawRect(skia.Rect(x, y_base - h, x + w, y_base), paint(color, a))
        if rnd.random() < 0.3:
            c.drawRect(skia.Rect(x + w * 0.4, y_base - h - 18, x + w * 0.5, y_base - h), paint(color, a))
        x += w + rnd.uniform(-10, 20)


def lamp_post(c, x, y, h, color=(55, 55, 60), a=255):
    c.drawLine(x, y, x, y - h, stroke_paint(color, max(2, h * 0.025), a))
    fill(c, path_smooth([(x - h * 0.04, y - h), (x + h * 0.04, y - h), (x + h * 0.025, y - h * 1.1), (x - h * 0.025, y - h * 1.1)]), color, outline=None, a=a)
    c.drawRect(skia.Rect(x - h * 0.03, y - h * 0.02, x + h * 0.03, y), paint(color, a))


def map_pose(pose, cam, Z, p, h_m, X0=0.0, Y0=0.0):
    """map a pose built in a local side-view space (1 m = 100 px, ground y=0, y up = negative)
    onto the 3D camera at depth Z. Sets p.h to the projected height."""
    s = cam.p(0, 0, Z)[2]
    p.h = h_m * s
    def m(pt):
        q = cam.p(X0 + pt[0] / 100.0, Y0 - pt[1] / 100.0, Z)
        return (q[0], q[1])
    out = dict(pose)
    out['root'] = m(pose['root'])
    for k in ('leg_r', 'leg_l', 'arm_r', 'arm_l'):
        if k in pose and isinstance(pose[k], dict) and pose[k].get('target') is not None:
            d = dict(pose[k]); d['target'] = m(pose[k]['target']); out[k] = d
    return out


def local_person(p, h_m):
    """switch a person to the local 100px/m space (call before walk_side / stand)"""
    p.h = h_m * 100


def taxi(c, x, y, s, wheel_rot=0.0):
    """yellow sedan taxi, front 3/4 view facing left-toward camera. (x,y) = ground under front wheel.
    s = pixels per metre"""
    c.save(); c.translate(x, y); c.scale(s / 100, s / 100)
    yel = (240, 178, 40)
    # body: side going back to the right, front at left
    shadow = path_smooth([(-120, 0), (330, -10), (350, 8), (-100, 16)])
    c.drawPath(shadow, blur_paint((40, 35, 30), 6, 120))
    side = path_smooth([(-95, -40), (-60, -95), (60, -100), (330, -95), (345, -60), (340, -15), (-90, -10)], tension=0.3)
    cel(c, side, yel, ow=3, off=10, k=0.25)
    cabin = path_poly([(-20, -98), (40, -150), (180, -152), (250, -100)])
    cel(c, cabin, yel, ow=3, off=6)
    # windows
    fill(c, path_poly([(-8, -100), (44, -143), (110, -144), (110, -100)]), (90, 110, 120), outline=(40, 40, 40), ow=2)
    fill(c, path_poly([(118, -100), (118, -144), (176, -145), (236, -102)]), (100, 120, 130), outline=(40, 40, 40), ow=2)
    c.drawPath(path_poly([(10, -102), (50, -140), (64, -140), (24, -102)]), paint((255, 255, 255), 70))
    # hood + front
    hood = path_smooth([(-100, -45), (-60, -98), (-20, -100), (-30, -60), (-120, -40)])
    cel(c, hood, light(yel, 0.1), ow=3)
    front = path_poly([(-125, -42), (-30, -58), (-28, -18), (-120, -10)])
    cel(c, front, yel, ow=3)
    fill(c, rect(-118, -40, -40, -28, 3), (60, 60, 60), ow=2)     # grille
    fill(c, oval(-104, -46, 10, 6), (255, 250, 220), ow=2)
    fill(c, oval(-45, -50, 10, 6), (255, 250, 220), ow=2)
    fill(c, rect(-130, -16, -24, -6, 3), (190, 190, 195), ow=2)   # bumper
    # roof sign
    fill(c, rect(80, -170, 150, -152, 3), (250, 245, 220), ow=2)
    # checker strip
    for k in range(12):
        fill(c, rect(20 + k * 25, -62, 32 + k * 25, -52), (30, 30, 30), outline=None)
    # door lines
    for xx in (115, 240):
        c.drawLine(xx, -95, xx, -16, stroke_paint(dark(yel, 0.5), 2))
    # wheels
    for wx in (-30, 260):
        fill(c, oval(wx, -10, 30, 30), (30, 30, 34), ow=2)
        fill(c, oval(wx, -10, 15, 15), (160, 160, 165), ow=1.5)
        a = math.radians(wheel_rot)
        c.drawLine(wx + 12 * math.cos(a), -10 + 12 * math.sin(a), wx - 12 * math.cos(a), -10 - 12 * math.sin(a), stroke_paint((90, 90, 95), 3))
    c.restore()


def cup_arm(p, pose, sip=0.0):
    """how a normal person carries a coffee: elbow at the side, forearm forward, cup upright
    at waist height; sip = 0..1 lifts it to the mouth and tips it a little."""
    v = pose['view']
    hh = p.h
    tilt = lerp(0, -28, sip)
    if v in ('R', 'R3', 'L', 'L3'):
        return {'sh': lerp(-6, 22, sip), 'el': lerp(82, 132, sip), 'grip': 'cup', 'cup': tilt}
    r = pose['root']
    if v == 'F':
        # held in front of the body on the screen-right side (his left hand)
        return {'target': (r[0] + hh * lerp(0.085, 0.045, sip), r[1] - hh * lerp(0.07, 0.24, sip)), 'grip': 'cup', 'cup': tilt}
    # back view: the cup hand is in front of him, hidden by the body
    return {'target': (r[0] - hh * 0.03, r[1] - hh * 0.08), 'grip': 'cup'}


def low_walk(p, x, gy, t, speed=1.8):
    """walking seen from below (legs out of frame): body bob, side sway, shoulders rocking"""
    ph = (t * speed / 2) % 1.0
    pose = stand(p, x + math.sin(2 * math.pi * ph) * p.h * 0.008, gy, 'F')
    r = pose['root']
    pose['root'] = (r[0], r[1] + p.h * 0.012 * math.cos(4 * math.pi * ph))
    pose['lean'] = 1.8 * math.sin(2 * math.pi * ph)
    return pose
