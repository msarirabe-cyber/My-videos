"""usage: python run.py sheet [step]  |  python run.py render <first> <last> <w> <h> <samples> <outdir>
(build.py is imported as a module on purpose: running it directly as __main__ crashed Blender at render time)"""
import sys, os, json; sys.path.insert(0, '.')
import build as B
from lib import *
mode = sys.argv[1]; S = B.build()
if mode == 'sheet':
    step = int(sys.argv[2]) if len(sys.argv) > 2 else 6; setup_render(270, 480, 10); os.makedirs(WORK + '/sheet', exist_ok=True)
    for f in range(1, S.frame_end + 1, step):
        S.frame_set(f); render(f'{WORK}/sheet/f{f:04d}.png')
elif mode == 'frames':   # python run.py frames <outdir> f1 f2 ...  (quick 270x480 test frames)
    setup_render(270, 480, 10); os.makedirs(sys.argv[2], exist_ok=True)
    for f in map(int, sys.argv[3:]):
        S.frame_set(f); render(f'{sys.argv[2]}/f{f:04d}.png')
else:
    a, b, w, h, sm, out = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), sys.argv[7]
    setup_render(w, h, sm); os.makedirs(out, exist_ok=True); hs = {}
    for f in range(a, b + 1):
        S.frame_set(f); hs[f] = B.head_screen(S, f); json.dump(hs, open(f'{out}/head_{a}_{b}.json', 'w'))
        if not os.path.exists(f'{out}/f{f:04d}.png'): render(f'{out}/f{f:04d}.png')
