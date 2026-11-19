"""Render a shot's frames.  python render.py SHOT OUTDIR --frames a-b --res W H --spp N [--step K]
VERSION env selects 'people' (default) or 'noppl'. FAST_CHECK=1 disables motion blur for the frame check."""
import sys, os, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('shot'); ap.add_argument('out'); ap.add_argument('--frames', default=None)
ap.add_argument('--res', nargs=2, type=int, default=[720, 1280]); ap.add_argument('--spp', type=int, default=12)
ap.add_argument('--step', type=int, default=1)
a = ap.parse_args()
import bpy, shots
f0, f1 = shots.SHOTS[a.shot]
if a.frames:
    x, y = map(int, a.frames.split('-')); f0, f1 = max(f0, x), min(f1, y)
frames = [f for f in range(f0, f1 + 1, a.step) if not os.path.exists(os.path.join(a.out, f'{f:04d}.png'))]
if not frames: print('NOTHING', a.shot); raise SystemExit
t0 = time.time()
S = shots.build_version(a.shot); s = S['scene']
print('BUILD', a.shot, round(time.time() - t0, 1), flush=True)
W, H = a.res
if a.shot in ('D1', 'D2'): H = H // 2
s.render.resolution_x, s.render.resolution_y = W, H
s.render.resolution_percentage = 100
s.cycles.samples = a.spp
if os.environ.get('FAST_CHECK'):
    s.render.use_motion_blur = False; s.cycles.max_bounces = 3
s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGB'
os.makedirs(a.out, exist_ok=True)
import json
from bpy_extras.object_utils import world_to_camera_view
track = {}
tp = os.path.join(a.out, f'track_{a.shot}.json')
if os.path.exists(tp): track = json.load(open(tp))
for f in frames:
    t = time.time(); s.frame_set(f)
    for key in ('tiny', 'apple'):
        o = S.get(key)
        if o is not None:
            c = o.matrix_world.translation + o.matrix_world.to_3x3() @ __import__('mathutils').Vector((0, 0, 0.5))
            v = world_to_camera_view(s, s.camera, c)
            track.setdefault(key, {})[str(f)] = [v.x, 1 - v.y, v.z]
    json.dump(track, open(tp, 'w'))
    s.render.filepath = os.path.join(a.out, f'{f:04d}.png')
    bpy.ops.render.render(write_still=True)
    print('FRAME', a.shot, f, round(time.time() - t, 1), flush=True)
print('TOTAL', a.shot, round(time.time() - t0, 1), flush=True)
