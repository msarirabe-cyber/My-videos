"""Scene 6 (18.0-22.0 s) DOG WALKER. Brownstone steps. One tug of a leash with the umbrella
and the six dogs run circles round the dog walker, wrapping him up like a mummy; the hero
walks toward the camera sipping his coffee."""
import math, random
from common import *

DUR = 4.0
CAM = Cam3(f=1200, cx=540, hy=860, X=0.0, Y=1.5, Z=0.0)
FOG = (244, 240, 234)
MAN_X, MAN_Z = 0.85, 3.9
T_TUG = 0.95
T_RUN = 1.15
H_ = hero()
MAN = Person(h=560, skin=SKINS['light'], hair=(120, 70, 40), hair_style='short', top=(40, 62, 120), pants=(70, 96, 140),
             shoes=(60, 50, 44), build=1.0, glasses='round', face='round')
DOGS = [  # colour, kind, size(m), spot, start angle
    ((160, 92, 50), 'dachs', 0.5, None, 3.0),
    ((40, 34, 32), 'lab', 0.55, (150, 90, 50), 3.6),
    ((236, 190, 80), 'lab', 0.42, None, 2.5),
    ((60, 56, 60), 'pointy', 0.4, None, 0.3),
    ((240, 236, 226), 'bull', 0.48, (200, 150, 110), 0.9),
    ((200, 150, 90), 'lab', 0.58, None, 0.0),
]
LEASH = [(200, 40, 40), (120, 40, 40), (180, 60, 50), (90, 30, 30), (160, 30, 30), (140, 50, 40)]


def background(c, t):
    sky(c, (240, 238, 234), (246, 242, 236), 0, H)
    Zb = 8.0
    # brownstone row with stoops
    for i, (x0, x1, colr) in enumerate(((-6, -2.2, (214, 196, 176)), (-2.2, 1.6, (200, 178, 156)), (1.6, 6.0, (214, 192, 168)))):
        quad3(c, CAM, [(x0, 0, Zb), (x1, 0, Zb), (x1, 14, Zb), (x0, 14, Zb)], fogged(colr, 6, FOG, 0, 20))
        for fl in range(4):
            for k in range(2):
                wx = x0 + 0.6 + k * (x1 - x0) * 0.45
                wy = 2.2 + fl * 2.7
                q0, q1 = CAM.pt(wx, wy + 1.7, Zb), CAM.pt(wx + 1.0, wy, Zb)
                window(c, q0[0], q0[1], q1[0], q1[1], frame=fogged((90, 74, 64), 6, FOG, 0, 22), glass=fogged((150, 158, 170), 6, FOG, 0, 22))
                if fl == 0:
                    # window box with flowers
                    fill(c, rect(q0[0] - 4, q1[1] + 2, q1[0] + 4, q1[1] + 22), fogged((110, 80, 60), 6, FOG, 0, 22), outline=None)
                    rnd = random.Random(i * 10 + k)
                    for f in range(9):
                        fx = q0[0] + rnd.random() * (q1[0] - q0[0])
                        c.drawCircle(fx, q1[1] - 2 + rnd.random() * 6, 7, paint(rnd.choice([(110, 150, 80), (220, 120, 120), (90, 130, 70)])))
    # stoops (stairs + railings) in front of the facade
    for sx, side in ((-2.0, 1), (2.0, -1)):
        for k in range(8):
            y = 1.6 - k * 0.2
            z = Zb - 0.3 - (7 - k) * 0.0 - k * 0.0
            zz = Zb - 0.4 - k * 0.32
            quad3(c, CAM, [(sx, y, zz), (sx + 1.5, y, zz), (sx + 1.5, y - 0.2, zz), (sx, y - 0.2, zz)], fogged((176, 150, 128), zz, FOG, 0, 18))
            quad3(c, CAM, [(sx, y, zz), (sx + 1.5, y, zz), (sx + 1.5, y, zz + 0.32), (sx, y, zz + 0.32)], fogged((206, 186, 164), zz, FOG, 0, 18))
        for rx in (sx, sx + 1.5):
            pts = [CAM.pt(rx, 2.5, Zb - 0.2), CAM.pt(rx, 1.0, Zb - 0.4 - 7 * 0.32)]
            line(c, pts, fogged((60, 50, 46), 6, FOG, 0, 20), w=5)
            for k in range(8):
                zz = Zb - 0.4 - k * 0.32
                a, b = CAM.pt(rx, 1.6 - k * 0.2, zz), CAM.pt(rx, 2.5 - k * 0.2 - 0.0, zz + 0.1)
                c.drawLine(*a, *b, stroke_paint(fogged((70, 60, 56), 6, FOG, 0, 20), 2.5))
    # sidewalk
    quad3(c, CAM, [(-30, 0, 1), (30, 0, 1), (30, 0, Zb), (-30, 0, Zb)], None,
          shader=lin(CAM.pt(0, 0, 1.2), CAM.pt(0, 0, Zb), [(206, 200, 194), (226, 222, 216)]))
    for k in range(8):
        Z = 1.5 + k * 0.9
        a, b = CAM.pt(-30, 0, Z), CAM.pt(30, 0, Z)
        c.drawLine(*a, *b, stroke_paint((190, 184, 178), 1.5, 140))
    fog_band(c, 700, 380, FOG, 120)


def dog_positions(t):
    """dogs mill around the walker; after the tug they run circles round him"""
    out = []
    run_t = max(0.0, t - T_RUN)
    spin = 2.6 * run_t + 1.2 * run_t * run_t      # radians travelled
    for i, (colr, kind, size, spot, a0) in enumerate(DOGS):
        if t < T_RUN:
            a = a0 + math.sin(t * 1.5 + i) * 0.08
            rx = 0.95 + 0.1 * (i % 2)
        else:
            a = a0 + spin * (1 + 0.04 * i)
            rx = lerp(1.0, 0.65, seg(t, T_RUN, DUR))
        X = MAN_X + math.cos(a) * rx
        Z = MAN_Z + math.sin(a) * 0.55
        facing = -1 if math.sin(a) > 0 else 1        # moving direction of increasing angle
        if t < T_RUN:
            facing = 1 if math.cos(a) < 0 else -1      # facing outward while waiting
        out.append((Z, X, i, facing, a))
    return out


def wrap_level(t):
    """0 = wrapped to the chest (as at the start), 1 = up to the eyes"""
    return seg(t, T_RUN, DUR - 0.3, lambda v: v)


def draw_man(c, t):
    s = CAM.p(MAN_X, 0, MAN_Z)[2]
    MAN.h = 1.8 * s
    gx, gy = CAM.pt(MAN_X, 0, MAN_Z)
    wob = math.sin(t * 8) * 4 * seg(t, T_RUN, T_RUN + 0.5)
    pose = stand(MAN, gx, gy, 'F', spread=0.02)
    pose['lean'] = wob
    pose['arm_r'] = {'sh': -2, 'el': 4}
    pose['arm_l'] = {'sh': 2, 'el': 4}
    pose['expr'] = 'sad' if t < T_TUG else 'shock'
    MAN.draw(c, pose)
    # leash wraps (stripes) from the knees up to the current level
    hh = MAN.h
    lvl = wrap_level(t)
    top = lerp(gy - hh * 0.72, gy - hh * 0.865, lvl)
    bot = gy - hh * 0.25
    c.save()
    c.translate(gx, gy); c.rotate(wob); c.translate(-gx, -gy)
    body = path_smooth([(gx - hh * 0.13, top), (gx + hh * 0.13, top), (gx + hh * 0.14, (top + bot) / 2), (gx + hh * 0.1, bot), (gx - hh * 0.1, bot), (gx - hh * 0.14, (top + bot) / 2)], tension=0.3)
    c.clipPath(body, skia.ClipOp.kIntersect, True)
    k = 0
    y = bot
    while y > top - 30:
        colr = LEASH[k % len(LEASH)]
        c.drawLine(gx - hh * 0.2, y + 14, gx + hh * 0.2, y - 10, stroke_paint(dark(colr, 0.4), 10))
        c.drawLine(gx - hh * 0.2, y + 14, gx + hh * 0.2, y - 10, stroke_paint(colr, 7))
        y -= 14
        k += 1
    c.restore()
    return gx, gy, top, hh


def draw_dogs(c, t, which, mstate):
    gx, gy, top, hh = mstate
    for Z, X, i, facing, a in which:
        colr, kind, size, spot, a0 = DOGS[i]
        s = CAM.p(X, 0, Z)[2]
        dx, dy = CAM.pt(X, 0, Z)
        run = seg(t, T_RUN - 0.1, T_RUN + 0.3)
        tilt = (-8 if facing > 0 else 8) * run * 0
        soft_shadow(c, dx, dy, s * size * 0.45, s * 0.04, a=60)
        col_pt = dog(c, dx, dy, s * size, colr, facing, phase=t * 3.2 + i * 0.3, kind=kind, run=max(run, 0.15), spot=spot,
                     collar=LEASH[i], ow=2)
        # leash to the man's wrapped middle (or his hands before the run)
        lvl_y = top + 20 if t > T_RUN else gy - hh * 0.45
        ax = gx + (hh * 0.12 if dx > gx else -hh * 0.12)
        mid = ((col_pt[0] + ax) / 2, (col_pt[1] + lvl_y) / 2 + 20)
        if i == 0 and T_TUG - 0.3 < t < T_RUN + 0.2:
            mid = HOOK.get('pt', mid)
        line(c, [col_pt, mid, (ax, lvl_y)], dark(LEASH[i], 0.2), w=4, smooth=True)


HOOK = {}


def draw_hero(c, t):
    proj = lambda X, Z: CAM.p(X, 0, Z)
    w = walk_depth(H_, t, proj, -1.0, 5.4, speed=1.7, step=0.26, dirz=-1, dx=-0.12)
    pose = depth_pose(H_, w, 1.86, 'F')
    r = pose['root']
    hh = H_.h
    sip = seg(t, 2.2, 2.55) * (1 - seg(t, 3.1, 3.5))
    pose['arm_l'] = {'target': (r[0] + hh * lerp(0.07, 0.035, sip), r[1] - hh * lerp(0.13, 0.26, sip)), 'grip': 'cup',
                     'prop': cup_prop(lerp(0, -20, sip)), 'wr': -170}
    pose['expr'] = 'sly'
    pose['head_tilt'] = -6 * sip
    act = seg(t, T_TUG - 0.4, T_TUG - 0.05) * (1 - seg(t, T_TUG + 0.25, T_TUG + 0.6))
    if act > 0:
        # the J handle hooks dog 0's leash and gives one tug
        d0 = [q for q in dog_positions(t) if q[2] == 0][0]
        dpt = CAM.pt(d0[1], 0.35, d0[0])
        man = CAM.pt(MAN_X, 0.8, MAN_Z)
        lp = ((dpt[0] + man[0]) / 2, (dpt[1] + man[1]) / 2 + 20)
        tug = math.sin(seg(t, T_TUG - 0.05, T_TUG + 0.2) * math.pi) * 40
        hook = (lerp(r[0] + hh * 0.2, lp[0] - tug, act), lerp(r[1] + hh * 0.3, lp[1] - tug * 0.3, act))
        HOOK['pt'] = hook
        hand = (r[0] + hh * lerp(0.1, 0.22, act) - tug * 0.5, r[1] + hh * lerp(0.0, -0.05, act))
        from s03 import hook_prop
        pose['arm_r'] = {'target': hand, 'grip': 'fist', 'prop': hook_prop(hook)}
        pose['face_yaw'] = 25
    else:
        HOOK.pop('pt', None)
        pose['arm_r'] = dict(pose['arm_r'], grip='fist', prop=umb_prop(3 * w['swing']))
    H_.draw(c, pose)


def draw(c, t):
    c.save()
    cam2d(c, t, DUR, 1.28, 1.34, 40, 60, cx=540, cy=1150)
    background(c, t)
    dp = dog_positions(t)
    back = [q for q in dp if q[0] > MAN_Z]
    front = [q for q in dp if q[0] <= MAN_Z]
    gx, gy = CAM.pt(MAN_X, 0, MAN_Z)
    s = CAM.p(MAN_X, 0, MAN_Z)[2]
    hh = 1.8 * s
    lvl = wrap_level(t)
    mstate = (gx, gy, lerp(gy - hh * 0.72, gy - hh * 0.865, lvl), hh)
    soft_shadow(c, gx, gy, hh * 0.12, hh * 0.02, a=70)
    draw_dogs(c, t, sorted(back, key=lambda q: -q[0]), mstate)
    draw_man(c, t)
    # hero is in front of everything (closer to camera), draw after the near dogs
    draw_dogs(c, t, sorted(front, key=lambda q: -q[0]), mstate)
    draw_hero(c, t)
    c.restore()
