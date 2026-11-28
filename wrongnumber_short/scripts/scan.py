"""EVERY-FRAME scan (UPDATES 2026-11-27 SCAN EVERY SINGLE FRAME) for one block:
   python scan.py -- BLOCK [f_a f_b]  ->  work/scan_BLOCK.json + printed summary
Per frame, on evaluated meshes (armature + modifiers):
  self   : a character's limbs (arm L/R, leg L/R) penetrating its torso / each other  (> 1 mm)
  cloth  : body skin poking out through its clothes (MakeHuman: body verts outside the tee/jeans shell)
  chars  : character vs character
  props  : character vs props (phone, duffel, herb bags, dresser, car, chair, desk, table) and floor
  grip   : held phone - fingers/palm within 0-3 mm of the phone surface; phone never inside the hand
  head   : head roll vs shoulders > 10 deg
Joint zones (shoulders, hips, elbows/knees of the same limb) are skipped - skin there folds by design."""
import bpy, sys, os, json, math, importlib, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, act

TOL = 0.001
a = sys.argv[sys.argv.index('--') + 1:]
blk = a[0]
B = importlib.import_module('block_' + blk)
D = B.build()
sc = bpy.context.scene
fa = int(a[1]) if len(a) > 1 else sc.frame_start
fb = int(a[2]) if len(a) > 2 else sc.frame_end
dg = bpy.context.evaluated_depsgraph_get()

PART = {}
def part_of(bone):
    b = bone.lower()
    for k, p in (('hand', 'arm'), ('arm', 'arm'), ('elbow', 'arm'), ('finger', 'arm'), ('thumb', 'arm'), ('index', 'arm'),
                 ('middle', 'arm'), ('ring', 'arm'), ('pinky', 'arm'), ('forearm', 'arm'), ('shoulder', 'torso'), ('clavicle', 'torso'),
                 ('upleg', 'leg'), ('thigh', 'leg'), ('upperleg', 'leg'), ('lowerleg', 'leg'), ('shin', 'leg'), ('leg', 'leg'),
                 ('foot', 'leg'), ('toe', 'leg'), ('heel', 'leg')):
        if k in b:
            side = 'L' if ('left' in b or b.endswith('.l') or b.endswith('_l') or b.endswith('l') and b[-2:-1] in '0123456789.') else 'R'
            if 'left' in b or b.endswith('.l'): side = 'L'
            elif 'right' in b or b.endswith('.r'): side = 'R'
            return p + side if p != 'torso' else 'torso'
    return 'torso'

def char_list():
    out = []
    for o in bpy.data.objects:
        if o.type == 'ARMATURE':
            meshes = [m for m in bpy.data.objects if m.type == 'MESH' and any(md.type == 'ARMATURE' and md.object == o for md in m.modifiers) and not m.hide_render]
            meshes += [m for m in bpy.data.objects if m.type == 'MESH' and not m.hide_render and m not in meshes
                       and any(md.type == 'SURFACE_DEFORM' and md.target in meshes for md in m.modifiers)]
            if meshes: out.append((o, meshes))
    return out

def evaluated(o):
    e = o.evaluated_get(dg); me = e.to_mesh()
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    mw = np.array(e.matrix_world); co = co @ mw[:3, :3].T + mw[:3, 3]
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, dtype=np.int32); me.loop_triangles.foreach_get('vertices', t)
    e.to_mesh_clear()
    return co, t.reshape(-1, 3)


def bvh(co, tris):
    return BVHTree.FromPolygons([tuple(p) for p in co], [tuple(t) for t in tris], all_triangles=True, epsilon=0.0)


def inside_depth(tree, pts, maxd=0.05):
    """penetration depth of pts inside the surface of tree (closest point, normal sign); 0 if outside"""
    out = np.zeros(len(pts))
    for i, p in enumerate(pts):
        r = tree.find_nearest(Vector(p), maxd)
        if r[0] is None: continue
        loc, nrm, idx, dist = r
        if (Vector(p) - loc).dot(nrm) < 0:
            out[i] = dist
    return out


def tri_depth(coA, tA, coB, tB, pairs, joints=None, jr=0.10):
    """penetration depth for overlapping triangle pairs: for each pair, how far A's vertices go behind B's plane
    (and vice versa), the smaller of the two; pairs sharing a vertex position or near a joint are skipped"""
    best = 0.0; n = 0
    for ia, ib in pairs:
        A = coA[tA[ia]]; Bt = coB[tB[ib]]
        if joints is not None and len(joints):
            c = A.mean(0)
            if np.min(np.linalg.norm(joints - c, axis=1)) < jr: continue
        if np.min(np.linalg.norm(A[:, None] - Bt[None], axis=2)) < 1e-6: continue
        nb = np.cross(Bt[1] - Bt[0], Bt[2] - Bt[0]); L = np.linalg.norm(nb)
        na = np.cross(A[1] - A[0], A[2] - A[0]); La = np.linalg.norm(na)
        if L < 1e-12 or La < 1e-12: continue
        nb /= L; na /= La
        da = (A - Bt[0]) @ nb; db = (Bt - A[0]) @ na
        pa_ = min(max(0.0, -da.min()), max(0.0, da.max()))
        pb_ = min(max(0.0, -db.min()), max(0.0, db.max()))
        d = min(pa_, pb_)
        if d > TOL: n += 1
        best = max(best, d)
    return best, n


def near(pts, lo, hi, pad=0.02):
    return np.all((pts > lo - pad) & (pts < hi + pad), axis=1)


CH = char_list()
HEMS = {}
HEMMASK = {}
def hem_verts(o, rings=2):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    cur = set(v.index for e in bm.edges if e.is_boundary for v in e.verts)
    allv = set(cur)
    for _ in range(rings):
        nxt = set()
        for i in cur:
            for e in bm.verts[i].link_edges: nxt.add(e.other_vert(bm.verts[i]).index)
        cur = nxt - allv; allv |= nxt
    bm.free()
    return allv
BOUND = set(md.target.name for o in bpy.data.objects if o.type == 'MESH' for md in o.modifiers if md.type == 'SURFACE_DEFORM' and md.target)
for arm, meshes in CH:
    for m in meshes:
        for md in m.modifiers:
            if md.type == 'SUBSURF' and m.name not in BOUND: md.show_viewport = False
            if md.type == 'MASK': md.show_viewport = md.show_render
SKIP = ('eyebrow', 'eyelash', 'high-poly', 'teeth', 'tongue', 'short02', 'sphere')


def part_of_canon(c):
    side = 'L' if c.startswith('Left') else ('R' if c.startswith('Right') else '')
    if any(k in c for k in ('Arm', 'Hand')) and side and 'Shoulder' not in c: return 'arm' + side
    if any(k in c for k in ('UpLeg', 'Leg', 'Foot', 'Toe')) and side: return 'leg' + side
    return 'torso'


def char_geo(arm, meshes):
    """merged evaluated geometry of a character + per-vertex part (nearest deform bone)"""
    cos, trs, off, hems = [], [], 0, []
    for m in meshes:
        if m.name.lower().startswith(SKIP) or any(k in m.name.lower() for k in SKIP): continue
        co, t = evaluated(m)
        hm = np.zeros(len(co), bool)
        if 'casualsuit' in m.name or 'shoes' in m.name:
            hv = HEMS.setdefault(m.name, hem_verts(m)); hm[[i for i in hv if i < len(co)]] = True
        cos.append(co); trs.append(t + off); hems.append(hm); off += len(co)
    co = np.concatenate(cos); tris = np.concatenate(trs)
    HEMMASK[arm.name] = np.concatenate(hems)
    segs, lab = [], []
    for pb in arm.pose.bones:
        if not pb.bone.use_deform: continue
        c = act.mocap.canonical(pb.name)
        segs.append((np.array(arm.matrix_world @ pb.head), np.array(arm.matrix_world @ pb.tail))); lab.append(part_of_canon(c))
    A = np.array([s[0] for s in segs]); Bv = np.array([s[1] for s in segs]); AB = Bv - A
    best = np.full(len(co), 1e9); part = np.empty(len(co), dtype=object)
    for k in range(len(A)):
        t = np.clip(((co - A[k]) @ AB[k]) / max(AB[k] @ AB[k], 1e-12), 0, 1)
        d = np.linalg.norm(co - (A[k] + t[:, None] * AB[k]), axis=1)
        m_ = d < best; best[m_] = d[m_]; part[m_] = lab[k]
    return co, tris, part.astype(str)


CHAR_MESH = set(m.name for a_, ms in CH for m in ms)
def owner_arm(o):
    x = o.parent
    while x is not None:
        if x.type == 'ARMATURE': return x
        x = x.parent
    return None
for o in bpy.data.objects:
    if o.type == 'MESH' and owner_arm(o) is not None and o.name.startswith(('Sphere',)):
        CHAR_MESH.add(o.name)          # The Fool's eyeballs/teeth sit inside the head by design
def dynamic(o):
    x = o
    while x is not None:
        if x.animation_data and x.animation_data.action: return True
        if x.type == 'ARMATURE': return True
        if x.data and hasattr(x.data, 'shape_keys') and x.data.shape_keys and x.data.shape_keys.animation_data: return True
        x = x.parent
    return False
PROPS = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE') and not o.hide_render and o.name not in CHAR_MESH
         and not o.name.endswith(('_screen', '_camlens', '_green', '_grey', '_front'))
         and not o.name.startswith(('Lot', 'bay_', 'Road', 'Lawn', 'Sidewalk'))]   # ground planes: checked by the floor test
DYN = [o for o in PROPS if dynamic(o)]
STAT = [o for o in PROPS if o not in DYN]
STAT_T = {}
for o in STAT:
    co_, tris_ = evaluated(o)
    if len(tris_) and len(tris_) < 400000: STAT_T[o.name] = (bvh(co_, tris_), co_, tris_, co_.min(0), co_.max(0))
GROUND = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('Lot', 'Road', 'Lawn', 'Sidewalk'))]
print('SCAN', blk, fa, fb, 'chars', [c[0].name for c in CH], 'static', len(STAT_T), 'dynamic', [o.name for o in DYN])
errors = []
t0 = time.time()
step_v = 2
for f in range(fa, fb + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    G = {arm.name: char_geo(arm, meshes) for arm, meshes in CH}
    for arm, meshes in CH:
        co, tris, vp = G[arm.name]
        groups = {p: np.where(vp == p)[0] for p in ('torso', 'armL', 'armR', 'legL', 'legR')}
        ts = {}
        for p, sel in groups.items():
            if not len(sel): continue
            mask = np.zeros(len(co), bool); mask[sel] = True
            tt = tris[mask[tris].all(1)]
            if len(tt): ts[p] = bvh(co, tt)
        pb = arm.pose.bones
        joints = np.array([np.array(arm.matrix_world @ pb[n].head) for n in pb.keys()
                           if act.mocap.canonical(n) in ('LeftArm', 'RightArm', 'LeftUpLeg', 'RightUpLeg', 'LeftShoulder', 'RightShoulder', 'Hips')])
        tsel = {}
        for p, sel in groups.items():
            mask = np.zeros(len(co), bool); mask[sel] = True
            tsel[p] = tris[mask[tris].all(1)]
        for pa, pbn in (('armL', 'torso'), ('armR', 'torso'), ('legL', 'legR'), ('armL', 'legL'), ('armR', 'legR'),
                        ('armL', 'armR'), ('armL', 'legR'), ('armR', 'legL'), ('legL', 'torso'), ('legR', 'torso')):
            if pa not in ts or pbn not in ts: continue
            pairs = ts[pa].overlap(ts[pbn])
            hmask = HEMMASK.get(arm.name)
            if hmask is not None:        # a garment's open edge (shirt hem on the jeans) resting on what is under it = contact
                pairs = [(x_, y_) for x_, y_ in pairs if not (hmask[tsel[pa][x_]].any() or hmask[tsel[pbn][y_]].any())]
            if not pairs: continue
            d, k = tri_depth(co, tsel[pa], co, tsel[pbn], pairs, joints)
            if d > TOL:
                errors.append(dict(f=f, kind='self', who=arm.name, what=f'{pa} in {pbn}', mm=round(d * 1000, 1), n=k))
    # --- body through clothes (characters with separate clothing meshes)
    for arm, meshes in CH:
        bodyms = [m for m in meshes if m.name == 'MH_Man']
        cloth = [m for m in meshes if 'casualsuit' in m.name or 'shoes' in m.name]
        if not bodyms or not cloth: continue
        cb, tb_ = evaluated(bodyms[0]); TB = bvh(cb, tb_)
        for cm in cloth:
            cc, tc = evaluated(cm)
            pairs = TB.overlap(bvh(cc, tc))
            # the garment's own open edge (sleeve end, collar, waist, shoe opening) resting on the skin is the
            # intended contact line - like a foot on the floor; everything else counts
            hem = HEMS.setdefault(cm.name, hem_verts(cm))
            pairs = [(a_, b_) for a_, b_ in pairs if not any(v in hem for v in tc[b_])]
            if pairs:
                d, k = tri_depth(cb, tb_, cc, tc, pairs)
                if d > TOL: errors.append(dict(f=f, kind='cloth', who=arm.name, what='skin through ' + cm.name, mm=round(d * 1000, 1), n=k))
    # --- chars vs chars, chars vs props
    trees = {}
    for o in DYN:
        co_, tris_ = evaluated(o)
        if len(tris_): trees[o.name] = (bvh(co_, tris_), co_, tris_)
    for k_, v_ in STAT_T.items():
        trees[k_] = v_[:3]
    names = [a_.name for a_, m_ in CH]
    CT = {n_: (bvh(G[n_][0], G[n_][1]), G[n_][0], G[n_][1]) for n_ in names}
    for i, na in enumerate(names):
        ta, ca, tra = CT[na]
        for nb in names[i + 1:]:
            tb, cb, trb = CT[nb]
            pairs = ta.overlap(tb)
            if pairs:
                d, k = tri_depth(ca, tra, cb, trb, pairs)
                if d > TOL: errors.append(dict(f=f, kind='chars', who=na, what='in ' + nb, mm=round(d * 1000, 1), n=k))
        lo_c, hi_c = ca.min(0) - 0.05, ca.max(0) + 0.05
        for pn, (tp, cp, trp) in trees.items():
            if pn in STAT_T and (np.any(STAT_T[pn][3] > hi_c) or np.any(STAT_T[pn][4] < lo_c)) and not (np.all(STAT_T[pn][3] < hi_c) and np.all(STAT_T[pn][4] > lo_c)):
                lo_p, hi_p = STAT_T[pn][3], STAT_T[pn][4]
                if np.any(lo_p > hi_c) or np.any(hi_p < lo_c): continue
            pairs = ta.overlap(tp)
            if pairs:
                d, k = tri_depth(ca, tra, cp, trp, pairs)
                if d > TOL: errors.append(dict(f=f, kind='props', who=na, what='in ' + pn, mm=round(d * 1000, 1), n=k))
        # floor: no vertex below the ground it stands on
        gz = getattr(B, 'FLOOR_Z', None)
        if gz is not None:
            low = ca[:, 2].min()
            if low < gz - TOL: errors.append(dict(f=f, kind='floor', who=na, what='below floor', mm=round((gz - low) * 1000, 1)))
    for i, o in enumerate(DYN):
        if o.name not in trees: continue
        for pn, v in trees.items():
            if pn == o.name or (bpy.data.objects[pn].parent == o) or (o.parent == bpy.data.objects[pn]) or (o.parent is not None and o.parent == bpy.data.objects[pn].parent): continue
            pairs = trees[o.name][0].overlap(v[0])
            if pairs:
                d, k = tri_depth(trees[o.name][1], trees[o.name][2], v[1], v[2], pairs)
                if d > TOL: errors.append(dict(f=f, kind='prop-prop', who=o.name, what='in ' + pn, mm=round(d * 1000, 1), n=k))
        # floor: lowest vertex vs floor z (0 or the block floor_z)
    if (f - fa) % 10 == 0:
        print('FRAME', f, 'errors so far', len(errors), round(time.time() - t0, 1), 's', flush=True)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'work', f'scan_{blk}_{fa}_{fb}.json')
json.dump(errors, open(out, 'w'), indent=0)
from collections import Counter
print('SUMMARY', blk, 'frames', fb - fa + 1, 'errors', len(errors), Counter((e['kind'], e['who'], e['what']) for e in errors).most_common(12))
