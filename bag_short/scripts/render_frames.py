"""render selected frames: python render_frames.py OUTDIR W H f1,f2,...  (or a-b ranges)"""
import bpy, sys, os, time
out, W, H, spec = sys.argv[-4], int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath='/root/bag_scene.blend')
s = bpy.context.scene
s.render.resolution_x, s.render.resolution_y = W, H
os.makedirs(out, exist_ok=True)
frames = []
for part in spec.split(','):
    if '-' in part:
        a, b = part.split('-'); frames += list(range(int(a), int(b) + 1))
    else:
        frames.append(int(part))
for f in frames:
    p = os.path.join(out, f'{f:04d}.png')
    if os.path.exists(p):
        continue
    t0 = time.time()
    s.frame_set(f); s.render.filepath = p
    bpy.ops.render.render(write_still=True)
    print('FRAME', f, round(time.time() - t0, 1), flush=True)
