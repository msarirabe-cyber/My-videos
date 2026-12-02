"""stills: scene 10 store and scene 11 street + cafe, raw vs PS1 pass (same pass as earlier scenes: ps1.py).
usage: still_sets.py -- OUT SET VIEW      SET store|street ; VIEW a|b"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from sets1011 import *
from build import world, sun, area, camera, render, ps1
import props1011 as Pp
args = sys.argv[sys.argv.index('--') + 1:]; OUT, SET, VIEW = args[0], args[1], args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
if SET == 'store':
    objs, lanes = build_store(); setm = objs + [p for l in lanes.values() for p in l[1]]
    world((0.9, 0.92, 0.95), 0.45)
    for x in (-3, 1, 5):
        area((x, 0, 3.6), (0, 0, 0), 3.0, 110, (1.0, 0.97, 0.92))
    # props on the counters for the still: gum, a bill, a stack, toilet roll in the open drawer B
    lanes['B'][2].location.y -= 0.3
    g, gp = Pp.make_gum(); g.location = (LANE_A[0] - 0.5, LANE_A[1] + 0.05, 0.885)
    if VIEW == 'a': cam = camera((-1.0, -3.9, 1.65), (-1.0, 1.0, 1.1), 16)
    else: cam = camera((3.0, -0.6, 1.75), (5.2, -3.3, 0.9), 18)
else:
    objs, bld = build_street11(); tables, cafe = build_cafe(); setm = objs + bld + cafe
    world((0.62, 0.72, 0.9), 0.9); sun((48, 0, 140), 3.2, (1.0, 0.94, 0.84))
    if VIEW == 'a': cam = camera((-1.0, -12.0, 1.9), (CAFE_X - 0.5, 2.0, 1.2), 22)
    else: cam = camera((CAFE_X - 3.2, -6.5, 1.6), (CAFE_X, 0.0, 1.0), 26)
render(f'{OUT}/set_{SET}_{VIEW}_raw.png', 960, 540, 16)
ps1.textures(setm, 256); ps1.decimate([o for o in setm if o.type == 'MESH' and not o.name.startswith('STORE')], 0.5); ps1.wobble([o for o in setm if o.type == 'MESH'])
render(f'{OUT}/_lo.png', 480, 270, 16); ps1.post(f'{OUT}/_lo.png', f'{OUT}/set_{SET}_{VIEW}_ps1.png', (960, 540)); os.remove(f'{OUT}/_lo.png')
os._exit(0)
