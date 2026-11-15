"""Checkpoint 1 stills for the bullet Short: Henry (1883 and 20 years older), the girlfriend, her brother,
the farmhouse, the big tree. usage: python stills.py [OUT_DIR] [--samples N]"""
import os, sys, math, time
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy
from mathutils import Vector, Quaternion
import kit, lib
import bullet_sets as sets, bullet_chars as chars
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = argv[0] if argv else os.path.join(REPO, 'outputs', 'stills_bullet')
SAMPLES = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 24
ONLY = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
s = kit.setup_render(False)
farm = sets.build_farm()
F = 1
s.frame_set(F)

def pose_stand(a, pos, yaw, arms=None):
    kit.stand(a, pos, yaw)
    kit.arms_hang(a, yaw, swingL=0.08, swingR=-0.05, curl=0.35)
    if arms: arms(a)
    a.look(kit.fwd(yaw) + Vector((0, 0, -0.05)))
    a.commit(F); a.finalize()

henry = chars.make_henry('henry')
pose_stand(henry, Vector((5.0, -7.2, 0)), math.radians(-35))
old = chars.make_henry('oldhenry', old=True)
def hips_hands(a):
    yaw = math.radians(40)
    for sd, sg in (('L', 1), ('R', -1)):
        hip = a.P('hips') + kit.left(yaw) * sg * 0.2 + Vector((0, 0, 0.02))
        a.arm_ik(sd, hip, kit.left(yaw) * sg * 1.0 - kit.fwd(yaw) * 0.6)
        a.hand(sd, Vector((0, 0, -1)) + kit.fwd(yaw) * 0.6, -kit.left(yaw) * sg)
        a.curl(sd, 0.5, thumb=0.3)
old_pos = sets.TREE + Vector((-1.25, 1.45, 0))
kit.stand(old, old_pos, math.radians(40))
hips_hands(old)
old.look(kit.fwd(math.radians(40)) + Vector((0, 0, 0.6)))
old.commit(F); old.finalize()

girl = chars.make_girl()
pose_stand(girl, Vector((-0.4, -0.6, sets.HOUSE['floor'])), math.radians(-25))

bro = chars.make_brother()
gun = chars.revolver('revolver')
yawb = math.radians(30)
kit.stand(bro, Vector((6.2, -1.2, 0)), yawb)
kit.arms_hang(bro, yawb, swingL=0.05, swingR=0.0, curl=0.35)
# right hand: revolver pointing down-forward by the hip
sd = 'R'
bro.aim('Rarm', 'Rfore', Vector((0, 0, -1)) - kit.left(yawb) * 0.15 + kit.fwd(yawb) * 0.15)
bro.aim('Rfore', 'Rhand', Vector((0, 0, -1)) + kit.fwd(yawb) * 0.75)
bro.hand('R', Vector((0, 0, -1)) + kit.fwd(yawb) * 1.2, kit.left(yawb))
bro.curl('R', 1.3, thumb=0.8)
bro.look(kit.fwd(yawb) + Vector((0, 0, -0.02)))
bro.commit(F); bro.finalize()
s.frame_set(F)
bro.sync(F)
kit.place_in_hand(bro, 'R', gun, grip_axis_local=Vector((0, 0, 1)), aim_local=Vector((0, -1, 0)), palm_off=0.026, along=-0.01)
print('BUILD', time.time() - t0, flush=True)

cam = lib.camera('Still', 35)
s.render.resolution_x, s.render.resolution_y = 540, 960
s.cycles.samples = SAMPLES
def shot(name, eye, tgt, lens, hide=()):
    if ONLY and not any(name.startswith(x) for x in ONLY): return
    for o in hide: o.hide_render = True
    cam.location = eye; cam.rotation_euler = lib.look_rot(eye, tgt); cam.data.lens = lens
    s.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    for o in hide: o.hide_render = False
    print('STILL', name, round(time.time() - t0, 1), flush=True)

shot('b1_henry_1883', Vector((5.0, -7.2, 0)) + Vector((1.2, -2.6, 1.35)), Vector((5.0, -7.2, 1.0)), 40)
shot('b2_henry_20_years_later', old_pos + kit.fwd(math.radians(40)) * 0.8 + kit.left(math.radians(40)) * 2.3 + Vector((0, 0, 1.5)), old_pos + kit.fwd(math.radians(40)) * 0.35 + Vector((0, 0, 1.3)), 30)
shot('b3_girlfriend', Vector((-1.3, -2.15, 1.55)), Vector((-0.4, -0.6, 1.2)), 30)
shot('b4_brother', Vector((6.2, -1.2, 0)) + kit.fwd(yawb) * 2.6 + kit.left(yawb) * 0.9 + Vector((0, 0, 1.4)), Vector((6.2, -1.2, 1.05)), 38)
shot('b5_farmhouse', Vector((9.5, -14.0, 2.2)), Vector((0.0, 0.0, 2.2)), 28)
shot('b6_big_tree', sets.TREE + Vector((-4.0, 4.6, 0.5)), sets.TREE + Vector((0, 0, 4.2)), 17)
print('TOTAL', time.time() - t0, flush=True)
