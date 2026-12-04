import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb
from sb import *
OUT = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS
S = setup_set(0.42); fz = S['floor_z']; print('DROP', sb.TOILET_DROP)
make_water(); lights()
arm, meshes, objs = load_man()
print('THIGHS L/R x', (arm.matrix_world @ arm.pose.bones['Thigh_L'].head).x, (arm.matrix_world @ arm.pose.bones['Thigh_R'].head).x)
sb._rest(arm); bare_legs(arm, meshes); hem = make_hem(arm, meshes, 'sweater'); pants = make_pants_down(arm, meshes)
def seq():
    q = mocap.Sequence(fps=FPS); q.add('get_up_from_chair', start=0.3, end=2.4); return q
res = B.apply_facing(arm, seq, 1, (2.67, 3.53), (1, 0, 0), fz)
sc.frame_set(25)
for o in meshes:
    print('MATS', [(m.name, sum(1 for p in o.data.polygons if p.material_index == i)) for i, m in enumerate(o.data.materials)])
pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=1)
sel = (np.abs(pts[:, 1] - 3.53) < 0.12) & (pts[:, 0] < 3.0) & (pts[:, 0] > 2.6) & (pts[:, 2] > 0.3)
print('BUTT lowest', pts[sel, 2].min(), 'hips', wpos(arm, 'Hips'))
for nm, cl, lk, ln in (('front', (3.9, 3.53, 0.9), (2.85, 3.53, 0.6), 30), ('side', (3.0, 2.85, 0.8), (2.85, 3.53, 0.6), 28), ('back34', (3.6, 4.6, 1.6), (2.85, 3.53, 0.6), 26), ('feet', (3.75, 3.25, 0.12), (2.95, 3.53, 0.2), 22)):
    camera(cl, lk, ln); render(f'{OUT}/d_{nm}.png', 360, 640, 16)
os._exit(0)
