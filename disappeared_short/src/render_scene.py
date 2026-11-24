"""render frames of a scene with its shot-list camera.
usage: python render_scene.py <scene> <frames: a-b | list:1,5,9> <outdir> <w> <h> <samples>
output files are named by GLOBAL frame number (scene start time * 30 + local frame)."""
import bpy, sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import motion, shots
WB = sys.argv[-1] == 'wb'
argv = sys.argv[:-1] if WB else sys.argv
name, fr, OUT, W, H, SMP = argv[-6], argv[-5], argv[-4], int(argv[-3]), int(argv[-2]), int(argv[-1])
START = {'club': 4.0, 'road': 24.2, 'bed_phone': 28.5, 'wake': 40.0, 'mirror_cold': 42.5, 'alarm_getup': 64.0, 'leave': 66.0,
         'city': 68.2, 'fence': 73.0, 'bed_night': 81.0, 'mirror_gold': 89.0}
END = {'club': 24.2, 'road': 28.5, 'bed_phone': 40.0, 'wake': 42.5, 'mirror_cold': 61.4, 'alarm_getup': 66.0, 'leave': 68.2,
       'city': 73.0, 'fence': 81.0, 'bed_night': 89.0, 'mirror_gold': 108.0}
FACING = {'club': 0, 'road': 90, 'bed_phone': 0, 'wake': 0, 'mirror_cold': 0, 'alarm_getup': 0, 'leave': 90, 'city': 90,
          'fence': 60, 'bed_night': 90, 'mirror_gold': 0}
os.makedirs(OUT, exist_ok=True)
S = motion.SCENES[name](samples=SMP, res=(W, H))
n = int(round((END[name] - START[name]) * 30)) + 1
arm = S['chars'][0][1]
extra = {}
for k in ('Clock', 'Phone'):
    o = bpy.data.objects.get(k)
    if o and o.parent is None: extra[k.lower()] = o.matrix_world.translation.copy()
cam = S['d']['cam']
shots.key_camera(cam, name, arm, n, FACING[name], extra)
mir = []
if name == 'mirror_gold':   # no golden bounce off the mirror onto his face: face stays in the hood's shadow
    for o in mir: o.visible_diffuse = False; o.visible_glossy = False
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.split('.')[0] in ('Wolf3D_Skin', 'Wolf3D_Eye', 'Wolf3D_Teeth'):
            o.visible_shadow = True
scn = bpy.context.scene; scn.render.image_settings.file_format = 'PNG'
if WB:   # frame-by-frame check: fast solid shading, frame number stamped
    scn.render.engine = 'BLENDER_WORKBENCH'; scn.display.shading.light = 'STUDIO'; scn.display.shading.color_type = 'MATERIAL'
    scn.view_settings.view_transform = 'Standard'
    scn.render.use_stamp = True; scn.render.use_stamp_frame = True; scn.render.stamp_font_size = 16
    for k in ('date', 'time', 'render_time', 'filename', 'camera', 'lens', 'scene', 'memory', 'hostname', 'marker', 'frame_range', 'sequencer_strip', 'note'):
        if hasattr(scn.render, 'use_stamp_' + k): setattr(scn.render, 'use_stamp_' + k, False)
if fr.startswith('list:'): want = sorted(int(x) for x in fr[5:].split(','))
else:
    a, b = fr.split('-'); want = list(range(int(a), min(int(b), n) + 1))
off = int(round(START[name] * 30))
BUDGET = float(os.environ.get('BUDGET', '1e9')); T0 = time.time()
want = [f for f in want if not os.path.exists(f'{OUT}/f_{f + off:05d}.png')]   # resume
print('TODO', len(want), flush=True)
if any(o.name.endswith('Emitter') for o in bpy.data.objects):
    scn.frame_start = -60   # the rain simulation starts 2 s before the scene
    for f in range(-60, 1): scn.frame_set(f)   # simulate the rain pre-roll
for f in range(1, (max(want) if want else 0) + 1):
    scn.frame_set(f)
    if f not in want: continue
    if time.time() - T0 > BUDGET: print('BUDGET STOP', f, flush=True); break
    t = time.time(); render_still(f'{OUT}/f_{f + off:05d}.png'); print('RT', f, round(time.time() - t, 1), flush=True)
