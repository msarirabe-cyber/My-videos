import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots_c.py')).read().split("if __name__ == '__main__':")[0]
exec(compile(src, 'shots_c', 'exec'))
from mathutils.bvhtree import BVHTree
ctx = build(); sc = ctx['sc']
tb = bpy.data.objects['Cube.018']; dg = bpy.context.evaluated_depsgraph_get(); e = tb.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world
TV = [M @ v.co for v in me.vertices]; print('TABLE bbox', [round(min(v[i] for v in TV), 3) for i in range(3)], [round(max(v[i] for v in TV), 3) for i in range(3)])
TT = BVHTree.FromPolygons(TV, [list(p.vertices) for p in me.polygons])
for f in (37, 38, 59, 73, 88, 131, 140, 183, 184):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); cnt = {}; ex = {}
    for o in ctx['mmeshes']:
        ee = o.evaluated_get(dg); mm = ee.to_mesh(); MW = ee.matrix_world; gn = {g.index: g.name for g in o.vertex_groups}
        T = BVHTree.FromPolygons([MW @ v.co for v in mm.vertices], [list(p.vertices) for p in mm.polygons])
        for a, b in T.overlap(TT):
            p = mm.polygons[a]; g = [gn.get(max(o.data.vertices[i].groups, key=lambda x: x.weight).group, '?') if o.data.vertices[i].groups else '?' for i in p.vertices]
            k = max(set(g), key=g.count); cnt[k] = cnt.get(k, 0) + 1; ex.setdefault(k, (MW @ mm.vertices[p.vertices[0]].co))
        ee.to_mesh_clear()
    print('DBG', f, cnt, {k: [round(c, 3) for c in v] for k, v in ex.items()})
os._exit(0)
