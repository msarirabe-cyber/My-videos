"""Checkpoint 1 stills for the plane Short.
usage: python stills.py OUT_DIR [--samples N] [--pass ground|sky]"""
import os, sys, math, time, random
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy
from mathutils import Vector
import kit, lib
import plane_sets as ps, plane_chars as pc
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = argv[0] if argv else os.path.join(REPO, 'outputs', 'stills_plane')
SAMPLES = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 24
PASS = argv[argv.index('--pass') + 1] if '--pass' in argv else 'ground'
ONLY = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
s = kit.setup_render(False)
F = 1; s.frame_set(F)
cam = lib.camera('Still', 35); cam.data.clip_end = 40000
s.render.resolution_x, s.render.resolution_y = 540, 960
s.cycles.samples = SAMPLES
def shot(name, eye, tgt, lens, roll=0.0):
    if ONLY and not any(name.startswith(x) for x in ONLY): return
    cam.location = eye; cam.rotation_euler = lib.look_rot(eye, tgt, math.radians(roll)); cam.data.lens = lens
    s.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('STILL', name, round(time.time() - t0, 1), flush=True)

if PASS == 'ground':
    lib.world_hdr(kit.SKY_EVENING, 1.0, rot_z=math.radians(200))
    sun = lib.light('Sun', 'SUN', (0, 0, 10), 2.2, col=(1.0, 0.72, 0.45)); sun.rotation_euler = (math.radians(78), 0, math.radians(-60))
    ap, T = ps.airport()
    P = ps.Plane('old')
    P.cabin_lights(0.9, col=(1.0, 0.9, 0.75))
    pax, floor_z = pc.fill_cabin(P)
    capt, visor = pc.make_captain(P)
    # two ground workers by the cabin door (port side, aft)
    w1 = pc.make_worker(1, 'man'); w2 = pc.make_worker(2, 'iwi')
    for a, pos, yaw in ((w1, Vector((4.6, -3.2, 0)), math.radians(160)), (w2, Vector((5.6, -3.6, 0)), math.radians(190))):
        kit.stand(a, pos, yaw); kit.arms_hang(a, yaw, swingL=0.1, swingR=-0.08)
        a.look(kit.fwd(yaw) + Vector((0, 0, 0.25))); a.commit(F); a.finalize()
    print('BUILD', round(time.time() - t0, 1), flush=True)
    shot('p1_plane_1989_runway', Vector((-21, -15, 1.4)), Vector((-2, 0, 2.6)), 30)
    shot('p2_cabin_from_behind', Vector((3.7, -0.3, 3.85)), Vector((-6, -0.1, 3.25)), 18)
    shot('p3_skeleton_passengers', Vector((-6.15, -0.25, 3.65)), Vector((-3.0, -0.6, 3.25)), 20)
    shot('p4_captain', Vector((-8.42, 0.12, 3.86)), Vector((-8.0, -0.48, 3.62)), 16)
    shot('p5_airport_workers', Vector((10.5, -9.5, 1.6)), Vector((2.0, 0.0, 2.2)), 26)
    shot('p6_control_tower', Vector((-60, 10, 3)), T + Vector((0, 0, 22)), 30)
else:
    ps.cloud_deck(z=-90)
    kit.sun_sky(elev=35, rot=120, strength=0.22, sun_energy=4.0, below=(5.0, 5.1, 5.4))
    P = ps.Plane('new')
    P.root.location = (0, 0, 0)
    for o in P.props: o.rotation_euler = o.rotation_euler
    print('BUILD', round(time.time() - t0, 1), flush=True)
    shot('p7_plane_1954_sky', Vector((-24, -18, 6)), Vector((0, 0, 2.5)), 32, roll=-6)
print('TOTAL', round(time.time() - t0, 1), flush=True)
