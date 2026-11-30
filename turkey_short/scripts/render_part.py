"""render one slice of turkey_short.

    ~/bpyenv/bin/python turkey_short/scripts/render_part.py A|B F0 F1 [samples]

Builds the scene (scene.build), renders frames F0..F1 at 720x1280 into turkey_short/parts/<part>_<F0>_<F1>/,
then encodes turkey_short/parts/<part>_<F0>_<F1>.mp4 (30 fps, lossless-ish crf 12).
"""
import os, sys, time, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import scene as SC

part, f0, f1 = sys.argv[-4], int(sys.argv[-3]), int(sys.argv[-2])
samples = int(sys.argv[-1])
t0 = time.time()
if part == 'B':          # bake only the fire sims this slice can see (each machine bakes its own, deterministic)
    need = []
    if f1 >= 300 and f0 <= 360:
        need.append('fireball')
    if f1 >= 338:
        need.append('garageB')
    os.environ['FIRE_WHICH'] = ','.join(need) or 'none'
os.environ.setdefault('TURKEY_BAKE', '1')
SC.build(part)
scn = bpy.context.scene
SC.render_settings((720, 1280), samples)
scn.cycles.use_adaptive_sampling = True
scn.cycles.adaptive_threshold = 0.02
scn.cycles.volume_step_rate = 2.0
scn.cycles.max_bounces = 6
scn.render.use_persistent_data = True
out = os.path.join(HERE, '..', 'parts', f'{part}_{f0:04d}_{f1:04d}')
os.makedirs(out, exist_ok=True)
print('build', round(time.time() - t0), 's', flush=True)
for f in range(f0, f1 + 1):
    p = os.path.join(out, f'{f:04d}.png')
    if os.path.exists(p):
        continue
    t1 = time.time()
    scn.frame_set(f)
    scn.render.filepath = p
    bpy.ops.render.render(write_still=True)
    print('frame', f, round(time.time() - t1, 1), 's', flush=True)
mp4 = out + '.mp4'
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-start_number', str(f0), '-i',
                os.path.join(out, '%04d.png'), '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', mp4], check=True)
print('DONE', mp4, round(time.time() - t0), 's', flush=True)
