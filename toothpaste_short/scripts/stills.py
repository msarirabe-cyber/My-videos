"""Checkpoint 1: stills of the cast and key props."""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import chars, rig, prep, sets, common, cast
from mathutils import Vector

OUT = sys.argv[sys.argv.index('--') + 1]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
NF = 1455
F = sets.build_factory(NF)
O = sets.build_office()
BA = sets.build_bathroom()
sets.build_world()
for b in sets.BOXES:
    x_close0 = int(((-2.75 - b['x0']) / sets.BELT_V) * 30); x_close1 = x_close0 + 15
    sets.set_flaps(b, x_close0, x_close1)

worker = cast.worker()
ceo = cast.ceo()
engs = [cast.engineer(i) for i in range(3)]
customer = cast.customer(os.environ['TP_TEX'])
bear = cast.mascot()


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
# ---------------- engineers strutting
for i, e in enumerate(engs):
    place(e, (-1.5 + i * 0.9, -3.2 - abs(i - 1) * 0.5, 0), 0)
    ph = 1 if i % 2 else -1
    e.apply({'hand_L': e.rest_hand('L', 0.93) + Vector((0.02, -0.12 * ph, 0.04)),
             'hand_R': e.rest_hand('R', 0.93) + Vector((-0.02, 0.12 * ph, 0.04)),
             'curl_L': (0.4, 0.5, 0.6, 0.6, 0.6), 'curl_R': (0.4, 0.5, 0.6, 0.6, 0.6),
             'foot_L': (0.1, -0.22 * ph, e.ankle_h + 0.0), 'foot_R': (-0.1, 0.22 * ph, e.ankle_h + 0.03), 'fpitch_R': -0.3 * (ph > 0), 'fpitch_L': -0.3 * (ph < 0),
             'hips': (0, 0, -0.03), 'head': (0.08, 0, 0)})
# ---------------- customer at her bathroom sink, opening a SMILEX box
place(customer, sets.BATH + Vector((0.0, 0.05, 0)), 180)
customer.apply({'hand_L': Vector((0.12, -0.35, 1.02)), 'hand_R': Vector((-0.12, -0.35, 1.02)),
                'palm_L': Vector((-1, 0, 0)), 'palm_R': Vector((1, 0, 0)), 'hdir_L': Vector((0, -1, 0)), 'hdir_R': Vector((0, -1, 0)),
                'curl_L': (0.5, 0.6, 0.6, 0.6, 0.6), 'curl_R': (0.5, 0.6, 0.6, 0.6, 0.6), 'head': (0.35, 0, 0)})
bpy.context.view_layer.update()
cbox = bpy.data.objects.new('cust_box', bpy.data.meshes['box_mesh']); s.collection.objects.link(cbox)
cbox.location = customer.root.matrix_world @ Vector((0, -0.35, 0.95)); cbox.rotation_euler = (0, 0, math.radians(90))
cbox.scale = (0.6, 0.6, 0.6)
# ---------------- mascot in the office
place(bear, sets.OFFICE + Vector((2.4, 3.6, 0)), -15)
bear.pose(armL=1.0, armR=-1.0, elbowR=0.9)  # right arm up waving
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
cul = customer.root.location
shot('07_customer', cul + Vector((1.05, 0.55, 1.5)), cul + Vector((0, 0.2, 1.25)), 24)
shot('08_mascot_office', sets.OFFICE + Vector((1.6, 0.6, 1.4)), bear.root.location + Vector((0, 0, 0.9)), 26)
shot('09_exterior', Vector((-28, -48, 26)), Vector((0, -4, 6)), 24)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'stills.blend'))
