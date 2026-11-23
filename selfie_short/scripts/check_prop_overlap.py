"""triangle-overlap test between a moving prop and static set objects, every 2nd frame"""
import sys, bpy
from mathutils.bvhtree import BVHTree
blend, prop, others, f0, f1 = sys.argv[-5], sys.argv[-4], sys.argv[-3].split(','), int(sys.argv[-2]), int(sys.argv[-1])
bpy.ops.wm.open_mainfile(filepath=blend)
s = bpy.context.scene
def wt(o, dg):
    e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world
    t = BVHTree.FromPolygons([M @ x.co for x in me.vertices], [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear(); return t
P = bpy.data.objects[prop]; parts = [P] + [c for c in P.children if c.type == 'MESH']
O = [bpy.data.objects[n] for n in others]
dg = bpy.context.evaluated_depsgraph_get(); static = {o.name: wt(o, dg) for o in O}
hits = []
for f in range(f0, f1 + 1, 2):
    s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    for p in parts:
        tp = wt(p, dg)
        for n, t in static.items():
            if tp.overlap(t): hits.append((f, p.name, n))
print('OVERLAP', len(hits), hits[:15])
