"""scene 5 stills: every hospital character, front / side / back, idle mocap pose, upright, measured heights."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from s5lib import *
OUT, MODE = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
fl = mat('floor', (0.55, 0.56, 0.58), rough=0.8); bpy.ops.mesh.primitive_plane_add(size=30); bpy.context.object.data.materials.append(fl)
roles = ['surgeon', 'or_patient', 'nurse', 'ward_patient', 'doctor']; loaded = []; allm = []
for i, r in enumerate(roles):
    arm, ms, ex = load_role5(r); x = (i - (len(roles) - 1) / 2) * 0.95
    pose_idle(arm, (x, 0.0), 0.0); upright(arm, [20]); bpy.context.scene.frame_set(20)
    lo, hi = eval_bbox(ms); arm.location.z -= lo.z; bpy.context.view_layer.update()
    lo, hi = eval_bbox(ms); print('HEIGHT', r, round(hi.z - lo.z, 3))
    loaded.append((r, arm, ms, ex)); allm += ms + ex
world((0.75, 0.78, 0.82), 0.8); sun((50, 0, 30), 2.5); area((0, -3, 3), (40, 0, 0), 5, 300); area((0, 3, 2.4), (-110, 0, 0), 4, 200, (0.8, 0.85, 1.0))
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
if MODE == 'ps1': ps1.wobble(allm)
for v, hd in (('front', 0), ('side', 90), ('back', 180)):
    for i, (r, arm, ms, ex) in enumerate(loaded):
        x = (i - (len(roles) - 1) / 2) * 0.95
        if hd:
            arm.location.z = 0; pose_idle(arm, (x, 0.0), hd); upright(arm, [20]); sc.frame_set(20)
            lo, hi = eval_bbox(ms); arm.location.z -= lo.z
    sc.frame_set(20); bpy.context.view_layer.update()
    camera((0, -6.6, 1.05), (0, 0, 0.92), 32)
    sc.render.resolution_x, sc.render.resolution_y = (960, 540) if MODE == 'raw' else (480, 270)
    sc.render.filepath = f'{OUT}/cast_{v}_{MODE}.png'; bpy.ops.render.render(write_still=True)
    if MODE == 'ps1': ps1.post(sc.render.filepath, sc.render.filepath, (960, 540))
# face close-ups (surgeon cap/mask, both patients)
sc.frame_set(20)
for i, (r, arm, ms, ex) in enumerate(loaded):
    x = (i - (len(roles) - 1) / 2) * 0.95
    arm.location.z = 0; pose_idle(arm, (x, 0.0), 0); upright(arm, [20]); sc.frame_set(20); lo, hi = eval_bbox(ms); arm.location.z -= lo.z
sc.frame_set(20); bpy.context.view_layer.update()
for i, (r, arm, ms, ex) in enumerate(loaded):
    x = (i - (len(roles) - 1) / 2) * 0.95; lo, hi = eval_bbox(ms)
    camera((x + 0.25, -0.75, hi.z - 0.1), (x, 0, hi.z - 0.13), 50)
    sc.render.resolution_x, sc.render.resolution_y = 480, 540
    sc.render.filepath = f'{OUT}/face_{r}.png'; bpy.ops.render.render(write_still=True)
os._exit(0)
