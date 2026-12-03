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
    objs, lanes = build_store(); setm = objs
    world((0.9, 0.92, 0.95), 0.45)
    for x in (-3, 1, 5):
        area((x, 0, 3.6), (0, 0, 0), 3.0, 110, (1.0, 0.97, 0.92))
    # props on the counters for the still: gum, a bill, a stack, toilet roll in the open drawer B
    dr = lanes['B'][2]; dr.location.x += 0.26          # drawer B slid out toward cashier B, stuffed with leaves + a roll
    l2, l2p = Pp.make_leaves('DRAWER_LEAVES', 30, 9, 0.16); l2.location = (REG_B[0] + 0.26, REG_B[1] - 0.14, COUNTER_Z + 0.012)
    t2, t2p = Pp.make_toilet_roll('DRAWER_ROLL'); t2.location = (REG_B[0] + 0.26, REG_B[1] + 0.13, COUNTER_Z + 0.072); t2.rotation_euler.y = math.radians(90)
    # check: no leaf touches the roll
    bpy.context.view_layer.update()
    import numpy as np
    rc = t2.matrix_world.translation; near = 0
    for lf in l2p[1:]:
        for v in lf.data.vertices:
            w = lf.matrix_world @ v.co
            if abs(w.x - rc.x) < 0.065 and ((w.y - rc.y) ** 2 + (w.z - rc.z) ** 2) ** 0.5 < 0.065: near += 1
    print('LEAF_ROLL_OVERLAP', near)
    g, gp = Pp.make_gum(); g.location = (4.85, -0.3, COUNTER_Z)
    b = Pp.make_bill('BILL_ONE', (0.45, 0.68, 0.42)); b.location = (4.85, -0.05, COUNTER_Z + 0.001)
    if VIEW == 'a': cam = camera((-1.0, -3.9, 1.65), (-1.0, 1.0, 1.1), 16)
    elif VIEW == 'b': cam = camera((0.8, -2.6, 2.0), (4.3, 0.6, 0.9), 18)
    else: cam = camera((REG_B[0] + 1.25, REG_B[1] - 0.55, 1.55), (REG_B[0] + 0.2, REG_B[1], 0.92), 30)
else:
    objs, bld = build_street11(); tables, cafe = build_cafe(); setm = objs + bld + cafe
    world((0.62, 0.72, 0.9), 0.9); sun((48, 0, 140), 3.2, (1.0, 0.94, 0.84))
    if VIEW == 'a': cam = camera((-1.0, -12.0, 1.9), (CAFE_X - 0.5, 2.0, 1.2), 22)
    else: cam = camera((CAFE_X - 3.2, -6.5, 1.6), (CAFE_X, 0.0, 1.0), 26)
render(f'{OUT}/set_{SET}_{VIEW}_raw.png', 960, 540, 16)
ps1.textures(setm, 256); ps1.decimate([o for o in setm if o.type == 'MESH' and not o.name.startswith('STORE')], 0.5); ps1.wobble([o for o in setm if o.type == 'MESH'])
render(f'{OUT}/_lo.png', 480, 270, 16); ps1.post(f'{OUT}/_lo.png', f'{OUT}/set_{SET}_{VIEW}_ps1.png', (960, 540)); os.remove(f'{OUT}/_lo.png')
os._exit(0)
