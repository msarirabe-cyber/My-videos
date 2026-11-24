"""Scene 12 (38.4-42.6 s) HEAVY MAN. Red awning + fruit stand. The heavy man in the brown suit
rests on a crate with a tall stack of cups; the hero hooks the crate away with the umbrella;
the man drops onto the pavement and the tall stack rains down on him until he is buried up
to his eyes."""
import math, random
from common import *

DUR = 4.2
G = 1450
T_HOOK = 1.15
T_DROP = 1.4
T_TOPPLE = 1.75
T_RAIN = 2.05
T_BURIED = 3.3
CR = (735, 150)           # crate x, height
H_ = hero(560)
HEAVY = Person(h=560, skin=SKINS['light'], hair=(90, 70, 60), hair_style='bald', jacket=(120, 76, 44), pants=(112, 72, 42),
               shoes=(50, 34, 26), bowtie=(140, 30, 30), build=1.55, belly=1.0, glasses='round', face='wide', shirt=(244, 240, 232))
NCUPS = 22


def background(c, t):
    sky(c, (236, 236, 236), (228, 228, 228), 0, H)
    # storefront on the right
    c.drawRect(skia.Rect(520, 640, W + 20, G), paint((214, 218, 220)))
    for x in (560, 760, 960):
        window(c, x, 760, x + 170, 1220, frame=(70, 80, 84), glass=(176, 196, 206), sash=False, sill=False)
    # red awning
    aw = path_poly([(500, 600), (W + 20, 600), (W + 20, 700), (560, 860)])
    c.drawPath(aw, shader_paint(lin((0, 600), (0, 860), [(210, 60, 50), (170, 40, 36)])))
    c.drawPath(aw, stroke_paint((110, 26, 24), 3))
    # fruit stand: angled crates of produce
    for k, (x, colr) in enumerate(((820, (120, 170, 70)), (960, (240, 150, 40)), (900, (220, 60, 50)))):
        y = 1180 + k * 0
        fill(c, path_poly([(x - 80, y), (x + 80, y - 40), (x + 80, y + 60), (x - 80, y + 70)]), (180, 130, 80), outline=(110, 76, 44), ow=2)
        rnd = random.Random(k)
        for j in range(16):
            px = x - 70 + rnd.random() * 140
            py = y - 10 - (px - x + 80) * 0.25 + rnd.random() * 20
            c.drawCircle(px, py, 14, paint(mix(colr, (255, 255, 255), rnd.random() * 0.2)))
            c.drawCircle(px - 3, py - 4, 4, paint((255, 255, 255), 90))
    fill(c, rect(780, 1250, 1060, G), (170, 120, 76), outline=(110, 76, 44), ow=2)
    for y in range(1270, G, 40):
        c.drawLine(782, y, 1058, y, stroke_paint((130, 90, 56), 3))
    # sign pole at the left
    c.drawLine(170, G, 170, 600, stroke_paint((120, 124, 130), 12))
    fill(c, rect(110, 700, 240, 740), (150, 156, 160), outline=(110, 114, 120), ow=2)
    fill(c, rect(150, 820, 190, 880), (170, 160, 120), outline=(120, 110, 80), ow=2)
    # wet pavement with reflections
    c.drawRect(skia.Rect(-20, G - 5, W + 20, H), shader_paint(lin((0, G), (0, H), [(196, 196, 198), (170, 172, 176)])))
    fog_band(c, 600, 300, (240, 240, 240), 140)


def crate(c, x, y, h=150, w=170):
    fill(c, rect(x - w / 2, y - h, x + w / 2, y), (196, 150, 96), outline=(120, 84, 50), ow=3)
    for k in range(1, 3):
        yy = y - h * k / 3
        c.drawLine(x - w / 2, yy, x + w / 2, yy, stroke_paint((140, 100, 60), 4))
    c.drawLine(x - w / 2 + 10, y - h + 8, x + w / 2 - 10, y - 8, stroke_paint((150, 110, 66), 3))


def crate_x(t):
    return CR[0] - 260 * seg(t, T_HOOK, T_HOOK + 0.4, ease_out)


def seat_y(t):
    drop = seg(t, T_DROP - 0.1, T_DROP + 0.1, ease_in)
    return lerp(G - CR[1], G - 10, drop)


def heavy_pose(t):
    sy = seat_y(t)
    x = CR[0] + 10
    hh = HEAVY.h
    bump = math.sin(math.pi * seg(t, T_DROP + 0.1, T_DROP + 0.3)) * 10
    pose = {'view': 'L3', 'root': (x, sy - hh * 0.06 - bump), 'lean': lerp(0, -12, seg(t, T_DROP, T_TOPPLE)),
            'leg_r': {'target': (x - hh * 0.3, G - HEAVY.L('ank')), 'foot': -10},
            'leg_l': {'target': (x - hh * 0.25, G - HEAVY.L('ank') - 2), 'foot': -10},
            'expr': 'smile' if t < T_HOOK + 0.1 else 'shock', 'face_yaw': 40}
    r = pose['root']
    lap = (r[0] - hh * 0.17, r[1] - hh * 0.1)
    if t < T_TOPPLE + 0.2:
        pose['arm_r'] = {'target': (lap[0] - 8, lap[1] - hh * 0.06), 'grip': 'fist'}
        pose['arm_l'] = {'target': (lap[0] + 10, lap[1] - hh * 0.05), 'grip': 'fist'}
    else:
        u = seg(t, T_TOPPLE + 0.2, T_RAIN) * (1 - seg(t, T_RAIN + 0.3, T_RAIN + 0.7))
        pose['arm_r'] = {'sh': lerp(30, 150, u), 'el': 30, 'grip': 'open'}
        pose['arm_l'] = {'sh': lerp(40, 130, u), 'el': 40, 'grip': 'open'}
    if t > T_BURIED:
        pose['blink'] = 1.0 if (t - T_BURIED) % 0.9 < 0.12 else 0.0
    return pose, lap


def cup_small(c, x, y, ang, s=1.0):
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    body = path_poly([(-14, -20), (14, -20), (10, 20), (-10, 20)])
    fill(c, body, (250, 248, 242), outline=(150, 140, 130), ow=1.8)
    fill(c, path_poly([(-13, -6), (13, -6), (11, 10), (-11, 10)]), (160, 110, 70), outline=None)
    fill(c, rect(-16, -25, 16, -19, 3), (240, 236, 228), outline=(150, 140, 130), ow=1.5)
    c.restore()


def tower(c, t, lap):
    """the tall stack of cups held on his lap, wobbling then toppling"""
    if t >= T_RAIN:
        return
    wob = math.sin(t * 9) * 3 * seg(t, T_DROP, T_TOPPLE)
    tip = 70 * seg(t, T_TOPPLE, T_RAIN, ease_in)
    for i in range(NCUPS):
        a = math.radians(wob + tip) * (i / NCUPS)
        x = lap[0] + math.sin(a) * i * 26
        y = lap[1] - 20 - math.cos(a) * i * 26
        cup_small(c, x, y, math.degrees(a))


def mound(c, t, center, eye_y):
    """cups raining down and piling up around him"""
    rnd = random.Random(8)
    n = 70
    fill_u = seg(t, T_RAIN, T_BURIED, lambda v: v)
    landed = int(n * fill_u)
    top_y = lerp(G, eye_y + 22, fill_u)
    # pile body (cups lying in a hump)
    if landed > 0:
        hump = path_smooth([(center[0] - 260, G), (center[0] - 170, (G + top_y) / 2 + 20), (center[0] - 60, top_y + 8), (center[0] + 60, top_y),
                            (center[0] + 180, (G + top_y) / 2 + 10), (center[0] + 260, G)], tension=0.35)
        c.drawPath(hump, paint((236, 232, 224)))
        c.save(); c.clipPath(hump, skia.ClipOp.kIntersect, True)
        for k in range(160):
            x = center[0] + rnd.uniform(-260, 260)
            y = rnd.uniform(top_y - 10, G + 10)
            cup_small(c, x, y, rnd.uniform(0, 360), 1.0)
        c.restore()
        for k in range(14):
            x = center[0] + rnd.choice([-1, 1]) * rnd.uniform(90, 170)
            y = top_y + abs(x - center[0]) * 0.25 + rnd.uniform(5, 15)
            cup_small(c, x, y, rnd.uniform(0, 360), 1.0)
    # cups still falling
    if T_RAIN <= t < T_BURIED + 0.3:
        for k in range(26):
            t0 = T_RAIN + k * (T_BURIED - T_RAIN) / 26
            v = t - t0
            if 0 <= v < 0.45:
                x = center[0] + rnd.uniform(-200, 200) + v * rnd.uniform(-60, 60)
                y = top_y - 700 + 0.5 * 3000 * v * v + rnd.uniform(-50, 50)
                if y < top_y:
                    cup_small(c, x, y, v * rnd.uniform(-600, 600))
    return top_y


def draw_hero(c, t):
    w = walk_side(H_, t, 80, G + 110, speed=1.8, step=0.26)
    pose = {'view': 'R3', 'root': w['root'], 'leg_r': w['leg_r'], 'leg_l': w['leg_l'], 'coat_swing': w['coat_swing']}
    r = pose['root']
    hh = H_.h
    sip = seg(t, 3.2, 3.5) * (1 - seg(t, 3.9, 4.2))
    pose['arm_l'] = {'target': (r[0] + hh * lerp(0.11, 0.13, sip), r[1] - hh * lerp(0.17, 0.31, sip)), 'grip': 'cup',
                     'prop': cup_prop(lerp(0, -35, sip)), 'wr': -150}
    pose['expr'] = 'sly'
    act = seg(t, T_HOOK - 0.4, T_HOOK - 0.05) * (1 - seg(t, T_HOOK + 0.45, T_HOOK + 0.8))
    if act > 0:
        cx = crate_x(t)
        hook = (lerp(r[0] + hh * 0.2, cx - 85, act), lerp(r[1] + hh * 0.4, G - 100, act))
        hand = (r[0] + hh * lerp(0.05, 0.2, act) - (CR[0] - cx) * 0.25, r[1] + hh * lerp(0.0, 0.08, act))
        from s03 import hook_prop
        pose['arm_r'] = {'target': hand, 'grip': 'fist', 'prop': hook_prop(hook)}
    else:
        pose['arm_r'] = dict(w['arm_r'], grip='fist', prop=umb_prop(w['arm_r']['sh'] * 0.5))
    H_.draw(c, pose)


def draw(c, t):
    c.save()
    cam2d(c, t, DUR, 1.3, 1.37, -30, -60, cx=600, cy=1230)
    background(c, t)
    crate(c, crate_x(t), G, CR[1])
    pose, lap = heavy_pose(t)
    soft_shadow(c, CR[0], G, 160, 14, a=70)
    HEAVY.draw(c, pose)
    tower(c, t, lap)
    hc = HEAVY.sk['head_c']
    hc = (-hc[0], hc[1]) if HEAVY.sk['mirror'] else hc
    top_y = mound(c, t, (CR[0] - 20, G), hc[1] + HEAVY.sk['hh'] * 0.02)
    if top_y is not None and t > T_RAIN:
        # his head (eyes up) pokes out of the top of the pile
        c.save(); c.clipRect(skia.Rect(0, 0, W, top_y - 2))
        HEAVY.draw(c, pose)
        c.restore()
    draw_hero(c, t)
    c.restore()
