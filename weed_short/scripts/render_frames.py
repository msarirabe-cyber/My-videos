"""render a frame range of a built .blend:  python render_frames.py -- <blend> <outdir> <first> <last> [w h samples]"""
import sys, os, bpy
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
s = bpy.context.scene
if len(a) > 4:
    s.render.resolution_x, s.render.resolution_y, s.cycles.samples = int(a[4]), int(a[5]), int(a[6])
s.render.use_motion_blur = False
os.makedirs(a[1], exist_ok=True)
for f in range(int(a[2]), int(a[3]) + 1):
    p = os.path.join(a[1], f'{f:04d}.png')
    if os.path.exists(p): continue
    s.frame_set(f); s.render.filepath = p
    bpy.ops.render.render(write_still=True)
