import bpy, sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
from sued_common import *
from sued_chars import *
from sued_anim import *
from sued_env import beer_bottle
import sued_hold as HD
OUT = sys.argv[-2]; over = json.loads(sys.argv[-1])
for k, v in over.items(): HD.GRIPS['bottle'].update(v) if k == 'bottle' else None
render_setup((400, 400), 12); world_color((0.5, 0.52, 0.55), 0.6)
area('Key', (-1.5, -3, 3), (0, 0, 1.2), 900, 2.5); area('Fill', (2.5, -2, 2), (0, 0, 1.2), 350, 3)
arm, meshes, P, F = load_robert('flannel'); B = Body(arm, meshes, P)
pose = stand_pose()
# right forearm forward, bottle upright in front of the chest
pose['dirs']['upper_arm.R'] = nz((-0.25, -0.15, -1)); pose['dirs']['forearm.R'] = nz((0.05, -1, 0.35)); pose['dirs']['hand.R'] = nz((0.0, -1, 0.15))
pose['up'] = {'hand.R': (-1, 0, 0)}
HD.grip_fingers('bottle', 'R', pose)
P.apply(pose); bpy.context.view_layer.update()
bt = beer_bottle(); HD.hold(bt, arm, 'R', 'bottle')
mw = HD.hand_matrix(arm, 'R'); c = mw.translation
cam = cam_obj(60)
for i, d in enumerate(((0.0, -0.6, 0.1), (-0.55, -0.2, 0.15), (0.0, 0.0, 0.6), (0.45, -0.3, -0.25))):
    aim(cam, c + Vector(d), c + Vector((0, -0.05, 0))); bpy.context.scene.render.filepath = os.path.join(OUT, f'h{i}.jpg'); bpy.ops.render.render(write_still=True)
aim(cam, Vector((0.3, -2.6, 1.3)), Vector((0, 0, 1.1))); cam.data.lens = 40; bpy.context.scene.render.filepath = os.path.join(OUT, 'wide.jpg'); bpy.ops.render.render(write_still=True)
print('HANDS', HD.hand_matrix(arm,'R').translation, HD.hand_matrix(arm,'L').translation, [o.name for o in bpy.data.objects if 'Bottle' in o.name])
