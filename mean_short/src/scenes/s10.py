"""Scene 10 (31.5-34.4 s) PIZZA. Camera on the pavement by the fire hydrant and the green
subway railing. A hand reaches for the pizza slice; just before it grabs it the umbrella
tip flips the slice cheese-down onto the pavement; the hero's shoes walk on."""
import math, random
from common import *

DUR = 2.9
T_FLIP = 1.05
H_ = hero()
SL = dict(tip=(-0.2, 0.78), c1=(0.1, 0.64), c2=(0.15, 0.9))


def cam_at(t):
    return Cam3(f=1250, cx=540 + 20 * ease(t / DUR), hy=930, X=0.0, Y=0.36, Z=-0.08 * ease(t / DUR))


def background(c, cam, t):
    sky(c, (240, 236, 230), (232, 226, 218), 0, H)
    c.drawRect(skia.Rect(0, cam.hy, W, H), paint((190, 184, 180)))
    # tan stucco wall behind with stains
    quad3(c, cam, [(-8, 0, 7), (0.6, 0, 7), (0.6, 8, 7), (-8, 8, 7)], (226, 206, 190))
    quad3(c, cam, [(0.6, 0, 7), (6, 0, 7), (6, 8, 7), (0.6, 8, 7)], (196, 150, 120))
    rnd = random.Random(3)
    for k in range(10):
        p = cam.pt(0.6 + rnd.random() * 5, rnd.random() * 3, 7)
        c.drawCircle(p[0], p[1], 20 + rnd.random() * 50, paint((176, 126, 100), 60))
    # pavement
    quad3(c, cam, [(-10, 0, 0.12), (10, 0, 0.12), (10, 0, 7), (-10, 0, 7)], None,
          shader=lin(cam.pt(0, 0, 0.3), cam.pt(0, 0, 7), [(196, 190, 186), (222, 216, 210)]))
    for k in range(12):
        Z = 0.6 + k * 0.6
        a, b = cam.pt(-10, 0, Z), cam.pt(10, 0, Z)
        c.drawLine(*a, *b, stroke_paint((170, 164, 160), 2, 140))
    # fire hydrant (left)
    hydrant(c, cam, -1.2, 4.2)
    # subway entrance railing (right): posts, rails, balusters
    rail(c, cam)


def hydrant(c, cam, X, Z):
    s = cam.p(X, 0, Z)[2]
    b = cam.pt(X, 0, Z)
    red = (200, 40, 36)
    body = path_smooth([(b[0] - s * 0.12, b[1]), (b[0] + s * 0.12, b[1]), (b[0] + s * 0.1, b[1] - s * 0.55), (b[0] + s * 0.12, b[1] - s * 0.62),
                        (b[0], b[1] - s * 0.75), (b[0] - s * 0.12, b[1] - s * 0.62), (b[0] - s * 0.1, b[1] - s * 0.55)], tension=0.2)
    cel(c, body, red, ow=2.5, off=s * 0.03)
    fill(c, rect(b[0] - s * 0.17, b[1] - s * 0.45, b[0] + s * 0.17, b[1] - s * 0.37, s * 0.03), dark(red, 0.1), ow=2)
    fill(c, rect(b[0] - s * 0.15, b[1] - s * 0.06, b[0] + s * 0.15, b[1], s * 0.02), dark(red, 0.2), ow=2)


def rail(c, cam):
    g = (40, 100, 80)
    # dark stair opening
    quad3(c, cam, [(0.7, 0.0, 2.6), (3.5, 0.0, 2.6), (3.5, 0.0, 6.5), (0.7, 0.0, 6.5)], (60, 56, 56))
    for X in (0.7,):
        top = [cam.pt(X, 0.95, 2.6), cam.pt(X, 0.95, 6.5)]
        bot = [cam.pt(X, 0.0, 2.6), cam.pt(X, 0.0, 6.5)]
        line(c, top, dark(g, 0.3), w=16)
        line(c, top, g, w=11)
        for k in range(26):
            Z = 2.6 + k * 0.15
            a, b = cam.pt(X, 0.0, Z), cam.pt(X, 0.95, Z)
            c.drawLine(*a, *b, stroke_paint(g, max(2, 40 / Z)))
        # big newel post near the camera with a globe on top
        for Z in (2.6, 6.5):
            s = cam.p(X, 0, Z)[2]
            p0, p1 = cam.pt(X, 0, Z), cam.pt(X, 1.15, Z)
            cel(c, rect(p0[0] - s * 0.07, p1[1], p0[0] + s * 0.07, p0[1]), g, ow=2.5)
            cel(c, oval(p1[0], p1[1] - s * 0.08, s * 0.09, s * 0.09), (230, 240, 220), ow=2)
    # railing that turns along the back
    top = [cam.pt(0.7, 0.95, 6.5), cam.pt(3.5, 0.95, 6.5)]
    line(c, top, g, w=8)
    for k in range(18):
        X = 0.7 + k * 0.16
        a, b = cam.pt(X, 0.0, 6.5), cam.pt(X, 0.95, 6.5)
        c.drawLine(*a, *b, stroke_paint(g, 4))


def slice_pts(theta):
    """3D points of the slice rotated about its long axis by theta (deg)"""
    tip, c1, c2 = SL['tip'], SL['c1'], SL['c2']
    mid = ((c1[0] + c2[0]) / 2, (c1[1] + c2[1]) / 2)
    ax = (mid[0] - tip[0], mid[1] - tip[1])
    L = math.hypot(*ax)
    ax = (ax[0] / L, ax[1] / L)
    nrm = (-ax[1], ax[0])
    def P(x, z):
        rx, rz = x - tip[0], z - tip[1]
        along = rx * ax[0] + rz * ax[1]
        lat = rx * nrm[0] + rz * nrm[1]
        th = math.radians(theta)
        lift = 0.07 * math.sin(math.radians(min(theta, 180)))     # it hops while flipping
        return (tip[0] + ax[0] * along + nrm[0] * lat * math.cos(th), 0.012 + lat * math.sin(th) * -1 + lift,
                tip[1] + ax[1] * along + nrm[1] * lat * math.cos(th))
    return P


def draw_slice(c, cam, t):
    theta = 180 * seg(t, T_FLIP, T_FLIP + 0.35)
    P = slice_pts(theta)
    tip, c1, c2 = SL['tip'], SL['c1'], SL['c2']
    outline = [P(*tip), P(*c1), P(lerp(c1[0], c2[0], 0.5) + 0.02, lerp(c1[1], c2[1], 0.5)), P(*c2)]
    pts = [cam.pt(*q) for q in outline]
    shadow = [cam.pt(q[0], 0.0, q[2]) for q in outline]
    c.drawPath(path_smooth(shadow, tension=0.2), blur_paint((40, 30, 30), 6, 90))
    face_up = theta < 90
    body = path_smooth(pts, tension=0.15)
    if face_up:
        cel(c, body, (244, 190, 80), ow=2.5, off=8)
        # tomato & melted cheese edge, pepperoni
        for (x, z) in ((-0.07, 0.76), (0.03, 0.71), (0.06, 0.82), (-0.13, 0.78)):
            q = P(x, z)
            sc = cam.p(*q)[2]
            ell = [cam.pt(*P(x + 0.028 * math.cos(a), z + 0.028 * math.sin(a))) for a in [k * math.pi / 8 for k in range(16)]]
            fill(c, path_poly(ell), (196, 50, 40), outline=(140, 30, 26), ow=1.5)
        # crust
        cr = [cam.pt(*P(c1[0] - 0.02, c1[1])), cam.pt(*P(c1[0] + 0.02, c1[1] - 0.01)), cam.pt(*P(c2[0] + 0.03, c2[1])), cam.pt(*P(c2[0] - 0.01, c2[1] + 0.01))]
        cel(c, path_smooth(cr, tension=0.3), (206, 140, 70), ow=2.5)
    else:
        cel(c, body, (210, 160, 96), ow=2.5, off=8)
        for k in range(10):
            q = cam.pt(*P(lerp(tip[0], c1[0], k / 10) + 0.02, lerp(tip[1], c2[1], (k % 3) / 3)))
            c.drawCircle(q[0], q[1], 3, paint((160, 110, 60)))
        if theta >= 180:
            # a little cheese squished out at the edges
            for k in range(5):
                q = cam.pt(*P(lerp(tip[0], c2[0], k / 5), lerp(tip[1], c2[1], k / 5) + 0.012))
                fill(c, oval(q[0], q[1] + 4, 10, 4), (250, 210, 100), outline=None)


def draw_reacher(c, cam, t):
    """somebody's hand reaching in from the right for the slice (stops when it flips)"""
    reach = seg(t, 0.2, T_FLIP + 0.2)
    back = seg(t, 1.9, 2.6)
    tgt = cam.pt(SL['c2'][0] + 0.08, 0.06, SL['c2'][1] - 0.02)
    hand = (lerp(W + 140, tgt[0] + 40, reach * (1 - back)), lerp(tgt[1] - 60, tgt[1], reach) )
    shoulder = (W + 420, hand[1] - 260)
    elbow = ((hand[0] + shoulder[0]) / 2 + 30, (hand[1] + shoulder[1]) / 2 + 70)
    cel(c, capsule(shoulder, elbow, 58, 50), (70, 90, 140), ow=3)
    cel(c, capsule(elbow, hand, 50, 42), (70, 90, 140), ow=3)
    skin = SKINS['tan']
    ang = ang_of((hand[0] - elbow[0], hand[1] - elbow[1]))
    c.save(); c.translate(*hand); c.rotate(-ang)
    open_ = 1 - seg(t, T_FLIP + 0.3, T_FLIP + 0.6) * 0.6
    p = path_smooth([(-30, -6), (30, -6), (42, 50), (25, 92 * open_ + 30), (-22, 95 * open_ + 28), (-40, 45)])
    cel(c, p, skin, ow=2.5)
    for xx in (-14, 4, 20):
        line(c, [(xx, 60), (xx * 1.1, 60 + 34 * open_)], dark(skin, 0.4), w=2)
    fill(c, capsule((-36, 18), (-62, 60), 12, 10), skin, ow=2.5)
    c.restore()


def draw_hero(c, cam, t):
    proj = lambda X, Z: cam.p(X, 0, Z)
    w = walk_depth(H_, t, proj, -0.62, 3.7, speed=1.9, step=0.3, dirz=-1, dx=0.04)
    pose = depth_pose(H_, w, 1.86, 'F')
    r = pose['root']
    hh = H_.h
    pose['arm_l'] = {'target': (r[0] + hh * 0.07, r[1] - hh * 0.14), 'grip': 'cup', 'prop': cup_prop(), 'wr': -170}
    pose['expr'] = 'sly'
    pose['head_tilt'] = 8
    act = seg(t, T_FLIP - 0.4, T_FLIP - 0.02) * (1 - seg(t, T_FLIP + 0.35, T_FLIP + 0.7))
    if act > 0:
        flick = seg(t, T_FLIP - 0.05, T_FLIP + 0.25)
        P = slice_pts(0)
        edge = cam.pt(*P(SL['tip'][0] + 0.12, SL['tip'][1] - 0.06))
        hand = (r[0] - hh * lerp(0.08, 0.02, act), r[1] + hh * lerp(0.05, 0.08, act))
        tip = (lerp(hand[0], edge[0], act), lerp(hand[1] + hh * 0.45, edge[1] - flick * 40, act))
        pose['arm_r'] = {'target': hand, 'grip': 'fist', 'prop': umb_prop(0, tip_to=tip)}
    else:
        pose['arm_r'] = dict(pose['arm_r'], grip='fist', prop=umb_prop(3 * w['swing']))
    H_.draw(c, pose)
    return w['Z']


def draw(c, t):
    cam = cam_at(t)
    background(c, cam, t)
    # the hero is behind the slice until he passes it
    zh = 3.7 - 0.3 * 1.86 * 1.9 * t
    if zh > 0.85:
        draw_hero(c, cam, t)
        draw_slice(c, cam, t)
    else:
        draw_slice(c, cam, t)
        draw_hero(c, cam, t)
    draw_reacher(c, cam, t)
