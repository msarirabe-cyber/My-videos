"""render a frame range from the built scene: python render_part.py -- in.blend first last outdir WxH samples"""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); f0, f1, out = int(a[1]), int(a[2]), a[3]
w, h = map(int, a[4].split('x')); os.makedirs(out, exist_ok=True)
sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.cycles.samples = int(a[5])
sc.render.image_settings.file_format = 'PNG'
for f in range(f0, f1 + 1):
    p = f'{out}/f_{f:04d}.png'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    print('DONE', f, flush=True)
