"""render frames: python render_video.py -- blend outdir w h samples frames(e.g. 1-180 or 5,40,100)"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index('--') + 1:]
blend, out, w, h, smp, fr = a[0], a[1], int(a[2]), int(a[3]), int(a[4]), a[5]
bpy.ops.wm.open_mainfile(filepath=blend)
scn = bpy.context.scene
scn.render.resolution_x, scn.render.resolution_y = w, h
scn.cycles.samples = smp
scn.render.image_settings.file_format = 'PNG'
os.makedirs(out, exist_ok=True)
frames = []
for part in fr.split(','):
    if '-' in part:
        x, y = part.split('-'); frames += list(range(int(x), int(y) + 1))
    else:
        frames.append(int(part))
for f in frames:
    p = f'{out}/{f:04d}.png'
    if os.path.exists(p): continue
    t = time.time(); scn.frame_set(f); scn.render.filepath = p
    bpy.ops.render.render(write_still=True)
    print(f'FRAME {f} {time.time()-t:.1f}s', flush=True)
