"""Checkpoint 1 stills: characters, sets, key props"""
import sys; sys.path.insert(0, '/home/user/My-videos/closet_short/scripts')
from lib import *
import house, props, chars, sets, mocap, scene_utils as su
from PIL import Image, ImageFilter
OUT = sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 540, 960
sc.view_settings.view_transform = 'AgX'; sc.render.use_motion_blur = False
world_hdri('kloofendal_48d_partly_cloudy_puresky', 1.0, 0)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.0; sun.rotation_euler = (math.radians(50), 0, math.radians(30)); sun.data.angle = math.radians(3)

hc = coll('house'); H = house.build(hc)
for p in [(-1.0, 0.2, 2.25), (2.6, -0.3, 2.25), (2.6, 1.4, 2.25), (0.7, 3.3, 2.05), (0.7, -1.9, 2.25)]:
    ld = bpy.data.lights.new('room', 'AREA'); ld.energy = 160; ld.size = 1.0; ld.color = (1, 0.93, 0.82)
    L = bpy.data.objects.new('room', ld); hc.objects.link(L); L.location = p
# security camera in the corridor ceiling corner, looking down the corridor (-Y)
cam1, _ = props.security_cam(hc, (1.36, 4.36, 2.03), 180)
props.cable(hc, [(1.36, 4.42, 2.12), (1.43, 4.46, 2.15), (1.47, 4.46, 2.15), (1.47, 4.46, 0.3)], 'cable1')
# closet contents
o = house.OSH
props.mattress_set(hc, o['x0'] + 0.03, o['x1'] - 0.02, o['y0'] + 0.03, o['y1'] - 0.03, o['top'] + 0.03)
H['osh']['updoor_0'].location.y += 0.86

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
ONLY = os.environ.get('ONLY', '')
def shot(name, loc, tgt, lens=24, roll=0.0):
    if ONLY and name[:2] not in ONLY.split(',') and not name.startswith('_'): return
    cam.location = loc; q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y'); cam.rotation_euler = q.to_euler()
    cam.rotation_euler.rotate_axis('Z', math.radians(roll)); cam.data.lens = lens; cam.data.clip_start = 0.02
    sc.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True); print('STILL', name)

# 1) grainy b/w security-camera picture for the phone screen (empty corridor + kitchen)
sc.render.resolution_x, sc.render.resolution_y = 320, 240
shot('_cctv_raw', (1.3, 4.2, 1.98), (0.7, 0.5, 0.9), 14)
im = Image.open(f'{OUT}/_cctv_raw.png').convert('L').filter(ImageFilter.GaussianBlur(1.2))
a = np.asarray(im).astype(float); a = np.clip(a * 1.6 + 25, 0, 255) + np.random.default_rng(1).normal(0, 22, a.shape)
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGB').save(f'{OUT}/cctv.png')
sc.render.resolution_x, sc.render.resolution_y = 540, 960

# characters in the house
cc = coll('chars')
man = chars.man(cc, (3.1, -0.25, 0)); o1 = chars.officer(cc, 1, (0.0, 3.0, 0)); o2 = chars.officer(cc, 2, (1.1, 3.0, 0))
for (r, a), at, hd, clip in [((man[0], man[1]), (3.25, -0.22), 90, 'idle_still'), ((o1[0], o1[1]), (1.05, -0.6), -10, 'idle_still'), ((o2[0], o2[1]), (1.3, 0.5), 15, 'idle_still')]:
    seq = mocap.Sequence(30); seq.add(clip, start=1.0, end=2.0)
    mocap.apply(a, seq, start_frame=1, at=at, heading=hd)
sc.frame_set(15)
H['fridge']['fr_door'].rotation_euler.z = math.radians(-95)
H['fridge']['fz_door'].rotation_euler.z = 0
# stills
shot('01_man_fridge', (2.2, -0.9, 1.55), (3.8, -0.15, 1.0), 22)
shot('02_fridge_food', (3.05, -0.62, 1.45), (4.1, -0.2, 0.75), 30)
shot('03_officers', (1.4, -2.6, 1.6), (1.15, -0.1, 1.1), 24)
shot('04_tatami_shoji', (2.0, -1.6, 1.7), (-1.0, 0.4, 0.8), 16)
shot('05_oshiire', (0.4, 0.2, 1.45), (-2.9, 0.2, 1.4), 16)
shot('06_closet_inside', (-1.5, 0.2, 1.95), (-2.6, -0.25, 1.95), 18)
shot('07_corridor_door', (1.0, 1.0, 1.6), (0.7, 4.6, 1.2), 16)
shot('08_seccam', (0.6, 3.3, 1.5), (1.36, 4.36, 2.0), 35)
# props on a neutral stage far away: flip phone with cctv picture, briefcase, flashlight
pc = coll('props')
pr, lid, smat, ext = props.flip_phone(pc, f'{OUT}/cctv.png')
pr.location = (100, 0, 1.0); pr.rotation_euler = (math.radians(65), 0, 0); lid.rotation_euler.x = math.radians(20)
bc = props.briefcase(pc); bc.location = (100.25, 0.1, 0.8)
box('pstage', (100, 0.2, 0.75), (1.2, 0.8, 0.1), tex('table_wood', 'japanese_cedar_planks', 2.0, 'object', tint=(0.55, 0.38, 0.22), rough=0.35), pc)
tr, tl = props.flashlight(pc, 'torch1'); tr.location = (99.75, 0.0, 0.83); tr.rotation_euler = (0, 0, math.radians(-30))
shot('09_props', (100.0, -0.55, 1.15), (100.05, 0.05, 0.92), 35)
shot('10_phone_screen', (100.0, -0.10, 1.13), (100.0, 0.03, 1.06), 50)
# office + town + bathroom
oc = coll('office'); O = sets.office(oc)
shot('11_office', O['at'] + Vector((1.4, -1.6, 1.5)), O['at'] + Vector((0, 0.3, 0.8)), 20)
tc = coll('town'); sets.town(tc)
T = sets.TOWN_AT
shot('12_town_aerial', T + Vector((-8, -30, 22)), T + Vector((0, -2, 0)), 24, roll=-12)
shot('13_front_door', T + Vector((0.4, -8.5, 1.5)), T + Vector((1.7, -3, 1.2)), 24)
bc2 = coll('bath'); sets.bathroom(bc2)
B = sets.BATH_AT
ld = bpy.data.lights.new('bl', 'POINT'); ld.energy = 300; L = bpy.data.objects.new('bl', ld); bc2.objects.link(L); L.location = B + Vector((3.7, 3.7, 2.5))
shot('14_bathroom', B + Vector((4.7, 5.3, 1.6)), B + Vector((2.6, 2.0, 0.8)), 16)
