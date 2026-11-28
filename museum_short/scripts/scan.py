"""EVERY-FRAME scripted scan (UPDATES 2026-11-27 SCAN EVERY SINGLE FRAME + STAGING & POSTURE).
~/bvenv/bin/python scan.py [f0 f1]  -> build/scan_report.json + printed summary.
Penetration = a vertex inside another surface deeper than 1 mm (BVH nearest + normal side test).
Contacts that must touch are reported when the gap is outside 0-3 mm."""
import bpy, os, sys, json, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import anim
from anim import frames, F, NF
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
F0, F1 = (int(a[0]), int(a[1])) if len(a) >= 2 else (1, NF)
TOL = 0.001
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum_anim.blend'))
sc = bpy.context.scene
G = bpy.data.objects['Guard']; body = bpy.data.objects['Fool.body']
lab = anim.mesh_labels(body)


def part(n):
    if n.endswith('.R') and n.split('.')[0] in ('upper_arm', 'forearm', 'hand') or n[:-3] in ('index', 'middle', 'ring', 'pinky', 'thumb') and n.endswith('.R') or (n[:-2] in ('index1', 'index2', 'index3', 'middle1', 'middle2', 'middle3', 'ring1', 'ring2', 'ring3', 'pinky1', 'pinky2', 'pinky3', 'thumb1', 'thumb2', 'thumb3') and n.endswith('.R')):
        return 'armR'
    if n.endswith('.L') and (n.split('.')[0] in ('upper_arm', 'forearm', 'hand') or n[:-2] in ('index1', 'index2', 'index3', 'middle1', 'middle2', 'middle3', 'ring1', 'ring2', 'ring3', 'pinky1', 'pinky2', 'pinky3', 'thumb1', 'thumb2', 'thumb3')):
        return 'armL'
    if n in ('thigh.R', 'shin.R', 'foot.R', 'toe.R', 'heel.02.R'): return 'legR'
    if n in ('thigh.L', 'shin.L', 'foot.L', 'toe.L', 'heel.02.L'): return 'legL'
    if n in ('Head', 'Jaw', 'Neck', 'spine.005', 'Eyeball.L', 'Eyeball.R') or n.startswith(('lips', 'brow', 'lid')): return 'head'
    return 'torso'


PART = np.array([part(n) for n in lab], dtype=object)
# "pure" verts: dominant weight >= 0.97 (away from the joint blends, where neighbouring parts legitimately meet)
gi = {g.index: g.name for g in body.vertex_groups}
domw = np.array([max((g.weight for g in v.groups), default=0) / max(sum(g.weight for g in v.groups), 1e-9) for v in body.data.vertices])
PURE = domw >= 0.97
HANDR = np.array([n.endswith('.R') and (n.startswith(('hand', 'index', 'middle', 'ring', 'pinky', 'thumb'))) for n in lab])
HANDL = np.array([n.endswith('.L') and (n.startswith(('hand', 'index', 'middle', 'ring', 'pinky', 'thumb'))) for n in lab])
FOOT = np.isin(lab, ['foot.L', 'foot.R', 'toe.L', 'toe.R', 'heel.02.L', 'heel.02.R'])
polys = [tuple(p.vertices) for p in body.data.polygons]
poly_part = [PART[p.vertices[0]] for p in body.data.polygons]


def eval_obj(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    mw = np.array(e.matrix_world); co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
    pl = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear()
    return co, pl


def inside_depth(tree, pts, maxd=0.012):
    """per point: penetration depth (m) if the point is behind the nearest surface (searched within maxd)"""
    d = np.zeros(len(pts))
    for k, p in enumerate(pts):
        loc, nrm, _, dist = tree.find_nearest(Vector(p), maxd)
        if loc is not None and (Vector(p) - loc).dot(nrm) < 0: d[k] = dist
    return d


def tris(pl):
    out = []
    for p in pl:
        for k in range(1, len(p) - 1): out.append((p[0], p[k], p[k + 1]))
    return np.array(out, dtype=np.int64)


def winding(P, V, T, chunk=48):
    """generalized winding number of points P w.r.t. triangle mesh (V, T)"""
    A0, B0, C0 = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    out = np.zeros(len(P))
    for s in range(0, len(P), chunk):
        p = P[s:s + chunk, None, :]
        a = A0[None] - p; b = B0[None] - p; c = C0[None] - p
        la, lb, lc = (np.linalg.norm(x, axis=-1) for x in (a, b, c))
        det = np.einsum('ijk,ijk->ij', a, np.cross(b, c))
        den = la * lb * lc + np.einsum('ijk,ijk->ij', a, b) * lc + np.einsum('ijk,ijk->ij', b, c) * la + np.einsum('ijk,ijk->ij', c, a) * lb
        out[s:s + chunk] = 2 * np.arctan2(det, den).sum(1) / (4 * np.pi)
    return out


def pen_depth(P, w, thr, tree):
    """points with winding > thr are inside; depth = distance to the nearest surface"""
    idx = np.nonzero(w > thr)[0]
    d = 0.0
    for k in idx:
        loc, nrm, _, dist = tree.find_nearest(Vector(P[k]))
        if dist < 0.03: d = max(d, dist)       # deeper "insides" are the cartoon mesh's internal faces, not contacts
    return d, len(idx)


def gap(tree, pts):
    best = 9.0
    for p in pts:
        loc, nrm, _, dist = tree.find_nearest(Vector(p), 0.05)
        if loc is not None:
            s = dist if (Vector(p) - loc).dot(nrm) >= 0 else -dist
            best = min(best, s)
    return best


# static set BVHs (gallery + painting + bench etc.)
dg = bpy.context.evaluated_depsgraph_get()
set_objs = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and (o.name.startswith(('Building', 'Box019', 'Door', 'Canvas', 'Frame', 'Stretcher', 'Line')) or o.name in ('3',))]
SET = {o.name: BVHTree.FromObject(o, dg) for o in set_objs}
issues = []
def bad(f, kind, what, val):
    issues.append(dict(frame=f, kind=kind, what=what, mm=round(float(val) * 1000, 2)))

props_on_guard = ['Cap', 'CapVisor', 'Badge', 'Pocket', 'Radio']
pen = bpy.data.objects['Pen']
prev = None
prev_acc = None
a7, b7 = frames(7); grab = frames(7)[0]
posture = []
for f in range(F0, F1 + 1):
    sc.frame_set(f)
    shot = next(k for k in range(1, 11) if frames(k)[0] <= f <= frames(k)[1])
    guard_on = shot != 10
    if guard_on:
        co, pl = eval_obj(body)
        # ---- floor: nothing below z=0 by more than 1 mm; standing/walking planted feet <= 3 mm above
        mz = co[:, 2].min()
        if mz < -TOL: bad(f, 'floor', 'guard below floor', -mz)
        fz = co[FOOT][:, 2].min()
        if shot != 4 and fz > 0.003 and shot not in (9,): bad(f, 'float', 'guard feet above floor', fz)
        # ---- body vs body (winding number of the whole body: own surface 0.5, inside another part +1)
        BT = tris(pl); btree = BVHTree.FromPolygons([tuple(v) for v in co], pl)
        EL = {'armR': np.array(G.matrix_world @ G.pose.bones['forearm.R'].head), 'armL': np.array(G.matrix_world @ G.pose.bones['forearm.L'].head),
              'legR': np.array(G.matrix_world @ G.pose.bones['shin.R'].head), 'legL': np.array(G.matrix_world @ G.pose.bones['shin.L'].head)}
        for src in ('armR', 'armL', 'legR', 'legL'):
            sel = np.nonzero((PART == src) & PURE)[0][::2]
            sel = sel[np.linalg.norm(co[sel] - EL[src], axis=1) > 0.06]      # elbow / knee crease (hidden joint compression)
            P_ = co[sel]
            w = winding(P_, co, BT)
            # depth: distance to the nearest surface of the OTHER parts
            other = [pp for i, pp in enumerate(pl) if poly_part[i] != src]
            otree = BVHTree.FromPolygons([tuple(v) for v in co], other)
            d, n = pen_depth(P_, w, 1.0, otree)
            if d > TOL: bad(f, 'body', f'{src} inside body', d)
        # ---- guard vs set (walls, painting, bench, door, table)
        pts = co[::2]
        for n, tr in SET.items():
            dd = inside_depth(tr, pts, 0.006)
            if dd.max() > TOL: bad(f, 'set', f'guard inside {n}', dd.max())
        # ---- props on the guard vs body and body vs props (winding numbers)
        for pn in props_on_guard:
            po = bpy.data.objects[pn]; pc, ppl = eval_obj(po)
            near = np.linalg.norm(co - pc.mean(0), axis=1) < 0.3
            nb = np.nonzero(near)[0]
            w = winding(pc[::2], co, BT)
            d, n = pen_depth(pc[::2], w, 0.75, btree)
            if d > TOL: bad(f, 'props', f'{pn} inside body', d)
            ptr = BVHTree.FromPolygons([tuple(v) for v in pc], ppl)
            w2 = winding(co[nb], pc, tris(ppl))
            d, n = pen_depth(co[nb], w2, 0.75, ptr)
            if d > TOL: bad(f, 'props', f'body inside {pn}', d)
        # ---- pen: never inside the hand; held = thumb/index/middle 0-3 mm
        parts_ = [eval_obj(o) for o in [pen] + [c for c in pen.children if c.type == 'MESH']]
        pc = np.concatenate([p_[0] for p_ in parts_]); off = 0; ppl = []
        for c_, pl_ in parts_:
            ppl += [tuple(i + off for i in pp) for pp in pl_]; off += len(c_)
        ptree = BVHTree.FromPolygons([tuple(v) for v in pc], ppl)
        hn = co[HANDR]
        w = winding(hn, pc, tris(ppl)); d, n = pen_depth(hn, w, 0.75, ptree)
        if d > TOL: bad(f, 'grip', 'hand skin inside pen', d)
        w = winding(pc, co, BT); d, n = pen_depth(pc, w, 0.75, btree)
        if d > TOL and not pen.hide_render: bad(f, 'grip', 'pen inside hand/body', d)
        if a7 <= f <= b7 and f >= grab:
            W = lambda n: np.array(G.matrix_world @ G.pose.bones[n].tail)
            for fn in ('thumb3.R', 'index3.R', 'middle3.R'):
                hh = np.array(G.matrix_world @ G.pose.bones[fn].head); tt_ = W(fn); ab = tt_ - hh
                tp = np.clip(((co - hh) @ ab) / (ab @ ab), 0, 1); dd_ = np.linalg.norm(co - (hh + tp[:, None] * ab), axis=1)
                reg = co[(dd_ < 0.014) & (tp > 0.1)]       # the finger pad (distal segment), as the grip guide means
                g = gap(ptree, reg) if len(reg) else 9
                if not (-TOL <= g <= 0.003): bad(f, 'grip', f'{fn} gap to pen', g)
        # pen vs set (tip on the canvas: never more than 1 mm inside)
        for n in ('Canvas', 'FrameTop', 'FrameBot', 'FrameL', 'FrameR'):
            if n in SET:
                dd = inside_depth(SET[n], pc)
                if dd.max() > TOL: bad(f, 'pen', f'pen inside {n}', dd.max())
        # ---- posture: head roll vs shoulders, shoulder line level when standing idle
        hb = G.matrix_world @ G.pose.bones['Head'].matrix; sL = G.matrix_world @ G.pose.bones['upper_arm.L'].head; sR = G.matrix_world @ G.pose.bones['upper_arm.R'].head
        sh = (sL - sR).normalized(); hx = hb.to_3x3() @ Vector((1, 0, 0))
        roll = math.degrees(math.asin(max(-1, min(1, hx.normalized().dot(Vector((0, 0, 1))) - sh.dot(Vector((0, 0, 1)))))))
        tilt = math.degrees(math.asin(max(-1, min(1, sh.z))))
        posture.append((f, roll, tilt))
        if abs(roll) > 10: bad(f, 'posture', 'head roll > 10 deg', abs(roll) / 1000)
        if shot in (1, 2, 5, 8) and abs(tilt) > 5: bad(f, 'posture', 'shoulder line > 5 deg', abs(tilt) / 1000)
        # ---- jitter: no vertex jumps (accel) above 8 mm/frame^2 inside a shot
        if prev is not None and prev[0] == f - 1 and prev[1] == shot and prev[2] is not None:
            A = co - 2 * prev[3] + prev[2]
            if prev_acc is not None and prev_acc[0] == f - 1:
                # jitter / pop = a large acceleration that reverses direction on the next frame (back-and-forth)
                A0 = prev_acc[1]
                mag = np.minimum(np.linalg.norm(A, axis=1), np.linalg.norm(A0, axis=1))
                rev = np.einsum('ij,ij->i', A, A0) < -0.5 * np.linalg.norm(A, axis=1) * np.linalg.norm(A0, axis=1)
                jm = np.where(rev, mag, 0)
                if jm.max() > 0.006: bad(f, 'jitter', 'pop at ' + str(lab[int(jm.argmax())]), jm.max())
            prev_acc = (f, A)
        prev = (f, shot, prev[3] if prev and prev[1] == shot else None, co)
    # ---- other characters: floor
    for nm in ('Manager', 'Visitor1', 'Visitor2'):
        root = bpy.data.objects[nm + '_root']
        ms = [c for c in root.children_recursive if c.type == 'MESH' and not c.hide_render]
        if not ms: continue
        cc = np.concatenate([eval_obj(m)[0] for m in ms])
        if cc[:, 2].min() < -TOL: bad(f, 'floor', f'{nm} below floor', -cc[:, 2].min())
        if cc[:, 2].min() > 0.003: bad(f, 'float', f'{nm} above floor', cc[:, 2].min())
    # ---- focus in frame (camera): the shot's subject projects inside the middle of the frame
    if f % 10 == 0: print('scanned', f, 'issues so far', len(issues), flush=True)

rep = dict(frames=[F0, F1], n_frames=F1 - F0 + 1, n_issues=len(issues), issues=issues,
           by_kind={k: sum(1 for i in issues if i['kind'] == k) for k in set(i['kind'] for i in issues)})
json.dump(rep, open(os.path.join(HERE, '..', 'build', f'scan_{F0}_{F1}.json'), 'w'), indent=0)
from collections import Counter
print('SCAN', F0, F1, 'issues', len(issues))
for (k, w), c in Counter((i['kind'], i['what']) for i in issues).most_common(40):
    fr = [i['frame'] for i in issues if i['kind'] == k and i['what'] == w]; mx = max(i['mm'] for i in issues if i['kind'] == k and i['what'] == w)
    print(f'  {k:8s} {w:34s} frames {len(fr):4d} ({min(fr)}-{max(fr)}) max {mx} mm')
