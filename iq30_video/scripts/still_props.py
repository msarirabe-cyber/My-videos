import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from build import *
args = sys.argv[sys.argv.index('--') + 1:]; OUT, MODE = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
fl = mat('table', (0.55, 0.5, 0.45), rough=0.6)
bpy.ops.mesh.primitive_plane_add(size=3); bpy.context.object.data.materials.append(fl)
cr, cl = load_prop('alarm_clock_01'); cr.location = (-0.17, 0, 0); cr.rotation_euler.z = math.radians(-20); bpy.context.view_layer.update(); ground(cr, cl)
tb = make_toothbrush(); tb.location = (-0.02, -0.06, 0.006); tb.rotation_euler = (0, 0, math.radians(25))
cup = make_cup('CUP', (0.06, 0.08, 0))
blob = make_blob((0.2, 0.0, 0.0), 1.5)
props = cl + [tb, tb.children[0], cup, blob]
for o in props: print('PROP', o.name, [round(v, 3) for v in o.dimensions])
world((0.7, 0.72, 0.78), 0.6); area((0.2, -0.5, 0.8), (50, 0, 20), 0.6, 30); area((-0.3, 0.4, 0.5), (-60, 0, 180), 0.5, 12)
if MODE == 'ps1': ps1.textures(props, 64)
camera((0.02, -0.62, 0.3), (0.02, 0.0, 0.05), 40)
if MODE == 'raw': render(f'{OUT}/props_raw.png', 960, 540, 16)
else:
    render(f'{OUT}/props_ps1lo.png', 480, 270, 16); ps1.post(f'{OUT}/props_ps1lo.png', f'{OUT}/props_ps1.png', (960, 540))
os._exit(0)
