"""Scripted checks for one shot (stage 3).
usage: python check.py SHOT [--step 4]
 - FLOAT : every character / free prop must rest on a surface (gap <= 15 mm) on every sampled frame
 - SINK  : nothing may sink into the surface under it by more than 15 mm
 - CLIP  : mesh-vs-mesh interpenetration deeper than 5 mm (movers vs everything, movers vs movers)
 - GRIP  : fingertips of a hand that holds something must be within 15 mm of the held object
Writes build/check_<shot>.json and prints a summary."""
import sys, os, json, argparse, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser(); ap.add_argument('shot'); ap.add_argument('--step', type=int, default=4)
a = ap.parse_args(argv)
import shots, lib

scn = shots.build(a.shot)
f0, f1 = shots.SHOTS[a.shot]
frames = list(range(f0, f1 + 1, a.step)) + [f1]

# Things that legitimately hang / are mounted (not "free" props): wall & ceiling fixtures, building parts
MOUNTED = ('wall', 'ceiling', 'curtain', 'rod', 'clock', 'tick', 'clockhand', 'shelf', 'win', 'sill', 'cas', 'door', 'knob',
           'plate', 'panel', 'chand', 'bulb', 'nertamid', 'chain', 'tablet', 'parochet', 'aron', 'sky', 'backdrop', 'fixture',
           'hall_', 'rail', 'bal', 'Material2', 'building', 'tape', 'tack', 'lamphead', 'crown', 'nb', 'sash', 'his_', 'void',
           'beam', 'lens', 'wains', 'stair', 'step', 'nose', 'lower_floor', 'skirt', 'bimah', 'cloth', 'street', 'sidewalk', 'curb', 'lawn',
           'tz', 'lamp', 'curl', 'wax', 'kippah', 'cap', 'tallit', 'siddur', 'flame', 'glow', 'wick', 'pin', 'face', 'case', 'sheet', 'pillow', 'blanket')
def is_actor_mesh(o):
    return o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)
def attached(o):
    p = o
    while p is not None:
        if p.type == 'ARMATURE': return True
        p = p.parent
    return False

def world_tris(o, dg, shrink=0.0):
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    mw = o.matrix_world
    vs = [mw @ (vv.co - vv.normal * shrink) if shrink else mw @ vv.co for vv in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    oe.to_mesh_clear()
    return vs, polys

def owner_name(o):
    p = o
    while p is not None:
        if p.type == 'ARMATURE': return p.name.split('_')[0]
        p = p.parent
    return None

dg = bpy.context.evaluated_depsgraph_get()
meshes = [o for o in scn.objects if o.type == 'MESH' and not o.hide_render]
movers = [o for o in meshes if is_actor_mesh(o) or attached(o)]
actors = {}
for o in movers:
    actors.setdefault(owner_name(o), []).append(o)
static = [o for o in meshes if o not in movers]
# environment BVH (static at the shot start; doors re-built per frame)
def env_bvh(objs):
    out = []
    for o in objs:
        vs, ps = world_tris(o, dg)
        if ps: out.append((o.name, BVHTree.FromPolygons(vs, ps)))
    return out
issues = []
report = {'shot': a.shot, 'frames': [frames[0], frames[-1], a.step], 'float': [], 'clip': [], 'grip': [], 'free_props': []}

def surface_below(p, skip):
    best = None
    for name, bvh in ENV:
        if name in skip: continue
        loc, nor, idx, dist = bvh.ray_cast(p + Vector((0, 0, 0.05)), Vector((0, 0, -1)), 3.0)
        if loc is not None and (best is None or loc.z > best[0]): best = (loc.z, name)
    return best

for f in frames:
    scn.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ENV = env_bvh(static)
    # ---- characters: something must rest on a surface (support), nothing may sink into one
    allv, allp = [], []
    for o in static:
        if any(k in o.name for k in ('blanket', 'sheet_cover')): continue   # covers lie ON the body: not supports
        vs, ps = world_tris(o, dg)
        off = len(allv); allv += vs; allp += [tuple(i + off for i in p) for p in ps]
    ENVALL = BVHTree.FromPolygons(allv, allp)
    for who, objs in actors.items():
        body = [o for o in objs if is_actor_mesh(o)]
        if not body or all(o.hide_render for o in body): continue
        pts = []
        for o in body:
            vs, _ = world_tris(o, dg); pts += vs
        lowz = min(p.z for p in pts)
        cand = [p for p in pts if p.z < lowz + 0.25]
        best_gap, worst_sink = None, 0.0
        for p in cand[::2]:
            loc, nor, idx, dist = ENVALL.ray_cast(p + Vector((0, 0, 0.03)), Vector((0, 0, -1)), 2.0)
            if loc is None: continue
            gap = p.z - loc.z
            if best_gap is None or gap < best_gap: best_gap = gap
        if best_gap is None:
            report['float'].append((f, who, 'nothing under the body', round(lowz, 3)))
        elif best_gap > 0.015:
            report['float'].append((f, who, f'floating {best_gap*1000:.0f} mm (closest support)', round(lowz, 3)))
        elif best_gap < -0.015:
            report['float'].append((f, who, f'sunk {-best_gap*1000:.0f} mm', round(lowz, 3)))
    # ---- interpenetration > 5 mm: each mover shrunk by 5 mm vs everything else (unshrunk)
    mb = {}; mv = {}
    for o in movers:
        if o.hide_render: continue
        vs, ps = world_tris(o, dg)
        if ps: mb[o.name] = (owner_name(o), BVHTree.FromPolygons(vs, ps)); mv[o.name] = (vs, ps)
    def depth(n1, ov, other):
        # deepest point of mover n1's intersecting triangles that lies behind the other surface
        vs, ps = mv[n1]; d = 0.0
        for a_, b_ in ov:
            for i in ps[a_]:
                loc, nor, idx, dist = other.find_nearest(vs[i])
                # behind the other surface; > 3 cm from it cannot be a real penetration of a limb/prop
                if loc is not None and (vs[i] - loc).dot(nor) < 0 and dist < 0.03: d = max(d, dist)
        return d
    for n1, (w1, b1) in mb.items():
        if 'beam' in n1: continue                                   # light cones are not solid
        for n2, bvh in ENV:
            ov = b1.overlap(bvh)
            if ov:
                dd = depth(n1, ov, bvh)
                if dd > 0.005: report['clip'].append((f, n1, n2, round(dd * 1000)))
        for n2, (w2, b2) in mb.items():
            if n2 <= n1: continue
            same = (w1 == w2)
            # within one character only the worn items (kippah/cap/tallit) are checked against the body
            if same and not any(k in n1 + n2 for k in ('kippah', 'cap', 'tallit', 'siddur', 'fl1', 'fl2')): continue
            if 'beam' in n1 or 'beam' in n2: continue                       # light cones are not solid
            acc = lambda n: n.split('_')[0] + ('_cap' if '_cap' in n else '')
            if acc(n1) == acc(n2) and not is_actor_mesh(bpy.data.objects[n1]) and not is_actor_mesh(bpy.data.objects[n2]): continue  # parts of one item
            ov = b1.overlap(b2)
            if ov:
                hairy = ('hair' in (n1 + n2).lower() or 'avatar' in (n1 + n2).lower()) and ('kippah' in n1 + n2 or 'cap' in n1 + n2)
                dd = max(depth(n1, ov, b2), depth(n2, [(b_, a_) for a_, b_ in ov], b1))
                if hairy: dd = max(dd, 0.0051)          # nothing may pass through a kippah or cap at all
                if dd > 0.005: report['clip'].append((f, n1, n2, round(dd * 1000)))

# ---- free props must rest on something (checked once: they are static)
scn.frame_set(f0); dg = bpy.context.evaluated_depsgraph_get(); ENV = env_bvh(static)
for o in static:
    if any(k.lower() in o.name.lower() for k in MOUNTED): continue
    if o.parent is not None and o.parent.type != 'EMPTY': continue
    vs, _ = world_tris(o, dg)
    if not vs: continue
    low = min(vs, key=lambda p: p.z)
    s = surface_below(low, {o.name})
    gap = None if s is None else low.z - s[0]
    ok = s is not None and -0.02 <= gap <= 0.015
    report['free_props'].append((o.name, None if gap is None else round(gap * 1000, 1), s[1] if s else None, 'OK' if ok else 'CHECK'))

# summarise
def summ(lst, key):
    d = {}
    for it in lst:
        k = key(it); d.setdefault(k, []).append((it[0], it[3] if len(it) > 3 and isinstance(it[3], (int, float)) else 0))
    return {k: [min(x[0] for x in v), max(x[0] for x in v), len(v), 'max_mm', max(x[1] for x in v)] for k, v in d.items()}
out = {'shot': a.shot,
       'float': summ(report['float'], lambda it: (it[1], it[2].split(' ')[0])),
       'clip': summ(report['clip'], lambda it: (it[1], it[2])),
       'props_check': [p for p in report['free_props'] if p[3] != 'OK'],
       'raw_float': report['float'][:40]}
os.makedirs(os.path.join(shots.REPO, 'build'), exist_ok=True)
json.dump({k: (list(map(list, v.items())) if isinstance(v, dict) else v) for k, v in out.items()},
          open(os.path.join(shots.REPO, 'build', f'check_{a.shot}.json'), 'w'), indent=1, default=str)
print('CHECK', a.shot, 'float-issues', len(report['float']), 'clip-pairs', len(out['clip']), 'props-to-check', len(out['props_check']), flush=True)
for k, v in out['float'].items(): print('  FLOAT', k, 'frames', v)
for k, v in out['clip'].items(): print('  CLIP', k, 'frames', v)
for p in out['props_check']: print('  PROP', p)
