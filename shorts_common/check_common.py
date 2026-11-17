"""Scripted checks for one shot (stage 3).
usage: python check_common.py SHORT SHOT [--step 4]
 - FLOAT / SINK: the lowest part of every character must rest on a surface (gap <= 15 mm, sink <= 15 mm)
 - CLIP: a character's meshes (and what it holds / wears) entering the set or another character > 5 mm
 - HAT: head / hair inside a hat volume (zero tolerance)
Writes build/<short>/check_<shot>.json and prints a summary."""
import sys, os, json, argparse, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser(); ap.add_argument('short'); ap.add_argument('shot'); ap.add_argument('--step', type=int, default=4)
a = ap.parse_args(argv)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, f'{a.short}_short'))
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
shots = importlib.import_module(f'{a.short}_shots')
import kit
scn = shots.build(a.shot)
f0, f1 = shots.SHOTS[a.shot]
frames = list(range(f0, f1 + 1, a.step)) + [f1]
NOT_SOLID = ('trail', 'ring', 'flash', 'smoke', 'puff', 'dust', 'gunsmoke', 'fireball', 'ripple', 'xray', 'glow', 'beam', 'spark',
             'flame', 'clouds', 'overcast', 'lowcloud', 'sky', 'scope', 'blip', 'sweep', 'opening', 'chips', 'bark_', 'blastchips', 'axechips')

def arm_of(o):
    p = o
    while p is not None:
        if p.type == 'ARMATURE': return p
        for m in getattr(p, 'modifiers', []):
            if m.type == 'ARMATURE' and m.object: return m.object
        p = p.parent
    return None

def tris(o, dg):
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    vs = [o.matrix_world @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
    oe.to_mesh_clear(); return vs, ps

meshes = [o for o in scn.objects if o.type == 'MESH']
movers = {}
for o in meshes:
    ar = arm_of(o)
    if ar is not None: movers.setdefault(ar.name.split('_')[0], []).append(o)
static = [o for o in meshes if arm_of(o) is None and not any(k in o.name.lower() for k in NOT_SOLID)]
report = {'float': [], 'clip': [], 'hat': []}
def visible(o): return not o.hide_render

for f in frames:
    scn.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    env = []
    allv, allp = [], []
    for o in static:
        if not visible(o): continue
        vs, ps = tris(o, dg)
        if not ps: continue
        env.append((o.name, BVHTree.FromPolygons(vs, ps), vs, ps))
        off = len(allv); allv += vs; allp += [tuple(i + off for i in p) for p in ps]
    ENV = BVHTree.FromPolygons(allv, allp) if allp else None
    mb = {}
    for who, objs in movers.items():
        body = [o for o in objs if visible(o) and any(m.type == 'ARMATURE' for m in o.modifiers)]
        if not body or ENV is None: continue
        pts = []
        for o in body: pts += tris(o, dg)[0]
        lowz = min(p.z for p in pts); cand = [p for p in pts if p.z < lowz + 0.2]
        best = None
        E = ENV
        own = [e for e in env if e[0].split('_')[0] == who]
        if own:                                    # a character's own unrigged parts (a baby's swaddle) are not a floor
            vv, pp = [], []
            for e in env:
                if e in own: continue
                off = len(vv); vv += e[2]; pp += [tuple(i + off for i in q) for q in e[3]]
            E = BVHTree.FromPolygons(vv, pp)
        for p in cand[::3]:
            hit = E.ray_cast(p + Vector((0, 0, 0.03)), Vector((0, 0, -1)), 2.0)
            if hit[0] is None: continue
            g = p.z - hit[0].z
            if best is None or g < best: best = g
        if best is None: report['float'].append((f, who, 'nothing below'))
        elif best > 0.015: report['float'].append((f, who, f'floating {best * 1000:.0f} mm'))
        elif best < -0.015: report['float'].append((f, who, f'sunk {-best * 1000:.0f} mm'))
        for o in objs:
            if not visible(o) or any(k in o.name.lower() for k in NOT_SOLID): continue
            vs, ps = tris(o, dg)
            if ps: mb[o.name] = (who, BVHTree.FromPolygons(vs, ps), vs, ps)
    def depth(vs, ps, ov, other):
        d = 0.0
        for a_, b_ in ov[:400]:
            for i in ps[a_]:
                loc, nor, idx, dist = other.find_nearest(vs[i])
                if loc is not None and (vs[i] - loc).dot(nor) < 0 and dist < 0.03: d = max(d, dist)
        return d
    for n1, (w1, b1, vs1, ps1) in mb.items():
        for n2, b2, vs2, ps2 in env:
            if n2 in ('ground', 'airport_grass', 'street', 'floor', 'runway', 'apron', 'taxi', 'shul_floor', 'track') or n2.startswith(('lane_', 'chk_')):   # feet are tested by FLOAT/SINK
                continue
            if n2.split('_')[0] == w1: continue        # a character's own unrigged parts (a baby's swaddle)
            ov = b1.overlap(b2)
            if ov:
                dd = depth(vs1, ps1, ov, b2)
                if dd > 0.005: report['clip'].append((f, n1, n2, round(dd * 1000)))
        for n2, (w2, b2, vs2, ps2) in mb.items():
            if n2 <= n1 or w1 == w2: continue
            ov = b1.overlap(b2)
            if ov:
                dd = max(depth(vs1, ps1, ov, b2), depth(vs2, ps2, [(y, x) for x, y in ov], b1))
                if dd > 0.005: report['clip'].append((f, n1, n2, round(dd * 1000)))
for hat, actor in kit.HATS:
    if hat.name in bpy.data.objects and visible(hat) and hat.parent is not None and actor.arm.name in bpy.data.objects:
        w = kit.check_hat(hat, actor, frames[::2])
        if w > 0: report['hat'].append((hat.name, 'head/hair touches the inside of the hat'))
def summ(lst):
    d = {}
    for it in lst:
        k = tuple(it[1:3]) if len(it) > 3 else tuple(it[1:])
        d.setdefault(k, []).append(it[0] if not isinstance(it[0], str) else 0)
    return {' | '.join(map(str, k)): [min(v), max(v), len(v)] for k, v in d.items()}
out = {'shot': a.shot, 'float': summ(report['float']), 'clip': summ(report['clip']), 'hat': report['hat']}
os.makedirs(os.path.join(REPO, 'build', a.short), exist_ok=True)
json.dump(out, open(os.path.join(REPO, 'build', a.short, f'check_{a.shot}.json'), 'w'), indent=1)
print('CHECK', a.short, a.shot, 'float', len(report['float']), 'clip-pairs', len(out['clip']), 'hat', len(report['hat']), flush=True)
for k, v in out['float'].items(): print('  FLOAT', k, v)
for k, v in out['clip'].items(): print('  CLIP', k, v)
for h in out['hat']: print('  HAT', h)
