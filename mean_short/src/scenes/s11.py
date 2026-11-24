"""Scene 11 (34.4-38.4 s) BASKETBALL. Fenced court, players in white. The ball flies over the
fence; the hero pops it with his umbrella tip; it goes flat and drops; the players freeze
and stare; he sips and walks on."""
import math, random
from common import *

DUR = 4.0
CG = 1185          # court ground (players' feet)
T_THROW = 0.35
T_POP = 1.2
H_ = hero(1350)
PLAYERS = []
for i, (sk, hair) in enumerate(((SKINS['light'], (60, 40, 30)), (SKINS['brown'], (20, 16, 16)), (SKINS['tan'], (30, 24, 20)),
                                (SKINS['fair'], (170, 110, 60)), (SKINS['dark'], (16, 14, 14)))):
    PLAYERS.append(Person(h=200, skin=sk, hair=hair, hair_style='short', top=(246, 246, 244), sleeve='none', pants=(24, 24, 28),
                          shorts=True, shoes=(240, 240, 240), socks=(250, 250, 250), build=1.0))
PX = [330, 450, 610, 700, 800]
POP = (690, 640)


def background(c, t):
    sky(c, (236, 226, 222), (226, 214, 208), 0, 700)
    # brick apartment blocks behind the court
    for x0, x1, top, base in ((-20, 300, 560, (176, 112, 92)), (280, 760, 470, (166, 96, 80)), (740, 1100, 520, (172, 106, 88))):
        c.drawRect(skia.Rect(x0, top, x1, CG), paint(base))
        c.drawRect(skia.Rect(x0 - 6, top - 14, x1 + 6, top + 6), paint(dark(base, 0.3)))
        for y in range(top + 40, CG - 120, 95):
            for x in range(x0 + 30, x1 - 40, 70):
                window(c, x, y, x + 34, y + 54, frame=dark(base, 0.4), glass=(170, 180, 196), sill=False, sash=False)
        # water tank on the roof
        tx = (x0 + x1) / 2
        fill(c, rect(tx - 24, top - 70, tx + 24, top - 14), (110, 80, 60), ow=2)
        fill(c, path_poly([(tx - 28, top - 70), (tx + 28, top - 70), (tx, top - 92)]), (90, 64, 50), ow=2)
    fire_escape(c, 470, 640, 120, 4, 120, col=(50, 40, 40), lw=3, rail=30)
    # court surface
    c.drawRect(skia.Rect(-20, CG - 60, W + 20, CG + 80), paint((178, 176, 176)))
    c.drawLine(-20, CG + 30, W + 20, CG + 30, stroke_paint((240, 240, 240), 4))
    # hoop on the right
    c.drawLine(980, CG - 20, 980, 760, stroke_paint((40, 40, 44), 10))
    c.drawLine(980, 770, 930, 770, stroke_paint((40, 40, 44), 8))
    fill(c, rect(880, 700, 940, 800), (240, 240, 240), outline=(40, 40, 44), ow=4)
    c.drawOval(skia.Rect(850, 790, 905, 802), stroke_paint((220, 80, 40), 4))
    # sidewalk in front
    c.drawRect(skia.Rect(-20, CG + 80, W + 20, H), shader_paint(lin((0, CG + 80), (0, H), [(196, 194, 192), (176, 174, 172)])))


def fence(c):
    top, bot = 700, CG + 90
    c.save()
    c.clipRect(skia.Rect(-20, top, W + 20, bot))
    p = stroke_paint((70, 74, 80), 2.2, 200)
    for k in range(-40, 80):
        x = k * 26
        c.drawLine(x, top, x + (bot - top), bot, p)
        c.drawLine(x + (bot - top), top, x, bot, p)
    c.restore()
    for x in (-10, 260, 540, 820, 1090):
        c.drawLine(x, top - 10, x, bot, stroke_paint((60, 62, 66), 9))
    c.drawLine(-20, top, W + 20, top, stroke_paint((60, 62, 66), 7))


def ball_pos(t):
    if t < T_THROW:
        return (450, CG - 150 + abs(math.sin(t * 9)) * 60), False
    if t < T_POP:
        u = (t - T_THROW) / (T_POP - T_THROW)
        x = lerp(450, 530, u)
        x = lerp(450, POP[0], u)
        y = lerp(CG - 160, POP[1], u) - math.sin(math.pi * u) * 380
        return (x, y), False
    v = t - T_POP
    return (POP[0] + v * 40, POP[1] + 0.5 * 2600 * v * v), True


def draw_ball(c, t):
    (x, y), flat = ball_pos(t)
    if not flat:
        r = 34
        cel(c, oval(x, y, r, r), (230, 110, 40), ow=2.5, off=8)
        c.save(); c.translate(x, y); c.rotate(t * 400)
        c.drawLine(-r, 0, r, 0, stroke_paint((60, 30, 20), 2))
        c.drawArc(skia.Rect(-r * 0.6, -r, r * 1.4, r), 120, 120, False, stroke_paint((60, 30, 20), 2))
        c.restore()
    else:
        v = t - T_POP
        c.save(); c.translate(x, y); c.rotate(v * 200)
        p = path_smooth([(-46, -6), (-10, -16), (40, -8), (50, 6), (6, 14), (-40, 10)])
        cel(c, p, (220, 100, 36), ow=2.5)
        c.restore()
        if v < 0.25:
            # pop burst lines
            for k in range(8):
                a = k * math.pi / 4
                r0, r1 = 40 + v * 200, 70 + v * 300
                bx, by = POP
                c.drawLine(bx + math.cos(a) * r0, by + math.sin(a) * r0, bx + math.cos(a) * r1, by + math.sin(a) * r1,
                           stroke_paint((250, 250, 250), 6, int(255 * (1 - v / 0.25))))


def draw_players(c, t):
    freeze = t > T_POP + 0.15
    for i, (P, x) in enumerate(zip(PLAYERS, PX)):
        ph = t * 2.2 + i * 0.7
        if not freeze:
            # moving around: little side-steps
            dx = math.sin(ph * 2) * 12
            pose = stand(P, x + dx, CG, 'F', spread=0.07)
            r = pose['root']
            pose['root'] = (r[0], r[1] + abs(math.sin(ph * 4)) * 4 + 8)
            pose['arm_r'] = {'sh': -25, 'el': 60}
            pose['arm_l'] = {'sh': 25, 'el': 60}
            pose['expr'] = 'smile'
            if i == 1 and t < T_THROW + 0.2:
                up = seg(t, 0.0, T_THROW)
                pose['arm_r'] = {'sh': lerp(-30, -170, up), 'el': 20, 'grip': 'open'}
                pose['arm_l'] = {'sh': lerp(30, 170, up), 'el': 20, 'grip': 'open'}
            pose['face_yaw'] = 0
        else:
            pose = stand(P, x + math.sin((T_POP + 0.15) * 2.2 * 2 + i * 1.4) * 12, CG, 'F', spread=0.07)
            pose['arm_r'] = {'sh': -15, 'el': 30, 'grip': 'open'}
            pose['arm_l'] = {'sh': 15, 'el': 30, 'grip': 'open'}
            pose['expr'] = 'shock'
            pose['face_yaw'] = -30
        P.draw(c, pose)


def draw_hero(c, t):
    w = walk_side(H_, t, 20, 2130, speed=1.5, step=0.085)
    pose = {'view': 'R3', 'root': w['root'], 'leg_r': w['leg_r'], 'leg_l': w['leg_l'], 'coat_swing': w['coat_swing']}
    r = pose['root']
    hh = H_.h
    sip = seg(t, 1.9, 2.25) * (1 - seg(t, 2.8, 3.2))
    pose['arm_l'] = {'target': (r[0] + hh * lerp(0.11, 0.13, sip), r[1] - hh * lerp(0.17, 0.31, sip)), 'grip': 'cup',
                     'prop': cup_prop(lerp(0, -35, sip)), 'wr': -150}
    pose['head_tilt'] = lerp(0, -10, sip)
    pose['expr'] = 'sly'
    act = seg(t, T_POP - 0.45, T_POP - 0.05) * (1 - seg(t, T_POP + 0.2, T_POP + 0.7))
    if act > 0:
        bx, by = POP
        hand = (r[0] + hh * lerp(0.0, 0.16, act), r[1] - hh * lerp(-0.02, 0.33, act))
        jab = math.sin(seg(t, T_POP - 0.08, T_POP + 0.06) * math.pi) * 25
        tip = (lerp(hand[0] + 20, bx - 10 + jab, act), lerp(hand[1] + hh * 0.45, by + 30 - jab, act))
        pose['arm_r'] = {'target': hand, 'grip': 'fist', 'prop': umb_prop(0, tip_to=tip)}
        pose['face_yaw'] = 70
    else:
        pose['arm_r'] = dict(w['arm_r'], grip='fist', prop=umb_prop(w['arm_r']['sh'] * 0.5))
    H_.draw(c, pose)


def draw(c, t):
    c.save()
    cam2d(c, t, DUR, 1.16, 1.21, 0, -30, cx=540, cy=960)
    background(c, t)
    draw_players(c, t)
    (bx, by), flat = ball_pos(t)
    behind = t < T_THROW + 0.35
    if behind:
        draw_ball(c, t)
    fence(c)
    if not behind:
        draw_ball(c, t)
    draw_hero(c, t)
    c.restore()
