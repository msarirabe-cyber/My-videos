"""Render frames of scene.blend.
usage: blender-python render_frames.py OUTDIR W H SAMPLES FRAMES [--cam CamFlash] [--label]
FRAMES: '1-510' or '1,5,9' or '1-510:3' (step)."""
import sys, os
import bpy

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
a = [x for x in a if not x.endswith('.py')]
out, W, H, S, spec = a[0], int(a[1]), int(a[2]), int(a[3]), a[4]
cam = a[a.index('--cam') + 1] if '--cam' in a else None
blend = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scene.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
frames = []
for part in spec.split(','):
    step = 1
    if ':' in part:
        part, st = part.split(':'); step = int(st)
    if '-' in part:
        x, y = part.split('-'); frames += list(range(int(x), int(y) + 1, step))
    else:
        frames.append(int(part))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.cycles.samples = S
sc.cycles.use_denoising = True
sc.render.use_motion_blur = False
sc.render.use_persistent_data = True          # keep the static city BVH between frames
sc.render.image_settings.file_format = 'PNG'
if cam:
    sc.timeline_markers.clear()
    sc.camera = bpy.data.objects[cam]
os.makedirs(out, exist_ok=True)
for f in frames:
    p = os.path.join(out, f'{f:04d}.png')
    if os.path.exists(p):
        continue
    sc.frame_set(f)
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    print('FRAME', f, flush=True)
