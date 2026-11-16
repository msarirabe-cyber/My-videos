"""Shots of the Norton Short (global frame numbers, 24 fps). build(shot) returns the scene; sound events go to
build/norton/events_<shot>.json."""
import os, sys, math, random, json
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
sys.path.insert(0, os.path.join(REPO, 'plane_short'))
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
import kit, lib
from kit import fwd, left, smooth
import norton_sets as ns, norton_chars as nc
from norton_timing import SHOTS, TOTAL_FRAMES, FPS
EVENTS = {}
def ev(kind, frame): EVENTS.setdefault(kind, []).append(int(frame))
exec(open(os.path.join(HERE, 'salute_pose.py')).read())

def base_scene(f0, f1, shutter=0.4):
    s = kit.setup_render(True, shutter=shutter)
    s.frame_start, s.frame_end = f0, f1
    return s

def shot_camera(lens=30):
    c = lib.camera('Cam', lens); c.data.clip_end = 5000; c.data.clip_start = 0.05
    return c

def slope_plants(start, direction, n, stride, f_start, f_step, stance=0.11):
    """Footsteps up the sloped street: like kit.steps_line but every plant sits on the ground (z = grade)."""
    pl = kit.steps_line(Vector((start.x, start.y, 0)), direction, n, stride, f_start, f_step, stance=stance)
    return [(s, Vector((p.x, p.y, ns.gz(p.y) + (0.15 if abs(p.x) > ns.ROAD_W / 2 else 0.0))), f) for s, p, f in pl]

def walker(a, start, yaw, f0, f1, stride=0.62, step=12, upper=None, look=None, sound=None, pitch=0.08, arm_amp=0.4):
    d = fwd(yaw)
    n = int((f1 - f0) / step) + 2
    pl = slope_plants(start, d, n, stride, f0 - step // 2, step)
    kit.gait(a, pl, f0, f1, swing=max(6, step - 3), lift=0.08, yaw_fn=lambda f: yaw, pitch=pitch, bob=0.02, arm_amp=arm_amp,
             upper=upper, look=look, sound=sound)
    a.finalize()

def mourner_upper(a, f, yaw, sw):
    """Mourners walk with their hands clasped low in front, head bowed."""
    F, Lt = fwd(yaw), left(yaw)
    for sd, sg in (('L', 1), ('R', -1)):
        a.arm_ik(sd, a.P('hips') + F * 0.2 + Lt * sg * 0.035 + Vector((0, 0, -0.05)), Lt * sg * 0.8 - F * 0.3 + Vector((0, 0, -0.4)))
        a.hand(sd, (-Lt * sg + Vector((0, 0, -0.5))).normalized(), -F * 0.3 - Lt * sg * 0.7)
        a.curl(sd, 0.5, thumb=0.4)

def clone_actor(a, name, offset, yaw_off=0.0):
    """Linked copy of an animated actor (shares the action and the meshes) under a new root at an offset."""
    root = lib.empty(name + '_ROOT', a.root.location + Vector(offset))
    root.rotation_euler = (0, 0, yaw_off)
    arm = a.arm.copy(); lib.link(arm); arm.parent = root
    arm.animation_data_create(); arm.animation_data.action = a.arm.animation_data.action
    objs = [arm]
    if not hasattr(a, '_parts'): a._parts = list(a.root.children_recursive)      # cached: scanning grows with every clone
    for o in a._parts:
        if o is a.arm or o.type == 'ARMATURE': continue
        c = o.copy(); lib.link(c)
        if c.parent is a.arm or o.parent is a.arm: c.parent = arm
        elif o.parent is a.root: c.parent = root
        for m in c.modifiers:
            if m.type == 'ARMATURE': m.object = arm
        objs.append(c)
    return root, objs

# ---------------------------------------------------------------- A: the 1880 funeral
def build_A():
    f0, f1 = SHOTS['A']
    s = base_scene(f0, f1)
    ns.daylight(0.85)
    ns.street(y0=-40.0, y1=90.0)
    rng = random.Random(11)
    # the procession: mourners in dark clothes walking slowly up the street, hands clasped, heads bowed
    roles = ['mourner', 'crowd_grey', 'mourner', 'crowd_brown']
    walkers = []
    yaw = 0.0                                  # up the street (+y)
    for i in range(6):
        kind = 'man' if i % 3 else 'dave'
        a = nc.make_townsman(f'mw{i}', kind=kind, role=roles[i % 4])
        x = -2.4 + i * 0.95; y = -6.0 + (i % 2) * 0.7
        walker(a, Vector((x, y, 0)), yaw, f0 - 2, f1 + 2, stride=0.5, step=14, upper=mourner_upper,
               look=lambda f: fwd(0.0) + Vector((0, 0, -0.35)), pitch=0.12, arm_amp=0.0)
        walkers.append(a)
    # mourners lining the boardwalks: baked standing figures, linked copies
    import plane_chars as pc
    bakes = []
    for k, (kind, role) in enumerate((('man', 'mourner'), ('dave', 'mourner'), ('man', 'crowd_grey'), ('dave', 'crowd_brown'))):
        a = nc.make_townsman(f'st{k}', kind=kind, role=role)
        kit.stand(a, Vector((0, 0, 0)), 0.0); mourner_upper(a, 0, 0.0, 0.0); a.look(fwd(0.0) + Vector((0, 0, -0.3))); a.commit(0); a.finalize()
        o = pc.bake_static(a, [], name=f'stand_bake{k}'); pc.remove_actor(a)
        bakes.append(o)
    # mourners lining both sides of the road, three deep, facing the procession
    for sg in (-1, 1):
        for row in range(3):
            for j in range(70):
                y = -38 + j * 1.15 + rng.uniform(-0.25, 0.25) + row * 0.5
                x = sg * (ns.ROAD_W / 2 - 0.45 + row * 0.62 + rng.uniform(-0.08, 0.08))
                z = ns.gz(y) + (0.15 if abs(x) > ns.ROAD_W / 2 else 0.0)
                src = bakes[(j + row + (sg > 0)) % len(bakes)]
                o = bpy.data.objects.new(f'liner{sg}_{row}_{j}', src.data); lib.link(o)
                o.location = (x, y, z); o.rotation_euler = (0, 0, -sg * math.pi / 2 + rng.uniform(-0.35, 0.35))
    for b in bakes: b.hide_render = True
    cam = shot_camera(28)
    def keyc(f, eye, tgt, lens):
        return (f, Vector(eye), Vector(tgt), 0, lens)
    keys = [keyc(f0, (3.0, -15.0, ns.gz(-15) + 1.5), (0, -4.0, ns.gz(-4) + 1.3), 28),
            keyc(f0 + 30, (1.6, -16.0, ns.gz(-16) + 4.0), (0, -6.0, ns.gz(-6) + 1.2), 26),
            keyc(f0 + 70, (2.0, -22.0, ns.gz(-22) + 14.0), (0, -4.0, ns.gz(-4) + 0.5), 24),
            keyc(f1, (2.4, -26.0, ns.gz(-26) + 22.0), (0, 0.0, ns.gz(0)), 22)]
    kit.cam_keys(cam, f0, f1, keys, seed=1)
    # (done last: every later scene update would re-evaluate all the copied armatures)
    # rows of the procession behind: linked copies of the six walkers
    for r in list(range(1, 22)) + list(range(-6, 0)):
        for i, a in enumerate(walkers):
            if r < 0 and i % 2: continue
            dy = -r * 1.35 + rng.uniform(-0.2, 0.2)
            clone_actor(a, f'mw{i}_r{r}', (rng.uniform(-0.15, 0.15), dy, ns.gz(dy) - ns.gz(0)))
    ev('crowd_murmur', f0)
    return s

# ---------------------------------------------------------------- B: 1859, Norton walks the street
def build_B():
    f0, f1 = SHOTS['B']
    s = base_scene(f0, f1)
    ns.daylight(1.0)
    ns.street(y0=-30.0, y1=70.0)
    n = nc.make_norton('norton')
    yaw = 0.0
    start = Vector((-1.6, 2.0, 0))
    tip0, tip1 = f0 + 40, f0 + 62                 # tips his hat to a lady passing by
    def upper(a, f, yaw_, sw):
        kit.arms_hang(a, yaw_, swingL=-sw, swingR=sw, curl=0.4)
        u = smooth((f - tip0) / 6.0) * (1 - smooth((f - (tip1 - 6)) / 6.0))
        if u > 0:
            F_, L_ = fwd(yaw_), left(yaw_)
            brim = a.P('head') + F_ * 0.13 - L_ * 0.05 + Vector((0, 0, 0.17))
            hang = a.P('hips') - L_ * 0.25
            a.arm_ik('R', hang.lerp(brim - F_ * 0.02 - Vector((0, 0, 0.05)), u), -L_ + Vector((0, 0, -0.4)))
            a.hand('R', (Vector((0, 0, 1)) * 0.6 + L_ * 0.6).normalized(), -F_)
            a.curl('R', 0.9 * u + 0.4 * (1 - u), thumb=0.6)
    look = lambda f: (fwd(0.0) + Vector((0, 0, 0.02))) if not (tip0 - 4 <= f <= tip1) else (fwd(0.0) + left(0.0) * 0.8)
    steps = []
    walker(n, start, yaw, f0 - 2, f1 + 2, stride=0.55, step=11, upper=upper, look=look, sound=steps, pitch=0.04, arm_amp=0.45)
    for f in steps: ev('step_wood', f)
    # a lady passing the other way (he tips his hat to her) and a few townsfolk
    lady = nc.make_shopkeeper('lady')
    walker(lady, Vector((0.2, 14.0, 0)), math.pi, f0 - 2, f1 + 2, stride=0.5, step=12)
    others = []
    for i, (x, y, yw) in enumerate(((2.8, 20.0, math.pi), (-3.6, 26.0, 0.0), (3.2, 4.0, 0.0))):
        a = nc.make_townsman(f'tw{i}', kind='man' if i % 2 == 0 else 'dave', role=('crowd_brown', 'crowd_grey', 'crowd_brown')[i])
        walker(a, Vector((x, y, 0)), yw, f0 - 2, f1 + 2, stride=0.6, step=12)
    cam = shot_camera(30)
    def N(f):
        n.sync(f); return n.root.matrix_world @ n.P('chest')
    L_ = left(0.0); F_ = fwd(0.0)
    keys = [(f0, N(f0) + L_ * 2.6 - F_ * 0.6 + Vector((0, 0, -0.1)), N(f0), 0, 30),            # tracking alongside
            (f0 + 30, N(f0 + 30) + L_ * 2.3 + F_ * 0.4, N(f0 + 30), 0, 32),
            (f0 + 55, N(f0 + 55) + L_ * 1.6 + F_ * 1.8 + Vector((0, 0, 0.1)), N(f0 + 55), 0, 32),
            (f0 + 85, N(f0 + 85) + F_ * 3.0 + L_ * 0.5 + Vector((0, 0, 0.15)), N(f0 + 85), 0, 34),   # glides in front
            (f1, N(f1) + F_ * 3.6 - L_ * 0.3 + Vector((0, 0, 0.2)), N(f1) + Vector((0, 0, 0.1)), 0, 32)]
    kit.cam_keys(cam, f0, f1, keys, seed=2)
    ev('street', f0)
    return s

BUILDERS = {'A': build_A, 'B': build_B}

def build(shot):
    EVENTS.clear()
    s = BUILDERS[shot]()
    os.makedirs(os.path.join(REPO, 'build', 'norton'), exist_ok=True)
    json.dump(EVENTS, open(os.path.join(REPO, 'build', 'norton', f'events_{shot}.json'), 'w'))
    return s
