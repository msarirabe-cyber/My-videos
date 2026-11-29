"""scripted checks for beat_1112.py (run with: beat_1112.py -- --check)
- mocap.check (floor, joints, self-intersection, props) for both medics + the 3 watchers
- body-to-body: min vertex distance medic <-> idiot, medic <-> medic, everyone <-> watchers (every frame)
- idiot + bucket vs the gurney (no vertex inside the pad/rails), bucket bottom resting on the deck
- hands on the bucket rim every frame of the hold (distance hand verts -> rim)
- ambulance: wheels touching the road, gurney wheels on the cabin floor"""
import bpy, numpy as np
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import mocap, handpose as hp
import closeups as cu


def pts(objs):
    v = [o for o in objs if not o.hide_render]
    return cu.body_pts(v) if v else np.zeros((0, 3))


def closest(A_objs, B_objs):
    best = (9, None, None)
    for oa in A_objs:
        for ob in B_objs:
            d = min_dist(pts([oa]), pts([ob]), step=2)
            if d < best[0]:
                best = (d, oa.name, ob.name)
    return best


def kd(P):
    t = KDTree(len(P))
    for i, p in enumerate(P):
        t.insert(p, i)
    t.balance(); return t


def min_dist(A, B, step=3):
    if len(A) == 0 or len(B) == 0:
        return 9.0
    t = kd(B); return min(t.find(Vector(p))[2] for p in A[::step])


def inside(P, objs):
    dg = bpy.context.evaluated_depsgraph_get(); n = 0; worst = 0.0
    for o in objs:
        e = o.evaluated_get(dg); tr = BVHTree.FromObject(e, dg)
        mw = np.array(e.matrix_world); mwi = np.linalg.inv(mw)
        lo, hi = hp_bounds(o)
        Q = P[np.all((P > lo) & (P < hi), axis=1)]
        for q in Q:
            d = hp._signed(tr, mwi, mw, q)
            if d < -0.002:
                n += 1; worst = min(worst, d)
    return n, worst


def hp_bounds(o):
    import props
    W = props._world_pts(o); return W.min(0) - 0.01, W.max(0) + 0.01


def wtree(objs):
    dg = bpy.context.evaluated_depsgraph_get(); vs = []; ps = []
    for o in objs:
        if o.hide_render:
            continue
        eo = o.evaluated_get(dg); me = eo.to_mesh(); mw = eo.matrix_world; n0 = len(vs)
        vs += [mw @ v.co for v in me.vertices]; ps += [tuple(i + n0 for i in p.vertices) for p in me.polygons]
        eo.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps) if ps else None


def ov(a, b):
    return len(a.overlap(b)) if a and b else 0


def run_overlap(g):
    scn = g['scn']; F0, F1, FWIPE = g['F0'], g['F1'], g['FWIPE']
    a, _ = g['IDI']; MED = g['MED']; WATCH = g['WATCH']; seat = g['seat']
    chains = g['lower']; gobjs = g['gobjs']
    tot = {}
    for f in range(F0, F1 + 1):
        scn.frame_set(f)
        I = wtree(a[2]); S = wtree([seat] + [o for o in seat.children if o.type == 'MESH']); C = wtree(chains); G = wtree(gobjs)
        r = {'idiot-chain': ov(I, C), 'idiot-gurney': ov(I, G)}
        if f < FWIPE:
            A = wtree(MED['A'][2]); B = wtree(MED['B'][2])
            r.update({'medA-idiot': ov(A, I), 'medB-idiot': ov(B, I), 'medA-medB': ov(A, B),
                      'medA-bucket': ov(A, S), 'medB-bucket': ov(B, S), 'medics-gurney': ov(A, G) + ov(B, G)})
        if f % 3 == 0:
            W = [wtree(X[2]) for X in WATCH]
            r['watchers'] = ov(W[0], W[1]) + ov(W[1], W[2]) + ov(W[0], W[2])
        for k, v in r.items():
            if v:
                tot.setdefault(k, []).append(f)
    print('OVERLAP frames-with-overlap per pair:')
    for k, v in tot.items():
        print('  ', k, len(v), v[:12])
    print('OVERLAP pairs clean except above; frames scanned', F1 - F0 + 1)


def run(g):
    scn = g['scn']; F0, F1, FWIPE = g['F0'], g['F1'], g['FWIPE']
    a, ires = g['IDI']; MED = g['MED']; WATCH = g['WATCH']; seat = g['seat']; gobjs = g['gobjs']
    errors = []
    # 1. mocap.check (medics: unhide for the check - they are hidden after the time jump)
    for k, (root, arm, meshes, res) in MED.items():
        for o in meshes + [arm]:
            if o.animation_data and o.animation_data.action:
                for fc in list(o.animation_data.action.fcurves):
                    if fc.data_path.startswith('hide'):
                        o.animation_data.action.fcurves.remove(fc)
            o.hide_render = False; o.hide_viewport = False
    for name, (root, arm, meshes, res) in list(MED.items()):
        rep = mocap.check(arm, res, obstacles=[], every=3, verbose=False)
        bad = {k: v for k, v in rep.items() if k in ('self', 'joints') and v}
        print('SELF', name, rep['self'])
        print('MOCAP medic', name, 'floor', len(rep['floor']), 'self', list(rep['self'].keys()), 'joints', list(rep['joints'].keys()))
        if rep['floor'] or rep['self'] or rep['joints']:
            errors.append(('mocap', name, rep['floor'][:5], list(rep['self'].keys()), list(rep['joints'].keys())))
    for i, (root, arm, meshes, res) in enumerate(WATCH):
        rep = mocap.check(arm, res, obstacles=[], every=5, verbose=False)
        print('MOCAP watcher', i, 'floor', len(rep['floor']), 'self', list(rep['self'].keys()), 'joints', list(rep['joints'].keys()), 'slide', rep['slide_cm'])
        if rep['floor'] or rep['self'] or rep['joints']:
            errors.append(('mocap watcher', i))
    # 2-4 per frame
    idi = [o for o in a[2]]
    for f in range(F0, F1 + 1, 2):
        scn.frame_set(f)
        PI = pts(idi)
        if f < FWIPE:
            for k in MED:
                for o in MED[k][2]:
                    o.hide_render = False
            PA = pts(MED['A'][2]); PB = pts(MED['B'][2])
            dAI = min_dist(PA, PI); dBI = min_dist(PB, PI); dAB = min_dist(PA, PB)
            # medic bodies vs gurney + bucket (hands excluded: they hold the rim)
            nG, wG = inside(np.concatenate([PA, PB]), gobjs)
            nS, wS = inside(np.concatenate([PI]), gobjs)
            hands = []
            for k in ('A', 'B'):
                T = MED[k][3].T
                for sd in ('Left', 'Right'):
                    hpw = mocap.target_fk(T, MED[k][3].M[f - F0:f - F0 + 1], MED[k][3].hips[f - F0:f - F0 + 1])[0][T.j(sd + 'Hand')]
                    hands.append(hpw)
            nH, wH = inside(np.concatenate([PA, PB]), [seat])
            line = f'F{f} medA-idiot {dAI*100:.1f}cm medB-idiot {dBI*100:.1f}cm A-B {dAB*100:.1f}cm medics-in-gurney {nG} idiot-in-gurney {nS} ({wS*100:.1f}cm) medics-in-bucket {nH} ({wH*100:.1f}cm)'
            print(line)
            if f == F0 + 20:
                print('  CLOSEST A-idiot', closest(MED['A'][2], idi), 'A-B', closest(MED['A'][2], MED['B'][2]))
            if f + 2 >= FWIPE:
                for k in MED:
                    for o in MED[k][2]:
                        o.hide_render = True
            if dAI < 0.004 or dBI < 0.004 or dAB < 0.15 or nG or nS or nH:
                errors.append(line)
        else:
            nS, wS = inside(PI, gobjs)
            if nS:
                errors.append(f'F{f} idiot-in-gurney {nS}')
        # watchers vs everybody
        PW = [pts(X[2]) for X in WATCH]
        for i in range(len(PW)):
            for j in range(i + 1, len(PW)):
                d = min_dist(PW[i], PW[j], step=6)
                if d < 0.15:
                    errors.append(f'F{f} watchers {i}-{j} {d:.2f}')
        if f < FWIPE:
            for i in range(len(PW)):
                for M in (PI, pts(MED['A'][2]), pts(MED['B'][2])):
                    d = min_dist(PW[i], M, step=6)
                    if d < 0.15:
                        errors.append(f'F{f} watcher {i} too close {d:.2f}')
    # 5. ambulance wheels on the road
    for f in (F0, (F0 + F1) // 2, F1):
        scn.frame_set(f)
        for hub in g['wheels']:
            P = pts(list(hub.children))
            print('WHEEL', f, hub.name, 'bottom z', round(float(P[:, 2].min()), 3))
    scn.frame_set(F1)
    gw = pts(gobjs)
    print('GURNEY inside bottom', round(float(gw[:, 2].min()), 3), 'floor', round(g['FLOOR'], 3))
    print('ERRORS', len(errors))
    for e in errors[:40]:
        print('  ', e)


def run_detail(g, f):
    """per-object overlap breakdown at one frame"""
    scn = g['scn']; scn.frame_set(f)
    a, _ = g['IDI']; MED = g['MED']; seat = g['seat']; chains = g['lower']
    S = [seat] + [o for o in seat.children if o.type == 'MESH']
    def rows(A, B, tag):
        for oa in A:
            ta = wtree([oa])
            for ob in B:
                n = ov(ta, wtree([ob]))
                if n:
                    print('DETAIL', f, tag, oa.name, 'x', ob.name, n)
    rows(a[2], chains, 'idiot-chain')
    for k in MED:
        rows(MED[k][2], a[2], f'med{k}-idiot')
        rows(MED[k][2], S, f'med{k}-bucket')


def run_self(g, f):
    """idiot: forearm+hand faces vs Spine* (torso) faces, faces labelled by dominant bone; pairs sharing a vertex ignored"""
    scn = g['scn']; scn.frame_set(f)
    a, _ = g['IDI']
    dg = bpy.context.evaluated_depsgraph_get()
    V = []; P = []; lab = []
    for o in a[2]:
        if o.hide_render or o.type != 'MESH':
            continue
        names = {vg.index: vg.name for vg in o.vertex_groups}
        dom = []
        for v in o.data.vertices:
            gbest = max(v.groups, key=lambda x: x.weight, default=None)
            dom.append(names.get(gbest.group, '') if gbest else '')
        eo = o.evaluated_get(dg); me = eo.to_mesh(); mw = eo.matrix_world; n0 = len(V)
        if len(me.vertices) != len(dom):
            eo.to_mesh_clear(); continue
        V += [mw @ v.co for v in me.vertices]
        for p in me.polygons:
            P.append(tuple(i + n0 for i in p.vertices))
            from collections import Counter
            lab.append(Counter(dom[i] for i in p.vertices).most_common(1)[0][0])
        eo.to_mesh_clear()
    arm_idx = [i for i, l in enumerate(lab) if any(k in l for k in ('ForeArm', 'Hand'))]
    tor_idx = [i for i, l in enumerate(lab) if 'Spine' in l]
    A = BVHTree.FromPolygons(V, [P[i] for i in arm_idx]); B = BVHTree.FromPolygons(V, [P[i] for i in tor_idx])
    pairs = [(arm_idx[i], tor_idx[j]) for i, j in A.overlap(B)]
    pairs = [(i, j) for i, j in pairs if not set(P[i]) & set(P[j])]
    by = {}
    for i, j in pairs:
        k = (lab[i], lab[j]); by[k] = by.get(k, 0) + 1
    print('SELF forearm/hand vs torso overlaps', len(pairs), by)


def run_conf(g):
    """confetti pieces on his body vs every surface (his meshes, gel, bucket, chains): BVH overlap per piece, every frame"""
    scn = g['scn']; a, _ = g['IDI']; seat = g['seat']
    body = [o for o in g['CONF'] if o.parent == a[1]]
    surf = [o for o in a[2] + g['gel'] + [seat] + list(seat.children) + g['lower'] if o.type == 'MESH']
    bad = {}
    for f in range(g['F0'], g['F1'] + 1):
        scn.frame_set(f); S = wtree(surf)
        for o in body:
            n = ov(wtree([o]), S)
            if n:
                bad.setdefault(o.name, []).append(f)
    print('CONF body pieces', len(body), 'pieces-with-overlap', len(bad), {k: (len(v), v[:4]) for k, v in bad.items()})


def conf_gaps(g):
    """min distance (mm) from each body confetti piece's vertices to the nearest surface, at F0 and F1"""
    scn = g['scn']; a, _ = g['IDI']; seat = g['seat']
    body = [o for o in g['CONF'] if o.parent == a[1]]
    surf = [o for o in a[2] + g['gel'] + [seat] + list(seat.children) + g['lower'] if o.type == 'MESH']
    for f in (g['F0'], g['F1']):
        scn.frame_set(f); S = wtree(surf); out = {}
        for o in body:
            mw = o.matrix_world
            out[o.name] = round(min((mw @ v.co - S.find_nearest(mw @ v.co)[0]).length for v in o.data.vertices) * 1000, 2)
        print('CONFGAP', f, 'min', min(out.values()), 'max', max(out.values()), {k: v for k, v in out.items() if v > 1.5 or v < 1.0})
