"""Scene 7 (22.0-26.0 s) NIGHT WINDOW. The couple looks in the warm shop window; a big man
in a dark coat comes running along the sidewalk; the hero, standing calmly at the left,
steers him with the umbrella straight into the couple - all three end up in a cartoon pile."""
import math, random
from common import *

DUR = 4.0
G = 1330            # sidewalk line (feet)
T_STEER = 1.25
T_CRASH = 2.05
H_ = hero(560)
TRENCH = Person(h=600, skin=SKINS['light'], hair=(40, 30, 26), hair_style='short', coat=(150, 120, 80), coat_len=0.24,
                coat_open=False, coat_gap=0.0, cuff_flare=1.2, pants=(80, 66, 50), hat=('fedora', (100, 80, 56)), build=1.05, tie=(40, 30, 30))
WOMAN = Person(h=560, skin=SKINS['fair'], hair=(40, 26, 26), hair_style='long', coat=(56, 104, 110), coat_len=0.26, coat_open=False,
               coat_gap=0.0, cuff_flare=1.2, pants=(40, 40, 44), shoes=(40, 20, 20), build=0.88, lips=(170, 60, 70))
BIG = Person(h=650, skin=SKINS['light'], hair=(200, 200, 196), hair_style='short', coat=(56, 52, 52), coat_len=0.25, coat_open=False,
             coat_gap=0.0, cuff_flare=1.2, pants=(44, 44, 48), build=1.45, belly=0.6, face='wide')
CLERK = Person(h=300, skin=SKINS['light'], hair=(50, 36, 30), hair_style='short', top=(80, 150, 120), build=1.0)


def background(c, t):
    sky(c, (34, 44, 74), (48, 58, 90), 0, H)
    # building facade above (night blue brick)
    brick_wall(c, -20, -20, W + 20, 760, base=(62, 70, 100), bh=20, seed=12, mortar=(44, 50, 76))
    for k in range(3):
        for y in (180, 470):
            window(c, 120 + k * 330, y, 260 + k * 330, y + 190, frame=(40, 44, 64), glass=(70, 84, 120),
                   lit=(250, 214, 150) if (k + y) % 3 == 0 else None)
    # shopfront
    c.drawRect(skia.Rect(-20, 760, W + 20, G), paint((48, 56, 84)))
    # big window + door
    win = (300, 870, 1080, 1180)
    c.drawRect(skia.Rect(*win), shader_paint(lin((0, 870), (0, 1180), [(255, 226, 170), (250, 200, 130)])))
    # interior: counter, shelves, hanging lamp, clerk
    c.save(); c.clipRect(skia.Rect(*win))
    fill(c, rect(330, 1060, 640, 1180), (200, 150, 100), outline=(150, 110, 70), ow=2)
    for y in (930, 990):
        fill(c, rect(700, y, 1060, y + 10), (190, 140, 90), outline=None)
        rnd = random.Random(y)
        for k in range(9):
            x = 720 + k * 38
            fill(c, rect(x, y - 34 - rnd.random() * 10, x + 24, y), rnd.choice([(200, 90, 70), (110, 140, 90), (230, 200, 120)]), outline=(120, 90, 60), ow=1)
    pose = stand(CLERK, 470, 1200, 'F')
    pose['arm_r'] = {'target': (440, 1062), 'grip': 'relax'}
    pose['arm_l'] = {'target': (505, 1062), 'grip': 'relax'}
    pose['expr'] = 'neutral'
    CLERK.draw(c, pose)
    fill(c, rect(330, 1060, 640, 1080), (220, 170, 120), outline=None)
    glow(c, 560, 900, 140, (255, 240, 200), 160)
    c.drawLine(560, 870, 560, 890, stroke_paint((60, 50, 40), 2))
    fill(c, path_poly([(540, 900), (580, 900), (570, 888), (550, 888)]), (60, 60, 50), outline=None)
    c.restore()
    for x in (300, 560, 820, 1080):
        c.drawRect(skia.Rect(x - 10, 860, x + 10, 1190), paint((36, 42, 64)))
    c.drawRect(skia.Rect(290, 860, W + 20, 875), paint((36, 42, 64)))
    c.drawRect(skia.Rect(290, 1180, W + 20, G), paint((40, 46, 70)))
    for x in (330, 590, 850):
        c.drawRect(skia.Rect(x, 1210, x + 200, 1300), paint((54, 62, 90)))
    # dark wall left with door
    fill(c, rect(40, 860, 250, G), (36, 40, 60), outline=(24, 28, 44), ow=3)
    # green awning
    aw = path_poly([(20, 740), (W + 20, 740), (W + 20, 800), (40, 860)])
    c.drawPath(aw, shader_paint(lin((0, 740), (0, 860), [(40, 100, 80), (26, 70, 58)])))
    for k in range(14):
        x = 40 + k * 80
        c.drawLine(x, 745, x - 10, 850, stroke_paint((30, 80, 64), 3))
    c.drawPath(aw, stroke_paint((14, 40, 34), 3))
    # sidewalk with warm light pool from the window
    c.drawRect(skia.Rect(-20, G - 10, W + 20, H), shader_paint(lin((0, G), (0, H), [(70, 76, 104), (40, 44, 66)])))
    c.drawPath(path_poly([(300, G - 10), (1080, G - 10), (1200, G + 260), (220, G + 260)]),
               shader_paint(lin((0, G), (0, G + 260), [colA((255, 210, 150), 120), colA((255, 210, 150), 0)])))
    c.drawLine(-20, G + 330, W + 20, G + 330, stroke_paint((30, 34, 50), 6))


def couple_poses(t):
    tp = stand(TRENCH, 700, G, 'L3', lean=-3)
    tp = merge(tp, arm_r={'sh': 4, 'el': 20}, arm_l={'sh': 12, 'el': 60}, face_yaw=60, head_tilt=-4, expr='neutral')
    wp = stand(WOMAN, 830, G, 'L3', lean=-2)
    wp = merge(wp, arm_r={'target': (760, G - WOMAN.h * 0.5), 'grip': 'relax'}, arm_l={'sh': 6, 'el': 30}, face_yaw=60, expr='smile')
    return tp, wp


def big_pose(t):
    """runs in from the left, the umbrella turns him into the couple"""
    local = 0.6
    if t < T_CRASH:
        w = walk_side(BIG, max(0, t - local), -260, G, speed=3.0, step=0.42, direction=1, arm_swing=40)
        steer = seg(t, T_STEER, T_STEER + 0.3)
        pose = {'view': 'R3', 'root': w['root'], 'leg_r': w['leg_r'], 'leg_l': w['leg_l'], 'lean': 14 + 6 * steer,
                'arm_r': {'sh': w['arm_r']['sh'] * 1.6, 'el': 80, 'grip': 'fist'},
                'arm_l': {'sh': w['arm_l']['sh'] * 1.6, 'el': 80, 'grip': 'fist'},
                'expr': 'yell' if steer < 0.5 else 'shock', 'coat_swing': w['coat_swing']}
        return pose
    return None


def pile(c, t):
    """cartoon heap: a rolling dust cloud with arms, legs and shoes poking out - nobody hurt"""
    u = t - T_CRASH
    x0, y0 = 690, G - 150
    grow = seg(u, 0, 0.25, ease_out)
    rnd = random.Random(5)
    limbs = [  # angle, colour, kind
        (-150, (56, 52, 52), 'leg'), (-120, (150, 120, 80), 'arm'), (-60, (44, 44, 48), 'leg'), (-30, (56, 104, 110), 'arm'),
        (20, (80, 66, 50), 'leg'), (160, (56, 52, 52), 'arm'), (200, (40, 40, 44), 'leg'), (120, (150, 120, 80), 'arm')]
    for i, (ang, colr, kind) in enumerate(limbs):
        a = math.radians(ang + math.sin(u * 9 + i * 1.7) * 18)
        L = (170 if kind == 'leg' else 140) * grow
        base = (x0 + math.cos(a) * 80, y0 + math.sin(a) * 55)
        end = (x0 + math.cos(a) * (80 + L), y0 + math.sin(a) * (55 + L * 0.7))
        cel(c, capsule(base, end, 22, 17), colr, ow=2.5)
        if kind == 'leg':
            c.save(); c.translate(*end); c.rotate(math.degrees(a))
            cel(c, path_smooth([(-10, -16), (40, -14), (48, 4), (-12, 14)]), (40, 30, 30), ow=2)
            c.restore()
        else:
            fill(c, oval(end[0], end[1], 17, 19), (240, 205, 178), outline=(150, 110, 90), ow=2)
    # the cloud itself
    for k in range(16):
        ang = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(30, 110) * grow
        wob = math.sin(u * 7 + k) * 10
        cx, cy = x0 + math.cos(ang) * rr * 1.25 + wob, y0 + math.sin(ang) * rr * 0.7
        fill(c, oval(cx, cy, 68 * grow + 10, 60 * grow + 10), (206, 204, 222), outline=(150, 146, 170), ow=2.5)
    for k in range(10):
        ang = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(0, 60) * grow
        c.drawCircle(x0 + math.cos(ang) * rr * 1.2, y0 + math.sin(ang) * rr * 0.6, 58 * grow, paint((222, 220, 236)))
    # fedora pops out and rolls away
    hx = x0 + 170 + 170 * seg(u, 0.2, 1.4, ease_out)
    hy = G - 30 - math.sin(math.pi * seg(u, 0.2, 0.7)) * 220
    c.save(); c.translate(hx, hy); c.rotate(u * 300)
    fill(c, oval(0, 0, 40, 12), (100, 80, 56), outline=(60, 46, 30), ow=2)
    fill(c, rect(-22, -30, 22, 0, 8), (100, 80, 56), outline=(60, 46, 30), ow=2)
    c.restore()
    from s03 import star
    for k in range(4):
        a = t * 6 + k * 1.6
        star(c, x0 + math.cos(a) * 140, y0 - 230 + math.sin(a) * 22, 15, (250, 220, 80))


def draw_hero(c, t):
    pose = stand(H_, 170, G, 'F', spread=0.04)
    r = pose['root']
    hh = H_.h
    sip = seg(t, 0.2, 0.5) * (1 - seg(t, 0.9, 1.1)) + seg(t, 2.6, 2.9) * (1 - seg(t, 3.4, 3.7))
    pose['arm_l'] = {'target': (r[0] + hh * lerp(0.07, 0.035, sip), r[1] - hh * lerp(0.13, 0.27, sip)), 'grip': 'cup',
                     'prop': cup_prop(lerp(0, -20, sip)), 'wr': -170}
    pose['expr'] = 'sly'
    pose['face_yaw'] = 20 if t < T_STEER + 0.6 else 35
    act = seg(t, T_STEER - 0.35, T_STEER) * (1 - seg(t, T_STEER + 0.5, T_STEER + 0.9))
    if act > 0:
        bp = big_pose(min(t, T_CRASH - 0.01))
        bx = bp['root'][0] if bp else 600
        # umbrella held out like a gate arm, tip pushing the runner's side toward the window
        hand = (r[0] - hh * lerp(0.08, 0.02, act), r[1] - hh * lerp(-0.05, 0.12, act))
        tip = (lerp(hand[0], max(bx - 10, hand[0] + 150), act), lerp(hand[1] + hh * 0.45, r[1] - hh * 0.05, act))
        pose['arm_r'] = {'target': hand, 'grip': 'fist', 'prop': umb_prop(0, tip_to=tip)}
    else:
        pose['arm_r'] = {'sh': -6, 'el': 10, 'grip': 'fist', 'prop': umb_prop(-2)}
    H_.draw(c, pose)


def draw(c, t):
    c.save()
    cam2d(c, t, DUR, 1.22, 1.28, 30, 0, cx=540, cy=1120)
    background(c, t)
    if t < T_CRASH:
        tp, wp = couple_poses(t)
        TRENCH.draw(c, tp)
        WOMAN.draw(c, wp)
        draw_hero(c, t)
        bp = big_pose(t)
        if bp:
            soft_shadow(c, bp['root'][0], G, BIG.h * 0.15, 10, a=80)
            BIG.draw(c, bp)
    else:
        draw_hero(c, t)
        pile(c, t)
    c.restore()
