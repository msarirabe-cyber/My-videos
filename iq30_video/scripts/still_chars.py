import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from build import *
args = sys.argv[sys.argv.index('--') + 1:]; OUT, MODE = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
fl = mat('floor', (0.35, 0.33, 0.3), rough=0.8)
bpy.ops.mesh.primitive_plane_add(size=20); bpy.context.object.data.materials.append(fl)
you, ym, _ = load_char('you'); rm, rmm, _ = load_char('roommate')
pose_idle(you, (-0.45, 0.0), 0.0); pose_idle(rm, (0.45, 0.0), 0.0); upright(you, [20]); upright(rm, [20]); bpy.context.scene.frame_set(20)
for o in ym: o['face'] = faces.FACES.index('neutral')
for a_, m_ in ((you, ym), (rm, rmm)):
    lo_, hi_ = bbox(m_); a_.location.z -= lo_.z; bpy.context.view_layer.update()
for n, m in (('you', ym), ('roommate', rmm)):
    lo, hi = bbox(m); print('HEIGHT', n, round(hi.z - lo.z, 3), 'feet', round(lo.z, 3))
world((0.6, 0.68, 0.8), 0.7); sun((50, 0, 30), 2.5); area((0, -2, 3), (40, 0, 0), 3, 200)
area((0, 2.5, 2.2), (-110, 0, 0), 2, 150, (0.8, 0.85, 1.0))   # rim light from behind
if MODE == 'ps1': ps1.wobble(ym + rmm)
camera((0.0, -4.2, 1.15), (0.0, 0.0, 0.95), 35)
if MODE == 'raw': render(f'{OUT}/chars_raw.png', 960, 540, 16)
else:
    render(f'{OUT}/chars_ps1lo.png', 480, 270, 16); ps1.post(f'{OUT}/chars_ps1lo.png', f'{OUT}/chars_ps1.png', (960, 540))
os._exit(0)
