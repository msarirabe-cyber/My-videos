import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ['reeser_shots.py', 'CDE', '/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad/reeser/dbg', '316', '490', '1', '100', '100']
os.environ['ONLY'] = '99999'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reeser_shots.py')).read())
import bpy, numpy as np, math
from collections import Counter
LL = info['S']['landlady']; b0 = LL.meshes[0]
gn = {g.index: g.name for g in b0.vertex_groups}
vb = [gn[max(v.groups, key=lambda g: g.weight).group] if v.groups else '' for v in b0.data.vertices]
from reeser_chars import skirt_pokes
for g in (319, 422, 478):
    bpy.context.scene.frame_set(g); bpy.context.view_layer.update(); LL._wa = 0.0
    LL._armpts = []
    n, w, a = skirt_pokes(LL)
    P = np.array([q for q, o in LL._armpts]) if LL._armpts else None
    hp = LL.arm.matrix_world @ LL.arm.pose.bones['Hips'].head
    if P is not None:
        O = np.array([o for q, o in LL._armpts]); print('ARMDEPTH', g, 'n', len(O), 'depth pct50/max', round(float(np.median(O)), 3), round(float(O.min()), 3))
    if P is not None: print('ARMPTS', g, 'mean rel', np.round(P.mean(0) - np.array(hp), 3), 'zmin', round(P[:, 2].min(), 3), 'zmax', round(P[:, 2].max(), 3), 'skirt top/hem', LL.skirt_dims)
    print('ARMDBG', g, n, w, a, 'deepest arm inside', round(LL._wa, 3))
