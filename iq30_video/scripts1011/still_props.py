"""stills: every built prop for scenes 10-11 (real sizes), raw + PS1 pass, close-ups."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
import props1011 as P
from build import world, sun, area, camera, render, ps1, mat
OUT = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
fl = mat('floor', (0.55, 0.53, 0.5), rough=0.8); bpy.ops.mesh.primitive_plane_add(size=30); bpy.context.object.data.materials.append(fl)
world((0.7, 0.74, 0.8), 0.7); sun((50, 0, 30), 1.8); area((0, -2, 2.5), (40, 0, 0), 3, 50)
root, parts, drawer = P.make_checkout('CO', drawer_open=0.28); root.location = (0, 0, 0)
H = 0.905   # belt surface
g, gp = P.make_gum(); g.location = (-0.42, 0.05, 0.88)
b = P.make_bill('BILL_ONE', (0.45, 0.68, 0.42)); b.location = (-0.75, 0.1, H + 0.001)
s, sp = P.make_stack('STACK', 150, (0.45, 0.68, 0.42)); s.location = (-0.95, 0.12, H)
f, fp = P.make_fan(); f.location = (-1.25, 0.05, H + 0.001)
l, lp = P.make_leaves(); l.location = (-1.55, 0.08, H + 0.01)
tr, trp = P.make_toilet_roll(); tr.location = (-1.75, 0.08, H + 0.0575); tr.rotation_euler.x = math.radians(90)
# leaves + a roll stuffed in the open drawer
l2, l2p = P.make_leaves('DRAWER_LEAVES', 22, 9, 0.12); l2.parent = drawer; l2.location = (0, 0, 0.03)
t2, t2p = P.make_toilet_roll('DRAWER_ROLL'); t2.parent = drawer; t2.location = (0.06, 0.02, 0.066); t2.rotation_euler.y = math.radians(90)
# cafe set
t, tp = P.make_cafe_table(); t.location = (1.6, 0.6, 0)
st, stp = P.make_stool(); st.location = (2.15, 0.2, 0)
c, cp = P.make_cup(); c.location = (1.5, 0.6, 1.05)
ph, php = P.make_phone(); ph.location = (1.68, 0.47, 1.05); ph.rotation_euler.z = 1.2
cap, capp = P.make_cap(); cap.location = (1.42, 0.42, 1.05)
tray = P.make_tray(); tray.location = (1.74, 0.78, 1.05)
allm = [o for o in bpy.data.objects if o.type == 'MESH' and o.name != 'Plane']
views = {'wide': ((0.3, -3.2, 1.9), (0.2, 0.3, 0.75), 28), 'counter': ((-1.1, -0.85, 1.35), (-1.15, 0.08, 0.9), 35),
         'register': ((0.25, -1.15, 1.45), (-0.2, -0.3, 0.95), 35), 'cafe': ((1.9, -1.0, 1.55), (1.7, 0.6, 1.0), 35)}
for k, (loc, tgt, lens) in views.items():
    camera(loc, tgt, lens); render(f'{OUT}/props_{k}_raw.png', 960, 540, 16)
ps1.textures(allm, 128); ps1.wobble(allm)
for k, (loc, tgt, lens) in views.items():
    camera(loc, tgt, lens); render(f'{OUT}/_lo.png', 480, 270, 16); ps1.post(f'{OUT}/_lo.png', f'{OUT}/props_{k}_ps1.png', (960, 540))
os.remove(f'{OUT}/_lo.png'); os._exit(0)
