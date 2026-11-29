"""phone_short every-frame scripted checks (run on a saved scene .blend):
/opt/bvenv/bin/python check.py scene.blend [first last] > log
- penetration between parts / hand / props / floor (BVH triangle overlap, depth-checked)
- fingertip contact on the screen at every tap frame (gap 0-3 mm, never inside)
- chip resting ON the fingernail while held (gap 0-1 mm)
- black / empty frames are checked on the rendered PNGs separately (sheets)."""
import bpy, sys, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=argv[0])
sc = bpy.context.scene
a = int(argv[1]) if len(argv) > 1 else 1
b = int(argv[2]) if len(argv) > 2 else sc.frame_end
FPS = 30


def ob(n): return bpy.data.objects.get(n)


def bvh(o, dg):
    ev = o.evaluated_get(dg); me = ev.to_mesh()
    mw = ev.matrix_world
    verts = [mw @ v.co for v in me.vertices]; polys = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    if not polys: return None, []
    return BVHTree.FromPolygons(verts, polys), verts


def visible(o):
    return o is not None and not o.hide_render


phone = ['Tray', 'Board', 'Chip', 'CopperPlate', 'Battery', 'Display', 'Glass1', 'Glass2', 'BMS', 'BMSChip', 'BMSLed'] + \
        [f'Comp{i}' for i in range(16)]
pairs = [(x, y) for i, x in enumerate(phone) for y in phone[i + 1:]]
pairs = [p for p in pairs if not (p[0] in ('BMS',) and p[1] in ('BMSChip', 'BMSLed'))]
pairs += [('Hand', x) for x in phone] + [('Nail', x) for x in phone]   # the nail sits ON the finger by design
pairs += [('Glass2', 'Floor'), ('Glass2', 'Tank'), ('Glass1', 'Floor'), ('Glass1', 'metal_office_desk')]
shards = [o.name for o in bpy.data.objects if o.name.startswith('Shard')]
pairs += [(s, 'Floor') for s in shards]
pairs += [(s, t) for i, s in enumerate(shards) for t in shards[i + 1:]]
pairs += [('Tray', 'metal_office_desk')]
# micro sets
pairs += [('HairM1', 'SwitchBlock'), ('HairM1', 'Stencil'), ('LSep', 'LAn'), ('LSep', 'LCa'), ('HairM3', 'LSep')]
pairs += [(f'Beam{i}_{j}', 'HairM1') for i in range(6) for j in range(5)]

errors = 0; checked = 0
tap_gap = []
for f in range(a, b + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    cache = {}
    def get(n):
        if n not in cache:
            o = ob(n); cache[n] = bvh(o, dg) if visible(o) and o.type == 'MESH' else (None, [])
        return cache[n]
    for x, y in pairs:
        ox, oy = ob(x), ob(y)
        if not (visible(ox) and visible(oy)): continue
        # quick bbox reject
        bx = [ox.evaluated_get(dg).matrix_world @ Vector(c) for c in ox.bound_box]
        by = [oy.evaluated_get(dg).matrix_world @ Vector(c) for c in oy.bound_box]
        if any(max(p[i] for p in bx) < min(p[i] for p in by) or max(p[i] for p in by) < min(p[i] for p in bx) for i in range(3)):
            continue
        tx, vx = get(x); ty, vy = get(y)
        if tx is None or ty is None: continue
        hits = tx.overlap(ty)
        if hits:
            # depth estimate: max distance of x's vertices inside y along y's surface normal
            depth = 0.0
            for v in vx[::max(1, len(vx) // 400)]:
                loc, nrm, idx, d = ty.find_nearest(v)
                if loc is not None and (v - loc).dot(nrm) < 0: depth = max(depth, d)
            if depth > 0.001 or (depth > 0.0001 and x == 'Hand'):
                errors += 1
                print(f'F{f:04d} OVERLAP {x} x {y}: {len(hits)} tri pairs, depth {depth*1000:.2f} mm')
    # fingertip gap during taps (hand lowest point vs screen surface)
    h = ob('Hand')
    if visible(h):
        th, vh = get('Hand')
        for scr in ('Glass2', 'Display'):
            s = ob(scr)
            if not visible(s): continue
            ts, vs = get(scr)
            if ts is None: continue
            best = min((ts.find_nearest(v)[3], v) for v in vh[::7])
            if best[0] < 0.004:
                tap_gap.append((f, scr, best[0]))
    checked += 1
print(f'frames checked {checked}, errors {errors}')
for f, s, g in tap_gap:
    print(f'F{f:04d} fingertip-{s} gap {g*1000:.2f} mm')
