"""Keith Short scenes. usage: python keith_shots.py SCENE OUTDIR FIRST LAST SAMPLES W H   (global frames; env ONLY=, QC=1)"""
import bpy, sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Matrix, Quaternion
import numpy as np
from keith_chars import *
from keith_env import *
import keith_poses as KP
import qc

SCENE, OUT = sys.argv[1], sys.argv[2]
FIRST, LAST = int(sys.argv[3]), int(sys.argv[4]); SAMPLES = int(sys.argv[5]); RES = (int(sys.argv[6]), int(sys.argv[7]))
FPS = 30; T = lambda g: (g - 1) / FPS
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def ss_(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def cam_obj(lens):
    cd = bpy.data.cameras.new('Cam'); cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24
    c = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(c); sc.camera = c; return c


def key_cam(c, g, loc, tgt, roll=0.0):
    c.location = loc; q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y')
    c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = q @ Matrix.Rotation(roll, 4, 'Z').to_quaternion()
    c.keyframe_insert('location', frame=g); c.keyframe_insert('rotation_quaternion', frame=g)


def spline(keys, t):
    ts = [k[0] for k in keys]; i = max(0, min(len(keys) - 2, sum(1 for x in ts if x <= t) - 1))
    t0, t1 = ts[i], ts[i + 1]; u = min(1, max(0, (t - t0) / (t1 - t0)))
    def cr(idx):
        p0 = Vector(keys[max(0, i - 1)][idx]); p1 = Vector(keys[i][idx]); p2 = Vector(keys[i + 1][idx]); p3 = Vector(keys[min(len(keys) - 1, i + 2)][idx])
        return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    return cr(1), cr(2)


def face_yaw(d):
    """yaw that turns a character (canonical facing -Y) to face direction d"""
    return math.atan2(d.x, -d.y)


def keith(at=None):
    K, Kobjs = load_keith(); PK = Poser(K, BABY_MAP['hips'])
    KP.LEGS_K = (PK.world_len(BABY_MAP['thigh.L']), PK.world_len(BABY_MAP['shin.L']))
    return K, Kobjs, PK


def place(P, pose, meshes, h_fn, frame, ground_meshes=None):
    """apply pose and snap the lowest point of the feet/body onto the terrain under the character"""
    P.apply(pose); bpy.context.view_layer.update()
    snap_h(P, pose, ground_meshes or meshes, h_fn, frame=frame)


# ============================================================ A: hillside at dawn, Keith face down in the snow
def h_A(x, y):
    base = 0.16 * y + 0.35 * math.sin(x * 0.18) * math.cos(y * 0.11) + 0.08 * math.sin(x * 0.9 + y * 0.7)
    r = math.hypot(x, y); w = min(1, max(0, (r - 1.0) / 1.8)); w = w * w * (3 - 2 * w)
    return base * w + (0.0) * (1 - w)


def scene_A(first=FIRST, last=LAST, hide_keith_after=None):
    world_hdr('evening_road_01_puresky_4k.hdr', 0.5, rot=2.6)
    sun(5.0, (80, 0, 160), (1.0, 0.6, 0.33), angle=2)
    terrain(120, (0, 20, 0), h_A, res=170, bare=0.22)
    for p, r, s in (((-22, 32), 0.3, 1.0), ((18, 38), 1.9, 1.1), ((-40, 10), 0.9, 0.9), ((40, 14), 2.6, 1.0), ((0, 55), 1.2, 1.2)):
        pines(p, r, s, h_A)
    falling_snow((0, 2, h_A(0, 2)), size=(14, 14), height=8, count=3500, first=first, last=last, speed=0.7)
    K, Kobjs, PK = keith()
    for g in range(first, last + 1):
        t = T(g)
        pose = remap(KP.baby_facedown(t, 0.0, shiver=1.0, yaw=math.pi / 2), BABY_MAP)
        place(PK, pose, Kobjs, h_A, g)
    cam = cam_obj(30)
    for g in range(first, last + 1):
        t = T(g); k = ss_(0.0, 4.6, t) * 0.75 + t / 4.6 * 0.25
        c = PK.bone_world_head(BABY_MAP['chest']) if False else Vector((0.1, 0.0, 0.1))
        a = math.radians(-35 + 160 * k); d = 0.95 + 2.6 * k; hgt = 0.3 + 1.9 * k
        loc = c + Vector((math.cos(a) * d, math.sin(a) * d, hgt))
        loc.z = max(loc.z, h_A(loc.x, loc.y) + 0.15)
        key_cam(cam, g, loc, c + Vector((0, 0.25 * k, 0.04 + 0.2 * k)), roll=0.05 * (1 - k) * math.sin(t * 2))
    qc.char('Keith', K, Kobjs, BABY_MAP, radii=qc.CHILD_R)
    return dict(h=h_A, chars=[(K, Kobjs)])


# ============================================================ B: the ranch, grey afternoon (one continuous camera)
def h_B(x, y):
    return 0.12 * math.sin(x * 0.17) * math.cos(y * 0.13) + 0.05 * math.sin(x * 0.6 + y * 0.4)


def scene_B(first=FIRST, last=LAST):
    # green, sunny ranch afternoon: deliberately unlike the snowy wilderness (it is far away from where he is found)
    world_sky(1.5); sun(4.8, (50, 0, 30), (1.0, 0.92, 0.8), angle=3)
    BARN = (0.0, 14.0); BROT = math.radians(150)
    flat = lambda x, y: h_B(x, y) * min(1, max(0, (math.hypot(x - BARN[0], y - BARN[1]) - 9.5) / 4.0))
    tf = terrain(160, (0, 10, 0), flat, res=170, bare=0.15); tf.name = 'Ranchfield'; tf.data.materials[0] = grass_material()
    bobjs, (x0, x1, y0, y1) = barn(BARN, BROT, flat(*BARN))
    def off_barn(x, y, m=0.35):
        dx, dy = x - BARN[0], y - BARN[1]; lx = dx * math.cos(-BROT) - dy * math.sin(-BROT); ly = dx * math.sin(-BROT) + dy * math.cos(-BROT)
        ex = max(x0 - m - lx, lx - x1 - m, 0); ey = max(y0 - m - ly, ly - y1 - m, 0)
        return min(1.0, math.hypot(ex, ey) / 0.25)
    cb, sb = math.cos(BROT), math.sin(BROT)
    corners = [Vector((BARN[0] + x * cb - y * sb, BARN[1] + x * sb + y * cb, 0)) for x in (x0, x1) for y in (y0, y1)]
    front = sorted(corners, key=lambda c: c.y)[:2]
    C = min(front, key=lambda c: c.x).copy(); C.z = flat(C.x, C.y)
    print('BARN corner', C, 'corners', corners)
    fence([(-15, 3.5), (-4, 3.5)], flat, 'FenceL'); fence([(3, 3.5), (15, 3.5)], flat, 'FenceR'); fence([(15, 3.5), (15, 20)], flat, 'FenceS')
    for p, r in (((7.5, 7.2), 2.2), ((9.8, 9.0), 1.7), ((11.0, 5.8), 2.9)): cow(p, r, flat, (first, last))
    for p, r, s in (((-30, 45), 0.3, 1.0), ((22, 50), 1.9, 1.1), ((-55, 20), 0.9, 0.9), ((55, 25), 2.6, 1.0)): pines(p, r, s, flat)
    grass_field((C.x + 3.0, C.y - 4.0), 40, flat, density=110, mask=off_barn)
    # grandparents chatting by the yard
    GM, GMo, PGM = load_rpm('grandma'); GP, GPo, PGP = load_rpm('grandpa'); GPHAT = put_hat(GP, PGP, 'Head', 'fedora', (0.15, 0.12, 0.09), scale=0.95)
    GPOS = {'gm': Vector((C.x + 3.2, C.y - 3.0, 0)), 'gp': Vector((C.x + 4.0, C.y - 2.4, 0))}
    K, Kobjs, PK = keith()
    start = C + Vector((2.3, -2.7, 0))
    # route keeps clear of the three barrels standing against the barn wall near the corner
    path = [(4.4, start), (6.3, start + Vector((-0.35, 0.15, 0))), (9.6, C + Vector((0.9, -1.0, 0))), (10.9, C + Vector((-0.45, -0.85, 0))),
            (12.2, C + Vector((-0.55, 0.0, 0))), (13.0, C + Vector((-0.15, 0.75, 0)))]
    def kpos(t):
        for (t0, p0), (t1, p1) in zip(path[:-1], path[1:]):
            if t <= t1: u = max(0, (t - t0) / (t1 - t0)); return p0.lerp(p1, u), (p1 - p0)
        return path[-1][1], (path[-1][1] - path[-2][1])
    for g in range(first, last + 1):
        t = T(g)
        for P_, arm_, objs_, key in ((PGM, GM, GMo, 'gm'), (PGP, GP, GPo, 'gp')):
            pose = remap(stand_pose(), DAVE_MAP)
            other = GPOS['gp' if key == 'gm' else 'gm']
            pose['yaw'] = face_yaw(other - GPOS[key]) + 0.25 * math.sin(t * 0.7 + (1 if key == 'gm' else 0))
            pose['rots'] = {DAVE_MAP['head']: Rz(0.1 * math.sin(t * 1.3)) @ Rx(0.05 * math.sin(t * 0.9))}
            pose['loc'] = GPOS[key] - (arm_.matrix_world @ arm_.data.bones[DAVE_MAP['hips']].head_local) * Vector((1, 1, 0))
            place(P_, pose, objs_, flat, g, leg_meshes(objs_) if key != 'gm' else objs_)
        p, d = kpos(t)
        tt = t - 4.4
        pose = KP.baby_toddle(tt, 0.0, freq=1.8, speed=0.0)
        pose['loc'] = p - (K.matrix_world @ K.data.bones[BABY_MAP['hips']].head_local) * Vector((1, 1, 0))
        pose = remap(pose, BABY_MAP); pose['yaw'] = face_yaw(d) if d.length > 1e-4 else 0.0
        place(PK, pose, Kobjs, flat, g)
        K.hide_render = t > 12.9; K.keyframe_insert('hide_render', frame=g)
        for o in Kobjs: o.hide_render = t > 12.9; o.keyframe_insert('hide_render', frame=g)
    cam = cam_obj(32)
    Kp = lambda t: kpos(t)[0]
    keys = [(4.3, Kp(4.4) + Vector((2.6, -3.4, 1.9)), Kp(4.4) + Vector((0, 0, 0.4))),
            (6.3, Kp(6.3) + Vector((0.7, -1.2, 0.7)), Kp(6.3) + Vector((0, 0, 0.35))),
            (7.8, Kp(7.8) + Vector((-1.0, -3.0, 6.5)), Kp(7.8)),
            (9.2, C + Vector((5.5, -9.0, 17.0)), C + Vector((5.0, 2.0, 0))),
            (10.7, C + Vector((5.0, -6.0, 7.0)), C + Vector((0.5, -0.5, 0.3))),
            (12.2, C + Vector((2.0, -3.6, 2.0)), C + Vector((-0.3, 0.4, 0.4))),
            (13.4, C + Vector((-1.3, -2.6, 1.6)), C + Vector((-1.4, 1.6, 0.3))),
            (14.6, C + Vector((-2.6, -0.4, 1.4)), C + Vector((-1.6, 3.5, 0.2)))]
    for g in range(first, last + 1):
        loc, tgt = spline(keys, T(g)); loc.z = max(loc.z, flat(loc.x, loc.y) + 0.3)
        key_cam(cam, g, loc, tgt)
    qc.char('Keith', K, Kobjs, BABY_MAP, radii=qc.CHILD_R, ground=lambda f: T(f) <= 12.9)
    qc.char('Grandma', GM, GMo, DAVE_MAP); qc.char('Grandpa', GP, GPo, DAVE_MAP, feet=leg_meshes(GPo))
    qc.hat(GPHAT, [o for o in GPo if o.type == 'MESH'], 'Grandpa')
    return dict(h=flat)


# ============================================================ C: ranch edge at dusk, searchers fan out toward the pines (crane rising)
def h_C(x, y):
    return 0.10 * math.sin(x * 0.21) * math.cos(y * 0.15) + 0.04 * math.sin(x * 0.7 + y * 0.5) + 0.012 * max(0, y - 8) ** 1.3


def forest(h_fn, y0, y1, x0, x1, step=5.5, seed=3, scale=(0.8, 1.25)):
    rng = random.Random(seed); out = []
    y = y0
    while y < y1:
        x = x0 + rng.uniform(0, step)
        while x < x1:
            out.append(pines((x + rng.uniform(-1.5, 1.5), y + rng.uniform(-1.5, 1.5)), rng.uniform(0, 6.28), rng.uniform(*scale), h_fn)); x += step * rng.uniform(0.8, 1.3)
        y += step * 0.9
    return out


def dusk_to_night(t0, t1, first, last, s0=0.32, s1=0.06, sun_e=(1.3, 0.0)):
    world_hdr('evening_road_01_puresky_4k.hdr', s0, rot=2.6)
    bg = bpy.context.scene.world.node_tree.nodes['Background']
    sn = sun(sun_e[0], (84, 0, 200), (1.0, 0.45, 0.25), angle=3)
    moon = sun(0.0, (50, 0, 40), (0.55, 0.65, 1.0), angle=2)
    for g in range(first, last + 1, 3):
        moon.data.energy = 0.35 * ss_(t0, t1, T(g)); moon.data.keyframe_insert('energy', frame=g)
    for g in range(first, last + 1, 3):
        u = ss_(t0, t1, T(g))
        bg.inputs['Strength'].default_value = s0 + (s1 - s0) * u; bg.inputs['Strength'].keyframe_insert('default_value', frame=g)
        sn.data.energy = sun_e[0] + (sun_e[1] - sun_e[0]) * u; sn.data.keyframe_insert('energy', frame=g)


def searchers_setup(spec, glow=0.18):
    from keith_crowd import Person
    out = []
    for kind, name, light in spec:
        pp = Person(kind, name)
        if light:
            fl = pp.give_flashlight('R', glow=glow)
            if glow <= 0: bpy.data.objects[fl.name + 'Beam'].hide_render = True
        out.append(pp)
    return out


def qc_people(people, extra_allow=()):
    for pp in people:
        qc.char(pp.name, pp.arm, pp.meshes, pp.map, feet=pp.feet)
        if pp.hat: qc.hat(pp.hat, pp.heads, pp.name)
        if pp.light:
            qc.prop(pp.light); qc.allow(pp.name, pp.light.name); qc.grip(FIRST, LAST, pp.name, pp.light_side, pp.light)


def scene_C(first=FIRST, last=LAST):
    from keith_crowd import walk
    dusk_to_night(14.4, 17.6, first, last)
    terrain(160, (0, 20, 0), h_C, res=170, bare=0.18)
    forest(h_C, 52, 75, -80, 80, step=42)                        # each pine instance is a ~50 m forest patch: its near edge sits at y ~ 27
    fence([(-16, -4.0), (-2.2, -4.0)], h_C, 'FenceL'); fence([(2.2, -4.0), (16, -4.0)], h_C, 'FenceR')
    bobjs, _ = barn((-11.0, -11.0), math.radians(200), h_C(-11.0, -11.0))
    falling_snow((0, 2, 0), size=(30, 30), height=12, count=3000, first=first, last=last, speed=0.7)
    people = searchers_setup([('searcher_g', 'SG', True), ('iwi', 'SI', True), ('searcher_d', 'SD', False)], glow=0.0)
    # start just past the gate, fan out toward the trees
    starts = [Vector((-1.2, -1.2, 0)), Vector((1.0, -0.6, 0)), Vector((0.1, -2.6, 0))]
    heads = [nz((-0.35, 1, 0)), nz((0.3, 1, 0)), nz((0.02, 1, 0))]
    spd = [1.25, 1.2, 1.3]; ph0 = [0.0, 1.9, 3.7]
    tA = T(first)
    for g in range(first, last + 1):
        t = T(g)
        for i, pp in enumerate(people):
            pos = starts[i] + heads[i] * spd[i] * (t - tA)
            look = Rz(0.35 * math.sin(t * 1.1 + i)) if i != 2 else Rz(0.5 * math.sin(t * 0.9))
            walk(pp, t, pos, heads[i], g, h_C, phi=ph0[i] + 2 * math.pi * 0.95 * (t - tA), look=look)
    cam = cam_obj(30)
    for g in range(first, last + 1):
        t = T(g); k = ss_(tA, T(last), t)
        ctr = sum((starts[i] + heads[i] * spd[i] * (t - tA) for i in range(3)), Vector()) / 3
        loc = ctr + Vector((0.2 - 0.8 * k, -5.6 - 4.0 * k, 1.5 + 7.5 * k))
        tgt = ctr + Vector((0, 2.0 + 5.0 * k, 0.8 - 0.6 * k))
        key_cam(cam, g, loc, tgt, roll=0.02 * math.sin(t * 1.7))
    qc_people(people)
    return dict(h=h_C, people=people)


# ============================================================ D: night forest floor, tiny footprints, flashlight lands, searcher kneels & points
def h_D(x, y):
    return 0.06 * math.sin(x * 0.4) * math.cos(y * 0.23) + 0.03 * math.sin(x * 1.1 + y * 0.6) + 0.004 * y


TRAIL_X = lambda y: 0.35 * math.sin(y * 0.16) + 0.15 * math.sin(y * 0.41)


def night(strength=0.08, moon=0.22, az=215):
    world_hdr('qwantani_night_puresky_4k.hdr', strength, rot=0.6)
    return sun(moon, (52, 0, az), (0.6, 0.7, 1.0), angle=1.5)


def scene_D(first=FIRST, last=LAST):
    from keith_crowd import pose_person, gait_pose, kneel_pose, blend
    night(0.08, 0.22, 215)
    terrain(160, (0, 20, 0), h_D, res=170, bare=0.0)
    for x, y, r in ((-33, 6, 0.3), (33, 14, 2.2), (-31, 42, 1.4), (34, 48, 0.8), (2, 52, 2.9)): pines((x, y), r, 1.05, h_D)
    prints = trail_prints(TRAIL_X, -0.6, 34.0)
    near = [p for p in prints if p[1] < 9.0]; far = [p for p in prints if p[1] >= 9.0]
    print_strip(near, TRAIL_X, -0.9, 9.2, h_D)
    print_decals(far, h_D)
    falling_snow((0, 6, 0), size=(16, 24), height=8, count=2500, first=first, last=last, speed=0.5)
    SG = searchers_setup([('searcher_g', 'SG', True)], glow=0.0)[0]
    bpy.data.objects[SG.light.name + 'Spot'].data.energy = 45
    P0 = Vector((1.05, -2.3, 0)); P1 = Vector((0.62, 0.15, 0)); arrive = 18.75
    kneel_t = (18.75, 19.3); point_t = (19.3, 19.75)
    tgt_print = min(prints, key=lambda p: abs(p[1] - 2.3))
    for g in range(first, last + 1):
        t = T(g)
        u = min(1.0, max(0.0, (t - 17.4) / (arrive - 17.4)))
        pos = P0.lerp(P1, 1 - (1 - u) ** 1.6)                         # eases to a stop at the prints
        head = nz((tgt_print[0] - pos.x, tgt_print[1] - pos.y, 0))
        walking = gait_pose(SG, 2 * math.pi * 0.95 * (t - 17.4), w_wk=max(0.0, 1 - ss_(arrive - 0.35, arrive, t)))
        kn = ss_(*kneel_t, t)
        gp = blend(walking, kneel_pose(0.45), kn)
        pu = ss_(*point_t, t)
        pose_person(SG, gp, pos, head, g, h_D, light_aim=0.45 + 0.75 * kn,
                    point=Vector((tgt_print[0], tgt_print[1], h_D(tgt_print[0], tgt_print[1]))), point_u=pu, plant=[('L', kn)])
    cam = cam_obj(32)
    keys = [(17.30, Vector((0.08, -0.35, 0.19)), Vector((0.0, 1.3, 0.0))),
            (18.20, Vector((0.02, 0.1, 0.21)), Vector((0.05, 1.6, 0.0))),
            (18.95, Vector((-1.8, 0.25, 0.75)), Vector((0.55, 0.3, 0.48))),
            (20.10, Vector((-2.1, 0.6, 0.9)), Vector((0.55, 0.25, 0.5))),
            (20.45, Vector((-0.55, 2.9, 0.5)), Vector((0.05, 5.2, 0.0))),
            (21.95, Vector((0.35, 9.5, 3.4)), Vector((0.6, 19.0, 0.3)))]
    for g in range(first, last + 1):
        loc, tgt = spline(keys, T(g)); loc.z = max(loc.z, h_D(loc.x, loc.y) + 0.12)
        key_cam(cam, g, loc, tgt, roll=0.015 * math.sin(T(g) * 1.3))
    qc_people([SG])
    return dict(h=h_D, people=[SG], expo=-0.15)


# ============================================================ E: night pine forest, snowing, searchers with sweeping beams (camera weaves)
def h_E(x, y):
    return 0.08 * math.sin(x * 0.33) * math.cos(y * 0.27) + 0.03 * math.sin(x * 0.9 + y * 0.5)


TREE_SCALE = 1.8


def forest_trees(h_fn, x0, x1, y0, y1, keep_clear, spacing=4.2, seed=8, proxies_near=None):
    """individual pines on a jittered grid; none within keep_clear(x, y) metres of a path. hidden trunk proxies for QC."""
    rng = random.Random(seed); out = []; prox = []
    col, info = pine_single()
    assert info['low_branch'] * TREE_SCALE * 0.85 > 1.95, 'lowest branches must clear the searchers heads'
    y = y0
    while y < y1:
        x = x0 + rng.uniform(0, spacing)
        while x < x1:
            px, py = x + rng.uniform(-1.3, 1.3), y + rng.uniform(-1.3, 1.3)
            if keep_clear(px, py) > 1.4:
                s = TREE_SCALE * rng.uniform(0.85, 1.15)
                out.append(tree((px, py), h_fn, s, rng.uniform(0, 6.28)))
                if proxies_near and proxies_near(px, py) < 4.0:
                    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=info['trunk_r'] * s + 0.03, depth=info['low_branch'] * s,
                                                        location=(px, py, h_fn(px, py) + info['low_branch'] * s / 2))
                    c = bpy.context.object; c.name = f'TrunkProxy{len(prox)}'; c.hide_render = True; prox.append(c)
            x += spacing * rng.uniform(0.85, 1.15)
        y += spacing * 0.9
    return out, prox


def scene_E(first=FIRST, last=LAST):
    from keith_crowd import walk
    night(0.11, 0.3, 215)
    terrain(160, (0, 20, 0), h_E, res=170, bare=0.0)
    lanes = [(-4.2, 0.4, 1.05, 0.0), (0.2, -1.6, 1.1, 2.1), (4.4, 0.8, 1.0, 4.0)]      # x, y0, speed, phase
    path = lambda i, t: Vector((lanes[i][0] + 0.25 * math.sin(t * 0.6 + i), lanes[i][1] + lanes[i][2] * (t - 21.7), 0))
    keys = [(21.6, Vector((-6.0, -5.2, 1.5)), Vector((-1.5, 1.0, 1.0))),
            (22.3, Vector((-2.1, -3.4, 1.35)), Vector((0.8, 1.5, 0.9))),
            (23.0, Vector((2.2, -1.9, 1.45)), Vector((0.6, 3.0, 0.9))),
            (23.6, Vector((2.3, 0.0, 1.7)), Vector((-1.0, 4.0, 0.9))),
            (24.1, Vector((1.8, 1.4, 1.9)), Vector((-2.5, 5.2, 0.9)))]
    cam_pts = [spline(keys, 21.6 + k * 0.05)[0] for k in range(52)]
    def clear(px, py):                                   # >1.4 means OK: 1.4 m from a searcher lane, 1.0 m from the camera path
        dc = min(math.hypot(px - c.x, py - c.y) for c in cam_pts)
        dl = min(abs(px - l[0]) for l in lanes) if -4 < py < 9 else 99
        return 2.0 if (dc > 1.0 and dl > 1.4) else 0.0
    trees, prox = forest_trees(h_E, -24, 24, -14, 40, clear, spacing=3.6, proxies_near=lambda x, y: min(abs(x - l[0]) for l in lanes) if -4 < y < 9 else 99)
    falling_snow((0, 3, 0), size=(20, 22), height=10, count=7000, first=first, last=last, speed=0.8)
    people = searchers_setup([('searcher_g', 'SG', True), ('allen', 'AL', True), ('iwi', 'SI', True)], glow=0.0)
    for pp in people:
        bpy.data.objects[pp.light.name + 'Spot'].data.energy = 80
        beam = bpy.data.objects[pp.light.name + 'Beam']; beam.hide_render = False
        m_ = bpy.data.materials.new(pp.name + 'Vol'); m_.use_nodes = True; nt = m_.node_tree
        for n in list(nt.nodes):
            if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
        vs = nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = 0.08; vs.inputs['Color'].default_value = (1, 0.93, 0.8, 1)
        nt.links.new(vs.outputs[0], nt.nodes['Material Output'].inputs['Volume']); beam.data.materials[0] = m_
    for g in range(first, last + 1):
        t = T(g)
        for i, pp in enumerate(people):
            pp.sweep = 0.5 * math.sin(t * 1.5 + lanes[i][3])
            look = Rz(0.6 * pp.sweep)
            p1 = path(i, t); p2 = path(i, t + 0.05)
            walk(pp, t, p1, (p2 - p1).normalized(), g, h_E, phi=lanes[i][3] + 2 * math.pi * 0.9 * (t - 21.7), look=look, light_aim=0.25)
    # soft cool moonlight fill that follows the search party (no shadows: reaches under the canopy)
    fd = bpy.data.lights.new('MoonFill', 'AREA'); fd.energy = 900; fd.size = 14; fd.color = (0.55, 0.65, 1.0); fd.use_shadow = False
    fo = bpy.data.objects.new('MoonFill', fd); sc.collection.objects.link(fo); fo.rotation_euler = (math.radians(25), 0, math.radians(200))
    for g in range(first, last + 1, 5):
        c = sum((path(i, T(g)) for i in range(3)), Vector()) / 3
        fo.location = c + Vector((-3, -5, 9)); fo.keyframe_insert('location', frame=g)
    cam = cam_obj(28)
    for g in range(first, last + 1):
        t = T(g); loc, _ = spline(keys, t)
        ctr = sum((path(i, t) for i in range(3)), Vector()) / 3
        near = min((path(i, t) for i in range(3)), key=lambda p: (p - Vector((loc.x, loc.y, 0))).length)
        tgt = near.lerp(ctr + Vector((0, 1.5, 0)), 0.35) + Vector((0, 0, 1.05))
        for i, pp in enumerate(people):                              # the camera never passes through anyone
            d = Vector((loc.x, loc.y, 0)) - path(i, t)
            if d.length < 1.2: loc = Vector((path(i, t).x + d.x / max(d.length, 1e-3) * 1.2, path(i, t).y + d.y / max(d.length, 1e-3) * 1.2, loc.z))
        key_cam(cam, g, loc, tgt, roll=0.03 * math.sin(t * 1.9))
    qc_people(people)
    for c in prox: qc.prop(c)
    return dict(h=h_E, people=people, expo=0.0)


# ============================================================ F: same hillside at dawn: father leads, spots, sprints, kneels and lifts Keith
def h_F(x, y):
    """scene A's hillside seen from the other side: rises toward -Y; flat within 2 m of Keith"""
    base = 0.16 * (-y) + 0.35 * math.sin(x * 0.18) * math.cos(-y * 0.11) + 0.08 * math.sin(x * 0.9 - y * 0.7)
    r = math.hypot(x, y); w = min(1, max(0, (r - 2.0) / 2.5)); w = w * w * (3 - 2 * w)
    return base * w


def scene_F(first=FIRST, last=LAST):
    from keith_crowd import Person, walk, gait_pose, pose_person, blend
    from keith_pickup import Pickup
    world_hdr('evening_road_01_puresky_4k.hdr', 0.5, rot=2.6 + math.pi)
    sun(5.0, (80, 0, 160 + 180), (1.0, 0.6, 0.33), angle=2)
    terrain(120, (0, -20, 0), h_F, res=170, bare=0.22)
    for p, r, s in (((-24, -34), 0.3, 1.0), ((20, -40), 1.9, 1.1), ((-42, -12), 0.9, 0.9), ((42, -16), 2.6, 1.0), ((0, -58), 1.2, 1.2)):
        pines(p, r, s, h_F)
    falling_snow((0, 2, 0), size=(16, 30), height=8, count=3000, first=first, last=last, speed=0.6)
    K, Kobjs, PK = keith()
    # Keith exactly as in scene A (face down, yaw pi/2 at the origin)
    pose0 = remap(KP.baby_facedown(0.0, 0.0, shiver=1.0, yaw=math.pi / 2), BABY_MAP); place(PK, pose0, Kobjs, h_F, None)
    KH = PK.bone_world_head(BABY_MAP['hips'])
    AL = Person('allen', 'AL'); SG = Person('searcher_g', 'SG'); SI = Person('iwi', 'SI')
    PU = Pickup(AL.P, AL.feet, PK, Kobjs, (KH.x, KH.y), 0.0)
    stop = PU.AL + AL.hips_xy()                                          # where his hips are when kneeling
    qc.char('Keith', K, Kobjs, BABY_MAP, radii=qc.CHILD_R, ground=lambda f: f < int(28.6 * 30) + 1)
    qc.char('AL', AL.arm, AL.meshes, AL.map, feet=AL.feet)
    PU.qc_names = ('AL', 'Keith')                                       # contact resolve uses the QC's own limb model
    T_walk, T_spot, T_sprint, T_dec, T_stop, T_down, T_lift, T_held = 23.8, 25.3, 25.6, 27.6, 28.3, 28.6, 29.55, 30.2
    # path (distance travelled s(t)) up the hill toward -Y, ending at the kneel spot
    def speed(t):
        if t < T_spot: return 1.35
        if t < T_sprint: return 1.35 - 0.3 * ss_(T_spot, T_sprint, t)
        if t < T_dec: return 1.05 + 3.6 * ss_(T_sprint, T_sprint + 0.45, t)
        return 4.65 * (1 - ss_(T_dec, T_stop, t))
    ts = [T_walk + i / 60 for i in range(int((T_stop - T_walk) * 60) + 2)]
    S = [0.0]
    for a, b in zip(ts[:-1], ts[1:]): S.append(S[-1] + speed(a) * (b - a))
    total = S[-1]
    def father_pos(t):
        t = min(max(t, T_walk), T_stop); i = min(len(ts) - 2, int((t - T_walk) * 60)); u = (t - ts[i]) * 60
        s = S[i] + (S[i + 1] - S[i]) * u
        return Vector((stop.x + 0.6 * math.sin((total - s) * 0.15) * min(1, (total - s) / 3), stop.y + 0.3 + (total - s), 0))
    heading = Vector((0, -1, 0))
    phi = 0.0; prev_t = None
    others = [(SG, Vector((1.4, 1.6, 0)), 0.9), (SI, Vector((-1.3, 2.5, 0)), 2.6)]
    for g in range(first, last + 1):
        t = T(g)
        # ---- the party behind him walks on, then slows to a stop
        for pp, off, ph in others:
            wk = 1 - ss_(27.4, 28.4, t)
            tt = min(t, 28.4)
            pos = Vector((stop.x, stop.y + total, 0)) + off + Vector((0, -1.15 * (tt - T_walk) - 0.55 * max(0, t - 27.4) * (1 - wk), 0))
            walk(pp, t, pos, heading, g, h_F, w_wk=wk, phi=ph + 2 * math.pi * 0.9 * (t - T_walk), look=Rx(-0.1 * ss_(T_spot, T_sprint, t)))
        # ---- the father
        if t < T_stop:
            sp = ss_(T_sprint, T_sprint + 0.35, t) * (1 - ss_(T_dec + 0.2, T_stop, t))
            wk = 1 - sp if t < T_dec else max(0.0, 1 - ss_(T_dec + 0.3, T_stop, t)) * (1 - sp)
            if prev_t is not None: phi += 2 * math.pi * (0.95 + 0.75 * sp) * (t - prev_t)
            look = Rz(0.25 * ss_(T_spot, T_spot + 0.2, t) * (1 - ss_(T_sprint, T_sprint + 0.3, t))) @ Rx(-0.18 * ss_(T_spot, T_spot + 0.25, t))
            walk(AL, t, father_pos(t), heading, g, h_F, w_wk=wk, w_sp=sp, phi=phi, look=look)
            PK.apply(remap(KP.baby_facedown(t - 23.9, 0.0, shiver=1.0, yaw=math.pi / 2), BABY_MAP)); place(PK, remap(KP.baby_facedown(t - 23.9, 0.0, shiver=1.0, yaw=math.pi / 2), BABY_MAP), Kobjs, h_F, g)
        else:
            down = ss_(T_stop, T_down, t); k = ss_(T_down, T_lift, t); rel = ss_(T_lift, T_held, t)
            from_pose = gait_pose(AL, phi, 0.0, 0.0)
            PU.frame(g, k, t - 23.9, relief=rel, down=down, from_pose=from_pose, shift=Vector((0, 0.3 * (1 - down), 0)))
        prev_t = t
    # Keith: eyes closed until "alive", then open; a small breath
    body = [o for o in Kobjs if o.type == 'MESH' and o.data.shape_keys and 'Eye_Blink' in o.data.shape_keys.key_blocks][0]
    kb = body.data.shape_keys.key_blocks
    for g in range(first, last + 1, 2):
        t = T(g)
        kb['Eye_Blink'].value = 1 - ss_(29.15, 29.5, t); kb['Eye_Blink'].keyframe_insert('value', frame=g)
        br = ss_(29.0, 29.3, t) * (0.5 + 0.5 * math.sin(2 * math.pi * (t - 29.0) / 1.3))
        kb['Mouth_Lips_Part'].value = 0.35 * br; kb['Mouth_Lips_Part'].keyframe_insert('value', frame=g)
    # ---- camera: runs alongside, pushes in on Keith, slow rise at the end
    cam = cam_obj(30)
    KC = KH.copy(); KC.z = 0.15
    def held_mid():
        return (PU.REACH + Vector((0, 0.35, 1.05)))
    keys = []
    for tt in (23.75, 24.6, 25.4, 26.2, 26.9):
        fp = father_pos(tt); fp.z = h_F(fp.x, fp.y); keys.append((tt, fp + Vector((2.6, -0.9, 1.25)), fp + Vector((-0.1, -0.7, 1.0))))
    keys += [(27.6, KC + Vector((2.0, 2.1, 1.0)), KC + Vector((0, 0, 0.2))),
             (28.4, KC + Vector((1.35, 0.9, 0.62)), KC + Vector((0, 0.15, 0.2))),
             (29.3, KC + Vector((1.6, -0.2, 0.95)), held_mid() + Vector((0, 0, -0.1))),
             (30.3, KC + Vector((1.5, -0.9, 1.4)), held_mid() + Vector((0, 0, 0.05)))]
    for g in range(first, last + 1):
        t = T(g)
        loc, tgt = spline(keys, t)
        if t < 27.4:                                                   # runs alongside him, framed on him
            fp = father_pos(t); fp.z = h_F(fp.x, fp.y)
            l2 = fp + Vector((2.5, 0.1, 1.2)); t2 = fp + Vector((0.0, -0.25, 0.95))
            u = ss_(26.7, 27.4, t); loc = l2.lerp(loc, u); tgt = t2.lerp(tgt, u)
        loc.z = max(loc.z, h_F(loc.x, loc.y) + 0.25)
        key_cam(cam, g, loc, tgt, roll=0.02 * math.sin(t * 2.3))
    qc_people([SG, SI])
    if AL.hat: qc.hat(AL.hat, AL.heads, 'AL')
    qc.allow('AL', 'Keith')
    held_g = int(29.45 * 30) + 1
    qc.grip(held_g, last, 'AL', 'R', Kobjs); qc.grip(held_g, last, 'AL', 'L', Kobjs)
    return dict(h=h_F, people=[AL, SG, SI])


# ============================================================ G: 1952 newspaper on the ranch kitchen table (slow sideways glide)
def wood_material(name='Wood', c1=(0.32, 0.19, 0.09), c2=(0.18, 0.1, 0.045)):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 7.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.inputs['Scale'].default_value = 3.0; wv.inputs['Distortion'].default_value = 6.0; wv.inputs['Detail'].default_value = 3
    nt.links.new(mp.outputs[0], wv.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*c2, 1); cr.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(wv.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.45
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.08; nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def scene_G(first=FIRST, last=LAST):
    sc_ = bpy.context.scene
    w = bpy.data.worlds.new('W'); sc_.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.35, 0.3, 0.25, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.15
    # table
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.025)); tb = bpy.context.object; tb.scale = (1.6, 1.0, 0.05); tb.data.materials.append(wood_material())
    # back wall with a window glow, out of focus
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 1.6, 1.2), rotation=(math.radians(90), 0, 0)); wl = bpy.context.object
    wl.data.materials.append(mat('Wall', (0.55, 0.47, 0.36), 0.9))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-0.9, 1.58, 0.75), rotation=(math.radians(90), 0, 0)); win = bpy.context.object; win.scale = (0.7, 0.9, 1)
    wm = bpy.data.materials.new('Window'); wm.use_nodes = True; e = wm.node_tree.nodes['Principled BSDF']
    e.inputs['Emission Color'].default_value = (0.75, 0.82, 1.0, 1); e.inputs['Emission Strength'].default_value = 3.0; e.inputs['Base Color'].default_value = (0.8, 0.85, 1, 1)
    win.data.materials.append(wm)
    # newspaper: gently curled sheet
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0.05, 0.0, 0.003)); np_ = bpy.context.object
    np_.scale = (0.38, 0.52, 1); bpy.ops.object.transform_apply(scale=True)
    md = np_.modifiers.new('sub', 'SUBSURF'); md.subdivision_type = 'SIMPLE'; md.levels = md.render_levels = 5
    bpy.ops.object.modifier_apply(modifier='sub')
    for v in np_.data.vertices:
        v.co.z += 0.012 * (v.co.x / 0.19) ** 2 + 0.006 * math.sin(v.co.y * 9) * max(0, v.co.x / 0.19)
    for p in np_.data.polygons: p.use_smooth = True
    np_.rotation_euler = (0, 0, math.radians(-8))
    pm = bpy.data.materials.new('Paper'); pm.use_nodes = True; pb_ = pm.node_tree.nodes['Principled BSDF']
    tx = pm.node_tree.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(os.path.join(os.environ['KEITH_WORK'], 'newspaper.png'))
    pm.node_tree.links.new(tx.outputs['Color'], pb_.inputs['Base Color']); pb_.inputs['Roughness'].default_value = 0.85
    try: pb_.inputs['Subsurface Weight'].default_value = 0.1
    except Exception: pass
    np_.data.materials.append(pm)
    # coffee mug + a folded section under the paper
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.045, depth=0.1, location=(0.33, 0.24, 0.05)); mug = bpy.context.object
    mug.data.materials.append(mat('Enamel', (0.85, 0.85, 0.8), 0.25))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.028, minor_radius=0.008, location=(0.385, 0.24, 0.055), rotation=(math.radians(90), 0, 0)); h_ = bpy.context.object
    h_.data.materials.append(mug.data.materials[0])
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.04, depth=0.002, location=(0.33, 0.24, 0.095)); cof = bpy.context.object; cof.data.materials.append(mat('Coffee', (0.07, 0.035, 0.015), 0.15))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-0.32, 0.12, 0.0015)); np2 = bpy.context.object; np2.scale = (0.3, 0.42, 1); np2.rotation_euler = (0, 0, math.radians(14))
    np2.data.materials.append(mat('Paper2', (0.78, 0.74, 0.64), 0.9))
    # warm window key light + soft fill
    for n, loc, e_, col, size in (('Key', (-1.4, 0.8, 1.3), 260, (1.0, 0.86, 0.66), 1.2), ('Fill', (1.2, -1.0, 1.0), 60, (0.8, 0.85, 1.0), 2.0)):
        ld = bpy.data.lights.new(n, 'AREA'); ld.energy = e_; ld.size = size; ld.color = col
        o = bpy.data.objects.new(n, ld); sc_.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam = cam_obj(30); cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0
    head = Vector((0.06, 0.12, 0.01))                                    # the headline on the page
    for g in range(first, last + 1):
        t = T(g); k = ss_(T(first), T(last), t)
        loc = Vector((-0.16 + 0.26 * k, -0.52 + 0.03 * k, 0.62 - 0.04 * k))
        tgt = head + Vector((-0.05 + 0.08 * k, -0.05, 0))
        key_cam(cam, g, loc, tgt, roll=0.0)
        cam.data.dof.focus_distance = (tgt - loc).length; cam.data.dof.keyframe_insert('focus_distance', frame=g)
    return dict(h=lambda x, y: 0.0, expo=-0.75)


# ============================================================ H: night aerial of the wilderness, glowing dotted route from the barn
def h_H(x, y):
    return (6.0 * math.sin(x * 0.011 + 0.4) * math.cos(y * 0.009) + 3.0 * math.sin(x * 0.027 + y * 0.019) + 1.2 * math.sin(x * 0.07) * math.cos(y * 0.061))


ROUTE = [(0, 0), (30, 40), (20, 95), (55, 150), (110, 175), (130, 235), (100, 290), (140, 345), (190, 370), (215, 425)]


def route_pt(u):
    """Catmull-Rom along ROUTE, u in 0..1"""
    n = len(ROUTE) - 1; f = min(n - 1e-6, max(0.0, u * n)); i = int(f); s = f - i
    P = [Vector((*ROUTE[max(0, min(n, i + k))], 0)) for k in (-1, 0, 1, 2)]
    return 0.5 * ((2 * P[1]) + (-P[0] + P[2]) * s + (2 * P[0] - 5 * P[1] + 4 * P[2] - P[3]) * s * s + (-P[0] + 3 * P[1] - 3 * P[2] + P[3]) * s ** 3)


def scene_H(first=FIRST, last=LAST):
    night(0.07, 0.22, 215)
    terrain(900, (110, 210, 0), h_H, res=260, bare=0.12)
    rng = random.Random(21)
    path_pts = [route_pt(i / 400) for i in range(401)]
    def near_route(x, y): return min((Vector((x, y, 0)) - p).length for p in path_pts[::4])
    for i in range(70):                                                   # forest patches, leaving the route itself in the open
        x, y = rng.uniform(-200, 420), rng.uniform(-150, 560)
        if near_route(x, y) > 32: pines((x, y), rng.uniform(0, 6.28), rng.uniform(0.9, 1.3), h_H)
    barn((0.0, -12.0), math.radians(25), h_H(0, -12))
    fence([(-20, -30), (25, -30)], h_H, 'FenceH')
    # glowing dotted line, drawn on progressively from the barn
    gm = bpy.data.materials.new('Glow'); gm.use_nodes = True; nt = gm.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.72, 0.28, 1); em.inputs['Strength'].default_value = 14
    nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.0, location=(0, 0, -500)); dot = bpy.context.object; dot.data.materials.append(gm)
    L = sum((path_pts[i + 1] - path_pts[i]).length for i in range(400)); spacing = 7.0
    t0, t1 = 33.0, 35.4
    acc, nxt = 0.0, 0.0
    for i in range(400):
        a, b = path_pts[i], path_pts[i + 1]; seg = (b - a).length
        while nxt <= acc + seg:
            p = a.lerp(b, (nxt - acc) / seg); p.z = h_H(p.x, p.y) + 1.2
            d_ = bpy.data.objects.new('Dot', dot.data); sc.collection.objects.link(d_); d_.location = p
            gon = first + max(0, int(((t0 + (t1 - t0) * nxt / L) * 30) + 1 - first))
            d_.scale = (0, 0, 0); d_.keyframe_insert('scale', frame=max(first, gon - 1))
            d_.scale = (1.15, 1.15, 1.15); d_.keyframe_insert('scale', frame=gon + 2)
            d_.scale = (0.85, 0.85, 0.85); d_.keyframe_insert('scale', frame=gon + 6)
            nxt += spacing
        acc += seg
    bpy.data.objects.remove(dot)
    # the dot of light marking the end of the route (where he was found)
    cam = cam_obj(30)
    for g in range(first, last + 1):
        t = T(g); k = ss_(T(first), T(last), t)
        head = route_pt(min(1.0, max(0.0, (t - t0) / (t1 - t0))))
        focus = route_pt(0.03 + 0.62 * k)
        loc = focus + Vector((-25 + 10 * k, -95 + 25 * k, 0)); loc.z = h_H(loc.x, loc.y) + 230 - 80 * k
        tgt = focus.lerp(head, 0.35) + Vector((0, 30, 0)); tgt.z = h_H(tgt.x, tgt.y)
        key_cam(cam, g, loc, tgt)
    return dict(h=h_H, expo=-0.35)


# ============================================================ I: night forest, the tiny footprints lead into the dark (slow push)
def h_I(x, y):
    return 0.05 * math.sin(x * 0.4) * math.cos(y * 0.23) + 0.03 * math.sin(x * 1.1 + y * 0.6)


def scene_I(first=FIRST, last=LAST):
    night(0.24, 0.26, 200)
    terrain(160, (0, 20, 0), h_I, res=170, bare=0.0)
    TX = lambda y: 0.3 * math.sin(y * 0.2) + 0.12 * math.sin(y * 0.53)
    prints = trail_prints(TX, -1.0, 40.0, seed=9)
    near = [p for p in prints if p[1] < 10.0]; far = [p for p in prints if p[1] >= 10.0]
    print_strip(near, TX, -1.3, 10.2, h_I, width=2.4, res=0.012); print_decals(far, h_I)
    pts = [Vector((TX(y), y, 0)) for y in range(-4, 44)]
    def clear(px, py):
        return 2.0 if min(math.hypot(px - p.x, py - p.y) for p in pts) > (1.6 if py < 14 else 1.1) else 0.0
    forest_trees(h_I, -22, 22, -6, 60, clear, spacing=3.3, seed=13)
    falling_snow((0, 6, 0), size=(14, 26), height=9, count=3500, first=first, last=last, speed=0.45)
    # faint cold light on the nearest prints, darkness ahead
    fd = bpy.data.lights.new('Fill', 'AREA'); fd.energy = 90; fd.size = 1.2; fd.color = (0.6, 0.7, 1.0); fd.use_shadow = True     # low raking moonlight: the dents cast tiny shadows
    fo = bpy.data.objects.new('Fill', fd); sc.collection.objects.link(fo)
    cam = cam_obj(26)
    for g in range(first, last + 1):
        t = T(g); k = (t - T(first)) / (T(last) - T(first)); k = 0.75 * k + 0.25 * ss_(0, 1, k)
        y = -0.6 + 4.4 * k
        loc = Vector((TX(y) + 0.05, y, h_I(TX(y), y) + 0.42 - 0.12 * k))
        ya = y + 3.0; tgt = Vector((TX(ya), ya, h_I(TX(ya), ya) + 0.05 + 0.3 * k))
        key_cam(cam, g, loc, tgt, roll=0.01 * math.sin(t * 1.1))
        lp = Vector((TX(y + 4.5) - 2.2, y + 4.5, 0.55)); fo.location = lp
        fo.rotation_euler = (Vector((TX(y + 1.5), y + 1.5, 0)) - lp).to_track_quat('-Z', 'Y').to_euler()
        fo.keyframe_insert('location', frame=g); fo.keyframe_insert('rotation_euler', frame=g)
        fd.energy = 90 * (1 - 0.35 * k); fd.keyframe_insert('energy', frame=g)
    return dict(h=h_I, expo=0.0)


info = {'A': scene_A, 'B': scene_B, 'C': scene_C, 'D': scene_D, 'E': scene_E, 'F': scene_F, 'G': scene_G, 'H': scene_H, 'I': scene_I}[SCENE]()
if os.environ.get('LIST'):
    for o in bpy.data.objects:
        pass
    sc.frame_set(int(os.environ.get('LIST'))); bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o.type == 'ARMATURE':
            hb = [b for b in o.pose.bones if b.parent is None][0]
            print('POS', o.name, tuple(round(x, 2) for x in (o.matrix_world @ o.pose.bones[hb.name].head)))
    print('POS cam', tuple(round(x, 2) for x in sc.camera.matrix_world.translation))
    from qc import _bvh
    for h, heads, owner in qc.HATS:
        tr = _bvh(heads)[0]; M = h.matrix_world
        d = min(tr.find_nearest(M @ v.co)[3] for v in h.data.vertices)
        hb = h.parent.pose.bones[h.parent_bone] if h.parent_type == 'BONE' else None
        print('HAT', owner, h.name, 'parent', h.parent.name if h.parent else None, h.parent_bone, 'min_d', round(d, 3), 'hat_z', round(M.translation.z, 3),
              'headbone_z', round((h.parent.matrix_world @ hb.head).z, 3) if hb else None, [o.name for o in heads])
    for o in bpy.data.objects:
        if o.name.startswith('Flash_') and '.' not in o.name and o.type == 'MESH':
            print('LIGHT', o.name, tuple(round(x, 2) for x in o.matrix_world.translation), 'beam', tuple(round(x, 2) for x in (o.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()))
    sys.exit(0)
if os.environ.get('CAMDBG'):                           # debug: fixed camera relative to a bone's world position, e.g. "AL:hand.L:0.5,0.2,0.1"
    who, bone, off = os.environ['CAMDBG'].split(':'); off = Vector([float(x) for x in off.split(',')])
    sc.camera.animation_data_clear(); sc.frame_set(int(os.environ.get('ONLY', str(FIRST)).split(',')[0])); bpy.context.view_layer.update()
    arm_ = bpy.data.objects['Rig_' + who] if who != 'Keith' else [o for o in bpy.data.objects if o.type == 'ARMATURE' and BABY_MAP['hips'] in o.pose.bones][0]
    tgt_ = arm_.matrix_world @ arm_.pose.bones[bone].head
    sc.camera.location = tgt_ + off; sc.camera.rotation_mode = 'QUATERNION'; sc.camera.rotation_quaternion = (tgt_ - sc.camera.location).to_track_quat('-Z', 'Y')
    sc.camera.data.lens = 40
sc.frame_start, sc.frame_end = FIRST, LAST
render_settings(RES, SAMPLES)
if 'expo' in info and not os.environ.get('EXPO_FORCE'): sc.view_settings.exposure = info['expo']
if os.environ.get('QC'):
    qc.run(list(range(FIRST, LAST + 1, int(os.environ.get('QC_STEP', '1')))), ground_fn=info['h'], out=os.path.join(OUT, f'qc_{SCENE}.json'))
    sys.exit(0)
if os.environ.get('MASK'):
    # no rendering: project Keith's mesh into the camera with a z-buffer and save, per frame, a label map:
    # 0 = background, 1 = protruding foot (above ankle height), 2 = rest of Keith
    from bpy_extras.object_utils import world_to_camera_view
    MD = os.environ['MASK']; os.makedirs(MD, exist_ok=True)
    K, Kobjs = info['chars'][0]; W, H = RES
    for g in range(FIRST, LAST + 1):
        sc.frame_set(g); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        P_ = None; zb = np.full((H, W), np.inf); lab = np.zeros((H, W), np.uint8)
        ank = min((K.matrix_world @ K.pose.bones[BABY_MAP[f'foot.{s}']].head).z for s in 'LR')
        for o in Kobjs:
            if o.type != 'MESH': continue
            gi = {vg.index for vg in o.vertex_groups if 'Foot' in vg.name or 'Toe' in vg.name}
            e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
            mw = e.matrix_world; ow = o.data.vertices
            vw = [mw @ v.co for v in me.vertices]
            pr = np.array([tuple(world_to_camera_view(sc, sc.camera, p)) for p in vw])
            footw = np.array([sum(gg.weight for gg in ow[i].groups if gg.group in gi) for i in range(len(ow))]) if len(ow) == len(vw) else np.zeros(len(vw))
            vz = np.array([p.z for p in vw])
            prot = (footw > 0.3) & (vz > ank - 0.005)
            px = pr[:, 0] * W; py = (1 - pr[:, 1]) * H; dz = pr[:, 2]
            for tri in me.loop_triangles:
                a, b, c = tri.vertices
                if min(dz[a], dz[b], dz[c]) <= 0: continue
                xs = (px[a], px[b], px[c]); ys = (py[a], py[b], py[c])
                x0, x1 = max(0, int(min(xs))), min(W - 1, int(max(xs)) + 1); y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)) + 1)
                if x0 > x1 or y0 > y1: continue
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
                den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
                if abs(den) < 1e-9: continue
                l0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
                l1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den; l2 = 1 - l0 - l1
                ins = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
                z = l0 * dz[a] + l1 * dz[b] + l2 * dz[c]
                sub = zb[y0:y1 + 1, x0:x1 + 1]; upd = ins & (z < sub)
                sub[upd] = z[upd]
                lab[y0:y1 + 1, x0:x1 + 1][upd] = 1 if (prot[a] or prot[b] or prot[c]) else 2
            e.to_mesh_clear()
        np.save(os.path.join(MD, f'm{g:04d}.npy'), lab)
        print('MASK', g, int((lab == 1).sum()), flush=True)
    sys.exit(0)
ONLY = [int(x) for x in os.environ['ONLY'].split(',')] if os.environ.get('ONLY') else None
import time
for g in range(FIRST, LAST + 1):
    if ONLY and g not in ONLY: continue
    fn = os.path.join(OUT, f'g{g:04d}.jpg')
    if os.path.exists(fn): continue
    t0 = time.time(); sc.frame_set(g); sc.render.filepath = fn; bpy.ops.render.render(write_still=True)
    print('FRAME', g, round(time.time() - t0, 1), flush=True)
print('DONE', SCENE)
