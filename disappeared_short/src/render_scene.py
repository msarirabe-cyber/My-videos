"""render frames of a scene with its shot-list camera.
usage: python render_scene.py <scene> <first> <last> <outdir> <w> <h> <samples> <global_offset>"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import motion, shots
name, a, b, OUT, W, H, SMP, OFF = sys.argv[-8], int(sys.argv[-7]), int(sys.argv[-6]), sys.argv[-5], int(sys.argv[-4]), int(sys.argv[-3]), int(sys.argv[-2]), int(sys.argv[-1])
os.makedirs(OUT, exist_ok=True)
S = motion.SCENES[name](samples=SMP, res=(W, H))
cam = S['d']['cam']
shots.key_camera(cam, getattr(shots, name.upper()), 1, S['frames'][1])
scn = bpy.context.scene
scn.render.image_settings.file_format = 'PNG'
import time
for f in range(1, b + 1):
    scn.frame_set(f)
    if f < a: continue
    t = time.time(); render_still(f'{OUT}/f_{f + OFF:05d}.png'); print('RT', f, round(time.time() - t, 1), flush=True)
