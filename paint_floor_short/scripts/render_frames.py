"""render chosen frames of the built scene: python render_frames.py -- in.blend outdir WxH samples f1 f2 ..."""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); out = a[1]; os.makedirs(out, exist_ok=True)
w, h = map(int, a[2].split('x')); sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = w, h; sc.cycles.samples = int(a[3])
for f in map(int, a[4:]):
    sc.frame_set(f); sc.render.filepath = f'{out}/f_{f:04d}.png'; bpy.ops.render.render(write_still=True)
