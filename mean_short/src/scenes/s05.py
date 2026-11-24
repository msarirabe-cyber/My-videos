"""Scene 5 (15.0-18.0 s) SHEET. Looking straight up between brick buildings. The umbrella
tip pokes up and knocks a white sheet off the clothesline; it falls toward the lens and
lands over a man walking below, who staggers around like a ghost."""
import math, random
from common import *

DUR = 3.0
T_POKE = 0.95
T_LAND = 1.95
LINE_Y = 760
H_ = hero(1900)
MAN = Person(h=1100, skin=SKINS['tan'], hair=(50, 36, 28), hair_style='short', top=(96, 120, 84), pants=(60, 60, 70), build=1.0)
SHEET0 = (560, 760)       # where the sheet hangs (top centre)


def line_y(x):
    # clothesline from the left fire escape to the right wall, sagging
    x0, y0, x1, y1 = 250, 700, 905, 690
    u = (x - x0) / (x1 - x0)
    return lerp(y0, y1, u) + math.sin(math.pi * clamp(u)) * 40


def walls(c, t):
    sky(c, (236, 238, 242), (220, 226, 232), 0, H)
    # far tall buildings in the haze (sky gap)
    for x0, x1, top, colr in ((330, 470, 0, (214, 218, 224)), (600, 760, 120, (206, 212, 220)), (470, 610, 380, (226, 228, 232))):
        c.drawRect(skia.Rect(x0, top, x1, H), paint(colr))
    fog_band(c, 900, 500, (240, 242, 244), 180)
    # left building (red brick) - edge leans in toward the top
    left = path_poly([(0, -50), (300, -50), (380, 1100), (440, H + 50), (0, H + 50)])
    c.save(); c.clipPath(left, skia.ClipOp.kIntersect, True)
    brick_wall(c, 0, -50, 460, H + 50, base=(150, 74, 56), bh=22, seed=7)
    c.drawRect(skia.Rect(0, -50, 460, H + 50), shader_paint(lin((0, 0), (460, 0), [colA((40, 20, 20), 120), colA((255, 220, 200), 30)])))
    # fire escape zig-zagging up
    for k in range(6):
        y = 1700 - k * 300
        sc = 1 - k * 0.08
        fire_escape(c, 20 + k * 15, y, 300 * sc, 2, 150 * sc, col=(28, 24, 26), lw=4 * sc, rail=60 * sc)
    for k in range(5):
        y = 1780 - k * 300
        window(c, 300 + k * 12, y - 160, 360 + k * 10, y, frame=(70, 50, 44), glass=(120, 130, 150), sill=False)
    c.restore()
    c.drawPath(left, stroke_paint((60, 30, 26), 4))
    # right building (dark brick) with windows in perspective
    right = path_poly([(1080, -50), (760, -50), (700, 1100), (650, H + 50), (1080, H + 50)])
    c.save(); c.clipPath(right, skia.ClipOp.kIntersect, True)
    brick_wall(c, 640, -50, 1080, H + 50, base=(110, 84, 74), bh=20, seed=9)
    c.drawRect(skia.Rect(640, -50, 1080, H + 50), shader_paint(lin((640, 0), (1080, 0), [colA((255, 240, 230), 20), colA((20, 16, 20), 140)])))
    for k in range(9):
        y = 1860 - k * 210
        for j in range(2):
            x = 760 + j * 170 - k * 8 + (k * 4 if j else 0)
            window(c, x, y - 140, x + 90 - k * 4, y, frame=(50, 40, 40), glass=(140, 160, 186), sill=True)
    c.restore()
    c.drawPath(right, stroke_paint((40, 30, 30), 4))


def laundry(c, t, sheet_on):
    xs = [250, 905]
    pts = [(x, line_y(x)) for x in range(250, 906, 25)]
    line(c, pts, (60, 56, 56), w=3)
    # other laundry stays on the line
    items = [(330, 90, 120, (240, 240, 236)), (420, 70, 70, (210, 100, 90)), (760, 80, 110, (250, 210, 90)), (850, 60, 90, (240, 240, 236))]
    for x, w, h, colr in items:
        y = line_y(x)
        sway = math.sin(t * 2 + x) * 5
        p = path_smooth([(x - w / 2, y), (x + w / 2, line_y(x + w / 2)), (x + w / 2 + sway, y + h), (x - w / 2 + sway, y + h * 1.05)], tension=0.2)
        cel(c, p, colr, ow=2, off=6)
        for px in (x - w / 2 + 6, x + w / 2 - 6):
            fill(c, rect(px - 3, line_y(px) - 8, px + 3, line_y(px) + 6), (200, 170, 120), ow=1)
    if sheet_on:
        x, w, h = SHEET0[0], 150, 200
        sway = math.sin(t * 2.3) * 6
        p = path_smooth([(x - w / 2, line_y(x - w / 2)), (x + w / 2, line_y(x + w / 2)), (x + w / 2 + sway, line_y(x) + h),
                         (x + sway, line_y(x) + h + 8), (x - w / 2 + sway, line_y(x) + h)], tension=0.2)
        cel(c, p, (248, 248, 244), ow=2.2, off=8)
        for px in (x - w / 2 + 8, x + w / 2 - 8):
            fill(c, rect(px - 3, line_y(px) - 8, px + 3, line_y(px) + 6), (200, 170, 120), ow=1)


def falling_sheet(c, t):
    u = clamp((t - T_POKE) / (T_LAND - T_POKE))
    # falls toward the lens and down-left onto the walker
    x = lerp(SHEET0[0], 320, ease(u))
    y = lerp(line_y(SHEET0[0]) + 90, 1470, u ** 1.4)
    s = lerp(1.0, 3.2, u ** 1.6)
    flap = math.sin(u * 14) * 25 * (1 - u)
    c.save(); c.translate(x, y); c.rotate(flap - 20 * u)
    w, h = 150 * s, 200 * s
    p = path_smooth([(-w / 2, -h / 2 + math.sin(u * 9) * 20 * s), (0, -h / 2 - 10 * s), (w / 2, -h / 2 + math.cos(u * 9) * 20 * s),
                     (w / 2 + 10 * s, h / 2), (0, h / 2 + math.sin(u * 11) * 18 * s), (-w / 2 - 8 * s, h / 2)], tension=0.35)
    cel(c, p, (248, 248, 244), ow=2.5, off=10 * s)
    line(c, [(-w * 0.2, -h * 0.4), (-w * 0.1, h * 0.3)], (220, 220, 216), w=2 * s)
    line(c, [(w * 0.2, -h * 0.35), (w * 0.25, h * 0.35)], (220, 220, 216), w=2 * s)
    c.restore()


def walker(c, t):
    """man walking below (seen from under), then a staggering sheet-ghost"""
    x = lerp(-150, 330, seg(t, 0.0, T_LAND, lambda v: v)) if t < T_LAND else 330 + math.sin((t - T_LAND) * 5) * 60
    gy = 2470     # far below the frame: only head/shoulders show
    if t < T_LAND:
        w = walk_side(MAN, t, 120, gy, speed=2.0, step=0.12)
        pose = stand(MAN, x, gy, 'F')
        pose['root'] = (x, w['root'][1])
        sw = math.sin(t * 2 * math.pi)
        pose['arm_r'] = {'sh': -8 - 4 * sw, 'el': 15}
        pose['arm_l'] = {'sh': 8 - 4 * sw, 'el': 15}
        pose['expr'] = 'neutral'
        pose['head_tilt'] = -5
        MAN.draw(c, pose)
        return
    # ghost: sheet draped over him, arms up under the sheet, swaying
    u = t - T_LAND
    sway = math.sin(u * 5) * 12
    c.save(); c.translate(x, 1560); c.rotate(sway); c.scale(1.45, 1.45)
    settle = seg(u, 0, 0.25)
    hh = 150
    arms = 120 + 40 * math.sin(u * 7)
    p = path_smooth([(-30, -hh), (30, -hh), (60, -hh * 0.6), (arms + 60, -hh * 0.3), (arms + 80, -hh * 0.1), (110, 0), (130, 300), (40, 330),
                     (-40, 300), (-130, 330), (-110, 0), (-arms - 80, -hh * 0.15 + 10), (-arms - 60, -hh * 0.35), (-60, -hh * 0.6)], tension=0.35)
    cel(c, p, (248, 248, 244), ow=3, off=16)
    # eye holes dark where his face presses the sheet
    for sx in (-14, 14):
        fill(c, oval(sx, -hh * 0.72, 7, 10), (200, 200, 200), outline=None)
    c.restore()


def draw_hero(c, t):
    # head & shoulders from below at the bottom right, umbrella reaching up
    x = 840 - 20 * t
    gy = 3400
    pose = stand(H_, x, gy, 'F')
    r = pose['root']
    hh = H_.h
    pose['expr'] = 'sly'
    pose['head_tilt'] = -8
    pose['face_yaw'] = -20
    # cup in the left hand (screen right) at the chest
    pose['arm_l'] = {'target': (r[0] + hh * 0.03, r[1] - hh * 0.17), 'grip': 'cup', 'prop': cup_prop(), 'wr': -170}
    reach = seg(t, 0.2, 0.8) * (1 - seg(t, T_POKE + 0.3, T_POKE + 0.9))
    poke = math.sin(seg(t, T_POKE - 0.12, T_POKE + 0.1) * math.pi) * 40
    tipt = (lerp(r[0] - hh * 0.05, SHEET0[0] + 20, reach), lerp(r[1] + hh * 0.3, line_y(SHEET0[0]) + 30 - poke, reach))
    hand = (lerp(r[0] - hh * 0.12, r[0] - hh * 0.1, reach), lerp(r[1] + hh * 0.05, r[1] - hh * 0.42, reach))
    pose['arm_r'] = {'target': hand, 'grip': 'fist', 'prop': umb_prop(0, tip_to=tipt), 'wr': 0}
    H_.draw(c, pose)


def draw(c, t):
    c.save()
    # slow rotation looking up
    c.translate(540, 1000); c.rotate(-3 + 4 * ease(t / DUR)); c.scale(1.06 + 0.04 * t / DUR, 1.06 + 0.04 * t / DUR); c.translate(-540, -1000)
    walls(c, t)
    laundry(c, t, t < T_POKE)
    if T_POKE <= t < T_LAND:
        walker(c, t)
        falling_sheet(c, t)
    else:
        walker(c, t)
    draw_hero(c, t)
    c.restore()
