import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
from sued_common import *
from sued_chars import *
from sued_anim import *
OUT = sys.argv[-1]
render_setup((300, 300), 8); world_color((0.5, 0.52, 0.55), 0.6)
area('Key', (-1.5, -3, 3), (0, 0, 1.2), 900, 2.5)
arm, meshes, P = load_judge(); N = lambda n: JUDGE_MAP.get(n, n)
pose = remap(stand_pose(), JUDGE_MAP)
reach(P, pose, 'R', Vector((-0.3, -0.35, 1.35)), Vector((-0.6, 0.3, -0.8)), nz((0.15, -0.7, 0.55)), names=(N('upper_arm.R'), N('forearm.R'), N('hand.R')))
cam = cam_obj(70)
for i, ax in enumerate(((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1))):
    loc = {}
    for f in ('Index', 'Middle', 'Ring', 'Pinky'):
        for j in (1, 2, 3): loc[f'RightHand{f}{j}'] = tuple(1.2 * a for a in ax)
    pose['local'] = loc; P.apply(pose); bpy.context.view_layer.update()
    c = arm.matrix_world @ arm.pose.bones['RightHand'].head
    aim(cam, c + Vector((-0.1, -0.6, 0.1)), c); bpy.context.scene.render.filepath = os.path.join(OUT, f'a{i}.jpg'); bpy.ops.render.render(write_still=True)
