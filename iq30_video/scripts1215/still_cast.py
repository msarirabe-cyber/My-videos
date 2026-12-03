"""stills: scenes 12-15 characters front / side / back, idle pose, upright, measured heights. PS1 pass."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from cast1215 import *
from build import pose_idle, upright, world, sun, area, camera, render, mat, load_char
import ps1, faces
args = sys.argv[sys.argv.index('--') + 1:]; OUT, GROUP = args[0], args[1]
GROUPS = {'a': ['you', 'cone_man', 'operator', 'water_worker', 'controller', 'dog_owner'],
          'b': ['shopkeeper', 'switch_1', 'switch_2', 'switch_3', 'waker', 'starer']}
bpy.ops.wm.read_factory_settings(use_empty=True)
fl = mat('floor', (0.35, 0.33, 0.3), rough=0.8); bpy.ops.mesh.primitive_plane_add(size=30); bpy.context.object.data.materials.append(fl)
roles = GROUPS[GROUP]; loaded = []; allm = []
for i, r in enumerate(roles):
    arm, ms, ex = load_role(r); x = (i - (len(roles) - 1) / 2) * 0.9
    pose_idle(arm, (x, 0.0), 0.0); upright(arm, [20]); bpy.context.scene.frame_set(20)
    lo, hi = eval_bbox(ms); arm.location.z -= lo.z; bpy.context.view_layer.update()
    lo, hi = eval_bbox(ms); print('HEIGHT', r, round(hi.z - lo.z, 3))
    if r == 'cone_man':
        root, parts = put_cone_hat(arm, ms, 20); ex = ex + parts
    loaded.append((r, arm, ms, ex)); allm += ms + [p for p in ex if p.type == 'MESH']
world((0.6, 0.68, 0.8), 0.7); sun((50, 0, 30), 2.5); area((0, -3, 3), (40, 0, 0), 5, 300)
area((0, 3, 2.4), (-110, 0, 0), 4, 200, (0.8, 0.85, 1.0))
ps1.wobble(allm)
for v, hd in (('front', 0), ('side', 90), ('back', 180)):
    for i, (r, arm, ms, ex) in enumerate(loaded):
        x = (i - (len(roles) - 1) / 2) * 0.9
        if hd:
            arm.location.z = 0; pose_idle(arm, (x, 0.0), hd); upright(arm, [20]); bpy.context.scene.frame_set(20)
            lo, hi = eval_bbox(ms); arm.location.z -= lo.z
    bpy.context.scene.frame_set(20); bpy.context.view_layer.update()
    camera((0, -7.6, 1.15), (0, 0, 0.98), 32)
    render(f'{OUT}/cast_{GROUP}_{v}_lo.png', 480, 270, 16); ps1.post(f'{OUT}/cast_{GROUP}_{v}_lo.png', f'{OUT}/cast_{GROUP}_{v}.png', (960, 540))
os._exit(0)
