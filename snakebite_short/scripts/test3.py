import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb
from sb import *
OUT = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS
S = setup_set(0.42); fz = S['floor_z']
make_water(); lights()
arm, meshes, objs = load_man()
sb._rest(arm); bare_legs(arm, meshes); hem = make_hem(arm, meshes, 'sweater'); pants = make_pants_down(arm, meshes)
def seq():
    q = mocap.Sequence(fps=FPS); q.add('get_up_from_chair', start=0.3, end=2.4, hold=1.0); return q
res = B.apply_facing(arm, seq, 1, (2.67, 3.53), (1, 0, 0), fz)
def dev():
    q = mocap.Sequence(fps=FPS); q.add('look_at_device', start=2.0, end=6.0); return q
fr_ = list(range(1, 60))
layer_clip(arm, dev, ARM_BONES['L'] + ARM_BONES['R'], fr_, lambda f: 1.0)
ph = make_phone()
fing = ['Lower_Fingers_R', 'Upper_Fingers_R']
sc.frame_set(30)
ph.matrix_world = B.hand_hold_matrix(arm, 'Wrist_R', fing, 0.02)
faces.key(meshes, 1, 'neutral')
hd = wpos(arm, 'Head'); print('HEAD', hd, 'WRIST', wpos(arm, 'RightHand'), 'PHONE', ph.matrix_world.translation)
camera((3.75, 3.25, 0.12), (2.95, 3.53, 0.2), 22); render(f'{OUT}/s1_feet.png', 360, 640, 16)
camera(hd + Vector((0.75, -0.12, -0.12)), hd + Vector((0, 0, -0.18)), 40); render(f'{OUT}/s1b_face.png', 360, 640, 16)
camera(hd + Vector((0.9, -0.9, 0.0)), hd + Vector((0, 0, -0.5)), 30); render(f'{OUT}/s1_side.png', 360, 640, 16)
os._exit(0)
