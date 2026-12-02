import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from build import *
args = sys.argv[sys.argv.index('--') + 1:]; OUT, MODE = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
root, setm = load_set('street')
lo, hi = bbox(setm); print('STREET', lo, hi)
dg = lambda: bpy.context.evaluated_depsgraph_get()
def hit(o, d):
    h = bpy.context.scene.ray_cast(dg(), Vector(o), Vector(d).normalized()); return (h[1], h[4].name if h[0] else None)
for y in (-12, -10, -8, -6, -4): print('FRONT', y, hit((0, y, 30), (0, 0, -1)))
print('FACADE', hit((0, -15, 6), (0, 1, 0)), hit((-5, -15, 9), (0, 1, 0)))
arm, meshes, objs = load_char('roommate')
gz = hit((0, -8.0, 30), (0, 0, -1))[0].z
try:
    res = pose_idle(arm, (0.0, -8.0), 0.0); bpy.context.scene.frame_set(20)
except Exception as e: print('MOCAP_ERR', repr(e)); arm.location = (0, -8, gz)
lo2, hi2 = bbox(meshes); print('ROOMMATE', lo2, hi2, 'height', hi2.z - lo2.z, 'ground', gz)
world((0.62, 0.72, 0.9), 0.9)
sun((48, 0, 160), 3.0, (1.0, 0.93, 0.82))
if MODE == 'ps1': ps1_apply(setm, 128, 0.5)
camera((1.3, -11.2, 0.7), (-0.1, -6.5, 3.6), 16)
if MODE == 'raw': render(f'{OUT}/street_raw.png', 960, 540, 16)
else:
    render(f'{OUT}/street_ps1lo.png', 480, 270, 16); ps1.post(f'{OUT}/street_ps1lo.png', f'{OUT}/street_ps1.png', (960, 540))
os._exit(0)
