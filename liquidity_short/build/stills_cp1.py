"""Checkpoint 1 stills: every character, the main sets, key props.
python -I stills_cp1.py <assets dir> <out dir>
"""
import sys, os, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from mathutils import Vector
import liq_scene as L, liq_assets as LA
import mocap, scene_utils as su

A, OUT = sys.argv[-2], sys.argv[-1]
os.makedirs(OUT, exist_ok=True)
su.clear()
scn = bpy.context.scene
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = 48; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 540, 960
scn.render.fps = 30
scn.render.use_motion_blur = False
scn.view_settings.view_transform = 'AgX'; scn.view_settings.look = 'AgX - Medium High Contrast'; scn.view_settings.exposure = -0.35
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam); scn.camera = cam

LA.set_root(A)
LA.world_hdri(0.9)
F = L.build_mansion()
sign = L.for_sale_sign()
shop = L.build_petshop()

# characters lined up on the forecourt for their stills (idle mocap pose, never a T-pose)
chars = {}
specs = [('rich', 'rich', 1.82, L.dress_rich), ('clerk', 'clerk', 1.76, L.dress_clerk),
         ('agent', 'agent', 1.78, L.dress_agent), ('customer', 'customer', 1.74, L.dress_customer)]
for i, (key, folder, h, dress) in enumerate(specs):
    x = 40 + i * 6
    root, arm, meshes = L.load_character(os.path.join(A, folder), h, (x, -10, 0), key)
    dress(arm, meshes)
    seq = mocap.Sequence(30); seq.add('idle_still', start=0.5, end=2.0)
    res = mocap.apply(arm, seq, start_frame=1, at=(x, -10), heading=0)
    chars[key] = (root, arm, meshes, res)

# pigeon in its cage on the counter
cage = shop['cage']
cz = cage.matrix_world.translation + Vector((0, 0, cage['floor_z']))
rig, pig, PH = L.load_pigeon(os.path.join(A, 'pigeon_rc'), 0.27, cz, heading_deg=-20)

# props on the lawn for their stills
cal = L.calendar(Vector((-60, -10, 1.6)))
tag = L.price_tag_big(Vector((-75, -10, 3)))
dd = L.deed(Vector((-90, -10, 1.5)))
scale_root, beam, pans = L.balance_scale(Vector((-110, -10, 0)))

scn.frame_set(20)


ONLY = set(os.environ.get('ONLY', '').split(',')) - {''}


def shot(name, target, dist, yaw, pitch, lens):
    if ONLY and not any(name.startswith(o) for o in ONLY): return
    su.aim(cam, target, dist, yaw, pitch, lens)
    scn.render.filepath = os.path.join(OUT, name + '.png')
    t0 = time.time(); bpy.ops.render.render(write_still=True); print(name, f'{time.time() - t0:.1f}s', flush=True)


shot('01_rich_dude', (40, -10, 1.0), 4.2, 15, 6, 50)
shot('02_rich_dude_closeup', (40, -10, 1.62), 1.3, 25, 4, 60)
shot('03_clerk', (46, -10, 1.0), 4.2, 15, 6, 50)
shot('04_agent', (52, -10, 1.0), 4.2, 15, 6, 50)
shot('05_customer', (58, -10, 1.0), 4.2, 15, 6, 50)
shot('06_mansion', (0, 2, 5), 62, 20, 9, 30)
shot('07_mansion_door', (0, -3, 3), 22, 8, 6, 30)
s = L.SHOP
shot('08b_street', L.SHOP + Vector((0, -4, 3.5)), 17, -12, 6, 24)
shot('08_pet_shop', s + Vector((0, 0.6, 1.2)), 3.8, 12, 2, 18)
shot('09_pigeon_cage', cz + Vector((0, 0, 0.18)), 1.1, 20, 6, 50)
shot('10_pigeon_closeup', cz + Vector((0, 0, 0.17)), 0.55, 35, 4, 70)
shot('11_for_sale_sign', Vector((9.6, -18, 1.6)), 6, 10, 5, 40)
shot('12_calendar', Vector((-60, -10, 1.6)), 2.6, 0, 0, 50)
shot('13_price_tag', Vector((-75.5, -10, 3)), 27, 0, 0, 50)
shot('14_deed', Vector((-90, -10, 1.5)), 0.9, 0, 0, 50)
shot('15_scale', Vector((-110, -10, 4.5)), 34, 0, 4, 40)
