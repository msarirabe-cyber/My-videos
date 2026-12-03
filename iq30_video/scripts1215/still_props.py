"""stills: every built prop of scenes 12-15 on a grey table, real sizes (two sheets), raw + PS1 pass."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from props1215 import *
from build import world, sun, area, camera, make_trash_can, make_toothbrush, make_blob
import ps1
OUT = sys.argv[sys.argv.index('--') + 1]; which = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
fl = mat('floor', (0.45, 0.45, 0.47), rough=0.8); bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(fl)
world((0.7, 0.75, 0.85), 0.8); sun((50, 0, 30), 2.5); area((0, -3, 3), (40, 0, 0), 5, 250)
def place(o, x, y=0, z=0, rz=0): o.location = (x, y, z); o.rotation_euler.z = math.radians(rz); return o
if which == 'small':
    place(make_cone_hat()[0], -0.75, 0.1)
    r = make_remote(bitten=True); place(r, -0.4, 0, 0.011, 30)
    place(make_banana(), -0.22, 0, 0.02, 90)
    place(make_donut(), -0.05, 0, 0.016)
    place(make_magnifier(), 0.12, 0, 0.065); bpy.data.objects['MAGNIFIER'].rotation_euler.x = math.radians(90)
    place(make_bread(), 0.36, 0, 0)
    s, piv = make_switch(); place(s, 0.58, 0, 0.06)
    g = make_glowstick(); g.location = (0.7, 0, 0.006); g.rotation_euler = (0, math.radians(90), 0)
    place(make_candle(), 0.82, 0.05)
    place(make_snack_bag('SNACK1'), 1.0, 0, 0.1); place(make_sandwich(), 1.18, 0)
    lamp, plug, cm = make_lamp(); place(lamp, 1.42, 0.05); plug.location = (1.3, -0.15, 0.011)
    cord('CORD', [(1.42, 0.05, 0.01), (1.38, -0.05, 0.006), (1.32, -0.12, 0.006), (1.3, -0.13, 0.008)], cm)
    tb = make_toothbrush(); tb.location = (1.6, 0, 0.007)
    camera((0.42, -1.9, 0.85), (0.42, 0, 0.1), 32)
else:
    con, btns = make_console(); place(con, -2.6, 0.4)
    place(make_swivel_chair(), -2.6, -0.5, 0, 180)
    place(make_toaster(), -1.25, -0.3)
    rod = make_fishing_rod(); rod.location = (-1.4, 0.2, 0.02); rod.rotation_euler.z = math.radians(80)
    fr_, piv = make_fridge(); place(fr_, -0.4, 0.3); piv.rotation_euler.z = math.radians(-70)
    body, parts, _ = make_trash_can(); place(body, 0.55, 0.3)
    place(make_bench(), 1.9, 0.5)
    place(make_kiosk(), 3.9, 0.6)
    lp, lens, L = make_street_lamp(); place(lp, 5.4, 0.8, 0, 180)
    camera((1.4, -9.5, 2.6), (1.4, 0, 1.1), 30)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.render.resolution_x, sc.render.resolution_y = 960, 540
sc.view_settings.view_transform = 'Standard'; sc.render.filepath = f'{OUT}/props_{which}_raw.png'; bpy.ops.render.render(write_still=True)
sc.render.resolution_x, sc.render.resolution_y = 480, 270
for o in sc.objects:
    if o.type == 'MESH': pass
ps1.textures([o for o in sc.objects if o.type == 'MESH'], 64); ps1.wobble([o for o in sc.objects if o.type == 'MESH'])
sc.render.filepath = f'{OUT}/props_{which}_lo.png'; bpy.ops.render.render(write_still=True)
ps1.post(f'{OUT}/props_{which}_lo.png', f'{OUT}/props_{which}_ps1.png', (960, 540))
os._exit(0)
