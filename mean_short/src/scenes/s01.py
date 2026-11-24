"""Scene 1 (0.0-4.1 s) MANHOLE. Behind the hero on the sidewalk by the bakery window.
He drags the manhole cover OPEN with the umbrella tip; the woman in the beige coat,
staring at her phone, steps in and drops out of sight; her phone pops back up."""
import math, random
from common import *

DUR = 4.1
WALL_X = 1.55
CURB_X = -2.1
MH = (0.5, 4.5)       # manhole centre (X, Z)
MH_R = 0.34
HERO_X = -0.3
T_HOOK0, T_HOOK1 = 1.0, 1.75
T_FALL = 2.95
FOG = (236, 232, 226)

H_ = hero()
WOMAN = Person(h=500, skin=SKINS['fair'], hair=(30, 22, 22), hair_style='bob', coat=(220, 196, 158), coat_len=0.22,
               coat_open=False, coat_gap=0.0, cuff_flare=1.2, scarf=(200, 40, 40), pants=(40, 38, 42), shoes=(30, 26, 26),
               build=0.85, lips=(190, 80, 80), face='round')


def cam_at(t):
    return Cam3(f=1350, cx=400, hy=650, X=0.0, Y=1.55, Z=0.9 * ease(t / DUR) - 0.3)


def cover_pos(t):
    """cover centre: closed until the tip catches it, then dragged aside to the right/front"""
    u = seg(t, T_HOOK0 + 0.2, T_HOOK1, ease)
    return (MH[0] + 0.78 * u, MH[1] - 0.42 * u)


def hero_walk(t):
    return walk_depth(H_, t, None, HERO_X, 1.55, speed=2.0, step=0.33, dirz=1)


def ground_circle(cam, X, Z, r, n=40, y=0.0):
    return [cam.pt(X + r * math.cos(2 * math.pi * k / n), y, Z + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def draw_background(c, cam):
    sky(c, (226, 224, 222), (242, 236, 226), 0, H)
    # far end of the street: hazy buildings left & ahead
    hz = cam.pt(0, 0, 80)[1]
    rnd = random.Random(4)
    for i in range(14):
        Z = 30 + i * 6
        x0 = cam.pt(-22, 0, Z)[0] + rnd.random() * 30
        top = cam.pt(0, 8 + rnd.random() * 14, Z)[1]
        w = 60 + rnd.random() * 120
        c.drawRect(skia.Rect(x0 - w + i * 40, top, x0 + i * 40, hz + 5), paint(fogged((200, 188, 176), Z, FOG, 0, 60)))
    # road (left)
    quad3(c, cam, [(-30, 0, 1), (CURB_X, 0, 1), (CURB_X, 0, 120), (-30, 0, 120)], None,
          shader=lin(cam.pt(0, 0, 1), cam.pt(0, 0, 60), [(150, 146, 142), FOG]))
    # sidewalk
    quad3(c, cam, [(CURB_X, 0.12, 0.6), (WALL_X, 0.12, 0.6), (WALL_X, 0.12, 120), (CURB_X, 0.12, 120)], None,
          shader=lin(cam.pt(0, 0, 1), cam.pt(0, 0, 50), [(200, 196, 190), (226, 220, 212), FOG], [0, 0.5, 1]))
    # curb face
    quad3(c, cam, [(CURB_X, 0.0, 0.6), (CURB_X, 0.12, 0.6), (CURB_X, 0.12, 120), (CURB_X, 0.0, 120)], (170, 166, 160))
    # slab joints
    for k in range(40):
        Z = 1.0 + k * 1.5
        a, b = cam.pt(CURB_X, 0.12, Z), cam.pt(WALL_X, 0.12, Z)
        c.drawLine(*a, *b, stroke_paint(fogged((172, 166, 160), Z, FOG, 2, 40), max(0.6, 2.2 - Z * 0.05)))
    for X in (-0.7,):
        a, b = cam.pt(X, 0.12, 0.7), cam.pt(X, 0.12, 80)
        c.drawLine(*a, *b, stroke_paint((180, 174, 166), 1.6))
    # lamp posts along the curb
    for k in range(6):
        Z = 6 + k * 9
        b, tp = cam.pt(CURB_X + 0.3, 0.12, Z), cam.pt(CURB_X + 0.3, 4.2, Z)
        s = cam.p(0, 0, Z)[2]
        colp = fogged((60, 62, 66), Z, FOG, 0, 50)
        c.drawLine(*b, *tp, stroke_paint(colp, max(1.5, s * 0.11)))
        hd = cam.pt(CURB_X + 0.6, 4.2, Z)
        c.drawLine(*tp, *hd, stroke_paint(colp, max(1.2, s * 0.07)))
        fill(c, oval(hd[0], hd[1] + s * 0.06, s * 0.12, s * 0.07), colp, outline=None)
    draw_facade(c, cam)


def draw_facade(c, cam):
    X = WALL_X
    # upper wall (stone, warm) above the shopfronts
    quad3(c, cam, [(X, 2.75, 0.5), (X, 9, 0.5), (X, 9, 90), (X, 2.75, 90)], None,
          shader=lin(cam.pt(X, 3, 1), cam.pt(X, 3, 40), [(176, 150, 128), FOG]))
    # cornice band
    quad3(c, cam, [(X - 0.08, 2.6, 0.5), (X - 0.08, 2.85, 0.5), (X - 0.08, 2.85, 90), (X - 0.08, 2.6, 90)], None,
          shader=lin(cam.pt(X, 3, 1), cam.pt(X, 3, 40), [(120, 100, 86), FOG]))
    shops = [(0.5, 7.0, 'bakery'), (7.6, 12.0, 'shop2'), (12.6, 17.5, 'shop3'), (18.0, 23.5, 'shop2'), (24, 30, 'shop3'), (30.5, 38, 'shop2')]
    for z0, z1, kind in shops:
        # pillar before each shop
        quad3(c, cam, [(X - 0.05, 0.12, z0 - 0.6), (X - 0.05, 2.65, z0 - 0.6), (X - 0.05, 2.65, z0), (X - 0.05, 0.12, z0)],
              fogged((95, 86, 80), z0, FOG, 2, 45))
        framec = fogged((58, 72, 70) if kind != 'shop3' else (90, 60, 50), z0, FOG, 2, 45)
        # bulkhead
        quad3(c, cam, [(X, 0.12, z0), (X, 0.62, z0), (X, 0.62, z1), (X, 0.12, z1)], framec)
        # glass, warm interior light
        warm = fogged((255, 206, 120) if kind == 'bakery' else (236, 210, 170), z0, FOG, 4, 45)
        glass = quad3(c, cam, [(X, 0.62, z0), (X, 2.45, z0), (X, 2.45, z1), (X, 0.62, z1)], None,
                      shader=lin(cam.pt(X, 2.4, z0), cam.pt(X, 0.6, z0), [light(warm, 0.35), warm, dark(warm, 0.15)]))
        if kind == 'bakery':
            draw_bakery_interior(c, cam, z0, z1, glass)
        # transom / frames
        quad3(c, cam, [(X, 2.45, z0), (X, 2.65, z0), (X, 2.65, z1), (X, 2.45, z1)], framec)
        for zz in [z0 + (z1 - z0) * k / 3 for k in range(4)]:
            a, b = cam.pt(X, 0.62, zz), cam.pt(X, 2.65, zz)
            c.drawLine(*a, *b, stroke_paint(framec, max(1.5, cam.p(0, 0, zz)[2] * 0.06)))
        if kind == 'bakery':
            # warm light spilling on the sidewalk
            pth = path_poly([cam.pt(X, 0.12, z0), cam.pt(X - 1.6, 0.12, z0 + 0.6), cam.pt(X - 1.6, 0.12, z1 + 0.2), cam.pt(X, 0.12, z1)])
            c.drawPath(pth, shader_paint(lin(cam.pt(X, 0.12, 4), cam.pt(X - 1.6, 0.12, 4), [colA((255, 200, 120), 95), colA((255, 200, 120), 0)])))
    # awning-free upper windows
    for k in range(10):
        z0 = 1.2 + k * 3.6
        for yy in (3.4, 5.6, 7.8):
            fc = fogged((70, 62, 60), z0, FOG, 3, 50)
            quad3(c, cam, [(X - 0.01, yy, z0), (X - 0.01, yy + 1.4, z0), (X - 0.01, yy + 1.4, z0 + 1.3), (X - 0.01, yy, z0 + 1.3)],
                  fogged((130, 140, 150), z0, FOG, 3, 50), outline=fc, ow=max(1, 30 / z0))


def draw_bakery_interior(c, cam, z0, z1, glass):
    X = WALL_X
    c.save()
    c.clipPath(glass, skia.ClipOp.kIntersect, True)
    # shelves seen through the glass (slightly inside the shop)
    for yy in (0.95, 1.45, 1.95):
        a = [cam.pt(X + 0.3, yy, z0 + 0.4), cam.pt(X + 0.3, yy, z1 - 0.3), cam.pt(X + 0.3, yy + 0.06, z1 - 0.3), cam.pt(X + 0.3, yy + 0.06, z0 + 0.4)]
        c.drawPath(path_poly(a), paint((200, 160, 120)))
        rnd = random.Random(int(yy * 10))
        z = z0 + 0.6
        while z < z1 - 0.5:
            p = cam.p(X + 0.3, yy + 0.12, z)
            s = p[2]
            colb = rnd.choice([(214, 140, 60), (196, 112, 48), (232, 170, 90), (170, 92, 40)])
            fill(c, oval(p[0], p[1], s * 0.03, s * 0.07), colb, outline=dark(colb, 0.4), ow=1)
            fill(c, oval(p[0] - s * 0.005, p[1] - s * 0.02, s * 0.012, s * 0.025), light(colb, 0.4), outline=None)
            z += 0.22 + rnd.random() * 0.08
    # glass reflection
    c.drawPath(path_poly([cam.pt(X, 2.45, z0 + 1), cam.pt(X, 2.45, z0 + 2.2), cam.pt(X, 0.62, z0 + 3.5), cam.pt(X, 0.62, z0 + 2.3)]),
               paint((255, 255, 255), 45))
    c.restore()


def draw_manhole(c, cam, t):
    # hole (always there; covered while closed)
    hole = path_poly(ground_circle(cam, MH[0], MH[1], MH_R, y=0.121))
    c.drawPath(hole, paint((24, 20, 22)))
    # inner wall visible on the far side
    inner = path_poly(ground_circle(cam, MH[0], MH[1], MH_R * 0.98, y=0.121)[22:39] + ground_circle(cam, MH[0], MH[1] - 0.04, MH_R * 0.9, y=-0.25)[38:21:-1])
    c.save(); c.clipPath(hole, skia.ClipOp.kIntersect, True)
    c.drawPath(inner, paint((70, 62, 58)))
    c.restore()
    rim = path_poly(ground_circle(cam, MH[0], MH[1], MH_R * 1.1, y=0.121))
    c.drawPath(rim, stroke_paint((110, 100, 92), max(2, cam.p(0, 0, MH[1])[2] * 0.03)))
    return hole


def draw_cover(c, cam, t):
    cx, cz = cover_pos(t)
    pts = ground_circle(cam, cx, cz, MH_R, y=0.13)
    s = cam.p(cx, 0, cz)[2]
    # thickness edge
    edge = ground_circle(cam, cx, cz, MH_R, y=0.125)
    c.drawPath(path_poly([(x, y + s * 0.035) for x, y in edge]), paint((45, 38, 34)))
    p = path_poly(pts)
    c.drawPath(p, shader_paint(lin(cam.pt(cx - MH_R, 0.13, cz), cam.pt(cx + MH_R, 0.13, cz), [(120, 96, 72), (86, 68, 54)])))
    c.drawPath(p, stroke_paint((40, 32, 28), max(1.5, s * 0.02)))
    # cast pattern: rings + crosshatch
    for rr in (0.78, 0.5):
        c.drawPath(path_poly(ground_circle(cam, cx, cz, MH_R * rr, y=0.13)), stroke_paint((70, 54, 42), max(1, s * 0.012)))
    c.save(); c.clipPath(path_poly(ground_circle(cam, cx, cz, MH_R * 0.5, y=0.13)), skia.ClipOp.kIntersect, True)
    for k in range(-6, 7):
        a, b = cam.pt(cx + k * 0.05, 0.13, cz - 0.4), cam.pt(cx + k * 0.05, 0.13, cz + 0.4)
        c.drawLine(*a, *b, stroke_paint((70, 54, 42), max(1, s * 0.008)))
        a, b = cam.pt(cx - 0.4, 0.13, cz + k * 0.05), cam.pt(cx + 0.4, 0.13, cz + k * 0.05)
        c.drawLine(*a, *b, stroke_paint((70, 54, 42), max(1, s * 0.008)))
    c.restore()
    # pick hole (where the umbrella tip catches it)
    ph = cam.pt(cx - MH_R * 0.72, 0.13, cz - MH_R * 0.2)
    fill(c, oval(ph[0], ph[1], s * 0.022, s * 0.01), (25, 20, 20), outline=None)
    return ph


def woman_state(t):
    """woman walks toward the camera along X=MH[0]; reaches the hole at T_FALL"""
    speed = 2.0
    step = 0.3
    v = step * 1.65 * speed
    Z0 = MH[1] + 0.05 + v * T_FALL
    return None, Z0, v


def draw_woman(c, cam, t, hole):
    w, Z0, v = woman_state(t)
    proj = lambda X, Z: cam.p(X, 0.12, Z)
    tw = min(t, T_FALL + 0.1)
    w = walk_depth(WOMAN, tw, proj, MH[0], Z0, speed=2.0, step=0.3, dirz=-1)
    fall = max(0.0, t - T_FALL)
    drop = 0.5 * 9.0 * fall ** 2 * 1.2      # metres
    s = w['scale']
    extra = {'arm_r': {'target': None}, 'expr': 'neutral', 'head_tilt': 14, 'face_yaw': 0}
    pose = depth_pose(WOMAN, w, 1.66, 'F')
    # both hands hold the phone at the chest, head down looking at it
    sk_root = pose['root']
    chest = (sk_root[0] - WOMAN.h * 0.005, sk_root[1] - WOMAN.h * 0.2)
    # one hand holds the phone up in front of her chest, the other arm swings relaxed
    pose['arm_r'] = {'target': (chest[0] - WOMAN.h * 0.005, chest[1] + WOMAN.h * 0.1), 'grip': 'hold', 'phone': True}
    pose['arm_l'] = {'sh': 8 + 4 * w['swing'], 'el': 14, 'grip': 'relax'}
    pose['head_tilt'] = 0
    pose['face_yaw'] = 0
    pose['expr'] = 'neutral'
    pose['blink'] = 0.0
    if fall > 0:
        # shock: arms fly up, mouth open; phone leaves her hand
        u = seg(fall, 0.0, 0.18)
        pose['arm_r'] = {'sh': lerp(-20, -150, u), 'el': 30, 'grip': 'open'}
        pose['arm_l'] = {'sh': lerp(20, 150, u), 'el': 30, 'grip': 'open'}
        pose['expr'] = 'shock'
        pose['head_tilt'] = 0
        pose['root'] = (pose['root'][0], pose['root'][1] + drop * s)
        for k in ('leg_r', 'leg_l'):
            tx, ty = pose[k]['target']
            pose[k]['target'] = (tx, ty + drop * s)
    c.save()
    if fall > 0:
        # below the street she is only visible through the hole opening
        hc = cam.pt(MH[0], 0.12, MH[1])
        clip = skia.Path(hole)
        top = skia.Path(); top.addRect(skia.Rect(-100, -100, W + 100, hc[1]))
        clip = skia.Op(clip, top, skia.PathOp.kUnion_PathOp)
        c.clipPath(clip, skia.ClipOp.kIntersect, True)
    WOMAN.draw(c, pose)
    if fall > 0:
        # darkness inside the hole swallows her
        c.save(); c.clipPath(hole, skia.ClipOp.kIntersect, True)
        hc = cam.pt(MH[0], 0.12, MH[1])
        c.drawRect(skia.Rect(0, hc[1] - s * 0.15, W, H), shader_paint(lin((0, hc[1] - s * 0.3), (0, hc[1] + s * 0.2), [colA((20, 16, 18), 0), colA((20, 16, 18), 255)])))
        c.restore()
    c.restore()


def phone_prop():
    def f(c, wr, a, p, far):
        g = add(wr, down(a, p.L('hand') * 0.5))
        draw_phone(c, g, p.h * 0.045, -8)
    return f


def draw_phone(c, pos, size, ang, glow_a=255):
    c.save(); c.translate(*pos); c.rotate(ang)
    fill(c, rect(-size * 0.5, -size, size * 0.5, size, size * 0.15), (30, 30, 36), outline=(15, 15, 18), ow=1.2)
    c.drawRect(skia.Rect(-size * 0.4, -size * 0.85, size * 0.4, size * 0.85), paint((140, 190, 230), glow_a))
    c.restore()


def draw_phone_pop(c, cam, t):
    t0 = T_FALL + 0.5
    if t < t0:
        return
    u = t - t0
    # pops up out of the hole, flips, lands flat on the sidewalk beside it
    land_t = 0.62
    X0, Z0 = MH[0], MH[1]
    X1, Z1 = MH[0] - 0.55, MH[1] - 0.45
    if u < land_t:
        k = u / land_t
        X = lerp(X0, X1, k)
        Z = lerp(Z0, Z1, k)
        Y = 0.12 + 4.2 * u - 0.5 * 13.5 * u * u * 1.0 + (-0.35 * (1 - k) ** 6)
        Y = max(Y, 0.13)
        p = cam.p(X, Y, Z)
        # shadow on the ground
        g = cam.pt(X, 0.12, Z)
        soft_shadow(c, g[0], g[1], p[2] * 0.06, p[2] * 0.02, a=int(90 * k))
        draw_phone(c, (p[0], p[1]), p[2] * 0.075, u * 720)
    else:
        p = cam.p(X1, 0.13, Z1)
        s = p[2]
        pts = [cam.pt(X1 - 0.04, 0.13, Z1 - 0.07), cam.pt(X1 + 0.04, 0.13, Z1 - 0.07), cam.pt(X1 + 0.04, 0.13, Z1 + 0.07), cam.pt(X1 - 0.04, 0.13, Z1 + 0.07)]
        fill(c, path_poly(pts), (30, 30, 36), outline=(15, 15, 18), ow=1.2)
        inner = [cam.pt(X1 - 0.032, 0.131, Z1 - 0.06), cam.pt(X1 + 0.032, 0.131, Z1 - 0.06), cam.pt(X1 + 0.032, 0.131, Z1 + 0.06), cam.pt(X1 - 0.032, 0.131, Z1 + 0.06)]
        c.drawPath(path_poly(inner), paint((150, 200, 235)))


def draw_hero(c, cam, t):
    proj = lambda X, Z: cam.p(X, 0.12, Z)
    w = walk_depth(H_, t, proj, HERO_X, 1.55, speed=2.0, step=0.33, dirz=1)
    pose = depth_pose(H_, w, 1.86, 'B')
    pose['arms_front'] = ('arm_l',)
    pose['arm_l'] = cup_arm(H_, pose)
    sw = w['swing']
    pose['face_yaw'] = 180
    ph = cover_pos(t)
    # umbrella in the right hand (screen right in the back view)
    act = seg(t, T_HOOK0 - 0.15, T_HOOK0 + 0.25) * (1 - seg(t, T_HOOK1, T_HOOK1 + 0.35))
    rest = {'sh': -8 + 4 * sw, 'el': 8 + 6 * max(0, -sw), 'grip': 'fist', 'prop': umb_prop(-2 - 3 * sw)}
    if act > 0:
        cx, cz = cover_pos(t)
        tip = cam.pt(cx - MH_R * 0.72, 0.13, cz - MH_R * 0.2)
        sh = None
        # hand reaches out & down to the right; the tip sits in the cover's pick hole
        root = pose['root']
        hand = (root[0] + H_.h * lerp(0.09, 0.2, act), root[1] + H_.h * lerp(0.08, 0.02, act))
        relaxed_tip = None
        pose['arm_r'] = {'target': hand, 'grip': 'fist', 'prop': umb_prop(0, tip_to=tip) if act > 0.98 else
                         umb_prop(0, tip_to=None, lscale=1.0)}
        if act <= 0.98:
            # swinging the umbrella out toward the cover
            g0 = hand
            a0 = -2
            a1 = ang_of((tip[0] - hand[0], tip[1] - hand[1]))
            ls = dist(hand, tip) / (0.5 * H_.h)
            pose['arm_r']['prop'] = umb_prop(lerp(a0, a1, act), lscale=lerp(1.0, ls, act))
        pose['lean'] = 4 * act
    else:
        pose['arm_r'] = rest
    H_.draw(c, pose)
    return w


def draw(c, t):
    cam = cam_at(t)
    draw_background(c, cam)
    hole = draw_manhole(c, cam, t)
    if t < T_HOOK0 + 0.2:
        draw_cover(c, cam, t)
    w, Z0, v = woman_state(t)
    hero_Z = 1.55 + 0.33 * 1.86 * 2.0 * t
    wz = Z0 - v * min(t, T_FALL)
    ppl = [(wz, 'w'), (hero_Z, 'h')]
    if t >= T_HOOK0 + 0.2:
        draw_cover(c, cam, t)
    # woman (farther) first when she is farther away
    for z, who in sorted(ppl, reverse=True):
        if who == 'w':
            if t < T_FALL + 0.6:
                draw_woman(c, cam, t, hole)
            draw_phone_pop(c, cam, t)
        else:
            draw_hero(c, cam, t)
