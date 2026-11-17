"""Render frames of one shot of a short.
usage: python render.py SHORT SHOT [--frames all|a-b|a,b,c] [--res W H] [--samples N] [--out DIR] [--step K]
                        [--skip-existing] [--blend PATH]
SHORT is 'bullet' or 'plane' (module <short>_short/<short>_shots.py with build(shot) and SHOTS)."""
import sys, os, time, argparse, importlib
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument('short'); ap.add_argument('shot'); ap.add_argument('--frames', default='all')
ap.add_argument('--res', nargs=2, type=int, default=[720, 1280]); ap.add_argument('--samples', type=int, default=8)
ap.add_argument('--out', default=None); ap.add_argument('--step', type=int, default=1)
ap.add_argument('--blend', default=None); ap.add_argument('--skip-existing', action='store_true')
a = ap.parse_args(argv)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, f'{a.short}_short'))
import bpy
shots = importlib.import_module(f'{a.short}_shots')
f0, f1 = shots.SHOTS[a.shot]
if a.frames == 'all': frames = list(range(f0, f1 + 1, a.step))
elif '-' in a.frames: x, y = map(int, a.frames.split('-')); frames = list(range(x, y + 1, a.step))
else: frames = [int(x) for x in a.frames.split(',')]
out = a.out or os.path.join(REPO, 'build', a.short, 'frames')
if a.skip_existing:
    frames = [f for f in frames if not os.path.exists(os.path.join(out, f'{f:04d}.png'))]
    print(f'TODO {len(frames)} frames', flush=True)
    if not frames: raise SystemExit(0)
t0 = time.time()
s = shots.build(a.shot)
print(f'BUILD {a.shot} {time.time() - t0:.1f}s', flush=True)
if a.blend: bpy.ops.wm.save_as_mainfile(filepath=a.blend)
s.render.resolution_x, s.render.resolution_y = a.res
s.render.resolution_percentage = 100
s.cycles.samples = a.samples
if os.environ.get('FAST_CHECK'):      # frame-check pass: no motion blur, coarse volumes, fewer bounces
    s.render.use_motion_blur = False
    s.cycles.volume_step_rate = 4.0; s.cycles.volume_max_steps = 64
    s.cycles.max_bounces = 3; s.cycles.use_adaptive_sampling = True
s.render.image_settings.file_format = 'PNG'
s.render.image_settings.color_mode = 'RGB'
os.makedirs(out, exist_ok=True)
nb = getattr(shots, 'NO_BLUR', {}).get(a.shot)          # frame windows rendered without motion blur (slow motion)
mb0 = s.render.use_motion_blur
for f in frames:
    t = time.time()
    s.frame_set(f)
    if nb: s.render.use_motion_blur = mb0 and not (nb[0] <= f <= nb[1])
    s.render.filepath = os.path.join(out, f'{f:04d}.png')
    bpy.ops.render.render(write_still=True)
    print(f'FRAME {f} {time.time() - t:.1f}s', flush=True)
print(f'TOTAL {a.shot} {time.time() - t0:.1f}s', flush=True)
