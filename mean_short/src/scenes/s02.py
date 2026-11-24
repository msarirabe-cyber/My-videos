"""Scene 2 (4.1-8.1 s) FOUNTAIN. The hero passes in the foreground and flicks the little
girl's toy off the rim INTO the fountain; the splash soaks her."""
import math, random
from common import *

DUR = 4.0
CAM = Cam3(f=1300, cx=540, hy=880, X=0.0, Y=0.8, Z=0.0)
EC = (120, 1180)       # basin ellipse centre
ERX, ERY = 800, 150
RIM = 62
TOY0 = (839, 1128)
SPL = (470, 1095)
T_FLICK = 1.45
T_SPLASH = 1.95
H_ = hero()
GIRL = Person(h=270, child=True, head_r=0.21, hair=(28, 22, 24), hair_style='pigtails', top=(70, 130, 190), pants=(60, 90, 140),
              shoes=(200, 60, 70), skin=SKINS['fair'], build=0.95, face='wide')


def toy_at(t):
    if t < T_FLICK:
        return TOY0, 0.0
    u = clamp((t - T_FLICK) / (T_SPLASH - T_FLICK))
    x = lerp(TOY0[0], SPL[0], u)
    y = lerp(TOY0[1], SPL[1], u) - math.sin(math.pi * u) * 170
    return (x, y), u * 540


def draw_toy(c, pos, ang, s=1.0):
    """small yellow rubber duck"""
    c.save(); c.translate(*pos); c.rotate(ang); c.scale(s, s)
    body = path_smooth([(-20, -2), (-6, -12), (14, -10), (20, 2), (10, 12), (-14, 11)])
    cel(c, body, (250, 205, 40), ow=2, off=3)
    cel(c, oval(10, -20, 10, 10), (250, 205, 40), ow=2, off=2)
    fill(c, path_poly([(18, -20), (28, -17), (18, -14)]), (240, 120, 30), ow=1.5)
    fill(c, oval(12, -22, 2, 2.4), (20, 20, 20), outline=None)
    c.restore()


def background(c, t):
    sky(c, (214, 210, 214), (236, 230, 222), 0, 1150)
    far_city(c, 900, (214, 206, 204), seed=5, hmin=120, hmax=360)
    far_city(c, 930, (204, 196, 192), seed=8, hmin=60, hmax=200)
    fog_band(c, 900, 120, (236, 232, 228), 220)
    # trees behind the plaza
    for x, s, sd in ((150, 360, 1), (60, 300, 2), (880, 300, 4), (1000, 340, 5), (760, 220, 6)):
        tree(c, x, 1060, s, col=(176, 176, 104), trunk=(110, 96, 80), seed=sd)
    # the arch
    ax0, ax1, top, base = 430, 650, 760, 1060
    stone = (222, 212, 198)
    fill(c, rect(ax0, top, ax1, base), stone, outline=None)
    c.drawRect(skia.Rect(ax1 - 50, top, ax1, base), paint(dark(stone, 0.08)))
    fill(c, rect(ax0 - 14, top - 26, ax1 + 14, top + 8), light(stone, 0.2), outline=None)
    fill(c, rect(ax0 - 6, top + 34, ax1 + 6, top + 48), dark(stone, 0.05), outline=None)
    op = path_smooth([(495, base), (495, 900), (505, 862), (540, 845), (575, 862), (585, 900), (585, base)], tension=0.4)
    c.drawPath(op, paint((244, 242, 238)))
    c.drawPath(op, stroke_paint(dark(stone, 0.2), 2))
    for xx in (452, 610):
        c.drawLine(xx, top + 60, xx, base, stroke_paint(dark(stone, 0.12), 3))
    # plaza ground
    c.drawRect(skia.Rect(0, 1050, W, H), shader_paint(lin((0, 1050), (0, 1500), [(214, 206, 196), (190, 180, 170)])))
    for k in range(9):
        y = 1060 + k * k * 9
        c.drawLine(0, y, W, y, stroke_paint((178, 170, 160), 1.2, 140))
    lamp_post(c, 965, 1065, 150, (60, 60, 66))
    lamp_post(c, 1045, 1072, 120, (70, 70, 74))
    # fountain jet at the left
    jet = path_smooth([(0, 1120), (40, 1120), (78, 900), (60, 500), (20, 430), (0, 420)], tension=0.3)
    c.drawPath(jet, shader_paint(lin((0, 420), (90, 420), [colA((250, 252, 255), 230), colA((220, 234, 240), 120)])))
    for i in range(8):
        y = 470 + i * 80 + (t * 300 + i * 37) % 80
        c.drawLine(50 + i % 3 * 6, y, 58 + i % 3 * 6, y + 40, stroke_paint((255, 255, 255), 3, 150))


def basin(c, t):
    ex, ey = EC
    outer = oval(ex, ey, ERX, ERY)
    inner = oval(ex, ey + 6, ERX - RIM, ERY - RIM * 0.42)
    # front face of the stone rim
    face = skia.Path()
    face.addRect(skia.Rect(ex - ERX - 10, ey, ex + ERX + 10, H + 50))
    lower = oval(ex, ey + 760, ERX, ERY)
    face = skia.Op(skia.Op(face, outer, skia.PathOp.kUnion_PathOp), lower, skia.PathOp.kUnion_PathOp)
    clipr = skia.Path(); clipr.addRect(skia.Rect(-100, ey, W + 100, H + 100))
    face = skia.Op(face, clipr, skia.PathOp.kIntersect_PathOp)
    stone = (150, 132, 112)
    c.drawPath(outer, shader_paint(lin((0, ey - ERY), (W, ey), [light(stone, 0.18), stone])))
    c.drawPath(face, shader_paint(lin((0, ey), (0, H), [stone, dark(stone, 0.45)])))
    c.save(); c.clipPath(face, skia.ClipOp.kIntersect, True)
    # stone block joints + a lip shadow under the rim top
    c.drawPath(oval(ex, ey + 22, ERX, ERY), stroke_paint(dark(stone, 0.5), 18, 120))
    for k in range(1, 4):
        c.drawPath(oval(ex, ey + 150 + k * 170, ERX, ERY), stroke_paint(dark(stone, 0.3), 3, 150))
    for k in range(8):
        a = math.radians(5 + k * 11)
        xx = ex + ERX * math.cos(a)
        c.drawLine(xx, ey + ERY * math.sin(a) + 40, xx, H, stroke_paint(dark(stone, 0.28), 2, 110))
    c.restore()
    c.drawPath(outer, stroke_paint(dark(stone, 0.4), 2.5))
    # carved bumps on the front
    for k in range(5):
        a = math.radians(30 + k * 7)
        bx = ex + (ERX - 25) * math.cos(a) * 0.98
        by = ey + ERY * math.sin(a) + 70
        fill(c, oval(bx, by, 9, 6), dark(stone, 0.2), outline=None)
    # water
    c.drawPath(inner, shader_paint(lin((0, ey - ERY), (0, ey + ERY), [(70, 120, 120), (40, 84, 92)])))
    c.save(); c.clipPath(inner, skia.ClipOp.kIntersect, True)
    for k in range(6):
        y = ey - ERY + 30 + k * 34 + math.sin(t * 2 + k) * 4
        c.drawLine(ex - 600, y, ex + 600, y + 6, stroke_paint((140, 180, 180), 2, 90))
    # inner rim wall shading on the far side
    c.drawPath(oval(ex, ey - 20, ERX - RIM, ERY - RIM * 0.42), stroke_paint((90, 80, 70), 16, 120))
    c.restore()
    c.drawPath(inner, stroke_paint(dark(stone, 0.45), 2))


def ripple(c, t):
    if t < T_SPLASH:
        return
    u = t - T_SPLASH
    for k in range(3):
        r = (u - k * 0.25) * 160
        if r > 0:
            c.drawOval(skia.Rect(SPL[0] - r, SPL[1] - r * 0.22, SPL[0] + r, SPL[1] + r * 0.22),
                       stroke_paint((190, 220, 225), 3, int(clamp(200 - r)) ))


def draw_girl(c, t):
    wet = seg(t, T_SPLASH + 0.25, T_SPLASH + 0.6)
    GIRL.wet = wet
    GIRL.hair = mix((28, 22, 24), (12, 10, 14), wet)
    GIRL.top = mix((70, 130, 190), (40, 85, 140), wet)
    pose = stand(GIRL, 330, 1205, 'F', spread=0.04)
    if wet <= 0:
        # watching her duck happily, hands together on the rim edge
        pose = merge(pose, expr='grin', head_tilt=-4, arm_r={'target': (300, 1000), 'grip': 'relax'}, arm_l={'target': (360, 1002), 'grip': 'relax'})
    else:
        jump = seg(t, T_SPLASH + 0.25, T_SPLASH + 0.4) * (1 - seg(t, T_SPLASH + 0.4, T_SPLASH + 0.7))
        r = pose['root']
        pose['root'] = (r[0], r[1] - jump * 14)
        pose = merge(pose, expr='shock', arm_r={'sh': -28, 'el': 20, 'grip': 'open'}, arm_l={'sh': 28, 'el': 20, 'grip': 'open'})
    GIRL.draw(c, pose)
    if wet > 0:
        # soaked: wet sheen over her + drips
        drips(c, 330, 900, 90, 150, t, n=10, a=int(230 * wet))


def draw_hero(c, t):
    proj = lambda X, Z: CAM.p(X, 0, Z)
    w = walk_depth(H_, t, proj, 1.2, 5.9, speed=2.0, step=0.33, dirz=-1, dx=-0.05)
    pose = depth_pose(H_, w, 1.86, 'F')
    sw = w['swing']
    # cup in the left hand (screen right), sipping now and then
    sip = seg(t, 0.2, 0.6) * (1 - seg(t, 1.0, 1.3))
    r = pose['root']
    hh = H_.h
    pose['arm_l'] = {'target': (r[0] + hh * lerp(0.06, 0.03, sip), r[1] - hh * lerp(0.15, 0.33, sip)), 'grip': 'cup',
                     'prop': cup_prop(lerp(0, -25, sip)), 'wr': -170}
    pose['expr'] = 'sly'
    act = seg(t, T_FLICK - 0.35, T_FLICK) * (1 - seg(t, T_FLICK + 0.1, T_FLICK + 0.5))
    if act > 0:
        hand = (r[0] - hh * lerp(0.1, 0.17, act), r[1] + hh * lerp(0.05, 0.0, act))
        tip_rest = (hand[0] - hh * 0.05, hand[1] + hh * 0.48)
        flick = seg(t, T_FLICK - 0.12, T_FLICK + 0.08)
        tgt = (TOY0[0] - 10 + flick * -40, TOY0[1] - 8 - flick * 30)
        tip = (lerp(tip_rest[0], tgt[0], act), lerp(tip_rest[1], tgt[1], act))
        pose['arm_r'] = {'target': hand, 'grip': 'fist', 'prop': umb_prop(0, tip_to=tip)}
        pose['face_yaw'] = -20
    else:
        pose['arm_r'] = dict(pose['arm_r'], grip='fist', prop=umb_prop(3 * sw))
    H_.draw(c, pose)


def draw(c, t):
    c.save()
    cam2d(c, t, DUR, 1.0, 1.045, 0, -25, cx=540, cy=1000)
    background(c, t)
    draw_girl(c, t)
    basin(c, t)
    ripple(c, t)
    pos, ang = toy_at(t)
    if t < T_SPLASH:
        draw_toy(c, pos, ang)
    else:
        # duck bobbing in the water, upside down
        draw_toy(c, (SPL[0] + 30 * min(1, t - T_SPLASH), SPL[1] - 6 + math.sin(t * 6) * 3), 170)
    splash(c, SPL[0] - 40, SPL[1], 330, (t - T_SPLASH) / 1.1, seed=2)
    splash(c, SPL[0] - 110, SPL[1] - 10, 220, (t - T_SPLASH - 0.08) / 1.0, seed=5)
    draw_hero(c, t)
    c.restore()
