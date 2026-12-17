"""usage: python run.py <scene> sheet [step]            (270x480 test frames of the whole scene -> work/sheet_<scene>)
       python run.py <scene> frames <outdir> f1 f2 ...  (270x480 test frames)
       python run.py <scene> render <first> <last> <w> <h> <samples> <outdir>   (skips frames that already exist)
<scene> = sky | truck | yard | high | dusk  -> module scene_<scene>.py with build() -> Scene and FRAMES = (first, last), absolute video frames (30 fps).
(scene modules are imported, never run as __main__: that crashed Blender at render time. A segfault at interpreter exit is harmless.)"""
import sys, os, json, importlib; sys.path.insert(0, '.')
B = importlib.import_module('scene_' + sys.argv[1]); from lib import *
mode = sys.argv[2]; S = B.build(); S.frame_start, S.frame_end = B.FRAMES; S.render.fps = 30
import bpy
_K = float(os.environ.get('WIDE_K', '0'))
if _K:
    for c in bpy.data.cameras: c.sensor_fit = 'VERTICAL'; c.sensor_height = 36 * _K

if mode == 'sheet':
    step = int(sys.argv[3]) if len(sys.argv) > 3 else 6; out = f'{WORK}/sheet_{sys.argv[1]}'; setup_render(270, 480, 10); os.makedirs(out, exist_ok=True)
    for f in range(B.FRAMES[0], B.FRAMES[1] + 1, step):
        S.frame_set(f); render(f'{out}/f{f:04d}.png')
elif mode == 'frames':
    setup_render(*[int(v) for v in os.environ.get('FRAMES_RES', '270,480,10').split(',')]); os.makedirs(sys.argv[3], exist_ok=True)
    for f in map(int, sys.argv[4:]):
        S.frame_set(f); render(f'{sys.argv[3]}/f{f:04d}.png')
else:
    a, b, w, h, sm, out = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7]), sys.argv[8]
    setup_render(w, h, sm); os.makedirs(out, exist_ok=True); hs = {}
    for f in range(a, b + 1):
        S.frame_set(f)
        if hasattr(B, 'head_screen'): hs[f] = B.head_screen(S, f); json.dump(hs, open(f'{out}/head_{a}_{b}.json', 'w'))
        if not os.path.exists(f'{out}/f{f:04d}.png'): render(f'{out}/f{f:04d}.png')
