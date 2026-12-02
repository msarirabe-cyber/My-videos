import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from build import *
args = sys.argv[sys.argv.index('--') + 1:]; OUT, MODE = args[0], args[1]   # MODE raw|ps1
VIEW = args[2] if len(args) > 2 else 'wide'
bpy.ops.wm.read_factory_settings(use_empty=True)
root, setm = load_set('bath')
dg = lambda: bpy.context.evaluated_depsgraph_get()
def down(x, y, z=1.5):
    h = bpy.context.scene.ray_cast(dg(), Vector((x, y, z)), Vector((0, 0, -1))); return h[1].z, (h[4].name if h[0] else None)
# open the toilet lid: hinge at the back edge (x=2.715, z=0.58), front lifts up
lid = bpy.data.objects['Material2.572']
piv = Vector((2.722, 3.53, 0.579))
lid.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-100), 4, 'Y') @ Matrix.Translation(-piv) @ lid.matrix_world
bpy.context.view_layer.update()
lo, hi = bbox([lid]); print('LID', lo, hi)
# bowl interior: find the bottom of the bowl
bz, bn = down(2.93, 3.53, 0.9); print('BOWL_BOTTOM', bz, bn)
# water surface disc inside the bowl (PS1-simple, slightly transparent blue)
wm = mat('toilet_water', (0.42, 0.58, 0.66), rough=0.05, spec=0.8)
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=16, radius=0.1)
WZ = 0.40
water = obj_from_bm(bm, 'WATER', wm); water.location = (2.95, 3.53, WZ); water.scale = (1.2, 0.95, 1)
blob = make_blob((2.95, 3.53, WZ - 0.025), 1.5)
# counter props: toothbrush cup with the toothbrush, and the EMPTY toothpaste spot (small empty tray)
cz, cn = down(3.08, 2.42); print('COUNTER', cz, cn)
cup = make_cup('CUP', (3.0, 2.42, cz))
tb = make_toothbrush(); tb.location = (3.0, 2.42, cz + 0.012); tb.rotation_euler = (0, math.radians(-75), math.radians(20))
tm = mat('tray', (0.8, 0.82, 0.85), rough=0.3, spec=0.5)
bm = bmesh.new()
prof = [(0, 0), (0.07, 0), (0.075, 0.012), (0.07, 0.012), (0.066, 0.004), (0, 0.004)]
vs = [bm.verts.new((r, 0, z)) for r, z in prof]
for a, b in zip(vs, vs[1:]): bm.edges.new((a, b))
bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], angle=2 * math.pi, steps=20, axis=(0, 0, 1), cent=(0, 0, 0))
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
tray = obj_from_bm(bm, 'EMPTY_TRAY', tm); tray.location = (3.14, 2.42, cz); tray.scale = (1, 0.45, 1)
world((0.8, 0.8, 0.8), 0.12)
area((3.7, 3.7, 2.6), (0, 0, 0), 1.6, 90, (1.0, 0.93, 0.85))
area((3.6, 2.9, 1.9), (-40, 0, 0), 0.8, 20, (1.0, 0.96, 0.9))
props = [blob, water, cup, tb, tray]
if MODE == 'ps1':
    ps1_apply(setm, 128, 0.5); ps1.textures(props, 32)
CAMS = {'wide': ((4.45, 4.05, 1.65), (3.0, 2.95, 0.7), 16),
        'bowl': ((3.1, 3.53, 1.05), (2.9, 3.53, 0.3), 30),
        'counter': ((3.3, 2.95, 1.2), (3.07, 2.42, 0.99), 32)}
loc, look, lens = CAMS[VIEW]; camera(loc, look, lens)
if MODE == 'raw': render(f'{OUT}/bath_{VIEW}_raw.png', 960, 540, 16)
else:
    render(f'{OUT}/bath_{VIEW}_ps1lo.png', 480, 270, 16); ps1.post(f'{OUT}/bath_{VIEW}_ps1lo.png', f'{OUT}/bath_{VIEW}_ps1.png', (960, 540))
os._exit(0)
