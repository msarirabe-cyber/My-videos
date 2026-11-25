"""Checkpoint-1 stills: every character, the sets and the key props, each in BOTH looks
(real + ink) from the same render.   /root/bvenv/bin/python stills.py"""
import sys, os, math, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import lib, scene, toon
from scene import F

OUT = os.path.join(lib.WORK, 'stills_raw')
FINAL = os.path.join(lib.REPO, 'bag_short', 'stills')
os.makedirs(OUT, exist_ok=True); os.makedirs(FINAL, exist_ok=True)

S = scene.build(stills=True)
sc = S['sc']; ch = S['chars']
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 36


def look(loc, tgt, lens):
    cam.location = Vector(loc); cam.data.lens = lens
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()


def head(c, f):
    sc.frame_set(f); return lib.bone_head(c.arm, 'Head') + Vector((0, 0, 0.07))


def bone(c, f, k):
    sc.frame_set(f); return lib.bone_head(c.arm, k)


# ---- the CCTV picture on the monitor: Jamie's clear face seen from the wall camera
mon_img = os.path.join(lib.WORK, 'cctv_frame.png')
if not os.path.exists(mon_img):
    f = F(11.6); h = head(ch['jamie_walk'], f)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 24
    sc.render.resolution_x, sc.render.resolution_y = 640, 390
    sc.frame_set(f)
    look(lib.bone_head(ch['jamie_walk'].arm, 'Head') + Vector((0.25, 1.1, 0.55)), h, 40)
    sc.render.filepath = os.path.join(lib.WORK, 'cctv_raw.png'); bpy.ops.render.render(write_still=True)
    from PIL import Image, ImageFilter
    import numpy as np
    im = np.asarray(Image.open(sc.render.filepath).convert('L')).astype(np.float32) / 255
    im = np.clip((im - 0.05) * 1.25, 0, 1)
    y = np.arange(im.shape[0])[:, None]; im = im * (0.9 + 0.1 * (y % 3 == 0))
    yy, xx = np.mgrid[-1:1:complex(im.shape[0]), -1:1:complex(im.shape[1])]; im *= 1 - 0.35 * (xx ** 2 + yy ** 2)
    rgb = np.stack([im * 0.85, im * 1.0, im * 0.88], -1)
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)).save(mon_img)
    scr = bpy.data.objects[S['monitor']['screen']]
    nt = scr.data.materials[0].node_tree
    im_n = nt.nodes.new('ShaderNodeTexImage'); im_n.image = bpy.data.images.load(mon_img); im_n.extension = 'CLIP'
    nt.links.new(im_n.outputs[0], [n for n in nt.nodes if n.type == 'EMISSION'][0].inputs[0])

toon.setup(OUT, [S['colls']['chars']], [S['colls']['set'], S['colls']['jail'], S['colls']['props']], S['colls']['bag'],
           res=(540, 960), samples=32)

J1, CA, J2, FR, DE, J3, PO, SC = (ch[k] for k in ('jamie_shop', 'cashier', 'jamie_walk', 'friend', 'detective', 'jamie_jail', 'police', 'scientist'))
jb = S['jail_bounds']
shots = []
# 1 Jamie (shop) - face through the clear bag
f = F(0.5); h = head(J1, f); shots.append(('01_jamie_bag_face', f, h + Vector((0.72, -0.22, 0.02)), h, 50))
# 2 the robbery at the counter: Jamie points at the till, cashier behind
f = F(2.2); h = head(J1, f); t = Vector((scene.JAMIE_CTR[0] + 0.8, scene.COUNTER_Y, 1.25))
shots.append(('02_counter_point', f, t + Vector((-1.5, 2.6, 0.45)), t + Vector((0, -0.2, 0)), 22))
# 3 friend - scarf over nose and mouth
f = F(9.6); h = head(FR, f); shots.append(('03_friend_scarf', f, h + Vector((0.15, 0.75, 0.0)), h, 50))
# 4 both at the shop door, friend staring at Jamie
f = F(12.0); h = (head(J2, f) + head(FR, f)) / 2; shots.append(('04_friend_stares', f, h + Vector((0.0, 0.85, -0.05)), h - Vector((0, 0, 0.15)), 18))
# 5 exterior: wet street at night, station glowing
f = F(4.8); shots.append(('05_exterior_night', f, Vector((4.0, -19.0, 3.2)), lib.W(5, 5, 2.0), 22))
# 6 cashier full body
f = F(1.0); h = head(CA, f); shots.append(('06_cashier', f, h + Vector((-1.6, -0.5, -0.6)), h - Vector((0, 0, 0.6)), 30))
# 7 CCTV camera + monitor with detective pointing
f = F(14.2); m = S['monitor'].matrix_world.translation + Vector((0, 0, 0.3))
shots.append(('07_detective_monitor', f, m + Vector((0.9, -1.8, 0.55)), m + Vector((0.2, 0, -0.05)), 26))
f = F(13.4); c = S['cctv'].matrix_world.translation
shots.append(('08_cctv_camera', f, c + Vector((0.45, -0.75, -0.15)), c, 40))
# 9 jail: Jamie behind bars with the crumpled bag, officer outside
f = F(15.4); jc = (jb[0] + jb[1]) / 2
shots.append(('09_jail', f, Vector((jc.x + 0.6, jb[1].y + 2.6, 1.55)), Vector((jc.x - 0.1, jc.y + 0.9, 1.15)), 24))
f = F(15.4); hh = bone(J3, f, 'RightHand'); h = head(J3, f)
shots.append(('10_jail_bag_in_hand', f, (hh + h) / 2 + Vector((0.25, 1.25, 0.0)), (hh + h) / 2, 35))
# 11 lab: brain under the dome, scientist with the magnifying glass
f = F(17.3); d = S['dome'].matrix_world.translation + Vector((0, 0, 0.18))
shots.append(('11_lab_brain', f, d + Vector((-0.55, -1.25, 0.25)), d + Vector((0.12, 0.05, 0.25)), 28))
# 12 police officer + handcuffs, detective full body
f = F(15.4); h = head(PO, f); shots.append(('12_police', f, h + Vector((0.6, 2.0, -0.5)), h - Vector((0, 0, 0.7)), 30))
f = F(14.2); h = head(DE, f); shots.append(('13_detective', f, h + Vector((-0.9, -1.9, -0.55)), h - Vector((0, 0, 0.6)), 30))
# 14 props: till + bottles
f = F(2.2); t = S['till'].matrix_world.translation
shots.append(('14_till_bottles', f, t + Vector((-0.85, -0.45, 0.5)), t + Vector((0, 0.15, 0.12)), 35))

only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
for name, f, loc, tgt, lens in shots:
    if only and not any(name.startswith(o) for o in only):
        continue
    sc.frame_set(f); look(loc, tgt, lens)
    sc.frame_current = f
    bpy.ops.render.render(write_still=False)
    for st in ('real', 'ink'):
        src = os.path.join(OUT, st, f'{f:04d}.png')
        if os.path.exists(src):
            shutil.move(src, os.path.join(OUT, f'{name}_{st}.png'))
    print('STILL', name, flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(lib.WORK, 'stills.blend'))
