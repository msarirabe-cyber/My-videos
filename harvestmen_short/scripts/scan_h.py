"""harvestmen_short geometry scan, every frame (reuses the crush scan_c.py approach: BVH face overlap on evaluated meshes).
Checks: (1) any leg part vs any body (the other harvestman's body, and its own body for every section but the first),
(2) nothing below the floor (z < -2 mm), (3) any part vs the set props (ferns, branches, pebble), (4) leg-vs-leg overlaps between the two animals (reported; intended contact only in the grip/grab windows).
usage: scan_h.py -- OUT.json [F0 F1]"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index('--') + 1:]; OUTJ = a[0]; R = (int(a[1]), int(a[2])) if len(a) > 2 else None
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots_h.py')).read().split("if __name__ == '__main__':")[0]
exec(compile(src, 'shots_h', 'exec'))
from mathutils.bvhtree import BVHTree
ctx = build(); sc = ctx['sc']; M, F = ctx['M'], ctx['F']
def tree(o, dg):
    e = o.evaluated_get(dg); me = e.to_mesh(); Mw = e.matrix_world
    vs = [Mw @ v.co for v in me.vertices]; T = BVHTree.FromPolygons(vs, [list(p.vertices) for p in me.polygons]); lo = min(v.z for v in vs); e.to_mesh_clear(); return T, lo
def legparts(H, own_ok):
    out = []
    for L in H.legs.values():
        for m in L['meshes']:
            out.append((m, (not m.name.endswith('_first')) if own_ok else True))      # first section starts inside its socket ball (see below)
    return out
props = [o for o in ctx['setobjs'] if o.type == 'MESH' and o.name != 'FLOOR']
dg0 = bpy.context.evaluated_depsgraph_get(); PT = [(o.name, tree(o, dg0)[0]) for o in props]     # props don't move
grip = set(range(FR_['H'], FR_['WALK'] + 2))     # intended contact: his legs pin hers, her legs clamp his
res = {}; fs = range(R[0] if R else 1, (R[1] if R else END) + 1)
for f in fs:
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); r = dict(vs_prop=0, leg_vs_body=0, below_floor=0, leg_vs_leg=0, min_z=9.0, hits=[])
    bodies = {H.tag: [(o.name, tree(o, dg)[0]) for o in H.body_meshes if 'pupil' not in o.name and 'lid' not in o.name] for H in (M, F)}
    legs = {}
    for H in (M, F):
        for m, own in legparts(H, True):
            T_, lo = tree(m, dg); legs[m.name] = (H.tag, T_, own); r['min_z'] = min(r['min_z'], lo)
        for o in H.body_meshes:
            r['min_z'] = min(r['min_z'], tree(o, dg)[1])
    for n, (tag, T_, own) in legs.items():
        for btag, bts in bodies.items():
            for bn, bt in bts:
                if btag == tag and not own:      # a first section may only touch its own socket ball and the belly it grows out of
                    side, i = n.split('_leg')[1][0], int(n.split('_leg')[1][1])
                    if bn.endswith(SOCKET_SPH[(side, i)]) or bn.endswith('LowerBody'): continue
                if T_.overlap(bt): r['leg_vs_body'] += 1; r['hits'].append(f'{n} x {bn}')
    for H in (M, F):
        for o in H.body_meshes + [m for m, _ in legparts(H, True)]:
            T_ = tree(o, dg)[0]
            for pn, pt in PT:
                if T_.overlap(pt): r['vs_prop'] += 1; r['hits'].append(f'{o.name} x {pn}')
    mlegs = [v[1] for v in legs.values() if v[0] == 'M']; flegs = [v[1] for v in legs.values() if v[0] == 'F']
    mn = [(k, v[1]) for k, v in legs.items() if v[0] == 'M']; fn = [(k, v[1]) for k, v in legs.items() if v[0] == 'F']
    pairs = [f'{a_} x {b_}' for a_, ta in mn for b_, tb in fn if ta.overlap(tb)]; r['leg_vs_leg'] = len(pairs); r['ll_pairs'] = pairs[:4]
    r['below_floor'] = int(r['min_z'] < -0.002); r['grip_window'] = f in grip; r['min_z'] = round(r['min_z'], 4)
    res[f] = r
json.dump(res, open(OUTJ, 'w'))
bad = sorted(f for f, r in res.items() if r['leg_vs_body'] or r['below_floor'] or r['vs_prop'])
ll = sorted(f for f, r in res.items() if r['leg_vs_leg'] and not r['grip_window'])
print('SCANNED', len(res), 'frames; leg-through-body/floor/prop flagged', len(bad), bad[:60])
print('LEG-LEG overlaps outside grip windows', len(ll), ll[:60])
for f in ll[:10]: print('LL', f, res[f]['ll_pairs'])
for f in bad[:15]: print(f, res[f]['hits'][:4], res[f]['min_z'])
os._exit(0)
