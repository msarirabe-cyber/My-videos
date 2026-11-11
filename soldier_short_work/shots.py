"""Render one shot of the soldier Short.
usage: python shots.py SHOT OUTDIR FIRST LAST SAMPLES W H
Frames are GLOBAL frame numbers (frame g shows time (g-1)/30 s of the voice track)."""
import bpy, sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Matrix
import numpy as np
from chars import *
from env import *

SHOT, OUT = sys.argv[1], sys.argv[2]
FIRST, LAST = int(sys.argv[3]), int(sys.argv[4])
SAMPLES = int(sys.argv[5]); RES = (int(sys.argv[6]), int(sys.argv[7]))
FPS = 30
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
T = lambda g: (g - 1) / FPS


def cam_obj(lens=35):
    cd = bpy.data.cameras.new('Cam'); cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24
    c = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(c); sc.camera = c
    return c


def key_cam(c, g, loc, tgt, roll=0.0):
    c.location = loc
    q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y')
    c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = q @ Matrix.Rotation(roll, 4, 'Z').to_quaternion()
    c.keyframe_insert('location', frame=g); c.keyframe_insert('rotation_quaternion', frame=g)


def rot_off(v, yaw):
    return Rz(yaw) @ Vector(v)


def carry(P, pose, yaw, rifle, frame, height=0.30, curl=1.2, fwd_dist=0.34):
    """Rifle held level in front of the chest (out of the water): right hand on the stock wrist, left hand on the handguard.
    Arms reach forward, elbows down and out - no crossing."""
    P.apply(pose)
    hip = P.bone_world_head('hips')
    grip = hip + rot_off((-0.17, -fwd_dist, height), yaw)
    f = rot_off((1.0, -0.12, 0.10), yaw); u = rot_off((0, -0.15, 1.0), yaw)
    place_on(rifle, grip - nz(f) * 0.05, f, u)
    rifle.rotation_mode = 'QUATERNION'; rifle.rotation_quaternion = rifle.matrix_world.to_quaternion()
    rifle.keyframe_insert('location', frame=frame); rifle.keyframe_insert('rotation_quaternion', frame=frame)
    fn = nz(f); un = nz(u); rn = fn.cross(un).normalized()
    hR = nz(fn * 0.3 - un * 0.75 + rot_off((0, -0.35, 0), yaw))
    reach(P, pose, 'R', grip - hR * 0.07 + un * 0.02, rot_off((-0.7, 0.4, -1.0), yaw), hR)
    pose['wup'] = {'hand.R': un}
    hg = grip + fn * 0.36
    hL = nz(fn * 0.45 - un * 0.3 + rot_off((0, -0.6, 0), yaw))
    reach(P, pose, 'L', hg - hL * 0.07 - un * 0.035, rot_off((0.8, 0.4, -1.0), yaw), hL)
    pose['wup']['hand.L'] = un
    pose['local'].update(finger_curl('L', curl, 0.6)); pose['local'].update(finger_curl('R', curl, 0.7))


# ======================================================================= shot 1: jump from the boat
def shot1():
    seabed = lambda x, y: (0.1 * y if y < 5 else 0.5 + 0.03 * (y - 5)) + 0.04 * math.sin(x * 0.7) * math.sin(y * 0.9)
    night_world(0.12, rot=2.4); moon(1.6, (32, 0, 115))
    ocean(size=120, res=9, wave_scale=0.25, choppy=0.4, loc=(0, -40, 0), frames=LAST + 10, spatial=12)
    sand_plane(140, (0, 10, 0), seabed, res=140, color=(0.16, 0.14, 0.1))
    jungle_assets()
    scatter(70, lambda r: (r.uniform(-40, 40), r.uniform(7, 30)), seabed, PALMS + BROAD, (3.5, 6.0), seed=3, min_dist=2.2)
    scatter(25, lambda r: (r.uniform(-30, 30), r.uniform(5, 9)), seabed, PALMS, (3.5, 5.0), seed=4, min_dist=3.0, tilt=0.12)
    scatter(30, lambda r: (r.uniform(-30, 30), r.uniform(6, 20)), seabed, ['grass'] * 3 + ROCKS, (1.2, 2.0), seed=5)
    boat = build_boat(); boat.location = (0, -7.6, -0.32); boat.rotation_euler = (math.radians(-2), 0, 0)
    point_light('Lantern', (0.3, -8.9, 0.6), 18, (1.0, 0.5, 0.18), 0.06)
    arm, meshes, col = load_marine('young', 'A'); P = Poser(arm, 'hips')
    rifle = build_rifle()
    legs = (P.world_len('thigh.L'), P.world_len('shin.L')); full = sum(legs)
    yaw = math.pi
    Y0, Y1, Y2 = -6.25, -4.3, -2.7
    z_deck = 0.29
    land_g = None
    phi = 0.0
    for g in range(FIRST, LAST + 1):
        t = T(g)
        dirs, rots = {}, {}
        if t < 0.33:                                      # crouch on the bow
            k = ss(0.0, 0.33, t); th, kn = 0.15 + 0.55 * k, 0.3 + 1.0 * k
            y, zf = Y0, z_deck; air = False
        elif t < 0.83:                                    # flight
            k = (t - 0.33) / 0.5
            th, kn = 0.7 - 0.2 * k + 0.4 * math.sin(math.pi * k), 1.3 - 0.4 * k + 0.4 * math.sin(math.pi * k)
            y = Y0 + (Y1 - Y0) * k; zf = z_deck + (seabed(0, Y1) - z_deck) * k + 0.55 * math.sin(math.pi * k); air = True
        elif t < 1.2:                                     # landing crouch, recover
            k = ss(0.83, 1.2, t); th, kn = 0.75 - 0.5 * k, 1.45 - 1.1 * k
            y = Y1 + 0.15 * k; zf = seabed(0, y); air = False
            if land_g is None: land_g = g
        else:                                             # wading: high-stepping through water
            k = ss(1.2, 2.6, t); y = Y1 + 0.15 + (Y2 - Y1 - 0.15) * k; zf = seabed(0, y); air = False
            phi += 2 * math.pi * 0.85 / FPS
        if t < 1.2:
            for sd, sx, o in (('L', 1, 0.0), ('R', -1, 0.12)):
                dirs[f'thigh.{sd}'] = nz((sx * 0.08, -math.sin(th + o), -math.cos(th + o)))
                dirs[f'shin.{sd}'] = nz((sx * 0.03, -math.sin(th + o - kn), -math.cos(th + o - kn)))
                dirs[f'foot.{sd}'] = nz((sx * 0.06, -1, -0.1))
            h = legs[0] * math.cos(th) + legs[1] * math.cos(th - kn)
            drop = h - full
            lean = 0.35 * math.sin(math.pi * min(1, t / 1.2))
            rots = {'spine': Rx(lean * 0.5), 'chest': Rx(lean * 0.5), 'neck': Rx(-lean * 0.5), 'head': Rx(-lean * 0.4)}
        else:
            dirs, rots, drop = gait(phi, 1.0, 0.0, 0.0, legs)
            for sd in ('L', 'R'):                         # higher knees in the water
                d = dirs[f'thigh.{sd}']; dirs[f'thigh.{sd}'] = nz((d.x, d.y * 1.5 - 0.15, d.z))
            rots['spine'] = Rx(0.12); rots['chest'] = Rx(0.08)
        pose = dict(dirs=dirs, rots=rots, local={}, loc=Vector((0, y - 0.0, zf + (0 if air else drop))), yaw=yaw)
        # rifle held high across the chest (port arms)
        carry(P, pose, yaw, rifle, g, height=0.36 if air else 0.30)
        P.apply(pose, frame=g)
        head = P.bone_world_head('head')
        # camera: fast pull-back from his face (ease-out), ends wide on the beach-side
        k = 1 - (1 - min(1, (t - T(FIRST)) / 2.4)) ** 2.4
        face = head + Vector((0, 0, 0.12))
        ang = math.radians(10 + 85 * k); dist = 0.6 + 3.6 * k; hgt = -0.03 + 0.9 * k
        camp = face + Vector((math.sin(ang) * dist, math.cos(ang) * dist, hgt))
        tgt = face + Vector((0, 0, -0.45 * k))
        key_cam(cam, g, camp, tgt, roll=0.03 * math.sin(t * 3))
    if land_g: splash(Vector((0, Y1 + 0.1, 0.02)), land_g - 1, count=1200, speed=3.6)


# ======================================================================= shot 2: aerial of the island
def shot2():
    def island(x, y):
        r = math.sqrt((x / 95) ** 2 + (y / 140) ** 2)
        n = 0.08 * math.sin(x * 0.05 + 1.3) * math.cos(y * 0.07) + 0.05 * math.sin(x * 0.13 - y * 0.09)
        r = r + n
        if r > 1.0: return -6 * (r - 1.0) - 0.5
        return 22 * (1 - r) ** 1.6 - 0.5 + (0.6 if r > 0.93 else 0)
    night_world(0.12, rot=2.4); moon(0.7, (30, 0, 160), (0.55, 0.68, 1.0))
    ocean(size=900, res=8, wave_scale=1.0, choppy=0.5, loc=(0, 0, 0), frames=LAST + 10, spatial=60)
    sand_plane(420, (0, 0, 0), island, res=200, name='Island', color=(0.33, 0.29, 0.2))
    grass = bpy.data.materials.new('IslandGreen'); grass.use_nodes = True
    gb = grass.node_tree.nodes['Principled BSDF']; gb.inputs['Base Color'].default_value = (0.02, 0.06, 0.02, 1); gb.inputs['Roughness'].default_value = 0.95
    isl = bpy.data.objects['Island']; isl.data.materials.append(grass)
    for f in isl.data.polygons:
        c = isl.matrix_world @ f.center
        if island(c.x, c.y) > 1.2: f.material_index = 1
    jungle_assets()
    def region(r):
        while True:
            x, y = r.uniform(-90, 90), r.uniform(-135, 135)
            if island(x, y) > 1.0: return x, y
    scatter(1400, region, island, PALMS * 2 + BROAD * 3, (5.0, 9.0), seed=11)
    def rim(r):
        a = r.uniform(0, 6.283)
        for rr in np.linspace(1.0, 0.8, 30):
            x, y = 95 * rr * math.cos(a), 140 * rr * math.sin(a)
            if island(x, y) > 0.7: return x, y
        return 0, 0
    scatter(220, rim, island, PALMS, (5.0, 8.0), seed=12, tilt=0.15)
    for g in range(FIRST, LAST + 1):
        k = ss(T(FIRST), T(LAST), T(g)) * 0.6 + (T(g) - T(FIRST)) / (T(LAST) - T(FIRST)) * 0.4
        loc = Vector((-15 + 10 * k, -95 + 55 * k, 640 - 120 * k))
        tgt = loc + Vector((0.0, 95, -640))
        key_cam(cam, g, loc, tgt, roll=0.12 + 0.04 * k)


# ======================================================================= shot 3: hand tightens on the rifle
def shot3():
    ground = lambda x, y: 0.15 * math.sin(x * 0.4) * math.cos(y * 0.3)
    night_world(0.12, rot=1.2); moon(1.4, (55, 0, 200))
    sand_plane(80, (0, 0, 0), ground, res=60, name='JungleFloor', color=(0.09, 0.07, 0.04))
    jungle_assets()
    scatter(60, lambda r: (r.uniform(-20, 20), r.uniform(1.5, 25)), ground, BROAD + PALMS, (3.0, 5.0), seed=21, min_dist=1.6)
    scatter(25, lambda r: (r.uniform(-12, 12), r.uniform(-10, 1)), ground, BROAD, (3.0, 4.5), seed=22, min_dist=2.5)
    scatter(40, lambda r: (r.uniform(-10, 10), r.uniform(-6, 12)), ground, ['grass'], (0.8, 1.4), seed=23)
    point_light('WarmRim', (1.0, 1.2, 1.8), 40, (1.0, 0.5, 0.2), 0.3)
    fl = bpy.data.lights.new('CamFill', 'AREA'); fl.energy = 6; fl.size = 0.8; fl.color = (0.6, 0.72, 1.0)
    flo = bpy.data.objects.new('CamFill', fl); sc.collection.objects.link(flo); flo.parent = cam; flo.location = (0.25, 0.3, 0.1)
    arm, meshes, col = load_marine('young', 'A'); P = Poser(arm, 'hips'); rifle = build_rifle()
    yaw = math.radians(25)
    for g in range(FIRST, LAST + 1):
        t = T(g)
        pose = stand_pose(); pose['yaw'] = yaw
        pose['rots'] = {'head': Rx(math.radians(-4)), 'chest': Rx(math.radians(4))}
        tight = ss(4.95, 5.7, t)
        carry(P, pose, yaw, rifle, g, height=0.12 + 0.02 * tight, curl=0.6 + 0.75 * tight, fwd_dist=0.3)
        pose['loc'] = Vector((0, 0, ground(0, 0) - 0.01 * math.sin(t * 2)))
        P.apply(pose, frame=g)
        face = P.bone_world_head('head') + Vector((0, 0, 0.1))
        hand = rifle.matrix_world.translation.copy()
        k = ss(4.9, 7.5, t)
        loc = (hand + rot_off((0.22, -0.6, 0.1), yaw)).lerp(face + rot_off((0.1, -0.7, 0.02), yaw), k)
        tgt = (hand + Vector((0, 0, 0.03))).lerp(face, k)
        key_cam(cam, g, loc, tgt)


cam = cam_obj({'1': 24, '2': 35, '3': 50, '4': 40, '5': 20, '6': 45, '7': 30, '8a': 70, '8b': 70, '9': 32, '10': 35,
               '11': 35, '12': 30, '13': 35}.get(SHOT, 35))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots_b.py')).read())
SHOTS = {'1': shot1, '2': shot2, '3': shot3}; SHOTS.update(SHOTS_B)
SHOTS[SHOT]()
sc.frame_start, sc.frame_end = FIRST, LAST
render_settings(RES, SAMPLES, exposure=0.0)
ONLY = [int(x) for x in os.environ['ONLY'].split(',')] if os.environ.get('ONLY') else None
for g in range(FIRST, LAST + 1):
    if ONLY and g not in ONLY: continue
    fn = os.path.join(OUT, f'g{g:04d}.jpg')
    if os.path.exists(fn): continue
    _t0 = __import__('time').time()
    sc.frame_set(g); sc.render.filepath = fn; bpy.ops.render.render(write_still=True)
    print('FRAME', g, round(__import__('time').time() - _t0, 1), flush=True)
print('DONE', SHOT)
