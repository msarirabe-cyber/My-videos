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
    sp = WALK_SPEED; bl = 0.4
    base = mocap.Sequence(FPS)
    base.add('walk', start=0.45, end=1.05, speed=sp)                      # out of the doorway, toward the street
    base.add('walk', start=1.05 - bl * sp, end=1.75, speed=sp, blend=bl, turn=45)   # turning right...
    base.add('walk', start=1.75 - bl * sp, end=5.6, speed=sp, blend=bl, turn=45)    # ...and off along the street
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
    FC = 45                                   # the foot stops the wheel on this frame (4.5 s = on the beat)
    res, k = plan_walk(hero, FC - 3, 'Left', 4.6, at_y=-0.20, foot_x=0.25)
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
            dist = 0.95 * tt - 0.20 * tt * tt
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
    f_see = 64
    b = mocap.Sequence(FPS)
    b.add('pick_up_box', start=1.96, end=2.24, speed=0.28 / (f_see / FPS))        # bent over the shoe (slow, alive)
    b.add('pick_up_box', start=2.24, end=2.62, blend=0.15)                         # straightens up
    b.add('walk_frustrated_2', start=11.65, end=13.3, blend=0.45, turn=70, hold=1.0)   # turns round, hands to his head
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


SHOTS = {0: shot0, 1: shot1}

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
