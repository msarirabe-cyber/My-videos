"""usage: python render.py -- scene.blend outdir W H f0 f1 [step|list:1,5,9]"""
import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(__file__))
import common
a = sys.argv[sys.argv.index('--') + 1:]
blend, out, W, H, f0, f1 = a[0], a[1], int(a[2]), int(a[3]), int(a[4]), int(a[5])
step = a[6] if len(a) > 6 else '1'
bpy.ops.wm.open_mainfile(filepath=blend)
s = common.render_setup(W, H, int(os.environ.get('TP_SAMPLES', '8')))
s.render.use_motion_blur = True
s.render.use_persistent_data = True
s.render.image_settings.file_format = 'PNG'
os.makedirs(out, exist_ok=True)
frames = [int(x) for x in step[5:].split(',')] if step.startswith('list:') else list(range(f0, f1 + 1, int(step)))
t0 = time.time()
for f in frames:
    p = os.path.join(out, f'{f:04d}.png')
    if os.path.exists(p) and os.environ.get('TP_SKIP') == '1':
        continue
    s.frame_set(f)
    s.render.filepath = p
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'FRAME {f} {time.time()-t:.1f}s', flush=True)
print(f'TOTAL {time.time()-t0:.1f}s for {len(frames)} frames')
