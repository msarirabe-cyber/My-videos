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
    return evaluate_posed(rel)
def evaluate_posed(rel):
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
t0 = json.load(open(os.path.join(HERE, '..', 'data', 'grip_tune.json')))
rel = REL0 @ Matrix.Translation((0, t0['dy'], 0.09 + t0['dz'])) @ Matrix.Rotation(math.radians(t0['rot']), 4, 'X') @ Matrix.Translation((0, 0, -0.09))
best = None
SP = {}
def evaluate2(rel, sc_, spread):
    b2 = dict(base); m = list(b2['Middle'])[:3]; b2['Middle'] = tuple(m) + (spread,)
    grip.pose_fingers(G, {k: tuple(x * sc_.get(k, 1.0) for x in v[:3]) + tuple(v[3:]) for k, v in b2.items()})
    return evaluate_posed(rel)
for st in (1.15, 1.2, 1.25):
    for smd in np.arange(0.9, 1.31, 0.1):
        for spread in (-16, -10, -5, 5, 10, 16):
            sc_ = {'Thumb': st, 'Index': 0.75, 'Middle': smd}
            d1, d2, g = evaluate2(rel, sc_, spread); sc_ = dict(sc_, spread=spread)
            pen_ = max(d1, d2)
            miss = sum(max(0, v - 0.003) for v in g.values()) + sum(max(0, -v - 0.001) for v in g.values())
            cost = pen_ * 10 + miss
            if best is None or cost < best[0]: best = (cost, sc_, d1, d2, g)
print('REFINE', round(best[0] * 1000, 3), {k: round(float(v), 2) for k, v in best[1].items()}, round(best[2] * 1000, 2), round(best[3] * 1000, 2), {k: round(v * 1000, 2) for k, v in best[4].items()})
t0['scale'] = {k: float(v) for k, v in best[1].items()}
json.dump(t0, open(os.path.join(HERE, '..', 'data', 'grip_tune.json'), 'w'))
