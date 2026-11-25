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
# head check: sideways tilt must be ~0 on every frame each character is seen
spans = {'jamie_shop': (1, F(6.2)), 'cashier': (1, F(6.2)), 'jamie_walk': (F(4.4), F(13.8)), 'friend': (F(4.4), F(13.8)),
         'detective': (F(12.8), F(15.2)), 'jamie_jail': (F(14.2), F(24.5)), 'police': (F(14.2), F(16.6)), 'scientist': (F(15.4), F(19.2))}
for k, (a, b) in spans.items():
    rr, pp = [], []
    for f in range(a, b + 1):
        sc.frame_set(f); r_, p_ = lib.head_angles(ch[k].arm); rr.append(abs(r_)); pp.append(p_)
    print(f'HEADS {k:11s} max sideways tilt {max(rr):5.1f} deg   nod {min(pp):5.1f}..{max(pp):5.1f} (rest 24)', flush=True)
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
    look(Vector((DOOR := lib.bone_head(ch['jamie_walk'].arm, 'Head'))) + Vector((0.25, 1.1, 0.55)), h, 40)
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


def fwd(c, f):
    sc.frame_set(f)
    l = lib.bone_head(c.arm, 'LeftUpLeg'); r = lib.bone_head(c.arm, 'RightUpLeg')
    v = (l - r).cross(Vector((0, 0, 1))); v.z = 0; return v.normalized()


def front(c, f, dist, side=0.0, dz=0.0, tdz=0.0, lens=40, name=None, tgt=None):
    """camera in front of character c (side + = to the character's left)"""
    h = head(c, f); v = fwd(c, f); lft = Vector((0, 0, 1)).cross(v)
    loc = h + v * dist + lft * side + Vector((0, 0, dz))
    return (name, f, loc, tgt if tgt is not None else h + Vector((0, 0, tdz)), lens)


shots = []
shots.append(front(J1, F(0.5), 0.75, 0.2, 0.0, 0.0, 50, '01_jamie_bag_face'))
f = F(2.2); shots.append(('02_counter_point', f, Vector((5.5, 16.2, 1.6)), Vector((6.55, 13.4, 1.2)), 24))
shots.append(front(FR, F(9.6), 0.75, 0.1, 0.0, 0.0, 50, '03_friend_scarf'))
f = F(12.0); h = (head(J2, f) + head(FR, f)) / 2; shots.append(('04_friend_stares', f, h + fwd(J2, f) * 0.9 + Vector((0, 0, -0.05)), h - Vector((0, 0, 0.12)), 20))
shots.append(('05_exterior_night', F(4.8), Vector((4.0, -19.0, 3.2)), lib.W(5, 5, 2.0), 22))
f = F(1.0); h = head(CA, f); shots.append(('06_cashier', f, Vector((6.0, 13.0, 1.6)), h - Vector((0, 0, 0.35)), 28))
f = F(14.2); shots.append(('07_detective_monitor', f, Vector((8.25, 15.6, 1.75)), Vector((6.85, 14.7, 1.3)), 24))
c = S['cctv'].matrix_world.translation
shots.append(('08_cctv_camera', F(13.4), c + Vector((-1.0, 0.65, -0.3)), c + Vector((0, 0, -0.05)), 40))
f = F(15.4); jc = (jb[0] + jb[1]) / 2
shots.append(('09_jail', f, Vector((jc.x + 0.6, jb[1].y + 2.6, 1.55)), Vector((jc.x - 0.1, jc.y + 0.9, 1.15)), 24))
f = F(15.4); hh = bone(J3, f, 'RightHand')
shots.append(front(J3, f, 0.85, -0.2, -0.3, -0.4, 28, '10_jail_bag_in_hand'))
f = F(17.3); d = S['dome'].matrix_world.translation + Vector((0, 0, 0.2)); h = head(SC, f)
shots.append(('11_lab_brain', f, (d + h) / 2 + Vector((1.25, 0.25, 0.05)), (d + h) / 2 + Vector((0, 0, -0.05)), 30))
shots.append(front(PO, F(15.4), 0.7, 1.5, -0.1, -0.45, 30, '12_police'))
shots.append(front(DE, F(14.2), 1.6, 0.4, -0.3, -0.5, 30, '13_detective'))
t = S['till'].matrix_world.translation
f = F(17.3); mg = S['magnifier'].matrix_world.translation
shots.append(('15_magnifier_close', f, mg + Vector((0.55, 0.75, 0.05)), mg + Vector((-0.1, 0.1, -0.1)), 35))
shots.append(('14_till_bottles', F(2.2), t + Vector((-0.8, 0.45, 0.45)), t + Vector((0, 0.15, 0.12)), 35))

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
