"""search a small pen offset/tilt in the hand + finger curl scales so that: no pen vertex inside the body,
no hand vertex inside the pen, thumb/index/middle pads 0-3 mm from the pen. Writes data/grip_tune.json"""
import bpy, sys, os, json, math, numpy as np, itertools
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import grip, pen_test
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum_anim.blend'))
sc = bpy.context.scene; G = bpy.data.objects['Guard']; body = bpy.data.objects['Fool.body']; pen = bpy.data.objects['Pen']
sc.frame_set(370)
for fc in G.animation_data.action.fcurves:
    if any(f'pose.bones["{b}' in fc.data_path for b in ('thumb', 'index', 'middle', 'ring', 'pinky')): fc.mute = True
pen.constraints.clear(); pen.animation_data_clear() if pen.animation_data else None
gd = json.load(open(os.path.join(HERE, '..', 'data', 'grip.json')))
base = {k: tuple(v) for k, v in gd['curls'].items()}
REL0 = Matrix(gd['rel']) @ Matrix.Translation((0, 0, -0.068))
lab = None
gi = {g.index: g.name for g in body.vertex_groups}
lab = np.array([gi[max(v.groups, key=lambda g: g.weight).group] if len(v.groups) else '' for v in body.data.vertices], dtype=object)
HAND = np.array([n.endswith('.R') and n.startswith(('hand', 'index', 'middle', 'ring', 'pinky', 'thumb')) for n in lab])
def evaluate(rel, scale):
    grip.pose_fingers(G, {k: tuple(x * scale.get(k, 1.0) for x in v) for k, v in base.items()})
    HB = G.matrix_world @ G.pose.bones['hand.R'].matrix
    pen.matrix_world = HB @ rel; bpy.context.view_layer.update()
    co, pl = pen_test.eval_obj(body); pc, ppl = [], []
    allp = []
    for o in (pen,) + tuple(pen.children):
        c_, p_ = pen_test.eval_obj(o); allp.append((c_, p_))
    pc = np.concatenate([a[0] for a in allp])
    # pen inside body
    w = pen_test.winding(pc, co, pen_test.tris(pl))
    btr = BVHTree.FromPolygons([tuple(v) for v in co], pl)
    d1 = max([btr.find_nearest(Vector(p))[3] for p in pc[w > 0.5]] or [0])
    # hand inside pen (main pen body only)
    c0, p0 = allp[0]; ptr = BVHTree.FromPolygons([tuple(v) for v in c0], p0)
    hn = co[HAND]; w2 = pen_test.winding(hn, c0, pen_test.tris(p0))
    d2 = max([ptr.find_nearest(Vector(p))[3] for p in hn[w2 > 0.5]] or [0])
    gaps = {}
    for fn in ('thumb3.R', 'index3.R', 'middle3.R'):
        hh = np.array(G.matrix_world @ G.pose.bones[fn].head); tt = np.array(G.matrix_world @ G.pose.bones[fn].tail); ab = tt - hh
        tp = np.clip(((co - hh) @ ab) / (ab @ ab), 0, 1); dd = np.linalg.norm(co - (hh + tp[:, None] * ab), axis=1)
        reg = co[(dd < 0.014) & (tp > 0.1)]
        best = 9
        for p in reg:
            loc, n, i, dist = ptr.find_nearest(Vector(p)); best = min(best, dist if (Vector(p) - loc).dot(n) >= 0 else -dist)
        gaps[fn[:-3]] = best
    return d1, d2, gaps
res = []
s0 = {'Thumb': 1.0, 'Index': 0.7, 'Middle': 1.0}
for dy, rot, dz in itertools.product((-0.004, -0.002, 0.0, 0.002, 0.004), (-6, -3, 0, 3, 6), (0.0, 0.01)):
    rel = REL0 @ Matrix.Translation((0, dy, 0.09 + dz)) @ Matrix.Rotation(math.radians(rot), 4, 'X') @ Matrix.Translation((0, 0, -0.09))
    d1, d2, g = evaluate(rel, s0)
    res.append((max(d1, d2), dy, rot, dz))
res.sort()
print('TOP placements', [(round(r[0] * 1000, 2), r[1], r[2], r[3]) for r in res[:5]])
best = None
for _, dy, rot, dz in res[:4]:
    rel = REL0 @ Matrix.Translation((0, dy, 0.09 + dz)) @ Matrix.Rotation(math.radians(rot), 4, 'X') @ Matrix.Translation((0, 0, -0.09))
    for st in np.arange(0.8, 1.31, 0.1):
        for si in np.arange(0.5, 1.11, 0.1):
            for smd in np.arange(0.6, 1.31, 0.1):
                sc_ = {'Thumb': st, 'Index': si, 'Middle': smd}
                d1, d2, g = evaluate(rel, sc_)
                pen_ = max(d1, d2)
                miss = sum(max(0, v - 0.003) for v in g.values()) + sum(max(0, -v - 0.001) for v in g.values())
                cost = pen_ * 10 + miss
                if best is None or cost < best[0]: best = (cost, dy, rot, dz, sc_, d1, d2, g)
print('BEST', round(best[0] * 1000, 3), best[1:4], {k: round(float(v), 2) for k, v in best[4].items()}, 'pen-in-body', round(best[5] * 1000, 2), 'hand-in-pen', round(best[6] * 1000, 2), {k: round(v * 1000, 2) for k, v in best[7].items()})
json.dump(dict(dy=best[1], rot=best[2], dz=best[3], scale={k: float(v) for k, v in best[4].items()}), open(os.path.join(HERE, '..', 'data', 'grip_tune.json'), 'w'))
