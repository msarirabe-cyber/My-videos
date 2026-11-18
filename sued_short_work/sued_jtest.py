import bpy, sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
from sued_common import *
from sued_chars import *
from sued_anim import *
from sued_env import gavel, box
OUT = sys.argv[-1]
render_setup((300, 300), 10); world_color((0.5, 0.52, 0.55), 0.6)
area('Key', (-1.5, -3, 3), (0, 0, 1.2), 900, 2.5); area('Fill', (2.5, -2, 2), (0, 0, 1.2), 350, 3)
arm, meshes, P = load_judge(); B = Body(arm, meshes, P, mp=JUDGE_MAP); N = B.N
pose = remap(stand_pose(), JUDGE_MAP)
reach(P, pose, 'R', Vector((-0.3, -0.35, 1.35)), Vector((-0.6, 0.3, -0.8)), nz((0.15, -0.7, 0.55)), names=(N('upper_arm.R'), N('forearm.R'), N('hand.R')))
pose['local'].update({N(k): v for k, v in finger_curl('R', 1.3, 0.9).items()})
P.apply(pose); bpy.context.view_layer.update()
hm = arm.matrix_world @ arm.pose.bones['RightHand'].matrix
print('HANDAX', [tuple(round(x, 2) for x in hm.col[i][:3]) for i in range(3)])
gv = gavel(); gv.rotation_mode = 'QUATERNION'
cam = cam_obj(70); c = hm.translation
import sued_hold as HD
for i, (tw, rl) in enumerate((('index', 0.0), ('pinky', 0.0), ('index', 0.4), ('index', -0.4))):
    HD.hold_in_fist(gv, arm, 'R', Vector((0, 1, 0)), Vector((0, -0.21, 0)), N=N, roll=rl, toward=tw)
    aim(cam, c + Vector((-0.1, -0.7, 0.15)), c + Vector((0, 0, 0.05)))
    bpy.context.scene.render.filepath = os.path.join(OUT, f'g{i}.jpg'); bpy.ops.render.render(write_still=True)
