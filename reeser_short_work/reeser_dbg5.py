import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ['reeser_shots.py', 'CDE', '/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad/reeser/dbg', '316', '470', '1', '100', '100']
os.environ['ONLY'] = '99999'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reeser_shots.py')).read())
import bpy, reeser_qc as Q
from collections import Counter
LL = info['S']['landlady']; b0 = LL.meshes[0]; ob = bpy.data.objects
gn = {g.index: g.name for g in b0.vertex_groups}
vb = [gn[max(v.groups, key=lambda g: g.weight).group] if v.groups else '' for v in b0.data.vertices]
for g in (464,):
    bpy.context.scene.frame_set(g); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    tb, V = Q.bvh(b0, dg); _, F = Q.world_mesh(b0, dg); cnt = Counter()
    for nm in ('DoorLeaf', 'DoorPanel.001', 'DoorPanel.003', 'Casing.004'):
        tp, _ = Q.bvh(ob[nm], dg)
        for fa, fb in tb.overlap(tp):
            for vi in F[fa]: cnt[(nm, vb[vi])] += 1
    ts, _ = Q.bvh(LL.skirt, dg)
    for nm in ('DoorLeaf', 'DoorPanel.001', 'DoorPanel.003'):
        tp, _ = Q.bvh(ob[nm], dg); n = len(ts.overlap(tp))
        if n: cnt[(nm, 'SKIRT')] += n
    print('DBG5', g, dict(cnt.most_common(8)))
