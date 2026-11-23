"""render a frame range of a built .blend:  python render_frames.py -- <blend> <outdir> <first> <last> [w h samples]"""
import sys, os, time, bpy
T_START = time.time(); LIMIT = float(os.environ.get('TIME_LIMIT', '1e9'))   # seconds; stop cleanly before a tool timeout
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
    if time.time() - T_START > LIMIT: print('time limit reached at frame', f); break
    s.frame_set(f); s.render.filepath = p
    bpy.ops.render.render(write_still=True)
