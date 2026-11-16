"""Checkpoint 1 stills for the Norton Short. usage: python stills.py OUT_DIR [--samples N] [--only a,b]"""
import os, sys, math, time
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy
from mathutils import Vector
import kit, lib
import norton_sets as ns, norton_chars as nc
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = argv[0] if argv else os.path.join(REPO, 'outputs', 'stills_norton')
SAMPLES = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 24
ONLY = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
s = kit.setup_render(False); ns.daylight()
ns.street()
F = 1; s.frame_set(F)

def place(a, x, y, yaw, arms=None):
    kit.stand(a, Vector((x, y, ns.gz(y) + 0.0 if abs(x) < ns.ROAD_W / 2 else ns.gz(y) + 0.15)), yaw)
    kit.arms_hang(a, yaw, swingL=0.06, swingR=-0.04, curl=0.35)
    if arms: arms(a, yaw)
    a.look(kit.fwd(yaw) + Vector((0, 0, -0.03)))
    a.commit(F); a.finalize()

def salute(a, yaw):
    F_, L_ = kit.fwd(yaw), kit.left(yaw)
    head = a.P('head')
    brow = head + F_ * 0.12 - L_ * 0.045 + Vector((0, 0, 0.1))            # right fingertips at the right brow
    a.arm_ik('R', brow - L_ * 0.13 - F_ * 0.02 - Vector((0, 0, 0.02)), -L_ * 1.0 + F_ * 0.3 + Vector((0, 0, -0.2)))
    a.hand('R', (L_ * 1.0 + Vector((0, 0, 0.25))).normalized(), -F_ * 0.6 + Vector((0, 0, -0.8)))
    a.curl('R', 0.05, thumb=0.1)

def hands_behind(a, yaw):
    F_, L_ = kit.fwd(yaw), kit.left(yaw)
    for sd, sg in (('L', 1), ('R', -1)):
        a.arm_ik(sd, a.P('hips') - F_ * 0.16 + L_ * sg * 0.04 + Vector((0, 0, 0.0)), L_ * sg * 0.6 + F_ * 0.6)
        a.hand(sd, (-L_ * sg + Vector((0, 0, -0.4))).normalized(), -F_)
        a.curl(sd, 0.6, thumb=0.4)

nb = nc.make_norton('norton_biz'); place(nb, -1.2, 4.0, math.radians(15))
ne = nc.make_norton('norton_emp', uniform=True); place(ne, 1.4, 12.0, math.radians(-10), hands_behind)
c1 = nc.make_officer('cop1'); place(c1, -2.2, 20.0, math.radians(200), salute)
c2 = nc.make_officer('cop2'); place(c2, -1.3, 20.4, math.radians(195), salute)
sk = nc.make_shopkeeper('shopkeeper'); place(sk, ns.ROAD_W / 2 + 1.2, 30.0, math.radians(-80))
print('BUILD', round(time.time() - t0, 1), flush=True)

cam = lib.camera('Still', 35); cam.data.clip_end = 5000
s.render.resolution_x, s.render.resolution_y = 540, 960
s.cycles.samples = SAMPLES
def shot(name, eye, tgt, lens):
    if ONLY and not any(name.startswith(x) for x in ONLY): return
    cam.location = eye; cam.rotation_euler = lib.look_rot(eye, tgt); cam.data.lens = lens
    s.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
    print('STILL', name, round(time.time() - t0, 1), flush=True)
def at(x, y, z): return Vector((x, y, ns.gz(y) + z))
f15 = kit.fwd(math.radians(15)); fm10 = kit.fwd(math.radians(-10))
shot('n1_norton_businessman', at(-1.2, 4.0, 1.6) + f15 * 1.6 + kit.left(math.radians(15)) * 0.6, at(-1.2, 4.0, 1.25), 38)
shot('n2_norton_emperor', at(1.4, 12.0, 1.55) + fm10 * 2.4 - kit.left(math.radians(-10)) * 0.5, at(1.4, 12.0, 1.2), 36)
shot('n3_police_officers', at(-1.75, 20.2, 1.5) + kit.fwd(math.radians(197)) * 3.2, at(-1.75, 20.2, 1.15), 36)
shot('n4_shopkeeper', at(ns.ROAD_W / 2 + 1.2, 30.0, 1.6) + kit.fwd(math.radians(-80)) * 2.2 + Vector((0, -0.5, 0)), at(ns.ROAD_W / 2 + 1.2, 30.0, 1.2), 40)
shot('n5_san_francisco_street', at(2.2, -14.0, 1.8), at(-0.5, 25.0, 3.0), 26)
print('TOTAL', round(time.time() - t0, 1), flush=True)
