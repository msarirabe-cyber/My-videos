"""Checkpoint 1: stills of the cast and key props."""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import chars, rig, prep, sets, common
from mathutils import Vector

OUT = sys.argv[sys.argv.index('--') + 1]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
NF = 1455
F = sets.build_factory(NF)
O = sets.build_office()
sets.build_world()
for b in sets.BOXES:
    x_close0 = int(((-2.75 - b['x0']) / sets.BELT_V) * 30); x_close1 = x_close0 + 15
    sets.set_flaps(b, x_close0, x_close1)

worker = prep.prep_worker()
ceo_root, objs = chars.load('ceo'); ceo = rig.Char('ceo', ceo_root, next(o for o in objs if o.type == 'ARMATURE'))
engs = [prep.prep_engineer(i) for i in range(3)]
cool = prep.prep_coolman(); mr = prep.prep_mrman(); top = prep.prep_topmodel(); dancer = prep.prep_dancer(); bear = prep.prep_bear()
top.set_action('Standing_02'); dancer.set_action(dancer.dance)


def place(c, loc, yaw):
    c.root.location = Vector(loc) + getattr(c, 'offset', Vector()); c.root.rotation_euler = (0, 0, math.radians(yaw))


FRAME = 100
sets.animate_robots(130, -1)
s.frame_set(FRAME)
# ---------------- worker: arms crossed next to the fan, belt behind him
place(worker, (sets.FAN_X - 0.7, 1.25, 0), 0)
H = worker.head
worker.apply({'hand_L': Vector((-0.07, -0.25, 1.17)), 'hand_R': Vector((0.07, -0.29, 1.21)),
              'hdir_L': Vector((-1, 0.1, 0.05)), 'hdir_R': Vector((1, 0.2, 0.05)),
              'palm_L': Vector((0, 1, -0.2)), 'palm_R': Vector((0, 1, 0.1)),
              'pole_L': (0.5, 0.1, -1), 'pole_R': (-0.5, 0.1, -1),
              'curl_L': (0.4, 0.6, 0.6, 0.6, 0.6), 'curl_R': (0.4, 0.6, 0.6, 0.6, 0.6),
              'head': (0.05, 0.0, 0.12), 'torso': (-0.03, 0, 0.0),
              'foot_L': (0.12, 0.02, worker.ankle_h), 'foot_R': (-0.13, -0.04, worker.ankle_h), 'fyaw_L': 0.15, 'fyaw_R': -0.2})
# ---------------- CEO in his glass office, thumbs up
place(ceo, sets.OFFICE + Vector((0.6, 0.6, 0)), 20)
sh = ceo.head['RightArm']
ceo.apply({'hand_R': sh + Vector((-0.12, -0.36, -0.08)), 'palm_R': Vector((1, 0, 0)), 'hdir_R': Vector((0, -1, 0.15)),
           'curl_R': (0.0, 1.0, 1.0, 1.0, 1.0), 'tspread_R': 0.9, 'pole_R': (-0.5, 0.4, -0.6),
           'hand_L': ceo.rest_hand('L', 0.95), 'curl_L': (0.2, 0.3, 0.3, 0.3, 0.3),
           'head': (-0.05, 0.0, 0.0), 'foot_L': (0.11, 0.05, ceo.ankle_h), 'foot_R': (-0.11, -0.05, ceo.ankle_h)})
for o in ceo.root.children_recursive:
    if o.type == 'MESH' and o.data.shape_keys:
        kb = o.data.shape_keys.key_blocks
        for k, v in (('mouthSmile', 1.0), ('eyeSquintLeft', 0.3), ('eyeSquintRight', 0.3)):
            if k in kb:
                kb[k].value = v
# ---------------- engineers strutting
for i, e in enumerate(engs):
    place(e, (-1.5 + i * 0.9, -3.2 - abs(i - 1) * 0.5, 0), 0)
    ph = 1 if i % 2 else -1
    e.apply({'hand_L': e.rest_hand('L', 0.93) + Vector((0.02, -0.12 * ph, 0.04)),
             'hand_R': e.rest_hand('R', 0.93) + Vector((-0.02, 0.12 * ph, 0.04)),
             'curl_L': (0.4, 0.5, 0.6, 0.6, 0.6), 'curl_R': (0.4, 0.5, 0.6, 0.6, 0.6),
             'foot_L': (0.1, -0.22 * ph, e.ankle_h + 0.0), 'foot_R': (-0.1, 0.22 * ph, e.ankle_h + 0.03), 'fpitch_R': -0.3 * (ph > 0), 'fpitch_L': -0.3 * (ph < 0),
             'hips': (0, 0, -0.03), 'head': (0.08, 0, 0)})
# ---------------- extras (re-dressed)
place(cool, (-9.0, 2.2, 0), -20)
cool.apply({'hand_L': cool.rest_hand('L'), 'hand_R': cool.rest_hand('R')})
place(mr, (-10.2, 2.4, 0), 15)
mr.apply({'hand_L': mr.rest_hand('L'), 'hand_R': mr.rest_hand('R')})
place(top, (-11.4, 2.0, 0), 10)
place(dancer, sets.OFFICE + Vector((-1.8, 3.2, 0)), 15)
place(bear, sets.OFFICE + Vector((2.4, 3.6, 0)), -15)
bear.apply({'hand_L': bear.rest_hand('L'), 'hand_R': bear.rest_hand('R')})
# scale lights on, fan visible
common.render_setup(540, 960, 8)
cam = common.camera(lens=26)


def shot(name, loc, tgt, lens=26):
    cam.data.lens = lens
    common.look_at(cam, loc, tgt)
    s.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('STILL', name)


wl = worker.root.location
shot('01_worker', wl + Vector((0.9, -2.3, 1.45)), wl + Vector((0, 0, 1.15)), 30)
cl = ceo.root.location
shot('02_ceo', cl + Vector((0.2, -2.0, 1.5)), cl + Vector((0, 0, 1.2)), 30)
shot('03_engineers', Vector((-0.6, -7.6, 1.2)), Vector((-0.6, -3.4, 1.1)), 28)
shot('04_factory_line', Vector((-9.5, -2.6, 2.3)), Vector((-5.5, 0, 0.9)), 22)
shot('05_scale_machine', Vector((sets.SCALE_X - 3.2, -3.2, 2.0)), Vector((sets.SCALE_X, 0, 1.5)), 24)
fl = F['fan']['root'].location
shot('06_fan', fl + Vector((0.5, -0.9, 1.35)), fl + Vector((0, 0, 1.08)), 35)
shot('07_extras_factory', Vector((-10.2, -2.6, 1.5)), Vector((-10.2, 2.2, 1.0)), 24)
shot('08_extras_office', sets.OFFICE + Vector((0.2, -1.8, 1.5)), sets.OFFICE + Vector((0.3, 3.4, 1.0)), 20)
shot('09_exterior', Vector((-28, -48, 26)), Vector((0, -4, 6)), 24)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'stills.blend'))
