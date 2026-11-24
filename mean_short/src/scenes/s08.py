"""Scene 8 (26.0-28.4 s) BREAKDANCER. Low side view by an iron fence. The hero's umbrella
nudges the spinning breakdancer's legs; he spins off the cardboard head-first into a trash
can, legs sticking out."""
import math, random
from common import *

DUR = 2.4
G = 1460
T_NUDGE = 0.85
T_CAN = 1.4
DX, CANX = 640, 930
H_ = hero(1400)
DANCER = Person(h=520, skin=SKINS['tan'], hair=(30, 24, 22), hair_style='short', top=(40, 60, 110), pants=(36, 36, 44),
                shoes=(245, 245, 245), build=1.0, hat=('cap', (30, 30, 36)))


def background(c, t):
    c.drawRect(skia.Rect(0, 0, W, G), shader_paint(lin((0, 0), (0, G), [(216, 190, 186), (196, 168, 164)])))
    for y in range(80, G, 160):
        c.drawLine(0, y, W, y, stroke_paint((180, 150, 146), 3, 160))
    # top band / cornice
    c.drawRect(skia.Rect(0, 820, W, 860), paint((186, 156, 150)))
    # dark gate at the left
    fill(c, rect(-10, 700, 230, G), (70, 62, 66), outline=(40, 34, 38), ow=4)
    for x in range(10, 230, 34):
        c.drawLine(x, 760, x, G - 10, stroke_paint((50, 44, 48), 6))
    c.drawRect(skia.Rect(230, 700, 290, G), paint((206, 180, 172)))
    # iron fence
    for x in range(300, W + 40, 52):
        c.drawLine(x, 1140, x, G - 5, stroke_paint((50, 44, 50), 6))
        fill(c, path_poly([(x - 8, 1140), (x + 8, 1140), (x, 1118)]), (50, 44, 50), outline=None)
    c.drawLine(290, 1160, W + 20, 1160, stroke_paint((50, 44, 50), 7))
    c.drawLine(290, G - 40, W + 20, G - 40, stroke_paint((50, 44, 50), 7))
    # sidewalk + curb + road
    c.drawRect(skia.Rect(0, G - 10, W, 1780), shader_paint(lin((0, G), (0, 1780), [(214, 214, 214), (196, 196, 198)])))
    for x in range(-40, W, 260):
        c.drawLine(x, G, x - 60, 1780, stroke_paint((176, 176, 180), 2))
    c.drawRect(skia.Rect(0, 1780, W, 1810), paint((150, 150, 154)))
    c.drawRect(skia.Rect(0, 1810, W, H), paint((70, 70, 76)))


def cardboard(c):
    fill(c, path_smooth([(DX - 190, G + 20), (DX + 170, G + 8), (DX + 200, G + 50), (DX - 160, G + 60)], tension=0.2),
         (190, 140, 80), outline=(130, 90, 50), ow=2.5)


def trash_can(c, lid_off=0.0, t=0.0):
    x, y = CANX, G + 30
    w, h = 130, 250
    body = path_poly([(x - w * 0.5, y - h), (x + w * 0.5, y - h), (x + w * 0.44, y), (x - w * 0.44, y)])
    cel(c, body, (150, 156, 160), ow=3, off=14)
    for k in range(1, 5):
        yy = y - h * k / 5
        c.drawLine(x - w * 0.49 + k, yy, x + w * 0.49 - k, yy, stroke_paint((110, 116, 120), 3))
    fill(c, oval(x, y - h, w * 0.52, 14), (60, 62, 66), outline=(90, 94, 98), ow=3)
    if lid_off <= 0:
        fill(c, oval(x, y - h - 6, w * 0.56, 16), (170, 176, 180), outline=(100, 104, 108), ow=3)
        fill(c, rect(x - 18, y - h - 26, x + 18, y - h - 14, 6), (140, 146, 150), ow=2)
    return (x, y - h)


def dancer_spin_pose(t, x, ground):
    """headspin: upside down, legs in a V, rotating"""
    hh = DANCER.h
    ph = t * 3.2
    view = 'R3' if math.sin(ph * 2 * math.pi) > 0 else 'L3'
    spread = math.cos(ph * 2 * math.pi)
    root = (x, ground - hh * 0.5)
    pose = {'view': view, 'root': root, 'lean': 180,
            'leg_r': {'target': (x + hh * 0.3 * spread + hh * 0.18, ground - hh * 0.95), 'foot': 60},
            'leg_l': {'target': (x - hh * 0.3 * spread - hh * 0.18, ground - hh * 0.92), 'foot': 60},
            'arm_r': {'target': (x + hh * 0.12, ground - 4), 'grip': 'open'},
            'arm_l': {'target': (x - hh * 0.12, ground - 4), 'grip': 'open'},
            'expr': 'smile', 'head_tilt': 0}
    return pose


def draw_dancer(c, t):
    if t < T_NUDGE + 0.05:
        DANCER.draw(c, dancer_spin_pose(t, DX, G + 30))
        return
    u = clamp((t - T_NUDGE - 0.05) / (T_CAN - T_NUDGE - 0.05))
    if u < 1:
        # tumbles off in an arc toward the can, head first
        x = lerp(DX, CANX, u)
        y = lerp(G - 200, G - 330, u) - math.sin(math.pi * u) * 260
        pose = dancer_spin_pose(t, 0, DANCER.h * 0.5)
        pose['expr'] = 'shock'
        c.save(); c.translate(x, y); c.rotate(-40 + 200 * u - 160 * u)
        DANCER.draw(c, pose)
        c.restore()
        return
    # in the can: legs sticking out of the top, kicking
    v = t - T_CAN
    rim = (CANX, G + 30 - 250)
    kick = math.sin(v * 12) * 14
    pose = {'view': 'R3', 'root': (CANX, rim[1] + 40), 'lean': 180,
            'leg_r': {'target': (CANX + 60 + kick, rim[1] - 170), 'foot': 70},
            'leg_l': {'target': (CANX - 50 - kick, rim[1] - 160), 'foot': 60},
            'arm_r': {'sh': 180, 'el': 0}, 'arm_l': {'sh': 180, 'el': 0}}
    c.save()
    c.clipRect(skia.Rect(0, 0, W, rim[1] + 2))
    DANCER.draw(c, pose)
    c.restore()


def draw_hero(c, t):
    w = walk_side(H_, t, -520, G + 70, speed=2.0, step=0.3)
    pose = {'view': 'R3', 'root': w['root'], 'leg_r': w['leg_r'], 'leg_l': w['leg_l'], 'coat_swing': w['coat_swing']}
    r = pose['root']
    hh = H_.h
    pose['arm_l'] = {'sh': 20, 'el': 100, 'grip': 'cup', 'prop': cup_prop()}
    act = seg(t, T_NUDGE - 0.35, T_NUDGE - 0.02) * (1 - seg(t, T_NUDGE + 0.15, T_NUDGE + 0.5))
    if act > 0:
        legs = (DX + 90, G + 30 - DANCER.h * 0.85)
        hand = (r[0] + hh * lerp(0.02, 0.2, act), r[1] + hh * lerp(0.0, -0.05, act))
        tip = (lerp(hand[0] + 20, legs[0], act), lerp(hand[1] + hh * 0.45, legs[1], act))
        pose['arm_r'] = {'target': hand, 'grip': 'fist', 'prop': umb_prop(0, tip_to=tip)}
    else:
        pose['arm_r'] = dict(w['arm_r'], grip='fist', prop=umb_prop(w['arm_r']['sh'] * 0.5))
    H_.draw(c, pose)


def draw(c, t):
    c.save()
    cam2d(c, t, DUR, 1.12, 1.16, 0, -30, cx=540, cy=1300)
    background(c, t)
    cardboard(c)
    trash_can(c, lid_off=1 if t >= T_CAN else 0)
    draw_dancer(c, t)
    if t >= T_CAN:
        # lid knocked off, lying on the sidewalk
        v = seg(t, T_CAN, T_CAN + 0.4)
        lx = CANX + 160 * v
        ly = G + 40 - math.sin(math.pi * v) * 120
        c.save(); c.translate(lx, ly); c.rotate(v * 360)
        fill(c, oval(0, 0, 72, 15), (170, 176, 180), outline=(100, 104, 108), ow=3)
        c.restore()
    draw_hero(c, t)
    c.restore()
