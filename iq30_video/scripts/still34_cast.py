"""stills: every scenes 3-4 character, front / side / back, idle mocap pose, upright, measured heights."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from cast34 import *
args = sys.argv[sys.argv.index('--') + 1:]; OUT, GROUP, MODE = args[0], args[1], args[2]
GROUPS = {'a': ['you', 'driver_red', 'driver_blue', 'driver_brown', 'driver_teal'],
          'b': ['walker_yellow', 'walker_green', 'biz_navy', 'biz_grey', 'biz_black'],
          'c': ['car_thief', 'bank_thief', 'attacker', 'medic_1', 'medic_2']}
bpy.ops.wm.read_factory_settings(use_empty=True)
fl = mat('floor', (0.35, 0.33, 0.3), rough=0.8); bpy.ops.mesh.primitive_plane_add(size=30); bpy.context.object.data.materials.append(fl)
roles = GROUPS[GROUP]; loaded = []; allm = []
for i, r in enumerate(roles):
    arm, ms, ex = load_role(r); x = (i - (len(roles) - 1) / 2) * 0.95
    pose_idle(arm, (x, 0.0), 0.0); upright(arm, [20]); bpy.context.scene.frame_set(20)
    lo, hi = eval_bbox(ms); arm.location.z -= lo.z; bpy.context.view_layer.update()
    lo, hi = eval_bbox(ms); print('HEIGHT', r, round(hi.z - lo.z, 3), 'feet', round(lo.z, 3))
    if r.startswith('biz'):
        w, parts, rad = fit_watch(arm, ms, 'Left', r + '_watch'); print('WATCH', r, round(rad, 4)); ex += parts
    loaded.append((r, arm, ms, ex)); allm += ms + ex
bpy.context.scene.frame_set(20)
world((0.6, 0.68, 0.8), 0.7); sun((50, 0, 30), 2.5); area((0, -3, 3), (40, 0, 0), 5, 300)
area((0, 3, 2.4), (-110, 0, 0), 4, 200, (0.8, 0.85, 1.0))
if MODE == 'ps1': ps1.wobble(allm)
for v, hd in (('front', 0), ('side', 90), ('back', 180)):
    for i, (r, arm, ms, ex) in enumerate(loaded):
        x = (i - (len(roles) - 1) / 2) * 0.95
        if hd:
            arm.location.z = 0; pose_idle(arm, (x, 0.0), hd); upright(arm, [20]); bpy.context.scene.frame_set(20)
            lo, hi = eval_bbox(ms); arm.location.z -= lo.z
    bpy.context.scene.frame_set(20); bpy.context.view_layer.update()
    camera((0, -6.6, 1.05), (0, 0, 0.92), 32)
    if MODE == 'raw': render(f'{OUT}/cast_{GROUP}_{v}.png', 960, 540, 16)
    else:
        render(f'{OUT}/cast_{GROUP}_{v}_lo.png', 480, 270, 16); ps1.post(f'{OUT}/cast_{GROUP}_{v}_lo.png', f'{OUT}/cast_{GROUP}_{v}.png', (960, 540))
os._exit(0)
