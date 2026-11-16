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
from lib import mat, box, box_mm, cyl, sphere
import norton_sets as ns, norton_chars as nc
from norton_timing import SHOTS, TOTAL_FRAMES, FPS
TUNE = json.loads(os.environ.get('NORTON_TUNE', '{}'))          # hand-clearance tuning (frame check)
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
    # keep the original's parent chain (Man Player's armature sits under a 0.01-scale FBX empty, not the root directly)
    P = a.arm.matrix_world @ a.arm.matrix_basis.inverted()
    arm.matrix_parent_inverse = a.root.matrix_world.inverted() @ P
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
            bf, bz = TUNE.get('Bf', 0.13), TUNE.get('Bz', 0.11)
            brim = a.P('head') + F_ * bf - L_ * 0.05 + Vector((0, 0, bz))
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

# ---------------------------------------------------------------- helpers for the rest
def still_pose(a, pos, yaw, f0, f1, pose_fn, step=1):
    """Pose an actor every `step` frames with pose_fn(a, f, yaw) after a neutral stand at pos (on the ground)."""
    for f in range(f0, f1 + 1, step):
        kit.stand(a, pos, yaw); kit.arms_hang(a, yaw)
        pose_fn(a, f, yaw)
        a.commit(f)
    a.finalize()

def flat_cam(cam, f0, f1, keys):
    kit.cam_keys(cam, f0, f1, keys, seed=f0)

def expr(a, f, **vals):
    a.shape(f, **vals)

def norton_face_light(target, strength=60):
    L = lib.light('face_fill', 'AREA', target + Vector((0.4, -1.2, 0.5)), strength, col=(1.0, 0.88, 0.72), size=0.8)
    L.rotation_euler = lib.look_rot(L.location, target)
    return L

# ---------------------------------------------------------------- C: rice, then the crash
def build_C():
    f0, f1 = SHOTS['C']
    s = base_scene(f0, f1)
    ns.daylight(0.95)
    objs, board = ns.waterfront()
    up = ns.price_text('price_up', board, '$0.12 ▲'); crash = ns.price_text('price_down', board, '$0.03 ▼', col=(0.95, 0.25, 0.2))
    t_crash = f0 + 48                                         # 11.3 s
    kit.keyed_visibility(up, [(f0 - 5, t_crash - 1)]); kit.keyed_visibility(crash, [(t_crash, f1 + 5)])
    n = nc.make_norton('norton')
    pos = Vector((-1.2, 1.0, 0.0)); yaw = math.radians(10)
    sacks_pt = Vector((3.5, 3.6, 1.2))
    def pose(a, f, yaw_):
        F, Lt = fwd(yaw_), left(yaw_)
        if f < t_crash:
            u = smooth((f - f0) / 8.0)
            d = (sacks_pt - (a.P('Rarm') + pos)).normalized()
            a.arm_ik('R', a.P('Rarm') + d * 0.55 * u + (a.P('hips') - Lt * 0.25 - a.P('Rarm')) * (1 - u), -Lt + Vector((0, 0, -0.5)))
            a.hand('R', d, Vector((0, 0, -1)))
            a.curl('R', [0.05, 1.4, 1.5, 1.5], thumb=0.6)
            a.look((sacks_pt - pos).normalized() + Vector((0, 0, 0.1)))
        else:
            u = smooth((f - t_crash) / 6.0)
            for sd, sg in (('L', 1), ('R', -1)):
                side_head = a.P('head') + Lt * sg * TUNE.get('Cl', 0.14) + Vector((0, 0, TUNE.get('Cz', 0.0))) + F * 0.0
                a.arm_ik(sd, (a.P('hips') + Lt * sg * 0.25).lerp(side_head - Lt * sg * 0.0 + Vector((0, 0, -0.03)), u), Lt * sg + Vector((0, 0, -0.3)))
                a.hand(sd, Vector((0, 0, 1)), -Lt * sg)
                a.curl(sd, 0.5, thumb=0.4)
            a.look(F + Vector((0, 0, -0.05)))
    still_pose(n, pos, yaw, f0 - 1, f1 + 1, pose)
    expr(n, f0, mouthSmile=0.6, jawOpen=0.0, browInnerUp=0.0, eyeWideLeft=0, eyeWideRight=0)
    expr(n, t_crash, mouthSmile=0.0, jawOpen=0.0)
    expr(n, t_crash + 6, mouthSmile=0.0, jawOpen=0.6, mouthOpen=0.5, mouthFrownLeft=0.8, mouthFrownRight=0.8,
         browInnerUp=1.0, browOuterUpLeft=0.6, browOuterUpRight=0.6, eyeWideLeft=1.0, eyeWideRight=1.0)
    head = pos + Vector((0, 0, 1.6))
    norton_face_light(head, 25)
    cam = shot_camera(28)
    F = fwd(yaw)
    mid = Vector((1.15, 2.3, 1.15))                                                            # between Norton and the sacks
    keys = [(f0, Vector((-3.5, -4.0, 1.9)), mid, 0, 24),                                       # Norton + the rice stack
            (f0 + 24, Vector((-2.6, -3.4, 1.8)), mid + Vector((-0.3, 0, 0.05)), 0, 24),
            (t_crash - 8, Vector((-3.3, 1.2, 2.1)), Vector((-3.5, 4.5, 2.2)), 0, 30),              # the price board
            (t_crash + 8, Vector((-3.4, 2.3, 2.2)), Vector((-3.5, 4.5, 2.05)), 0, 34),
            (t_crash + 22, head + F * 1.7 + Vector((0, 0, 0.0)), head, 0, 34),
            (f1, head + F * 0.85, head + Vector((0, 0, 0.02)), 0, 40)]                             # fast push-in on his face
    flat_cam(cam, f0, f1, keys)
    ev('harbor', f0); ev('sad_trombone', f0 + 66)
    return s

# ---------------------------------------------------------------- D + E: the mirror, the match cut, the emperor
def build_DE():
    f0, f1 = SHOTS['DE']
    s = base_scene(f0, f1)
    ns.mirror_room()
    cut = 385                                   # 16.0 s: 'He declared himself...'
    pos = Vector((0.0, 1.35, 0.0)); yaw = math.pi       # facing the mirror (+y)
    n1 = nc.make_norton('norton_suit'); n2 = nc.make_norton('norton_emp', uniform=True)
    def pose1(a, f, yaw_):
        u = smooth((f - (f0 + 30)) / 24.0)
        a.bend('spine1', 0.25 * (1 - u), left(yaw_))                       # slumped, then straightens up
        a.look(fwd(yaw_) + Vector((0, 0, -0.35 * (1 - u))))
    def pose2(a, f, yaw_):
        F, Lt = fwd(yaw_), left(yaw_)
        a.bend('spine1', -0.04, Lt)
        for sd, sg in (('L', 1), ('R', -1)):             # hands behind the back
            a.arm_ik(sd, a.P('hips') - F * 0.17 + Lt * sg * 0.05, Lt * sg * 0.6 + F * 0.6)
            a.hand(sd, (-Lt * sg + Vector((0, 0, -0.4))).normalized(), -F); a.curl(sd, 0.6, thumb=0.4)
        u = smooth((f - (cut + 6)) / 12.0)
        a.look(F + Vector((0, 0, 0.18 * u)))                                  # raises his chin proudly
    still_pose(n1, pos, yaw, f0 - 1, cut + 1, pose1)
    still_pose(n2, pos, yaw, cut - 1, f1 + 1, pose2)
    for o in [n1.root] + list(n1.root.children_recursive): kit.keyed_visibility(o, [(f0 - 5, cut - 1)]) if o.type != 'EMPTY' else None
    for o in [n2.root] + list(n2.root.children_recursive): kit.keyed_visibility(o, [(cut, f1 + 5)]) if o.type != 'EMPTY' else None
    expr(n1, f0, mouthSmile=0.0, browInnerUp=0.6); expr(n1, f0 + 50, browInnerUp=0.0, browDownLeft=0.6, browDownRight=0.6)
    expr(n2, cut, mouthSmile=0.2); expr(n2, cut + 14, mouthSmile=0.7, browInnerUp=0.0)
    head = pos + Vector((0, 0, 1.62))
    cam = shot_camera(32)
    mirror_c = Vector((0, 2.42, 1.4))
    # glide around him to see him in the mirror; match cut on the reflection; fast pull back to reveal him
    keys = [(f0, Vector((1.5, -0.9, 1.85)), mirror_c, 0, 28),
            (f0 + 40, Vector((0.95, -0.1, 1.8)), mirror_c, 0, 32),
            (cut - 4, Vector((0.7, 0.45, 1.78)), mirror_c + Vector((0, 0, 0.15)), 0, 36),     # tight on the reflection
            (cut + 4, Vector((0.7, 0.45, 1.78)), mirror_c + Vector((0, 0, 0.15)), 0, 36),     # match cut: now in uniform
            (cut + 34, Vector((-0.9, -0.9, 1.6)), pos + Vector((0, 0, 1.15)), 0, 28),         # pulls back fast
            (f1, Vector((-1.4, -1.9, 1.45)), pos + Vector((0, 0, 1.05)), 0, 24)]
    flat_cam(cam, f0, f1, keys)
    ev('sting_small', cut)
    return s

# ---------------------------------------------------------------- F1: writing with the quill
def quill(name):
    m = kit.fabric(name + '_m', (0.95, 0.94, 0.9), rough=0.9, noise=0.2, scale=300)
    root = lib.empty(name)
    shaft = cyl(name + '_shaft', 0.0025, 0.26, (0, 0, -0.06), mat('quill_shaft', (0.9, 0.88, 0.8), 0.4), seg=8); shaft.parent = root
    bm = bmesh.new(); rows = []
    for k in range(11):
        u = k / 10; z = 0.02 + 0.18 * u; w = 0.022 * math.sin(math.pi * min(1, u * 1.1)) + 0.002
        rows.append([bm.verts.new((-w, 0, z)), bm.verts.new((w * 0.6, 0, z))])
    for r0, r1 in zip(rows[:-1], rows[1:]): bm.faces.new((r0[0], r0[1], r1[1], r1[0]))
    vane = lib.mesh_obj(name + '_vane', bm, m, smooth=True); vane.parent = root
    nib = cyl(name + '_nib', 0.0025, 0.012, (0, 0, -0.072), mat('ink_nib', (0.05, 0.05, 0.06), 0.3), seg=8, r2=0.0002); nib.parent = root
    return root

def build_F1():
    f0, f1 = SHOTS['F1']
    s = base_scene(f0, f1)
    desk = lib.box_mm('desk_top', (-0.7, -0.4, 0.74), (0.7, 0.4, 0.78), lib.wood_mat('desk2', (0.3, 0.17, 0.08), scale=8, rough=0.35))
    lib.box_mm('desk_body', (-0.65, -0.35, 0.0), (0.65, 0.35, 0.74), lib.wood_mat('desk3', (0.25, 0.14, 0.07)))
    lib.box_mm('room_floor2', (-3, -3, -0.05), (3, 3, 0), lib.wood_mat('fl2', (0.3, 0.2, 0.12), planks=True))
    tex = ns.proclamation_texture(os.path.join(REPO, 'build', 'norton', 'proclamation.png'))
    paper = ns.uv_quad('proclamation', 0.3, 0.39, (0.05, -0.05, 0.781), ns.img_mat('procm', tex, 0.9), rot=(0, 0, 0))
    ink = cyl('inkwell', 0.035, 0.06, (0.32, 0.12, 0.78), mat('inkglass', (0.05, 0.05, 0.08), 0.1), seg=16)
    lib.light('desk_lamp', 'POINT', (0.35, 0.25, 1.25), 60, col=(1.0, 0.8, 0.55), size=0.1)
    lib.world_color((0.2, 0.17, 0.13), 1.0)
    n = nc.make_norton('norton', uniform=True)
    pos = Vector((0.05, -0.65, 0.0)); yaw = 0.0                    # standing at the desk, writing (+y forward is away from camera? fwd(0) = -y)
    yaw = math.pi                                                   # faces +y (the desk)
    q = quill('quill')
    sign0 = f0 + 24
    paper_c = Vector((0.05, -0.05, 0.781))
    def pose(a, f, yaw_):
        F, Lt = fwd(yaw_), left(yaw_)
        a.bend('spine1', 0.45, Lt); a.bend('chest', 0.15, Lt)
        t = (f - f0) / FPS
        wob = Vector((0.012 * math.sin(t * 22), 0.008 * math.sin(t * 9), 0))
        if f >= sign0:                       # signature with a flourish
            u = (f - sign0) / 18.0
            wob = Vector((0.06 * math.sin(u * 6.0) * min(1, u), -0.03 + 0.05 * u, 0)) if u < 1.2 else Vector((0.06, 0.03, 0.02))
        tip = paper_c + Vector((0.0, -0.06, 0.004)) + wob
        a.arm_ik('R', tip + Vector((0.035, -0.07, 0.065)), Vector((1, 0, -0.6)))
        a.hand('R', (Vector((0, 1, 0)) + Vector((0, 0, -1.0))).normalized(), Vector((-0.6, 0, -1)))
        a.curl('R', [0.75, 1.1, 1.3, 1.4], thumb=1.0)
        a.arm_ik('L', paper_c + Vector((-0.24, -0.16, 0.035)), Lt + Vector((0, 0, -0.6)))
        a.hand('L', Vector((0, 1, 0)), Vector((0, 0, -1))); a.curl('L', 0.15, thumb=0.2)
        a.look((paper_c - (pos + Vector((0, 0, 1.6)))).normalized())
    still_pose(n, pos, yaw, f0 - 1, f1 + 1, pose)
    s.frame_set(f0); n.sync(f0)
    kit.place_in_hand(n, 'R', q, grip_axis_local=Vector((1, 0, 0)), aim_local=Vector((0, 0, -1)), palm_off=0.022, along=0.0)
    cam = shot_camera(45)
    keys = [(f0, paper_c + Vector((0.55, 0.35, 0.45)), paper_c + Vector((0, -0.05, 0.03)), 0, 38),
            (f0 + 20, paper_c + Vector((0.4, 0.42, 0.38)), paper_c + Vector((0, -0.05, 0.03)), 0, 42),
            (f1, paper_c + Vector((0.15, 0.5, 0.36)), paper_c + Vector((0.02, -0.04, 0.02)), 0, 45)]
    flat_cam(cam, f0, f1, keys)
    ev('quill', f0 + 2); ev('quill', sign0)
    return s

# ---------------------------------------------------------------- F2: the printing press
def build_F2():
    f0, f1 = SHOTS['F2']
    s = base_scene(f0, f1)
    iron = mat('press_iron', (0.06, 0.06, 0.065), 0.4, metal=0.7)
    wood = lib.wood_mat('press_wood', (0.28, 0.17, 0.09))
    lib.box_mm('pr_floor', (-6, -6, -0.05), (6, 6, 0), lib.wood_mat('pfl', (0.25, 0.18, 0.12), planks=True))
    lib.box_mm('pr_wall', (-6, 3, 0), (6, 3.1, 4), ns.bsets.board_mat('prw', (0.4, 0.33, 0.25), horizontal=True, board=0.18))
    for sx in (-0.6, 0.6): lib.box(f'press_side{sx}', (0.18, 0.5, 2.2), (sx, 0, 1.1), iron)
    lib.box('press_head', (1.4, 0.55, 0.3), (0, 0, 2.15), iron)
    lib.box('press_bed', (1.6, 1.2, 0.12), (0, -0.2, 0.9), wood)
    platen = lib.box('press_platen', (0.9, 0.7, 0.12), (0, -0.05, 1.6), iron)
    screw = cyl('press_screw', 0.06, 0.6, (0, -0.05, 1.66), iron, seg=12)
    lib.parent_keep(screw, platen)
    slam = f0 + 4
    for ff, z in ((f0, 1.6), (slam, 1.03), (slam + 6, 1.03), (slam + 12, 1.6)):
        platen.location.z = z; platen.keyframe_insert('location', frame=ff)
    tex = ns.newspaper_1859(os.path.join(REPO, 'build', 'norton', 'paper_1859.png'))
    paper = ns.uv_quad('paper1859', 0.6, 0.8, (0, -0.15, 0.97), ns.img_mat('np1859', tex, 0.85), rot=(0, 0, 0))
    # stays on the bed (nothing floats): the camera comes down onto the printed page instead
    lib.light('pr_light', 'AREA', (0, -1.5, 3.2), 300, col=(1.0, 0.86, 0.66), size=2.5)
    lib.world_color((0.15, 0.13, 0.1), 1.0)
    cam = shot_camera(28)
    keys = [(f0, Vector((1.8, -1.4, 1.6)), Vector((0, 0, 1.2)), 0, 26), (slam + 10, Vector((0.9, -1.9, 1.5)), Vector((0, -0.3, 1.0)), 0, 30),
            (f1, Vector((0.0, -0.62, 1.68)), Vector((0, -0.15, 0.97)), 0, 32)]                 # down onto the page (platen is up)
    flat_cam(cam, f0, f1, keys)
    ev('press_slam', slam)
    return s

# ---------------------------------------------------------------- G: inspecting the city
def build_G():
    f0, f1 = SHOTS['G']
    s = base_scene(f0, f1)
    ns.daylight(1.0); ns.street(y0=-20.0, y1=80.0)
    n = nc.make_norton('norton', uniform=True)
    lamp_y = 15.0; lamp = Vector((-(ns.ROAD_W / 2 + 0.35), lamp_y, ns.gz(lamp_y) + 3.3))
    yaw = math.pi                                  # up the street (+y)
    start = Vector((-2.6, 2.0, 0)); stop0, stop1 = f0 + 52, f0 + 76         # stops to inspect the gas lamp
    def behind(a, f, yaw_, sw):
        F, Lt = fwd(yaw_), left(yaw_)
        for sd, sg in (('L', 1), ('R', -1)):
            a.arm_ik(sd, a.P('hips') - F * 0.17 + Lt * sg * 0.05, Lt * sg * 0.6 + F * 0.6)
            a.hand(sd, (-Lt * sg + Vector((0, 0, -0.4))).normalized(), -F); a.curl(sd, 0.6, thumb=0.4)
    def look(f):
        if stop0 - 6 <= f <= stop1:
            return (lamp - (n.root.matrix_world @ n.P('head'))).normalized()
        return fwd(math.pi) + Vector((0, 0, -0.02))
    # walk, stop, walk: plants generated in two legs
    d = fwd(yaw); stride = 0.5; step = 13
    pl = slope_plants(start, d, 5, stride, f0 - 6, step)
    last_y = max(p.y for s_, p, fr in pl); t_rest = max(fr for s_, p, fr in pl)
    pl2 = slope_plants(Vector((start.x, last_y - 0.0, 0)), d, 6, stride, max(stop1, t_rest + 1), step)
    pl += [x for x in pl2[2:]]
    steps = []
    kit.gait(n, pl, f0, f1, swing=9, lift=0.07, yaw_fn=lambda f: yaw, pitch=0.02, bob=0.02, upper=behind, look=look, sound=steps)
    n.finalize()
    for f in steps: ev('step_wood', f)
    for i, (x, y, yw) in enumerate(((1.2, 12.0, 0.0), (2.8, 22.0, 0.0), (-0.6, 30.0, 0.0))):
        a = nc.make_townsman(f'pg{i}', kind='man' if i % 2 == 0 else 'dave', role=('crowd_brown', 'crowd_grey', 'crowd_brown')[i])
        walker(a, Vector((x, y, 0)), yw, f0 - 2, f1 + 2, stride=0.45, step=12,
               look=lambda f: fwd(0.0) + left(0.0) * 0.6)
        a.shape(f0, mouthSmile=0.7)
    cam = shot_camera(30)
    def N(f):
        n.sync(f); return n.root.matrix_world @ n.P('chest')
    Lt, F = left(math.pi), fwd(math.pi)
    # one continuous orbit around him (side -> behind, looking up the street at the lamp -> other side), keyed every 6
    # frames on his actual position so he never leaves the frame
    keys = []
    for f in list(range(f0, f1, 6)) + [f1]:
        u = (f - f0) / (f1 - f0); th = math.pi * (0.1 + 0.8 * smooth(u))
        dist = 2.4 - 0.5 * math.sin(math.pi * u)
        eye = N(f) + (-Lt * math.cos(th) - F * math.sin(th)) * dist + Vector((0, 0, 0.15 + 0.25 * math.sin(math.pi * u)))
        keys.append((f, eye, N(f) + Vector((0, 0, 0.05)), 0, 30))
    flat_cam(cam, f0, f1, keys)
    ev('street', f0)
    return s

# ---------------------------------------------------------------- H1: banknotes
def build_H1():
    f0, f1 = SHOTS['H1']
    s = base_scene(f0, f1)
    face = os.path.join(REPO, 'build', 'norton', 'norton_face.png')
    if not os.path.exists(face):
        face = None
    tex = ns.banknote_texture(os.path.join(REPO, 'build', 'norton', 'banknote.png'), face)
    lib.box_mm('table', (-1, -1, 0.7), (1, 1, 0.74), lib.wood_mat('tbl', (0.3, 0.17, 0.08), scale=8, rough=0.35))
    nm = ns.img_mat('note_m', tex, 0.8)
    rng = random.Random(3)
    for k in range(9):
        o = ns.uv_quad(f'note{k}', 0.32, 0.146, (rng.uniform(-0.03, 0.03), rng.uniform(-0.02, 0.02), 0.7405 + 0.0012 * k), nm, rot=(0, 0, rng.uniform(-0.12, 0.12)))
    lib.light('note_light', 'AREA', (0.3, -0.4, 1.4), 80, col=(1.0, 0.88, 0.7), size=0.8)
    lib.world_color((0.18, 0.15, 0.12), 1.0)
    cam = shot_camera(50)
    top = Vector((0, 0, 0.75))
    keys = [(f0, top + Vector((0.35, -0.45, 0.35)), top, 0, 45), (f0 + 20, top + Vector((0.05, -0.3, 0.32)), top, 0, 50),
            (f1, top + Vector((-0.12, -0.22, 0.26)), top + Vector((-0.04, 0, 0)), 0, 55)]
    flat_cam(cam, f0, f1, keys)
    return s

# ---------------------------------------------------------------- H2: the shop
def build_H2():
    f0, f1 = SHOTS['H2']
    s = base_scene(f0, f1)
    ns.shop_counter()
    lib.world_color((0.25, 0.22, 0.18), 1.0)
    n = nc.make_norton('norton', uniform=True)
    k = nc.make_shopkeeper('shopkeeper')
    note = ns.uv_quad('note_hand', 0.16, 0.073, (0, 0, 0), ns.img_mat('note_m2', ns.banknote_texture(os.path.join(REPO, 'build', 'norton', 'banknote.png'))), rot=(0, 0, 0))
    goods = lib.box('goods', (0.18, 0.12, 0.12), (0.3, 0.35, 1.11), kit.fabric('parcel', (0.65, 0.55, 0.4), noise=0.2))
    give = f0 + 14; take = f0 + 24
    npos = Vector((0.0, -0.75, 0.0)); kpos = Vector((0.0, 1.35, 0.0))
    mid = Vector((-0.05, 0.35, 1.12))
    def npose(a, f, yaw_):
        F, Lt = fwd(yaw_), left(yaw_)
        u = smooth((f - f0) / 10.0) * (1 - smooth((f - (take + 2)) / 8.0))
        a.arm_ik('R', (a.P('hips') - Lt * 0.25).lerp(mid - npos + Vector((0.04, -0.07, 0.02)) + npos * 0 , u) if False else (a.P('hips') - Lt * 0.25).lerp(mid - npos - F * 0.0 + Vector((0.0, -0.08, 0.0)), u), -Lt + Vector((0, 0, -0.6)))
        a.hand('R', F, Vector((0, 0, -1))); a.curl('R', 0.6 * u + 0.35 * (1 - u), thumb=0.7 * u)
        a.look(((kpos + Vector((0, 0, 1.55))) - (npos + Vector((0, 0, 1.62)))).normalized())
    def kpose(a, f, yaw_):
        F, Lt = fwd(yaw_), left(yaw_)
        u = smooth((f - give) / 8.0)
        if f < take + 6:
            a.arm_ik('R', (a.P('hips') - Lt * 0.25).lerp(mid - kpos + Vector((0.0, 0.08, 0.0)), u), -Lt + Vector((0, 0, -0.6)))
            a.hand('R', F, Vector((0, 0, -1))); a.curl('R', 0.6 * u, thumb=0.5 * u)
        else:                                        # shrugs and slides the goods over
            v = smooth((f - take - 6) / 8.0)
            for sd, sg in (('L', 1), ('R', -1)):
                a.arm_ik(sd, a.P('hips') + Lt * sg * 0.3 + F * 0.15 + Vector((0, 0, 0.1 * v)), Lt * sg + Vector((0, 0, -0.5)))
                a.hand(sd, F + Vector((0, 0, 0.5 * v)), Vector((0, 0, 1)) * v + (-Lt * sg) * (1 - v)); a.curl(sd, 0.2, thumb=0.1)
            a.rot('Lclav', Quaternion(F, 0.12 * v)) if 'Lclav' in a.map else None
        a.look(((npos + Vector((0, 0, 1.62))) - (kpos + Vector((0, 0, 1.5)))).normalized())
    still_pose(n, npos, math.pi, f0 - 1, f1 + 1, npose)
    still_pose(k, kpos, 0.0, f0 - 1, f1 + 1, kpose)
    k.shape(take + 6, mouthSmile=0.2, browInnerUp=0.0); k.shape(take + 12, mouthSmile=0.5, browInnerUp=0.8)
    s.frame_set(f0 + 10); n.sync(f0 + 10)
    kit.place_in_hand(n, 'R', note, grip_axis_local=Vector((1, 0, 0)), aim_local=Vector((0, 1, 0)), palm_off=0.015, along=0.04)
    # the note passes to the shopkeeper's hand at 'take'
    note2 = bpy.data.objects.new('note_hand2', note.data); lib.link(note2)
    s.frame_set(take); k.sync(take)
    kit.place_in_hand(k, 'R', note2, grip_axis_local=Vector((1, 0, 0)), aim_local=Vector((0, 1, 0)), palm_off=0.015, along=0.04)
    kit.keyed_visibility(note, [(f0 - 5, take - 1)]); kit.keyed_visibility(note2, [(take, f1 + 5)])
    for ff, x in ((take + 8, 0.3), (take + 16, -0.15)):
        goods.location.x = x; goods.keyframe_insert('location', frame=ff)
    cam = shot_camera(30)
    keys = [(f0, Vector((1.5, -1.9, 2.05)), Vector((0, 0.45, 1.25)), 0, 22), (f0 + 20, Vector((1.0, -1.3, 1.85)), Vector((0, 0.5, 1.25)), 0, 24),
            (f1, Vector((0.55, -0.55, 1.7)), Vector((0, 0.7, 1.3)), 0, 26)]          # pushes in over his shoulder, over the counter
    flat_cam(cam, f0, f1, keys)
    ev('register', take + 4)
    return s
# ---------------------------------------------------------------- I: arrested, the city gets mad
def cuff_pair(a, name):
    """Handcuffs closed around both wrists: one ring parented to each hand bone (they follow the hands)."""
    rings = ns.handcuffs(name, Vector())
    for k, sd in enumerate(('L', 'R')):
        w = a.P(sd + 'hand'); fwdh = (a.P(sd + 'middle1') - w).normalized()
        o = rings[k]
        o.location = a.root.matrix_world @ (w - fwdh * 0.035)
        o.rotation_euler = (a.root.matrix_world.to_3x3() @ fwdh).to_track_quat('Y', 'Z').to_euler()
        o.parent = a.root; bpy.context.view_layer.update(); lib.bone_parent(o, a.arm, a.map[sd + 'hand'])
    rings[2].hide_render = True
    return rings

def build_I(part=1):
    """I1: the arrest (Norton + officer). I2: hard cut to the angry crowd (separate shot: nothing pops in)."""
    f0, f1 = SHOTS[f'I{part}']
    s = base_scene(f0, f1)
    ns.daylight(1.0); ns.street(y0=-20.0, y1=70.0)
    npos = Vector((0.6, 10.0, ns.gz(10.0))); yaw = math.pi
    cpos = npos + Vector((0, 0.6, ns.gz(10.6) - ns.gz(10.0)))
    cam = shot_camera(30)
    if part == 1:
        n = nc.make_norton('norton', uniform=True)
        c = nc.make_officer('officer')
        def npose(a, f, yaw_):
            F, Lt = fwd(yaw_), left(yaw_)
            for sd, sg in (('L', 1), ('R', -1)):            # wrists together in front (cuffed)
                a.arm_ik(sd, a.P('hips') + F * 0.28 + Lt * sg * 0.06 + Vector((0, 0, 0.05)), Lt * sg * 0.8 + Vector((0, 0, -0.5)))
                a.hand(sd, F + Vector((0, 0, -0.3)), -Lt * sg); a.curl(sd, 0.5, thumb=0.4)
            a.look((cpos + Vector((0, 0, 1.6)) - (npos + Vector((0, 0, 1.6)))).normalized() + Vector((0, 0, 0.15)))
        def cpose(a, f, yaw_):
            F, Lt = fwd(yaw_), left(yaw_)
            for sd, sg in (('L', 1), ('R', -1)):            # hands on the cuffs / Norton's wrists (world space)
                a.arm_ik(sd, npos + Vector((sg * TUNE.get('Ix', 0.13), TUNE.get('Iy', 0.45), 1.0)), Lt * sg * 0.8 + Vector((0, 0, -0.5)))
                a.hand(sd, F + Vector((0, 0, -0.2)), -Lt * sg); a.curl(sd, 0.9, thumb=0.6)
            a.look(F + Vector((0, 0, -0.4)))
        still_pose(n, npos, yaw, f0 - 1, f1 + 1, npose)
        still_pose(c, cpos, 0.0, f0 - 1, f1 + 1, cpose)
        n.shape(f0, browDownLeft=0.0, mouthFrownLeft=0.0)
        n.shape(f0 + 10, browInnerUp=0.0, browDownLeft=0.8, browDownRight=0.8, mouthFrownLeft=0.7, mouthFrownRight=0.7)
        s.frame_set(f0); n.sync(f0); cuff_pair(n, 'cuffs')
        head = npos + Vector((0, 0, 1.55)); mid = head + Vector((0, 0.3, -0.4))
        keys = [(f0, head + Vector((2.3, -0.4, 0.1)), mid, 0, 30),              # both of them, the cuffs
                (f0 + 28, head + Vector((2.0, 1.2, -0.2)), mid, 0, 30),         # arcs round the officer
                (f1, head + Vector((1.5, 0.8, 0.05)), head + Vector((0, 0, -0.05)), 0, 32)]    # onto Norton's frown (front-side)
        flat_cam(cam, f0, f1, keys)
        ev('cuffs', f0 + 8)
        return s
    # part 2: the angry crowd, townsfolk shaking fists (raised high and out in front: clear of their heads)
    rng = random.Random(9)
    for i in range(7):
        a = nc.make_townsman(f'ang{i}', kind='man' if i % 2 == 0 else 'dave', role=('crowd_brown', 'crowd_grey', 'mourner')[i % 3])
        pos = Vector((-3.0 + i * 1.0, 20.0 + rng.uniform(-0.6, 0.6), 0)); pos.z = ns.gz(pos.y)
        def fist(a, f, yaw_, i=i):
            F, Lt = fwd(yaw_), left(yaw_)
            shake = 0.06 * math.sin((f - f0) * 1.2 + i)
            a.arm_ik('R', a.P('head') - Lt * 0.22 + F * 0.3 + Vector((0, 0, 0.3 + shake)), -Lt + Vector((0, 0, -0.3)))
            a.hand('R', Vector((0, 0, 1)), F); a.curl('R', 1.5, thumb=1.0)
            a.look(F + Vector((0, 0, 0.05)))
        still_pose(a, pos, 0.0, f0 - 1, f1 + 1, fist)
        a.shape(f0, browDownLeft=1.0, browDownRight=1.0, jawOpen=0.4, mouthFrownLeft=0.7, mouthFrownRight=0.7)
    keys = [(f0, Vector((0.0, 15.2, ns.gz(15.2) + 1.65)), Vector((0, 20, ns.gz(20) + 1.5)), 0, 28),
            (f1, Vector((0.0, 14.2, ns.gz(14.2) + 5.2)), Vector((0, 20, ns.gz(20) + 1.3)), 0, 26)]     # crane up over the angry crowd
    flat_cam(cam, f0, f1, keys)
    ev('angry_crowd', f0)
    return s

# ---------------------------------------------------------------- J1: the chief unlocks the cuffs
def build_J1():
    f0, f1 = SHOTS['J1']
    s = base_scene(f0, f1)
    ns.police_station(); lib.world_color((0.2, 0.18, 0.15), 1.0)
    n = nc.make_norton('norton', uniform=True); ch = nc.make_officer('chief')
    npos = Vector((0.0, 0.0, 0.0)); cpos = Vector((0.0, 0.62, 0.0))
    off = f0 + 18
    def npose(a, f, yaw_):
        F, Lt = fwd(yaw_), left(yaw_)
        u = smooth((f - off) / 8.0)
        for sd, sg in (('L', 1), ('R', -1)):
            together = a.P('hips') + F * 0.28 + Lt * sg * 0.06 + Vector((0, 0, 0.05))
            apart = a.P('hips') + Lt * sg * 0.25 + Vector((0, 0, -0.05))
            a.arm_ik(sd, together.lerp(apart, u), Lt * sg * 0.8 + Vector((0, 0, -0.5)))
            a.hand(sd, (F + Vector((0, 0, -0.3))).lerp(Vector((0, 0, -1)), u), -Lt * sg); a.curl(sd, 0.5 - 0.15 * u, thumb=0.4)
        a.look(F + Vector((0, 0, 0.12)))
    def cpose(a, f, yaw_):
        F, Lt = fwd(yaw_), left(yaw_)
        u = smooth((f - off - 4) / 10.0)
        a.arm_ik('R', npos + Vector((0.04, 0.3, 1.0)) if u < 0.5 else a.P('hips') - Lt * 0.25, -Lt + Vector((0, 0, -0.5)))
        a.hand('R', F + Vector((0, 0, -0.2)), Vector((0, 0, -1))); a.curl('R', 0.9, thumb=0.7)
        if u > 0:                                       # gestures toward the door
            a.arm_ik('L', a.P('Larm') + (Lt * 0.6 + F * 0.3 + Vector((0, 0, -0.1))) * 0.62 * u + (a.P('hips') + Lt * 0.25 - a.P('Larm')) * (1 - u), Lt + Vector((0, 0, -0.4)))
            a.hand('L', (Lt + F * 0.5).normalized(), Vector((0, 0, 1))); a.curl('L', 0.1, thumb=0.1)
        a.look(-F * 0 + F + Vector((0, 0, -0.1)))
    still_pose(n, npos, 0.0, f0 - 1, f1 + 1, npose)
    still_pose(ch, cpos, math.pi, f0 - 1, f1 + 1, cpose)
    s.frame_set(f0); n.sync(f0); rings = cuff_pair(n, 'cuffs')
    for r in rings[:2]: kit.keyed_visibility(r, [(f0 - 5, off)])
    cam = shot_camera(30)
    c = Vector((0, 0.3, 1.1))
    keys = [(f0, c + Vector((1.6, -1.4, 0.3)), c, 0, 32), (off, c + Vector((0.9, -0.9, 0.0)), c + Vector((0, 0, -0.1)), 0, 38),
            (f1, c + Vector((1.9, -2.2, 0.4)), c + Vector((0, 0, 0.2)), 0, 30)]
    flat_cam(cam, f0, f1, keys)
    ev('cuffs', off)
    return s

# ---------------------------------------------------------------- J2: officers salute him
def build_J2():
    f0, f1 = SHOTS['J2']
    s = base_scene(f0, f1)
    ns.daylight(1.0); ns.street(y0=-20.0, y1=70.0)
    n = nc.make_norton('norton', uniform=True)
    yaw = math.pi; start = Vector((-0.8, 4.0, 0))
    sal0 = f0 + 18
    def upper(a, f, yaw_, sw):
        if sal0 + 6 <= f <= sal0 + 34:
            kit.arms_hang(a, yaw_, swingL=-sw, swingR=0, curl=0.4); salute(a, yaw_, dict(f=TUNE.get('Jf', 0.23), l=0.11, z=TUNE.get('Jz', 0.13)))   # returns the salute
        else:
            kit.arms_hang(a, yaw_, swingL=-sw, swingR=sw, curl=0.4)
    walker(n, start, yaw, f0 - 2, f1 + 2, stride=0.5, step=12, upper=upper, look=lambda f: fwd(math.pi) - left(math.pi) * (0.7 if sal0 <= f <= sal0 + 34 else 0.0))
    cops = []
    for k, (x, y) in enumerate(((1.4, 9.0), (1.4, 10.0))):
        c = nc.make_officer(f'cop{k}')
        pos = Vector((x, y, ns.gz(y)))
        def cpose(a, f, yaw_):
            if f >= sal0: salute(a, yaw_)
            a.look(fwd(yaw_) + Vector((0, 0, 0.0)))
        still_pose(c, pos, math.radians(-90), f0 - 1, f1 + 1, cpose)
        cops.append(c)
    n.shape(sal0 + 6, mouthSmile=0.0); n.shape(sal0 + 14, mouthSmile=0.7)
    cam = shot_camera(30)
    def N(f):
        n.sync(f); return n.root.matrix_world @ n.P('chest')
    cops_c = Vector((1.4, 9.5, ns.gz(9.5) + 1.2))
    o0, o1, o2 = Vector((-1.6, -3.4, 0.6)), Vector((-2.2, -2.2, 0.5)), Vector((-2.6, 0.4, 0.5))
    keys = []                                   # keyed every 6 frames on his position: he stays framed as he passes them
    for f in list(range(f0, f1, 6)) + [f1]:
        if f <= sal0 + 8:
            u = (f - f0) / (sal0 + 8 - f0); off = o0.lerp(o1, u); w = 0.55 - 0.05 * u
        else:
            u = (f - sal0 - 8) / (f1 - sal0 - 8); off = o1.lerp(o2, u); w = 0.5 + 0.35 * u
        keys.append((f, N(f) + off, N(f) * w + cops_c * (1 - w), 0, 22 + 2 * min(1.0, (f - f0) / (sal0 + 8 - f0))))
    flat_cam(cam, f0, f1, keys)
    return s

# ---------------------------------------------------------------- K: the bridge order
def build_K():
    f0, f1 = SHOTS['K']
    s = base_scene(f0, f1)
    kit.sun_sky(elev=30, rot=60, strength=0.12, sun_energy=3.8, warm=(1.0, 0.85, 0.65))
    ns.bay_hill()
    n = nc.make_norton('norton', uniform=True)
    pos = Vector((0, 0, 30.0 - 0.013)); yaw = math.pi           # faces +y (the bay); feet on the curved hill top
    order = ns.uv_quad('order', 0.21, 0.28, (0, 0, 0), ns.img_mat('order_m', ns.proclamation_texture(os.path.join(REPO, 'build', 'norton', 'proclamation.png'))))
    def pose(a, f, yaw_):
        F, Lt = fwd(yaw_), left(yaw_)
        u = smooth((f - f0) / 10.0)
        a.arm_ik('R', a.P('Rarm') + (F * 0.8 + Vector((0, 0, 0.35))).normalized() * 0.58 * u + (a.P('hips') - Lt * 0.25 - a.P('Rarm')) * (1 - u), -Lt + Vector((0, 0, -0.3)))
        a.hand('R', (F + Vector((0, 0, 0.4))).normalized(), Vector((0, 0, -1))); a.curl('R', [0.05, 1.4, 1.5, 1.5], thumb=0.6)
        a.arm_ik('L', a.P('hips') + Lt * 0.22 + F * 0.25 + Vector((0, 0, 0.22)), Lt + Vector((0, 0, -0.5)))
        a.hand('L', F + Vector((0, 0, 0.6)), -Lt * 0.3 + F * -0.3); a.curl('L', [0.9, 1.0, 1.1, 1.2], thumb=0.8)
        a.look(F + Vector((0, 0, 0.05)))
    still_pose(n, pos, yaw, f0 - 1, f1 + 1, pose)
    s.frame_set(f0 + 12); n.sync(f0 + 12)
    kit.place_in_hand(n, 'L', order, grip_axis_local=Vector((1, 0, 0)), aim_local=Vector((0, 1, 0)), palm_off=0.01, along=0.03)
    n.shape(f0 + 10, mouthSmile=0.5)
    cam = shot_camera(28)
    head = pos + Vector((0, 0, 1.6))
    keys = []                                   # orbit at a safe distance: front-right -> over his shoulder (no pass through him)
    for f in range(f0, f0 + 49, 6):
        u = smooth((f - f0) / 48.0); th = math.radians(35 + 125 * u); dist = 2.5 + 0.6 * u
        eye = head + Vector((math.sin(th), math.cos(th), 0)) * dist + Vector((0, 0, -0.1 + 0.7 * u))
        keys.append((f, eye, head + Vector((0, 1.2 * u * u, -0.25 - 0.35 * u)), 0, 30 - 6 * u))      # stays on him
    keys.append((f1, head + Vector((0.5, -4.2, 3.2)), head + Vector((0, 9.0, -2.6)), 0, 22))      # rises behind him, bay beyond
    flat_cam(cam, f0, f1, keys)
    return s

# ---------------------------------------------------------------- L1: everyone laughed
def build_L1():
    f0, f1 = SHOTS['L1']
    s = base_scene(f0, f1)
    ns.daylight(1.0); ns.street(y0=-20.0, y1=70.0)
    people = []
    for i in range(6):
        a = nc.make_townsman(f'lg{i}', kind='man' if i % 2 == 0 else 'dave', role=('crowd_brown', 'crowd_grey', 'mourner')[i % 3])
        pos = Vector((-2.5 + i * 1.0, 12.0 + (i % 2) * 0.8, 0)); pos.z = ns.gz(pos.y)
        def laugh(a, f, yaw_, i=i):
            F, Lt = fwd(yaw_), left(yaw_)
            bob = 0.06 * math.sin((f - f0) * 1.4 + i)
            a.bend('spine1', 0.12 + bob, Lt)
            if i % 2 == 0:                               # pointing
                a.arm_ik('R', a.P('Rarm') + (F + Vector((0, 0, 0.55))).normalized() * 0.58, -Lt + Vector((0, 0, -0.3)))
                a.hand('R', (F + Vector((0, 0, 0.55))).normalized(), Vector((0, 0, -1))); a.curl('R', [0.05, 1.4, 1.5, 1.5], thumb=0.6)
            else:                                        # holding the belly
                for sd, sg in (('L', 1), ('R', -1)):
                    a.arm_ik(sd, a.P('hips') + F * 0.22 + Lt * sg * 0.08 + Vector((0, 0, 0.12)), Lt * sg + Vector((0, 0, -0.5)))
                    a.hand(sd, -Lt * sg, -F); a.curl(sd, 0.3, thumb=0.2)
            a.look(F + Vector((0, 0, 0.2 + bob)))
        still_pose(a, pos, 0.0, f0 - 1, f1 + 1, laugh)
        a.shape(f0, mouthSmile=1.0, jawOpen=0.45, eyeSquintLeft=0.6, eyeSquintRight=0.6)
        people.append(a)
    cam = shot_camera(28)
    c = Vector((0, 12.4, ns.gz(12.4) + 1.5))
    keys = [(f0, c + Vector((-1.8, -2.3, 0.1)), c + Vector((-0.8, 0, 0.1)), 0, 32),            # close on the laughing faces
            (f1, c + Vector((1.6, -2.2, 0.2)), c + Vector((0.8, 0, 0.1)), 0, 34)]
    flat_cam(cam, f0, f1, keys)
    ev('laugh', f0)
    return s

# ---------------------------------------------------------------- L2: present day, the bridge
def build_L2():
    f0, f1 = SHOTS['L2']
    s = base_scene(f0, f1)
    kit.sun_sky(elev=28, rot=70, strength=0.12, sun_energy=3.8, warm=(1.0, 0.85, 0.65))
    ns.bay_hill(); ns.modern_bridge()
    cam = shot_camera(26)
    keys = [(f0, Vector((60, 200, 95)), Vector((0, 700, 120)), 0, 24), (f0 + 35, Vector((40, 600, 85)), Vector((0, 1200, 110)), 0, 24),
            (f1, Vector((25, 1100, 78)), Vector((0, 1900, 90)), 0, 24)]          # glides fast along the bridge toward the city
    flat_cam(cam, f0, f1, keys)
    ev('triumph', 1031)
    return s

BUILDERS = {'A': build_A, 'B': build_B, 'C': build_C, 'DE': build_DE, 'F1': build_F1, 'F2': build_F2, 'G': build_G, 'H1': build_H1, 'H2': build_H2, 'I1': lambda: build_I(1), 'I2': lambda: build_I(2), 'J1': build_J1, 'J2': build_J2, 'K': build_K, 'L1': build_L1, 'L2': build_L2}

def build(shot):
    EVENTS.clear()
    s = BUILDERS[shot]()
    os.makedirs(os.path.join(REPO, 'build', 'norton'), exist_ok=True)
    json.dump(EVENTS, open(os.path.join(REPO, 'build', 'norton', f'events_{shot}.json'), 'w'))
    return s
