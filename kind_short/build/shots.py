"""The shots. Usage:  python -I shots.py <shot number> <out dir> [first last]
env: KIND_RES=540x960  KIND_SPP=24  KIND_STEP=1
Each shot is built in an empty scene; local frame 1 = first frame of the shot."""
import sys, os, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
import common
from common import *
from anim import *
import sets

# (start second, end second)
TIMES = [(0.0, 3.0), (3.0, 7.0), (7.0, 10.8), (10.8, 14.6), (14.6, 18.4), (18.4, 22.2), (22.2, 26.0), (26.0, 29.8), (29.8, 33.6), (33.6, 46.0)]


def nframes(k):
    return int(round((TIMES[k][1] - TIMES[k][0]) * FPS))


def steps_events(res, t0, who='hero', n=None):
    ev = []
    for side, i, j, a, t in foot_contacts(res):
        if n is None or i < n:
            ev.append(dict(t=round(t0 + i / FPS, 3), kind='step', who=who, x=float(a[0])))
    return ev


# ------------------------------------------------------------------ 0 OPENING
def shot0(cam):
    N = nframes(0); ev = []
    info = sets.set_opening(); dx = info['door_x']
    hero = make_hero((dx, sets.WALL_Y - 0.38, 0))
    sp = WSPEED; bl = 0.4
    base = mocap.Sequence(FPS)
    base.add(WCLIP, start=0.55, end=1.25, speed=sp)                      # out of the doorway, toward the street
    base.add(WCLIP, start=1.25 - bl * sp, end=2.0, speed=sp, blend=bl, turn=45)   # turning right...
    base.add(WCLIP, start=2.0 - bl * sp, end=3.8, speed=sp, blend=bl, turn=49)    # ...and off along the street
    res = hero_apply(hero, base, N, (dx, sets.WALL_Y - 0.38), 0, sips=(34,))
    mocap.fix_floor(hero.arm, res)
    # left hand settles the mailbag on his hip as he steps out (hand on the prop: arm IK)
    bag = hero.props['bag']; tg = []
    for f in range(len(res.M)):
        bpy.context.scene.frame_set(res.frames[0] + f)
        tg.append(np.array(bag.matrix_world @ Vector((0.045, -0.06, 0.135 + 0.085))))
    reach(hero, res, 'Left', np.array(tg), 2, 20, t_in=6, t_out=9)
    head_turn(hero, res, 14, yaw=28, t_in=8, hold=6, t_out=10)       # eyes/head lead the turn to his left (+X)
    P = joints(res); hx = jpos(res, 'Hips', P)[:, 0]
    W = 4.4
    sets.stage_camera(cam, width=W, y_subject=0.6)
    # the slow drift follows him for the first second; he leaves the frame at ~2.8 s
    x_end = hx[min(80, len(hx) - 1)] + 0.25 - W / 2          # his body crosses the right edge at ~2.7 s
    print('shot0 hips x at 0/30/60/84:', hx[0], hx[30], hx[60], hx[84], 'y', jpos(res, 'Hips', P)[[0, 30, 60, 84], 1], 'cam x end', x_end)
    cam.location.x = x_end - 0.25
    drift(cam, N, dx=0.5)
    ev += steps_events(res, TIMES[0][0], n=N)
    ev += [dict(t=0.0, kind='door'), dict(t=34 / FPS + 0.35, kind='sip')]
    return dict(events=ev, chars=[(hero, res)])


# ------------------------------------------------------------------ 1 STROLLER
def shot1(cam):
    N = nframes(1); ev = []; t0 = TIMES[1][0]
    info = sets.set_stroller(); slope = info['slope']
    hero = make_hero((-3, -0.2, 0))
    FC = 60                                   # the foot stops the wheel on this frame (5.0 s = on the beat)
    res, k = plan_walk(hero, FC - 3, 'Left', 4.2, at_y=-0.20, foot_x=-0.1)
    side, c0, c1, ankle, toe = k
    # --- stroller: rolls diagonally down toward the street, its front wheel runs into the side of his planted boot
    st = make_stroller(); R = st['wheel_r']
    a = math.radians(-52); d = np.array([math.cos(a), math.sin(a), 0.0]); nrm = np.array([-d[1], d[0], 0.0])
    wheel_local = np.array([0.30, -0.24, 0.0])
    hit = (ankle * 0.45 + toe * 0.55) * [1, 1, 0] + np.array([0.0, 0.062, 0.0])     # outer (left) side of the boot
    rot = lambda v, ang: np.array([v[0] * math.cos(ang) - v[1] * math.sin(ang), v[0] * math.sin(ang) + v[1] * math.cos(ang), 0.0])
    S_hit = hit - d * (R * 0.55 + 0.02) - rot(wheel_local, a)
    f_hit = c0 + 3
    frames = np.arange(0, N + 1)
    locs, rots = [], []
    # after the stop: his left leg swings through and the knee nudges the front round; it comes to
    # rest with the front wheels against the planter, across the slope
    f_knee = c1 + 2
    planter = info['planter']
    a_end = math.radians(-12)
    S_end = S_hit + np.array([0.30, 0.10, 0.0])
    px = (S_end + rot(np.array([0.30, 0.0, 0.0]), a_end))[0] + R + 0.02 + 0.45       # planter just beyond the front wheels
    planter.location = (px, S_end[1] + 0.02, 0)
    for f in frames:
        if f <= f_hit:
            tt = (f_hit - f) / FPS                      # seconds before the hit; speeding up downhill
            dist = 1.05 * tt - 0.14 * tt * tt
            p = S_hit - d * dist; ang = a
            if f > f_hit - 1: pass
        elif f <= f_knee:
            k2 = (f - f_hit) / 5.0                      # the weight rocks back a little and settles
            p = S_hit - d * 0.022 * math.sin(min(k2, 1.0) * math.pi) * (1 if k2 < 1 else 0); ang = a
        else:
            w = 1 - (1 - min(1.0, (f - f_knee) / 16.0)) ** 2.4          # pushed: fast then settling
            p = S_hit + (S_end - S_hit) * w; ang = a + (a_end - a) * w
        locs.append(tuple(p)); rots.append((0, 0, ang))
    bake(st, frames + 1, locs, rots)
    # --- the dad: bent right down doing up his shoe, back to the stroller; then he straightens,
    #     turns, and walks after it with both hands on his head
    dad = make_person('Dad', (-1.55, 1.0, 0))
    f_see = 74
    b = mocap.Sequence(FPS)
    b.add('pick_up_box', start=1.96, end=2.24, speed=0.28 / (f_see / FPS))        # bent over the shoe (slow, alive)
    b.add('pick_up_box', start=2.24, end=2.62, blend=0.15)                         # straightens up
    b.add('walk_frustrated_2', start=11.65, end=13.3, blend=0.4, turn=70, hold=1.0)   # turns round, hands to his head
    rd = mocap.apply(dad.arm, b, start_frame=1, at=(-1.55, 1.0), heading=-90)
    # (his hands come down to the shoe in the clip itself; forcing them lower put the forearms through the thighs)
    W = 4.8
    sets.stage_camera(cam, width=W, y_subject=0.2)
    cam.rotation_euler = (Matrix.Rotation(math.pi / 2, 3, 'X') @ Matrix.Rotation(math.radians(slope), 3, 'Z')).to_euler()
    drift(cam, N, dx=0.5)
    ev += steps_events(res, t0, n=N)
    ev += [dict(t=t0, kind='stroller_roll', dur=f_hit / FPS), dict(t=t0 + f_hit / FPS, kind='stroller_stop'),
           dict(t=t0 + f_knee / FPS, kind='stroller_nudge'), dict(t=t0 + (f_see + 22) / FPS, kind='gasp')]
    return dict(events=ev, chars=[(hero, res), (dad, rd)], props=[st])


# ------------------------------------------------------------------ 2 APPLES (top-down)
def shot2(cam):
    N = nframes(2); ev = []; t0 = TIMES[2][0]
    sets.set_apples()
    FC = 75                                    # 9.5 s: the apples land in his bag
    yb = 0.62                                  # line of the paper bag / the swung-out mailbag
    hero_y = yb - 0.45
    # --- shopper: standing with the bag in both arms (carry pose from the box clip), facing the street
    sh = make_person('Shopper', (0.15, yb + 0.36, 0))
    b = mocap.Sequence(FPS); b.add('idle_standing', start=0.8, end=0.8 + (N + 30) / FPS)
    seq = Layered(b).layer(held('pick_up_box', 3.0), BOTH_ARMS, 1.0)
    rs = person_apply(sh, seq, (0.15, yb + 0.36), 0)
    head_turn(sh, rs, 4, pitch=28, t_in=5, hold=FC + 14, t_out=8)             # staring down at the bag...
    head_turn(sh, rs, FC + 30, yaw=62, pitch=-6, t_in=9, hold=None)           # ...then round after him, frozen
    P = joints(rs); mid = (jpos(rs, 'LeftHand', P)[5] + jpos(rs, 'RightHand', P)[5]) / 2
    bag = make_paper_bag(False); torn = make_paper_bag(True)
    bpy.context.scene.frame_set(6)
    for o in (bag, torn):
        o.location = (mid[0], mid[1] - 0.02, mid[2] - 0.05); o.rotation_euler = (math.radians(-6), 0, 0)
    off = follow_bone(bag, sh, 'Spine2', 1, N + 1, ref_frame=6)
    follow_bone(torn, sh, 'Spine2', 1, N + 1, offset=off)
    show(bag, 1, True); show(torn, 1, False); show(bag, 3, False); show(torn, 3, True)      # it rips right at the start
    # --- hero: his mailbag passes under the torn bag on frame FC
    hero = make_hero((-3, hero_y, 0))
    res, _ = plan_walk(hero, None, None, 4.2, at_y=hero_y, x_at=(FC, mid[0] - 0.02))
    mb = hero.props['bag']; hinge = hero.props['flap_hinge']
    # the flap is thrown open and the bag swung out on its strap, under the falling apples; then tipped
    key(hinge, FC - 16, rot=(0, 0, 0)); key(hinge, FC - 8, rot=(0, math.radians(-150), 0))
    key(hinge, FC + 22, rot=(0, math.radians(-150), 0)); key(hinge, FC + 32, rot=(0, 0, 0))
    base_loc = mb.location.copy(); base_rot = mb.rotation_euler.copy(); par_inv = mb.matrix_parent_inverse.copy()
    mb.delta_location = (0, 0, 0)
    def bagkey(f, out, tilt):
        mb.delta_location = Vector((0, 0, 0)); bpy.context.view_layer.update()
        # outward = the character's left; work in the bag's own axes (x = outward)
        mb.delta_location = mb.matrix_basis.to_3x3() @ Vector((out, 0, out * 0.25)) if False else Vector((0, 0, 0))
    # swing-out as an extra offset along the bag's local x (outward) and a tilt about its local y
    import mathutils
    L0 = mb.matrix_local.copy()
    def setbag(f, out, tilt):
        mb.matrix_local = L0 @ Matrix.Translation((out, 0, out * 0.3)) @ Matrix.Rotation(math.radians(tilt), 4, 'Y')
        mb.keyframe_insert('location', frame=f); mb.keyframe_insert('rotation_euler', frame=f)
    setbag(FC - 16, 0, 0); setbag(FC - 6, 0.20, -8); setbag(FC + 4, 0.20, -8); setbag(FC + 12, 0.22, 55); setbag(FC + 18, 0.20, 55); setbag(FC + 30, 0, 0)
    # left hand on the bag while he does it
    tg = []
    for f in range(len(res.M)):
        bpy.context.scene.frame_set(res.frames[0] + f)
        tg.append(np.array(mb.matrix_world @ Vector((0.03, -0.16, 0.135 + 0.07))))
    reach(hero, res, 'Left', np.array(tg), FC - 12, FC + 22, t_in=7, t_out=9)
    # --- apples
    apple = load_apple(); apple.hide_render = True; apple.location = (0, 0, -5); apple.scale = (1.25, 1.25, 1.25)
    rng = np.random.default_rng(4)
    bpy.context.scene.frame_set(8); bot = np.array(torn.matrix_world.translation)
    apples = []
    # three get away: fall, bounce and roll off across the pavement
    for i, (f0, vel) in enumerate(((3, (-0.5, -0.9, 0.2)), (12, (0.7, -0.6, 0.1)), (24, (-0.15, -1.3, 0.0)))):
        a = copy_obj(apple, f'apple_loose{i}'); a.hide_render = False
        path = ballistic(bot + [rng.uniform(-0.05, 0.05), -0.02, -0.03], vel, N + 2 - f0, floor=0.051, bounce=0.38, roll=0.985)
        spin = np.cumsum(np.linalg.norm(np.diff(path, axis=0, prepend=path[:1]), axis=1)) / 0.041
        bake(a, np.arange(f0, N + 2), [tuple(q) for q in path], [(sp_ * 0.7, sp_ * 0.5, i) for sp_ in spin])
        for f in range(1, f0):
            a.location = tuple(path[0] + [0, 0, 0.12]); a.keyframe_insert('location', frame=f)
        ev.append(dict(t=t0 + (f0 + 14) / FPS, kind='apple_thud'))
        apples.append(a)
    # three drop into the open mailbag, ride along, and are tipped back into his arms
    bpy.context.scene.frame_set(FC + 40); chest = sh.arm.matrix_world @ sh.arm.pose.bones[common._bone(sh.arm, 'Spine2')].matrix
    for i in range(3):
        a = copy_obj(apple, f'apple_saved{i}'); a.hide_render = False
        fd = FC - 5 + i * 3                               # leaves the torn bag
        fl = fd + 5                                       # lands in the mailbag
        ft = FC + 12 + i * 2                              # tipped out
        fa = ft + 7                                       # lands back in his arms
        slot = Vector((0.0, -0.10 + i * 0.10, 0.02))      # where it sits in the mailbag
        rest = Vector((-0.09 + i * 0.09, 0.0, 0.0))       # where it ends up on the shopper's forearms
        for f in range(1, N + 2):
            bpy.context.scene.frame_set(f)
            pb_now = np.array(torn.matrix_world.translation) + [(-0.06 + i * 0.06), -0.01, 0.10]
            in_bag = np.array(mb.matrix_world @ slot)
            arms = np.array(torn.matrix_world.translation) + [rest[0], -0.02, 0.33]
            if f <= fd: p = pb_now
            elif f <= fl:
                w = (f - fd) / (fl - fd); p = pb_now + (in_bag - pb_now) * w; p[2] = pb_now[2] + (in_bag[2] - pb_now[2]) * w * w
            elif f <= ft: p = in_bag
            elif f <= fa:
                w = (f - ft) / (fa - ft); p = in_bag + (arms - in_bag) * w; p[2] += 0.10 * math.sin(w * math.pi)
            else: p = arms
            a.location = tuple(p); a.keyframe_insert('location', frame=f)
        ev.append(dict(t=t0 + fl / FPS, kind='apple_catch'))
    # --- camera: straight down, the hero crosses left to right; a slow turn keeps it alive
    scn = bpy.context.scene; asp = scn.render.resolution_x / scn.render.resolution_y
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36; cam.data.lens = 35; cam.data.shift_y = 0
    W = 3.3; h = W / (2 * math.tan(math.atan(18 * asp / 35)))
    cam.location = (mid[0] - 0.05, 0.50, h)
    cam.rotation_euler = (0, 0, math.radians(-2.5)); cam.keyframe_insert('rotation_euler', frame=1)
    cam.rotation_euler = (0, 0, math.radians(2.5)); cam.keyframe_insert('rotation_euler', frame=N)
    drift(cam, N, dx=0.3)
    for fc in cam.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    ev += steps_events(res, t0, n=N)
    ev += [dict(t=t0 + 2 / FPS, kind='paper_rip'), dict(t=t0 + (FC + 16) / FPS, kind='apple_catch'), dict(t=t0 + (FC + 28) / FPS, kind='gasp')]
    return dict(events=ev, chars=[(hero, res), (sh, rs)])


# ------------------------------------------------------------------ 3 LADDER
def shot3(cam):
    N = nframes(3); ev = []; t0 = TIMES[3][0]
    info = sets.set_ladder(); wall_y = info['wall_y']
    FC = 66                                    # 13.0 s: his hand meets the ladder
    lx = 0.25; L = 3.9; by = wall_y - 0.42
    lean = -math.atan((wall_y - by) / (L * 0.97))           # resting against the wall
    lad = make_ladder(L, shelf_side=-1); lad.location = (lx, by, 0)
    hero_y = by - 0.80
    # --- the painter stands high on a rung, facing the wall (built with the ladder upright, then he rides it)
    zr = lad['rungs'][7]
    pa = make_person('Painter', (lx, by - 0.17, zr + 0.017))
    b = mocap.Sequence(FPS); b.add('idle_standing', start=0.8, end=0.8 + (N + 20) / FPS)
    flail = mocap.Sequence(FPS); flail.add('cheer', start=0.95, end=1.75)
    nfl = FC + 6
    idx = 12 + 11 * np.sin(np.arange(N + 40) / 30 * 2 * math.pi * 1.6)          # arms windmilling up/out and back
    wgt = 1 - ease((np.arange(N + 40) - nfl) / 8.0)
    seq = Layered(b).layer(flail, BOTH_ARMS, wgt, index=idx)
    rp = mocap.apply(pa.arm, seq, start_frame=1, at=(lx, by - 0.17), heading=180, floor_z=zr + 0.017)
    mocap.fix_floor(pa.arm, rp)
    zc = zr + 1.62
    for sd, sx in (('Left', -1), ('Right', 1)):            # afterwards he clings on: both hands gripping the rails
        reach(pa, rp, sd, np.array([lx + sx * 0.235, by - 0.06, zc]), nfl + 4, N + 40, t_in=7, t_out=5)
    head_turn(pa, rp, FC + 36, yaw=-55, pitch=30, t_in=14, hold=None)        # ...then slowly peeks down after him
    mw = pa.root.matrix_world.copy(); pa.root.parent = lad; pa.root.matrix_world = mw
    # --- the ladder is sliding sideways along the wall, toward the left; shoved back upright; knocks and settles
    T1 = -15.0; push = 10
    def tilt(f):
        if f <= FC: return -3.0 + (T1 + 3.0) * (f / FC) ** 1.7
        k = (f - FC) / push
        if k <= 1: return T1 * (1 - ease(k))
        return 1.6 * math.exp(-(k - 1) * 2.0) * math.sin((k - 1) * 3.6)
    bake(lad, np.arange(1, N + 3), None, [(lean, math.radians(tilt(f)), 0) for f in range(0, N + 2)])
    # paint bucket on the shelf (on the left rail): slides out to the edge as the ladder tips, nudged back
    bk = make_ladder_bucket(); bk.parent = lad
    sx_, sy_, sz_ = lad['shelf']; f_n = FC - 5
    for f in range(0, N + 2):
        x = -0.10 * ease(f / (f_n - 6)) ** 1.5 if f <= f_n else -0.10 * (1 - ease((f - f_n) / 5.0))
        bk.location = (sx_ + x, sy_, sz_); bk.keyframe_insert('location', frame=f + 1)
    # --- hero: left hand nudges the bucket back, then straight-arms the rail upright as he walks past
    hero = make_hero((-3, hero_y, 0))
    bpy.context.scene.frame_set(FC + 1)
    rail0 = np.array(lad.matrix_world @ Vector((-lad['width'] / 2 - 0.03, -0.045, 1.50)))
    res, _ = plan_walk(hero, None, None, 4.2, at_y=hero_y, x_at=(FC, rail0[0] - 0.30))
    tg = []
    for f in range(len(res.M)):
        fr = res.frames[0] + f; bpy.context.scene.frame_set(fr)
        pb_ = np.array(bk.matrix_world @ Vector((-0.125, -0.02, 0.13)))
        pr = np.array(lad.matrix_world @ Vector((-lad['width'] / 2 - 0.035, -0.05, 1.50)))
        w = ease((f - (FC - 4)) / 4.0)
        tg.append(pb_ * (1 - w) + pr * w)
    reach(hero, res, 'Left', np.array(tg), f_n - 1, FC + push, t_in=8, t_out=9)
    head_turn(hero, res, FC - 16, yaw=14, t_in=6, hold=12, t_out=8)           # the small glance
    W = 4.6
    sets.stage_camera(cam, width=W, y_subject=0.5, lift=0.26)
    cam.location.x = 0.25
    drift(cam, N, dx=0.45)
    ev += steps_events(res, t0, n=N)
    ev += [dict(t=t0, kind='creak', dur=FC / FPS), dict(t=t0 + (FC + push) / FPS, kind='ladder_thunk'), dict(t=t0 + f_n / FPS, kind='bucket'),
           dict(t=t0 + 0.3, kind='yelp'), dict(t=t0 + (FC + 26) / FPS, kind='phew')]
    return dict(events=ev, chars=[(hero, res), (pa, rp)], obstacles=[lad])


# ------------------------------------------------------------------ 4 CART
def shot4(cam):
    N = nframes(4); ev = []; t0 = TIMES[4][0]
    info = sets.set_fruit(); cart = info['cart']
    FC = 72                                    # 17.0 s: the wheel meets his boot
    hero_y = -0.25
    hero = make_hero((-3, hero_y, 0))
    res, k = plan_walk(hero, FC - 2, 'Right', 4.2, at_y=hero_y, foot_x=-0.75)
    side, c0, c1, ankle, toe = k
    # --- the cart: runs in from the left on a slant; its front wheel is pinned by the outside of his planted boot,
    #     the cart swings round that wheel, and when he lifts the foot it rolls on to stop beside the stand
    rot = lambda v, ang: np.array([v[0] * math.cos(ang) - v[1] * math.sin(ang), v[0] * math.sin(ang) + v[1] * math.cos(ang), 0.0])
    a0 = math.radians(32); d = np.array([math.cos(a0), math.sin(a0), 0.0])
    wl = np.array([0.28, 0.25, 0.0])                               # front-left wheel
    pin = (ankle * 0.6 + toe * 0.4) * [1, 1, 0] + np.array([0.0, -0.062 - 0.035, 0.0])      # wheel centre beside the boot
    f_hit = c0 + 2; f_lift = c1 + 3
    # stopped: the tail kicks out a little round the pinned wheel. As he lifts the foot, the cart is
    # released and curves round BEHIND him, across to the stand, where it rolls to a stop.
    a1 = a0 + math.radians(16); a2 = math.radians(98)
    S1 = pin - rot(wl, a1)
    S_end = np.array([pin[0] + 0.02, 1.02, 0.0])
    ctrl = S1 + np.array([math.cos(a1), math.sin(a1), 0.0]) * 0.30
    locs, rots = [], []
    for f in range(0, N + 2):
        if f <= f_hit:
            tt = (f_hit - f) / FPS; ang = a0
            p = pin - rot(wl, a0) - d * (1.55 * tt)
        elif f <= f_lift:
            w = 1 - (1 - min(1.0, (f - f_hit) / 7.0)) ** 2.0
            ang = a0 + (a1 - a0) * w; p = pin - rot(wl, ang)
        else:
            w = 1 - (1 - min(1.0, (f - f_lift) / 30.0)) ** 2.4
            p = (1 - w) ** 2 * S1 + 2 * (1 - w) * w * ctrl + w * w * S_end
            ang = a1 + (a2 - a1) * min(1.0, w * 1.6)
        locs.append(tuple(p)); rots.append((0, 0, ang))
    bake(cart, np.arange(1, N + 3), locs, rots)
    # --- the owner in front of his stand: sees it coming, throws his arms up; afterwards lowers them and stares
    ow = make_person('FruitMan', (0.75, 0.55, 0))
    b = mocap.Sequence(FPS)
    b.add('idle_standing', start=4.0, end=5.0)
    b.add('cheer', start=0.9, end=1.5, blend=0.25, hold=(f_hit - 30 - 18 + 8) / FPS)          # arms up... and held up, frozen in alarm
    b.add('cheer', start=1.5, end=2.5, blend=0.3)                                         # arms come down
    b.add('idle_standing', start=2.0, end=4.0, blend=0.4)
    ro = person_apply(ow, b, (0.75, 0.55), -75)
    head_turn(ow, ro, f_hit + 22, yaw=35, pitch=12, t_in=10, hold=16, t_out=8)        # stares at the parked cart
    head_turn(ow, ro, f_hit + 50, yaw=-60, t_in=9, hold=None)                         # ...then after him
    W = 4.6
    sets.stage_camera(cam, width=W, y_subject=0.0)
    cam.location.x = -0.35
    drift(cam, N, dx=0.45)
    ev += steps_events(res, t0, n=N)
    ev += [dict(t=t0 + 0.2, kind='cart_roll', dur=f_hit / FPS - 0.2), dict(t=t0 + f_hit / FPS, kind='cart_clank'),
           dict(t=t0 + f_lift / FPS, kind='cart_roll', dur=0.8), dict(t=t0 + 0.75, kind='yelp'), dict(t=t0 + (f_hit + 30) / FPS, kind='phew')]
    return dict(events=ev, chars=[(hero, res), (ow, ro)], obstacles=[cart])


# ------------------------------------------------------------------ 5 HAT (ground level)
def shot5(cam):
    N = nframes(5); ev = []; t0 = TIMES[5][0]
    sets.set_hat()
    hero_y = -0.55
    hero = make_hero((-3, hero_y, 0))
    # the hero's stoop is one mocap clip: walk up, bend and pick something up, walk on (CMU 143_11)
    def mk(at, hd):
        b = mocap.Sequence(FPS); b.add('pick_up_box', start=0.12, end=3.85, speed=1.02)
        return hero_apply(hero, b, N + 30, at, hd)
    r0 = mk((0, hero_y), 90)
    P0 = joints(r0); lh = jpos(r0, 'LeftHand', P0)
    f_bend = int(np.argmin(lh[30:90, 2])) + 30
    cs = [q for q in foot_contacts(r0, P0) if q[1] < f_bend - 3]
    k = cs[-1]                                              # the last step before the bend comes down on the brim
    hips_b = jpos(r0, 'Hips', P0)[f_bend]
    res = mk((0.15 - k[4][0], hero_y), 90)
    mocap.fix_floor(hero.arm, res)
    P = joints(res); wr_r = jpos(res, 'RightHand', P)
    reach(hero, res, 'Right', wr_r + np.array([0.16, -0.10, 0.10]), f_bend - 10, f_bend + 10, t_in=8, t_out=9)   # thermos held clear of his knee
    P = joints(res); k = [q for q in foot_contacts(res, P) if q[1] < f_bend - 3][-1]
    side, c0, c1, ankle, toe = k
    f_stomp = c0 + 2
    H = np.array([toe[0] + 0.07, toe[1] + 0.19, 0.0])        # hat centre: its brim is under the toe of that boot
    # --- the musician, his open case, his guitar against the wall
    case = make_guitar_case(); case.location = (H[0] + 0.45, H[1] + 0.62, 0); case.rotation_euler = (0, 0, math.radians(8))
    mu = make_person('Musician', (H[0] + 0.55, H[1] + 1.45, 0))
    hat = mu.props['hat']; bpy.context.view_layer.update(); mwh = hat.matrix_world.copy(); hat.parent = None; hat.matrix_world = mwh
    f_up = f_bend + 26
    b = mocap.Sequence(FPS)
    b.add('pick_up_box', start=1.78, end=2.12, speed=0.34 / (f_up / FPS))          # bent forward, reaching after it
    b.add('pick_up_box', start=2.12, end=2.7, blend=0.15)                           # straightens up
    b.add('idle_standing', start=2.0, end=5.0, blend=0.4)
    rm = person_apply(mu, b, (H[0] + 0.55, H[1] + 1.45), -12)
    mocap.nod(mu.arm, rm, 1 + f_up + 22, count=1, deg=34, cycle=0.9)             # the little bow to his back
    g = make_guitar(); g.location = (H[0] + 1.75, sets.WALL_Y - 0.16, 0.26); g.rotation_euler = (math.radians(-9), 0, 0)
    # --- the hat: blown along the ground toward the street, stopped by the boot, scooped up, dropped in the case
    bpy.context.scene.frame_set(1)
    hat.rotation_euler = (0, 0, 0)
    lo, hi = world_bounds([hat]); hz = hat.location.z - lo[2]              # origin height above its lowest point
    start = np.array([case.location.x + 0.25, case.location.y + 0.45, 0.0])
    f_grab = f_bend; f_drop = f_bend + 9
    top_z = case['top_z']
    drop = np.array([case.location.x - 0.18, case.location.y - 0.02, top_z])
    hand = bone_track(hero, 'LeftHand', range(1, N + 2))
    grip = Vector((0, 0.10, 0))
    for f in range(1, N + 2):
        i = f - 1
        if i <= f_stomp:
            w = (i / f_stomp); w = 1 - (1 - w) ** 1.6                      # skidding and tumbling, slowing
            p = start + (H - start) * w; p[2] = hz + 0.05 * abs(math.sin(w * math.pi * 3)) * (1 - w)
            r = (0.35 * math.sin(w * 9) * (1 - w), 0.3 * math.sin(w * 7 + 1) * (1 - w), w * 5.2)
        elif i < f_grab - 3:
            p = H + [0, 0, hz]; r = (0, 0, 5.2)
        elif i <= f_drop:
            w = ease((i - (f_grab - 3)) / 4.0)
            hp = np.array(hand[i] @ grip); hp[2] = max(hp[2] - 0.02, hz)
            p = (H + [0, 0, hz]) * (1 - w) + hp * w
            w2 = ease((i - (f_drop - 4)) / 4.0); p = p * (1 - w2) + (drop + [0, 0, hz]) * w2
            r = (0, 0, 5.2)
        else:
            p = drop + [0, 0, hz]; r = (0, 0, 5.2)
        hat.location = tuple(p); hat.rotation_euler = r
        hat.keyframe_insert('location', frame=f); hat.keyframe_insert('rotation_euler', frame=f)
    # left hand: onto the crown of the hat, across to the case, away (hand on the prop)
    tg = np.array([np.array(hat.matrix_world.translation) for _ in range(1)])
    track = []
    for f in range(1, len(res.M) + 1):
        bpy.context.scene.frame_set(min(f, N + 1)); track.append(np.array(hat.matrix_world.translation) + [0, -0.02, 0.13])
    reach(hero, res, 'Left', np.array(track), f_grab - 2, f_drop, t_in=7, t_out=8)
    # coins skitter along with it and stop
    rng = np.random.default_rng(3)
    for j in range(5):
        cn = make_coin()
        e = H + [rng.uniform(-0.45, 0.5), rng.uniform(-0.35, 0.25), 0]; s0 = start + [rng.uniform(-0.2, 0.2), rng.uniform(-0.1, 0.1), 0]
        for f in range(1, N + 2):
            w = min(1.0, (f - 1) / (f_stomp + 6 + j * 3)); w = 1 - (1 - w) ** 2
            p = s0 + (e - s0) * w
            cn.location = (p[0], p[1], 0.002 + 0.012 * abs(math.sin(w * 14 + j)) * (1 - w)); cn.keyframe_insert('location', frame=f)
        ev.append(dict(t=t0 + 0.2 + j * 0.17, kind='coin'))
    # --- camera almost on the pavement, the boot lands huge in the foreground
    cam.data.sensor_fit = 'AUTO'; cam.data.shift_y = 0
    look_at(cam, (H[0] - 0.05, H[1] - 1.05, 0.085), (H[0] + 0.25, H[1] + 1.2, 0.80), 15)
    drift(cam, N, dx=0.16)
    ev += steps_events(res, t0, n=N)
    ev += [dict(t=t0, kind='wind', dur=1.6), dict(t=t0 + f_stomp / FPS, kind='stomp'), dict(t=t0 + f_drop / FPS, kind='hat_drop'),
           dict(t=t0 + (f_up + 24) / FPS, kind='phew')]
    return dict(events=ev, chars=[(hero, res), (mu, rm)])


# ------------------------------------------------------------------ 6 GLASS
def shot6(cam):
    N = nframes(6); ev = []; t0 = TIMES[6][0]
    sets.set_cafe()
    FC = 69                                    # 24.5 s: the glass lands in his hand
    hero_y = -0.35
    xw, yw = 0.25, hero_y + 0.98
    # --- waiter: carries the tray on his right hand (drink_coffee carry pose), swings round toward the street
    wa = make_person('Waiter', (xw, yw, 0))
    f_turn = FC - 30
    b = mocap.Sequence(FPS)
    b.add('idle_standing', start=3.5, end=3.5 + (f_turn + 9) / FPS)
    b.add('idle_standing', start=1.0, end=1.0 + (FC + 34 - f_turn) / FPS, blend=0.6, turn=80)         # turns with the tray
    b.add('idle_standing', start=2.5, end=5.5, blend=0.55, turn=88)                                   # spins round to look after him
    seq = Layered(b).layer(drink_seq(), RARM, 1.0, index=np.zeros(N + 60))
    rw = person_apply(wa, seq, (xw, yw), -80)
    curl_fingers(wa, 'Right', 0.25, 0.3)
    tray = make_tray()
    bpy.context.scene.frame_set(1)
    hm = pb_matrix(wa, 'RightHand'); hp = hm.translation
    fwd = Vector((math.sin(math.radians(-80)) * -1, -math.cos(math.radians(-80)), 0))
    tray.location = (hp[0], hp[1], hp[2] + 0.055); 
    bpy.context.view_layer.update()
    # centre the tray a little ahead of the hand, in the direction he faces
    P = joints(rw); face = jpos(rw, 'RightHand', P)[0] - jpos(rw, 'RightArm', P)[0]; face[2] = 0; face /= np.linalg.norm(face)
    tray.location = (hp[0] + face[0] * 0.07, hp[1] + face[1] * 0.07, hp[2] + 0.06)
    off = follow_bone(tray, wa, 'RightHand', 1, N + 1, ref_frame=1)
    g1 = make_glass(True, (1.0, 0.55, 0.05)); g2 = make_glass(False, (0.75, 0.1, 0.15))
    tz = tray['top_z']
    # the small glass stays put; the tall one slides to the rim as he turns, tips off, is caught and put back
    track_t = bone_track(wa, 'RightHand', range(1, N + 2))
    tm = [m @ off for m in track_t]
    for f in range(1, N + 2):
        g2.matrix_world = tm[f - 1] @ Matrix.Translation((0.07, 0.06, tz)); g2.keyframe_insert('location', frame=f); g2.keyframe_insert('rotation_euler', frame=f)
    f_off = FC - 7
    hand = bone_track(hero_dummy := None, None, []) if False else None
    hero = make_hero((-3, hero_y, 0))
    bpy.context.scene.frame_set(FC + 1); tpos = np.array(tm[FC].translation)
    res, _ = plan_walk(hero, None, None, 4.2, at_y=hero_y, x_at=(FC, tpos[0] - 0.40), sips=(FC + 24,))
    # where the tall glass goes: on the tray -> sliding to the street-side rim -> falling -> in his hand -> back on the tray
    street = Vector((0, -1, 0))
    def on_tray(f, r):           # r metres from the tray centre toward the street
        m = tm[f - 1]; c = m @ Vector((0, 0, tz)); return np.array(c) + np.array(street) * r
    p_edge = on_tray(f_off, 0.20)
    catch = np.array([p_edge[0] + 0.02, p_edge[1] - 0.06, 0.93])
    f_put = FC + 9
    gp = []
    for f in range(1, N + 2):
        i = f - 1
        if i <= f_turn + 4: p = on_tray(f, -0.05); tip = 0
        elif i <= f_off:
            w = ease((i - f_turn - 4) / (f_off - f_turn - 4)); p = on_tray(f, -0.05 + 0.25 * w); tip = 0
        elif i <= FC:
            w = (i - f_off) / (FC - f_off); p = p_edge + (catch - p_edge) * w; p[2] = p_edge[2] + (catch[2] - p_edge[2]) * w * w; tip = 0.5 * w
        elif i <= f_put:
            w = ease((i - FC) / (f_put - FC)); q = on_tray(f, 0.02); p = catch + (q - catch) * w; p[2] += 0.05 * math.sin(w * math.pi); tip = 0.5 * (1 - w)
        else: p = on_tray(f, 0.02); tip = 0
        gp.append(p)
        g1.location = tuple(p); g1.rotation_euler = (tip, 0, 0)
        g1.keyframe_insert('location', frame=f); g1.keyframe_insert('rotation_euler', frame=f)
    gp = np.array(gp + [gp[-1]] * 60)
    tgt = gp[:len(res.M)] + np.array([0.0, -0.045, 0.02])            # his wrist just street-side of the glass
    reach(hero, res, 'Left', tgt, FC - 2, f_put, t_in=8, t_out=9)
    head_turn(wa, rw, FC + 4, pitch=30, yaw=-15, t_in=7, hold=18, t_out=8)        # stares at the tray, at the glass
    W = 4.6
    sets.stage_camera(cam, width=W, y_subject=0.0)
    cam.location.x = xw - 0.1
    drift(cam, N, dx=-0.45)
    ev += steps_events(res, t0, n=N)
    ev += [dict(t=t0 + f_off / FPS, kind='glass_slide'), dict(t=t0 + FC / FPS, kind='ting'), dict(t=t0 + f_put / FPS, kind='ting2'),
           dict(t=t0 + (FC + 24) / FPS + 0.35, kind='sip'), dict(t=t0 + (FC + 30) / FPS, kind='gasp')]
    return dict(events=ev, chars=[(hero, res), (wa, rw)])


# ------------------------------------------------------------------ 7 KITE (straight up)
def shot7(cam):
    N = nframes(7); ev = []; t0 = TIMES[7][0]
    sets.set_kite()
    FC = 60                                    # 28.0 s: the flick
    cx, cy = 0.0, 0.0                          # camera on the ground
    hero_y = cy - 0.62
    tree = make_tree(seed=8, trunk_h=3.0, crown_r=2.2); tree.location = (cx - 0.55, cy + 0.25, 0)
    bark = mat('bark', (0.32, 0.22, 0.14), 0.9)
    tip = np.array([cx + 0.10, hero_y + 0.30, 2.42])
    tb = np.array([tree.location.x, tree.location.y, 2.05])
    br = tube('kite_branch', [tuple(tb), tuple(tb * 0.5 + tip * 0.5 + [0, 0, 0.16]), tuple(tip)], 0.03, bark, seg=8)
    twig = bpy.data.objects.new('twig_piv', None); link(twig); twig.location = tuple(tip)
    leaf = sphere('twig_leaves', (0, 0.05, 0.12), 0.22, mat('leaf_b', (0.28, 0.60, 0.18), 0.85), twig, seg=12, scale=(1, 1, 0.7))
    kite = make_kite(); 
    k0 = tip + [0.12, -0.05, 0.10]
    # --- hero: reaches into the bag for the rolled newspaper, flicks the branch without looking up, puts it back
    hero = make_hero((-3, hero_y, 0))
    res, _ = plan_walk(hero, None, None, 4.2, at_y=hero_y, x_at=(FC, tip[0] - 0.12))
    mb = hero.props['bag']
    tr = []
    for f in range(len(res.M)):
        bpy.context.scene.frame_set(res.frames[0] + f)
        tr.append(np.array(mb.matrix_world @ Vector((0.0, -0.10, 0.135 + 0.10))))
    tr = np.array(tr); F = len(res.M); t = np.arange(F)
    sh = jpos(res, 'LeftArm')
    up = sh + np.array([0.10, 0.06, 0.50])                      # arm up over his shoulder
    up[:, 0] = np.clip(up[:, 0], None, tip[0] - 0.02)
    w = ease((t - (FC - 13)) / 10.0) * (1 - ease((t - (FC + 4)) / 14.0))
    tgt = tr * (1 - w[:, None]) + up * w[:, None]
    tgt[:, 0] += 0.22 * 4 * w * (1 - w); tgt[:, 1] += 0.10 * 4 * w * (1 - w)        # swings out in front, never across his chest
    reach(hero, res, 'Left', tgt, FC - 26, FC + 30, t_in=8, t_out=9)
    paper = make_newspaper()
    P = joints(res); el = jpos(res, 'LeftForeArm', P); wr = jpos(res, 'LeftHand', P)
    for f in range(1, N + 2):
        i = f - 1; d = wr[i] - el[i]; d /= np.linalg.norm(d)
        q = Vector(d).to_track_quat('Z', 'Y')
        flick = 0.5 * math.sin(np.clip((i - (FC - 3)) / 6.0, 0, 1) * math.pi)       # the wrist snap
        paper.matrix_world = Matrix.Translation(Vector(wr[i] + d * 0.02)) @ q.to_matrix().to_4x4() @ Matrix.Rotation(-flick, 4, 'Y')
        paper.keyframe_insert('location', frame=f); paper.keyframe_insert('rotation_euler', frame=f)
    show(paper, 1, False); show(paper, FC - 17, True); show(paper, FC + 27, False)
    # --- the branch shivers, the kite pops free and sails off into the sky
    for f in range(1, N + 2):
        i = f - 1; a = 0.0 if i < FC else 0.35 * math.exp(-(i - FC) / 7.0) * math.sin((i - FC) * 1.3)
        twig.rotation_euler = (a, a * 0.6, 0); twig.keyframe_insert('rotation_euler', frame=f)
        if i <= FC:
            sway = 0.06 * math.sin(i * 0.5)
            kite.location = tuple(k0); kite.rotation_euler = (math.radians(70) + sway, 0.3 + sway, 0.4)
        else:
            tt = (i - FC) / FPS
            p = k0 + np.array([0.85 * tt + 0.25 * tt * tt, -0.15 * tt, 1.9 * tt + 0.8 * tt * tt])
            kite.location = tuple(p); kite.rotation_euler = (math.radians(70) + math.radians(22) * min(tt * 2, 1.0) + 0.18 * math.sin(tt * 6), 0.3 + 0.22 * math.sin(tt * 5), 0.4 + tt * 0.8)
        kite.keyframe_insert('location', frame=f); kite.keyframe_insert('rotation_euler', frame=f)
    # --- the kite flyer: jumping under it; then both arms thrown up
    kg = make_person('KiteGuy', (cx + 0.40, cy + 0.62, 0))
    b = mocap.Sequence(FPS)
    b.add('jump_up', start=0.75, end=2.25, speed=1.2)
    b.add('jump_up', start=0.75, end=2.0, speed=1.2, blend=0.25)
    b.add('cheer', start=3.0, end=3.9, blend=0.3, hold=0.25)
    b.add('cheer', start=1.0, end=1.6, blend=0.35, turn=150, hold=1.0)
    rk = person_apply(kg, b, (cx + 0.40, cy + 0.62), 25)
    head_turn(kg, rk, 0, pitch=-32, t_in=1, hold=None)                 # looking up at it
    # --- camera on the ground, looking straight up the trunk
    cam.data.sensor_fit = 'AUTO'; cam.data.shift_y = 0; cam.data.lens = 14
    cam.location = (cx, cy, 0.07)
    cam.rotation_euler = (math.pi, 0, math.radians(-3)); cam.keyframe_insert('rotation_euler', frame=1)
    cam.rotation_euler = (math.pi, 0, math.radians(3)); cam.keyframe_insert('rotation_euler', frame=N)
    drift(cam, N, dx=0.10)
    for fc in cam.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    ev += steps_events(res, t0, n=N)
    ev += [dict(t=t0 + FC / FPS, kind='rustle'), dict(t=t0 + (FC + 2) / FPS, kind='flutter', dur=1.6), dict(t=t0 + 0.4, kind='hup'), dict(t=t0 + 1.5, kind='hup'),
           dict(t=t0 + (FC + 22) / FPS, kind='cheer1')]
    return dict(events=ev, chars=[(hero, res), (kg, rk)])


# ------------------------------------------------------------------ 8 DOOR
def shot8(cam):
    N = nframes(8); ev = []; t0 = TIMES[8][0]
    info = sets.set_door(); wall_y = info['wall_y']; hinge = info['hinge']; dx = info['door_x']
    FC = 51                                    # 31.5 s: his forearm meets the door
    hero_y = wall_y - 0.62
    # the door: pushed open inward, stays open while the courier gets through, swings shut
    f_shut = FC + 50
    for f in range(1, N + 2):
        i = f - 1
        if i <= FC: a = 0.0
        elif i <= FC + 11: a = -82 * (1 - (1 - (i - FC) / 11.0) ** 2)
        elif i <= f_shut: a = -82 + 6 * math.sin((i - FC - 11) / 14.0)
        else: a = -79 * (1 - ease((i - f_shut) / 11.0))
        hinge.rotation_euler = (0, 0, math.radians(a)); hinge.keyframe_insert('rotation_euler', frame=f)
    hero = make_hero((-3, hero_y, 0))
    res, _ = plan_walk(hero, None, None, 4.2, at_y=hero_y, x_at=(FC, dx - 0.40))
    tr = []
    for f in range(len(res.M)):
        bpy.context.scene.frame_set(min(res.frames[0] + f, N + 1))
        tr.append(np.array(hinge.matrix_world @ Vector((-0.66, -0.075, 1.22))))
    reach(hero, res, 'Left', np.array(tr), FC, FC + 9, t_in=8, t_out=9)
    # --- the courier with his tall stack: stuck in front of the door, then shuffles in behind the hero
    co = make_person('Courier', (-0.95, hero_y - 0.78, 0))
    f_go = FC + 3
    b = mocap.Sequence(FPS)
    b.add('idle_standing', start=1.0, end=1.0 + f_go / FPS + 0.3)
    b.add('pick_up_box', start=2.85, end=3.75, speed=0.62, blend=0.35, hold=2.0)
    wgt = 1 - ease((np.arange(N + 80) - f_go) / 9.0)
    seq = Layered(b).layer(held('pick_up_box', 3.0), BOTH_ARMS, wgt)
    tgt = np.array([dx + 0.05, wall_y + 0.2]); st = np.array([-0.95, hero_y - 0.78]); dv = tgt - st
    hd = math.degrees(math.atan2(dv[0], -dv[1]))
    rc = person_apply(co, seq, tuple(st), hd)
    stack = make_box_stack(4)
    bpy.context.scene.frame_set(3)
    P = joints(rc); mid = (jpos(rc, 'LeftHand', P)[2] + jpos(rc, 'RightHand', P)[2]) / 2
    stack.location = (mid[0], mid[1], mid[2] - 0.03); stack.rotation_euler = (0, 0, math.radians(hd))
    follow_bone(stack, co, 'Spine2', 1, N + 1, ref_frame=3)
    top = bpy.data.objects[stack['boxes'][-1]]; r0 = top.rotation_euler.copy()
    for f in range(1, N + 2):
        i = f - 1; a = 0.0
        if i > f_shut - 4: a = 0.16 * math.exp(-(i - f_shut + 4) / 9.0) * math.sin((i - f_shut + 4) * 0.9)
        elif i > f_go: a = 0.03 * math.sin((i - f_go) * 0.7)
        top.rotation_euler = (r0[0] + a, r0[1] + a * 0.5, r0[2]); top.keyframe_insert('rotation_euler', frame=f)
    W = 4.6
    sets.stage_camera(cam, width=W, y_subject=0.3, lift=0.24)
    cam.location.x = 0.05
    drift(cam, N, dx=0.45)
    ev += steps_events(res, t0, n=N); ev += steps_events(rc, t0, who='courier', n=N)
    ev += [dict(t=t0 + FC / FPS, kind='door_open'), dict(t=t0 + f_shut / FPS, kind='door_creak'), dict(t=t0 + (f_shut + 11) / FPS, kind='door_shut'),
           dict(t=t0 + 0.5, kind='grunt'), dict(t=t0 + (f_shut + 2) / FPS, kind='box_wobble')]
    return dict(events=ev, chars=[(hero, res), (co, rc)])


# ------------------------------------------------------------------ 9 THE PAYOFF
def seq_len(b):
    return len(b.build()[1])


def shot9(cam):
    N = nframes(9); ev = []; t0 = TIMES[9][0]
    sets.set_plaza()
    scn = bpy.context.scene
    F_SNAP = 42                                 # 35.0 s: the strap snaps, the music drops out
    F_RUSH = 72                                 # 36.0 s: the music swells, they come running
    F_IN = 226                                  # 9c: they step up and hold the letters out
    HY = 1.0
    # ------------------------------------------------ hero: walks in, stops dead, stands amazed, looks round at them
    hero = make_hero((-4, HY, 0))
    start = 0.05
    r0 = mocap.apply(hero.arm, walk_seq(0.05, 6.0), start_frame=1, at=(0, HY), heading=90)
    kk = [q for q in foot_contacts(r0) if q[1] >= F_SNAP + 2][0]
    start = 0.05 + (kk[1] - (F_SNAP + 2)) / FPS * WSPEED
    base = walk_seq(start, (F_SNAP + 8) / FPS)
    base.add('surprised', start=4.30, end=5.25, blend=0.25)            # the startled stop
    base.add('idle_standing', start=2.0, end=2.0 + (F_IN - 20 - seq_len(base)) / FPS + 0.4, blend=0.4)
    F_LOOK = F_IN + 6
    base.add('idle_standing', start=0.8, end=5.9, blend=0.6)
    base.add('idle_standing', start=1.5, end=5.9, blend=0.8)
    mk = lambda at, hd: hero_apply(hero, base, N + 30, at, hd)
    hd = straighten(hero, mk, (0, HY), 90, F_SNAP)
    res = mk((0, HY), hd)
    hx_stop = jpos(res, 'Hips')[F_SNAP + 40, 0]
    res = mk((-0.2 - hx_stop, HY), hd)
    mocap.fix_floor(hero.arm, res)
    head_turn(hero, res, F_SNAP + 4, pitch=18, t_in=5, hold=22, t_out=8)       # stares down at the burst bag
    head_turn(hero, res, F_SNAP + 34, pitch=-22, t_in=8, hold=40, t_out=10)    # ...then up at the letters
    head_turn(hero, res, F_LOOK, yaw=-55, t_in=12, hold=16, t_out=12)          # looks round at all of them: right...
    head_turn(hero, res, F_LOOK + 44, yaw=55, t_in=14, hold=18, t_out=14)      # ...and left
    Ph = joints(res); hstop = jpos(res, 'Hips', Ph)[F_SNAP + 60]
    # ------------------------------------------------ the mailbag: strap snaps, bag drops ahead of him and bursts open
    bag = hero.props['bag']; strap = hero.props['strap']
    scn.frame_set(F_SNAP + 1); bpy.context.view_layer.update()
    m_snap = bag.matrix_world.copy()
    gbag = copy_obj(bag, 'Mailbag_ground', linked=True)
    gbag.parent = None; gbag.matrix_world = m_snap
    gh = [o for o in descendants(gbag) if 'hinge' in o.name][0]
    ground = np.array([hstop[0] + 0.80, HY + 0.05, 0.062])
    p0 = np.array(m_snap.translation)
    f_land = F_SNAP + 10
    for f in range(1, N + 2):
        i = f - 1
        if i <= F_SNAP: continue
        if i <= f_land:
            w = (i - F_SNAP) / (f_land - F_SNAP)
            p = p0 + (ground - p0) * w; p[2] = p0[2] + (ground[2] - p0[2]) * w * w
            r = (0, math.radians(-90) * w, math.radians(90) * (1 - w) + 0.3 * w)
        else:
            k = i - f_land; p = ground + [0, 0, 0.03 * math.exp(-k / 3.0) * abs(math.sin(k * 0.9))]; r = (0, math.radians(-90), 0.3)
        gbag.location = tuple(p); gbag.rotation_euler = r
        gbag.keyframe_insert('location', frame=f); gbag.keyframe_insert('rotation_euler', frame=f)
    key(gh, f_land - 2, rot=(0, 0, 0)); key(gh, f_land + 4, rot=(0, math.radians(-160), 0))
    for o, vis0 in ((bag, True), (strap, True), (gbag, False)):
        show(o, 1, vis0); show(o, F_SNAP + 1, not vis0)
    # ------------------------------------------------ the eight: run in, stop, catch, later step up and hold the letters out
    def rush(name, slot, toward, f_enter, run_s, mid, arms=None, final='pass_object'):
        """mid: [(clip, start, end, kw)] between the stop and the step-up; arms: (seq, joints) layer from the start"""
        c = make_person(name, (0, 0, 0))
        v = np.array(toward, float) - np.array(slot, float); v /= np.linalg.norm(v)
        hd = math.degrees(math.atan2(v[0], -v[1]))
        b = mocap.Sequence(FPS)
        b.add('run', start=0.5, end=0.5 + run_s)
        b.add('run_to_stop', start=0.25, end=1.65, blend=0.25)
        n_stop = seq_len(b)
        for clip, a, e, kw in mid:
            b.add(clip, start=a, end=e, **kw)
        left = F_IN - f_enter - seq_len(b)
        if left > 12:
            b.add('idle_standing', start=3.0, end=3.0 + left / FPS + 0.4, blend=0.4)
        n_in = seq_len(b)
        b.add('walk_casual', start=0.3, end=0.95, blend=0.35)             # a couple of steps up to him
        if final == 'pass_object':
            b.add('pass_object', start=1.0, end=3.0, blend=0.4, hold=6.0)   # holds them out
        else:
            b.add('idle_standing', start=0.6, end=5.9, blend=0.4)
        q = b if arms is None else Layered(b).layer(arms[0], arms[1], arms[2] if len(arms) > 2 else 1.0)
        r = mocap.apply(c.arm, q, start_frame=1, at=(0, 0), heading=hd)
        end = jpos(r, 'Hips')[n_stop - 1]
        at = (slot[0] - end[0], slot[1] - end[1])
        r = mocap.apply(c.arm, q, start_frame=f_enter, at=at, heading=hd)
        mocap.fix_floor(c.arm, r)
        c.f_enter = f_enter; c.f_stop = f_enter + n_stop; c.f_in = f_enter + n_in; c.dir = v; c.hd = hd
        return c, r

    hxy = (hstop[0], HY)
    carry = (drink_seq(), RARM, 1.0)                       # right forearm held out level (tray / hat)
    cradle = (held('pick_up_box', 3.0), BOTH_ARMS, 1.0)
    jump = [('jump_up', 0.75, 2.3, dict(blend=0.3)), ('jump_up', 0.75, 2.3, dict(blend=0.3))]
    arms_up = [('cheer', 0.9, 1.75, dict(blend=0.3)), ('cheer', 2.9, 3.9, dict(blend=0.35))]
    cast = {}
    cast['Dad'] = rush('Dad', (-2.75, 0.05), (0.5, 0.05), 76, 1.25, [], final='idle')
    cast['FruitMan'] = rush('FruitMan', (2.95, -0.05), (-0.5, -0.05), 80, 1.3, [], final='idle')
    cast['Waiter'] = rush('Waiter', (-1.45, 1.05), hxy, 86, 1.0, [], arms=carry, final='idle')
    cast['Painter'] = rush('Painter', (ground[0] + 0.62, HY + 0.05), (ground[0] - 1, HY + 0.05), 90, 1.0, arms_up, final=None)
    cast['Musician'] = rush('Musician', (2.0, 2.35), hxy, 84, 1.9, [], arms=carry, final='idle')
    cast['Shopper'] = rush('Shopper', (-1.7, 2.3), hxy, 88, 1.9, jump)
    cast['KiteGuy'] = rush('KiteGuy', (1.45, -0.80), hxy, 102, 1.6, jump)
    cast['Courier'] = rush('Courier', (-1.55, -0.70), hxy, 106, 1.6, [], arms=cradle, final='idle')
    # the painter instead: picks up the bag, knots the strap, hangs it back on the hero
    pa, rp = cast['Painter']
    b = mocap.Sequence(FPS)
    b.add('run', start=0.5, end=1.5); b.add('run_to_stop', start=0.25, end=1.65, blend=0.25); n_stop = seq_len(b)
    b.add('cheer', start=0.9, end=1.75, blend=0.3); b.add('cheer', start=2.9, end=3.9, blend=0.35)
    b.add('idle_standing', start=3.0, end=3.0 + (F_IN - 90 - seq_len(b)) / FPS + 0.4, blend=0.4)
    n_pick0 = seq_len(b)
    b.add('pick_up_box', start=1.72, end=2.62, blend=0.35)             # bends, picks the bag up
    n_pick = n_pick0 + int((2.10 - 1.72) * FPS) - 10
    b.add('two_hand_work', start=3.0, end=4.6, blend=0.4)              # ties the broken strap in a knot
    n_tie_end = seq_len(b)
    b.add('walk_casual', start=0.3, end=0.75, blend=0.35)
    b.add('pass_object', start=1.0, end=2.6, blend=0.35)               # hangs it back on him
    n_hang = seq_len(b) - 20
    b.add('idle_standing', start=0.6, end=5.9, blend=0.5)
    rp = mocap.apply(pa.arm, b, start_frame=1, at=(0, 0), heading=pa.hd)
    end = jpos(rp, 'Hips')[n_stop - 1]
    rp = mocap.apply(pa.arm, b, start_frame=90, at=(ground[0] + 0.62 - end[0], HY + 0.05 - end[1]), heading=pa.hd)
    mocap.fix_floor(pa.arm, rp); cast['Painter'] = (pa, rp)
    F_PICK = 90 + n_pick; F_TIE_END = 90 + n_tie_end; F_HANG = 90 + n_hang
    # ------------------------------------------------ their props
    def push(c, r, prop, ahead, handle):
        """stroller / cart rolled along in front of a runner: follows his hips, both hands on the handle"""
        P = joints(r); h = jpos(r, 'Hips', P); n = len(h)
        ang = math.atan2(c.dir[1], c.dir[0])
        locs = [(h[min(max(f - c.f_enter, 0), n - 1), 0] + c.dir[0] * ahead, h[min(max(f - c.f_enter, 0), n - 1), 1] + c.dir[1] * ahead, 0) for f in range(1, N + 2)]
        bake(prop, np.arange(1, N + 2), locs, [(0, 0, ang)] * (N + 1))
        side = np.array([-c.dir[1], c.dir[0], 0])
        tg = {}
        for sd, sg in (('Left', 1), ('Right', -1)):
            pts = []
            for i in range(n):
                f = c.f_enter + i; o = np.array(locs[min(max(f - 1, 0), N)])
                pts.append(o + np.array([c.dir[0], c.dir[1], 0]) * handle[0] + side * sg * handle[1] + [0, 0, handle[2]])
            reach(c, r, sd, np.array(pts), 0, n + 10, t_in=1, t_out=1)
    dad, rdad = cast['Dad']; stroller = make_stroller(); push(dad, rdad, stroller, 0.92, (-0.50, 0.17, 1.00))
    fm, rfm = cast['FruitMan']; cart = make_cart(); push(fm, rfm, cart, 0.95, (-0.50, 0.20, 1.02))
    wa, rwa = cast['Waiter']; tray = make_tray(); curl_fingers(wa, 'Right', 0.25, 0.3)
    mu, rmu = cast['Musician']; hat = mu.props['hat']; curl_fingers(mu, 'Right', 0.5, 0.5)
    def in_hand(c, obj, fref, lift, flip=False):
        scn.frame_set(fref); hm = pb_matrix(c, 'RightHand'); hp = hm.translation
        P = joints(cast[c.name][1]); i = fref - c.f_enter
        fw = jpos(cast[c.name][1], 'RightHand', P)[i] - jpos(cast[c.name][1], 'RightForeArm', P)[i]; fw[2] = 0; fw /= np.linalg.norm(fw)
        obj.parent = None
        obj.matrix_world = Matrix.Translation((hp[0] + fw[0] * 0.07, hp[1] + fw[1] * 0.07, hp[2] + lift)) @ (Matrix.Rotation(math.pi, 4, 'X') if flip else Matrix.Identity(4))
        return follow_bone(obj, c, 'RightHand', 1, N + 1, ref_frame=fref)
    in_hand(wa, tray, wa.f_stop + 5, 0.06)
    bpy.context.view_layer.update(); mwh = hat.matrix_world.copy()
    in_hand(mu, hat, mu.f_stop + 5, 0.13, flip=True)                # his hat, held out upside down to catch them
    g = make_guitar(); scn.frame_set(1)
    sp = pb_matrix(mu, 'Spine2')
    g.matrix_world = sp @ Matrix.Translation((0, 0.05, 0)) ; 
    P = joints(rmu); c2 = jpos(rmu, 'Spine2', P)[0]; back = -np.array([mu.dir[0], mu.dir[1], 0])
    g.matrix_world = Matrix.Translation(Vector(c2 + back * 0.19 + [0, 0, -0.05])) @ Matrix.Rotation(math.atan2(mu.dir[1], mu.dir[0]) + math.pi / 2, 4, 'Z') @ Matrix.Rotation(math.radians(35), 4, 'Y') @ Matrix.Rotation(math.pi, 4, 'Z')
    follow_bone(g, mu, 'Spine2', 1, N + 1, ref_frame=1)
    brush = make_brush(); scn.frame_set(1)
    hm = pb_matrix(pa, 'RightHand'); brush.matrix_world = hm @ Matrix.Translation((0, 0.07, 0.03)) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Translation((0, 0, -0.07))
    follow_bone(brush, pa, 'RightHand', 1, N + 1, ref_frame=1)
    curl_fingers(pa, 'Right', 1.0, 0.8)
    # the bag in the painter's hands, then back on the hero's hip (the real bag + strap + a knot reappear)
    hand_p = bone_track(pa, 'LeftHand', range(1, N + 2)); hand_r = bone_track(pa, 'RightHand', range(1, N + 2))
    hip_m = []
    for f in range(1, N + 2):
        scn.frame_set(f); hip_m.append(bag.matrix_world.copy())
    for f in range(F_PICK - 6, N + 2):
        i = f - 1
        mid = (np.array(hand_p[i].translation) + np.array(hand_r[i].translation)) / 2 + [0, 0, -0.10]
        wp = ease((f - (F_PICK - 6)) / 8.0)
        p = ground * (1 - wp) + mid * wp
        wh = ease((f - (F_HANG - 12)) / 12.0)
        hp_ = np.array(hip_m[i].translation); p = p * (1 - wh) + hp_ * wh
        e0 = Euler((0, math.radians(-90) * (1 - wp), 0.3 + (math.atan2(pa.dir[1], pa.dir[0]) + math.pi / 2 - 0.3) * wp)).to_quaternion()
        qh = hip_m[i].to_quaternion(); q = e0.slerp(qh, wh)
        gbag.location = tuple(p); gbag.rotation_euler = q.to_euler()
        gbag.keyframe_insert('location', frame=f); gbag.keyframe_insert('rotation_euler', frame=f)
    key(gh, F_PICK + 4, rot=(0, math.radians(-160), 0)); key(gh, F_PICK + 14, rot=(0, 0, 0))
    knot = sphere('strap_knot', (0, 0, 0), 0.028, mat('leather_dark', (0.20, 0.10, 0.04), 0.6), seg=10)
    scn.frame_set(1); bpy.context.view_layer.update()
    sv = np.array([strap.matrix_world @ v.co for v in strap.data.vertices]) if False else None
    cst = np.array(pb_matrix(hero, 'Spine2').translation)
    knot.location = (cst[0] + 0.02, cst[1] - 0.0, cst[2] + 0.02)
    # put the knot on the front of his chest, on the strap line
    co_s, _ = common._rest_pts(strap) if False else (None, None)
    attach(hero, knot, 'Spine2')
    for o, on in ((gbag, True), (bag, False), (strap, False), (knot, False)):
        show(o, F_HANG, on); show(o, F_HANG + 1, not on)
    show(knot, 1, False)
    carried = {'Dad': [stroller], 'FruitMan': [cart], 'Waiter': [tray], 'Musician': [hat, g], 'Painter': [brush]}
    for nm, (c, r) in cast.items():
        objs = list(c.meshes) + list(c.extra) + [o for o in c.props.values()] + carried.get(nm, [])
        for o in objs:
            if o.hide_render: continue            # (beard / glasses switched off for this person)
            show(o, 1, False); show(o, c.f_enter, True)
    # ------------------------------------------------ anchors where letters are caught
    anchors = {}     # name -> (list of 4x4 per frame, n letters, first catch frame, kind)
    def track_obj(o, local):
        out = []
        for f in range(1, N + 2):
            scn.frame_set(f); out.append(o.matrix_world @ Matrix.Translation(local))
        return out
    def flat(mats):   # keep position, drop tilt (letters lie flat in a tray / basket)
        return [Matrix.Translation(m.translation) @ Matrix.Rotation(m.to_euler().z, 4, 'Z') for m in mats]
    anchors['Dad'] = (flat(track_obj(stroller, Vector((0.12, 0, 0.83)))), 6, dad.f_stop + 6)
    anchors['FruitMan'] = (flat(track_obj(cart, Vector((0.05, 0, 0.47)))), 7, fm.f_stop + 6)
    anchors['Waiter'] = (flat(track_obj(tray, Vector((0, 0, 0.012)))), 5, wa.f_stop + 8)
    anchors['Musician'] = (flat(track_obj(hat, Vector((0, 0, 0.02)))), 5, mu.f_stop + 8)
    for nm, bone, n, loc in (('Shopper', 'RightHand', 3, (0, 0.09, 0.03)), ('KiteGuy', 'RightHand', 3, (0, 0.09, 0.03)),
                             ('Courier', 'Spine2', 4, None), ('Painter', 'LeftHand', 3, (0, 0.09, 0.03))):
        c, r = cast[nm]; tr = bone_track(c, bone, range(1, N + 2))
        if loc is None:
            tr = [Matrix.Translation(Vector(m.translation) + Vector((c.dir[0] * 0.17, c.dir[1] * 0.17, -0.04))) @ m.to_3x3().to_4x4() @ Matrix.Rotation(math.radians(70), 4, 'X') for m in tr]
        else:
            tr = [m @ Matrix.Translation(loc) for m in tr]
        anchors[nm] = (tr, n, c.f_stop + 10)
    # ------------------------------------------------ the letters
    rng = np.random.default_rng(11)
    letters = []; li = 0
    last_catch = 214
    for nm, (tr, n, f_first) in anchors.items():
        f_first = max(f_first, 128)
        if nm == 'Painter': last = F_PICK - 30
        else: last = last_catch
        for j in range(n):
            fc_ = int(f_first + (last - f_first) * (j + rng.uniform(0.1, 0.9)) / n)
            letters.append((nm, j, fc_)); li += 1
    src = ground + [0, 0, 0.15]
    for k, (nm, j, fc_) in enumerate(letters):
        L = make_letter(k)
        tr = anchors[nm][0]
        fs = f_land + 1 + int(rng.uniform(0, 5))
        v = np.array([rng.uniform(-1.6, 1.6), rng.uniform(-1.1, 1.1), rng.uniform(5.0, 8.5)])
        p = src.copy(); path = []; sway = rng.uniform(0, 6.28); sp_ = rng.uniform(2.0, 3.5)
        for f in range(fs, fc_ + 1):
            tt = (f - fs) / FPS
            path.append(p.copy())
            for _ in range(2):
                acc = np.array([0.35, 0.0, -2.6]) - 1.55 * v + np.array([0.9 * math.sin(sway + tt * sp_), 0.7 * math.cos(sway * 1.3 + tt * sp_ * 0.8), 0.0])
                v = v + acc / 60.0; p = p + v / 60.0
            if p[2] < 1.25: p[2] = 1.25 + 0.12 * math.sin(tt * 3 + sway); v[2] = max(v[2], 0)       # hangs in the wind, never lands
        path = np.array(path)
        off = Matrix.Translation((rng.uniform(-0.05, 0.05), rng.uniform(-0.04, 0.04), 0.004 + 0.006 * j)) @ Matrix.Rotation(rng.uniform(-0.6, 0.6), 4, 'Z')
        nb = 13
        rot0 = rng.uniform(0, 6.28, 3); rv = rng.uniform(-5, 5, 3)
        for f in range(1, N + 2):
            if f < fs:
                L.location = (src[0], src[1], src[2] - 0.12); L.rotation_euler = (0, 0, 0)
            elif f <= fc_:
                i = f - fs; tt = i / FPS
                A = tr[f - 1] @ off
                w = ease((f - (fc_ - nb)) / nb)
                pp = path[i] * (1 - w) + np.array(A.translation) * w
                q0 = Euler(tuple(rot0 + rv * tt)).to_quaternion(); q = q0.slerp(A.to_quaternion(), w)
                L.location = tuple(pp); L.rotation_euler = q.to_euler()
            else:
                A = tr[f - 1] @ off
                L.location = A.translation; L.rotation_euler = A.to_euler()
            L.keyframe_insert('location', frame=f); L.keyframe_insert('rotation_euler', frame=f)
        show(L, 1, False); show(L, fs, True)
        ev.append(dict(t=t0 + fc_ / FPS, kind='paper'))
    # ------------------------------------------------ hero: tips his cap (left hand to the peak) and smiles
    F_TIP = F_HANG + 22
    hat_h = hero.props['hat']
    tgc = []
    for f in range(len(res.M)):
        scn.frame_set(min(res.frames[0] + f, N + 1)); tgc.append(np.array(hat_h.matrix_world @ Vector((0.03, -0.17, 0.0))))
    reach(hero, res, 'Left', np.array(tgc), F_TIP, F_TIP + 20, t_in=10, t_out=11)
    for f, a in ((F_TIP, 0), (F_TIP + 7, -16), (F_TIP + 16, -16), (F_TIP + 25, 0)):
        hat_h.delta_rotation_euler = (math.radians(a), 0, 0); hat_h.keyframe_insert('delta_rotation_euler', frame=f)
    mocap.nod(hero.arm, res, 1 + F_TIP + 4, count=1, deg=14, cycle=0.8)
    face = common.hero_face(hero)
    if face:
        for f, o_, s_ in ((1, 0, 0), (F_SNAP + 2, 0, 0), (F_SNAP + 8, 1, 0), (F_RUSH + 60, 1, 0), (F_RUSH + 85, 0.25, 0), (F_HANG, 0, 0), (F_HANG + 14, 0, 1), (N, 0, 1)):
            face['open'].value = o_; face['open'].keyframe_insert('value', frame=f)
            face['smile'].value = s_; face['smile'].keyframe_insert('value', frame=f)
    # ------------------------------------------------ camera: wide on the square, then a slow push in on the group
    W0, W1 = 7.2, 4.6
    d0 = sets.stage_camera(cam, width=W0, y_subject=HY, lift=0.20)
    asp = scn.render.resolution_x / scn.render.resolution_y
    d1 = W1 / (2 * math.tan(math.atan(18 * asp / 35)))
    xc = hstop[0] + 0.25
    for f, x, d, lift in ((1, xc - 0.45, d0, 0.20), (F_IN, xc - 0.05, d0 * 0.97, 0.20), (N, xc + 0.15, d1, 0.17)):
        cam.location = (x, HY - d, 1.45); cam.keyframe_insert('location', frame=f)
        cam.data.shift_y = lift; cam.data.keyframe_insert('shift_y', frame=f)
    for fc in cam.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    # ------------------------------------------------ sound events
    ev += steps_events(res, t0, n=F_SNAP + 20)
    for nm, (c, r) in cast.items():
        for side, i, j, a, t in foot_contacts(r):
            f = c.f_enter + i
            if f < c.f_stop + 4: ev.append(dict(t=round(t0 + f / FPS, 3), kind='step', who=nm, x=float(a[0])))
    ev += [dict(t=t0 + F_SNAP / FPS, kind='snap'), dict(t=t0 + f_land / FPS, kind='bag_drop'), dict(t=t0 + (f_land + 1) / FPS, kind='flutter', dur=5.0),
           dict(t=t0 + (F_SNAP + 8) / FPS, kind='gasp'), dict(t=t0 + dad.f_enter / FPS, kind='stroller_roll', dur=1.6), dict(t=t0 + fm.f_enter / FPS, kind='cart_roll', dur=1.6),
           dict(t=t0 + F_TIE_END / FPS, kind='knot'), dict(t=t0 + (F_HANG + 16) / FPS, kind='cheer_group')]
    # how close do they get to each other? (nobody goes through anybody)
    hh = jpos(res, 'Hips', Ph)[:N, :2]
    tracks = {'Hero': np.concatenate([hh, np.repeat(hh[-1:], max(0, N - len(hh)), 0)])}
    for nm, (c, r) in cast.items():
        h = jpos(r, 'Hips')[:, :2]; full = np.repeat(h[:1], N, 0); n = min(len(h), N - c.f_enter + 1)
        full[c.f_enter - 1:c.f_enter - 1 + n] = h[:n]; full[c.f_enter - 1 + n:] = h[n - 1]; tracks[nm] = full
    names = list(tracks); worst = []
    for a in range(len(names)):
        for b_ in range(a + 1, len(names)):
            dmin = np.linalg.norm(tracks[names[a]] - tracks[names[b_]], axis=1)
            worst.append((float(dmin.min()), int(dmin.argmin()), names[a], names[b_]))
    print('CLOSEST PAIRS (m, frame):', sorted(worst)[:6])
    print('frames: snap', F_SNAP, 'pick', F_PICK, 'tie_end', F_TIE_END, 'hang', F_HANG, 'tip', F_TIP, 'arrive', {n_: c.f_stop for n_, (c, r) in cast.items()})
    return dict(events=ev, chars=[(hero, res)] + list(cast.values()))


SHOTS = {0: shot0, 1: shot1, 2: shot2, 3: shot3, 4: shot4, 5: shot5, 6: shot6, 7: shot7, 8: shot8, 9: shot9}




if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    k = int(args[0]); out = args[1]; os.makedirs(out, exist_ok=True)
    N = nframes(k)
    f0, f1 = (int(args[2]), int(args[3])) if len(args) > 3 else (1, N)
    su.clear(); common._mats.clear()
    rx, ry = [int(v) for v in os.environ.get('KIND_RES', '540x960').split('x')]
    cam = render_setup((rx, ry), int(os.environ.get('KIND_SPP', '24')))
    world_daylight()
    t = time.time()
    info = SHOTS[k](cam)
    scn = bpy.context.scene; scn.frame_start = 1; scn.frame_end = N
    if os.environ.get('KIND_CAM'):                 # debug close-up: "x,y,z,tx,ty,tz,lens"
        v = [float(q) for q in os.environ['KIND_CAM'].split(',')]
        cam.animation_data_clear(); cam.data.shift_y = 0; cam.data.sensor_fit = 'AUTO'
        look_at(cam, v[0:3], v[3:6], v[6])
    json.dump(info['events'], open(os.path.join(out, f'events_{k}.json'), 'w'))
    print('BUILT shot', k, 'in %.1fs' % (time.time() - t), flush=True)
    if os.environ.get('KIND_CHECK'):               # scripted checks (section 10.11 / 11)
        rep = {}
        for c, r in info['chars']:
            r2 = mocap.check(c.arm, r, obstacles=[], verbose=False)
            F = N
            rep[c.name] = {kk: (vv if not isinstance(vv, (list, tuple)) else [q for q in vv][:12]) for kk, vv in r2.items()}
        def clean(o):
            if isinstance(o, dict): return {str(a): clean(b) for a, b in o.items()}
            if isinstance(o, (list, tuple)): return [clean(v) for v in o]
            if isinstance(o, (np.floating, np.integer)): return o.item()
            return o
        json.dump(clean(rep), open(os.path.join(out, f'check_{k}.json'), 'w'), indent=1)
        print('CHECK', json.dumps(clean(rep))[:3000]); sys.exit(0)
    if os.environ.get('KIND_SAVE'):
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f'shot{k}.blend'))
    step = int(os.environ.get('KIND_STEP', '1'))
    for f in range(f0, f1 + 1, step):
        fp = os.path.join(out, f's{k}_{f:04d}.png')
        if os.path.exists(fp): continue
        scn.frame_set(f); scn.render.filepath = fp
        bpy.ops.render.render(write_still=True)
    print('RENDERED', k, f0, f1, 'in %.1fs' % (time.time() - t), flush=True)
