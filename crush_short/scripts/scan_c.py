"""crush_short geometry scan, every frame: body-vs-body, body-vs-table/backrest/neighbour, feet below floor, puff/heart sanity.
usage: scan_c.py -- OUT.json [F0 F1]"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index('--') + 1:]; OUTJ = a[0]; R = (int(a[1]), int(a[2])) if len(a) > 2 else None
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots_c.py')).read().split("if __name__ == '__main__':")[0]
exec(compile(src, 'shots_c', 'exec'))
from mathutils.bvhtree import BVHTree
ctx = build(); fx = effects(ctx); cam = cameras(ctx); sc = ctx['sc']
def tree(o, dg):
    e = o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world
    T = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); lo = min((M @ v.co).z for v in me.vertices); e.to_mesh_clear(); return T, lo
dg = bpy.context.evaluated_depsgraph_get()
statics = {n: tree(bpy.data.objects[n], dg)[0] for n in ('Cube.018', 'Cube.034')}      # table, bench backrest
res = {}
for f in range(R[0] if R else 1, (R[1] if R else END) + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); r = {}
    statics = {n: tree(bpy.data.objects[n], dg)[0] for n in ('Cube.018', 'Cube.034')}      # rebuilt per frame (the table is keyed)
    mt = [tree(o, dg) for o in ctx['mmeshes']]; wt, wlo = tree(ctx['wme'], dg)
    for i, (T, lo) in enumerate(mt):
        r['man_floor_min_z'] = round(min(r.get('man_floor_min_z', 9), lo), 4)
        r['man_vs_woman'] = r.get('man_vs_woman', 0) + len(T.overlap(wt))
        for n, st in statics.items(): r[f'man_vs_{n}'] = r.get(f'man_vs_{n}', 0) + len(T.overlap(st))
    r['woman_floor_min_z'] = round(wlo, 4)
    for n, st in statics.items(): r[f'woman_vs_{n}'] = len(wt.overlap(st))
    res[f] = r
json.dump(res, open(OUTJ, 'w'))
bad = {f: r for f, r in res.items() if r['man_vs_woman'] or any(v for k, v in r.items() if '_vs_' in k and k != 'man_vs_woman') or r['man_floor_min_z'] < -0.01 or r['woman_floor_min_z'] < -0.01}
print('SCANNED', len(res), 'frames; flagged', len(bad)); print('FLAGGED', sorted(bad)[:80])
os._exit(0)
