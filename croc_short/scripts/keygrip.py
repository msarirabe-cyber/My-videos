"""Keys grip for the Rocketbox mom: keys placed in the hand, then each finger closes until it touches (0-3 mm, no overlap).
fit_grip(rig, body, keys, side) -> (key basis matrix relative to the hand bone, {finger: curl weight}, report)"""
import bpy, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

FIST = {1: 72, 2: 88, 3: 55}; THUMB = {1: 30, 2: 40, 3: 35}
FINGERS = ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')


def curl_axes(rig, side):
    W = rig.matrix_world; B = rig.data.bones
    h = W @ B[side + 'Hand'].head_local; i1 = W @ B[side + 'HandIndex1'].head_local; p1 = W @ B[side + 'HandPinky1'].head_local
    n = (i1 - h).cross(p1 - h).normalized() * (1 if side == 'Left' else -1)       # back of the hand (mocap.py)
    out = {}
    for Fg in FINGERS:
        d = None
        for k in (1, 2, 3):
            b = B.get(f'{side}Hand{Fg}{k}')
            if b is None: continue
            c = B.get(f'{side}Hand{Fg}{k + 1}')
            if c is not None: d = (W @ c.head_local - W @ b.head_local).normalized()
            elif d is None: d = (W @ b.tail_local - W @ b.head_local).normalized()
            if Fg == 'Thumb':      # the thumb wraps across, towards the middle finger's middle joint
                tgt = W @ B[side + 'HandMiddle2'].head_local
                ax = d.cross(tgt - W @ b.head_local).normalized()
            else:
                ax = n.cross(d).normalized()
            out[b.name] = ((W @ b.matrix_local).to_3x3().normalized().inverted() @ ax).normalized()
    return out


def set_finger(rig, axes, side, Fg, w):
    tab = THUMB if Fg == 'Thumb' else FIST
    for k, ang in tab.items():
        pb = rig.pose.bones.get(f'{side}Hand{Fg}{k}')
        if pb is None: continue
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(axes[pb.name], math.radians(ang * w))


def hand_frame(rig, side):
    """posed world frame of the hand: fw (to the knuckles), palm (palm side), t (pinky -> thumb), knuckle point"""
    W = rig.matrix_world; pb = lambda n: rig.pose.bones[n]
    h = W @ pb(side + 'Hand').head; m1 = W @ pb(side + 'HandMiddle1').head
    i1 = W @ pb(side + 'HandIndex1').head; p1 = W @ pb(side + 'HandPinky1').head
    fw = (m1 - h).normalized()
    back = (i1 - h).cross(p1 - h).normalized() * (1 if side == 'Left' else -1)
    t = (i1 - p1); t = (t - fw * t.dot(fw)).normalized()
    palm = -back; palm = (palm - fw * palm.dot(fw) - t * palm.dot(t)).normalized()
    return fw, palm, t, m1, h


def _mesh_world(ob):
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); me = e.to_mesh()
    V = [ob.matrix_world @ v.co for v in me.vertices]; P = [list(p.vertices) for p in me.polygons]
    e.to_mesh_clear(); return V, P


def finger_vertices(body, side):
    vg = {g.index: g.name for g in body.vertex_groups}; out = {}
    for v in body.data.vertices:
        if not v.groups: continue
        g = max(v.groups, key=lambda x: x.weight); nm = vg.get(g.group, '')
        for Fg in FINGERS:
            if nm.startswith(side + 'Hand' + Fg): out.setdefault(Fg, []).append(v.index)
    return out


def _tree_of(V, P, vids):
    vs = set(vids)
    polys = [pl for pl in P if any(i in vs for i in pl)]
    used = sorted({i for pl in polys for i in pl}); m = {i: k for k, i in enumerate(used)}
    return BVHTree.FromPolygons([V[i] for i in used], [[m[i] for i in pl] for pl in polys]), [V[i] for i in vids]


def fit_grip(rig, body, keys, side='Right', verbose=True):
    """1) open hand, keys against the palm (ring + fob inside, main key out of the pinky side = ice-pick hold);
       2) each finger closes until it touches the keys (true triangle overlap test, gap 0-3 mm);
       3) the thumb closes until it rests on the index / middle finger."""
    axes = curl_axes(rig, side)
    FV = finger_vertices(body, side)
    KV = np.array([tuple(v.co) for v in keys.data.vertices]); KP = [list(p.vertices) for p in keys.data.polygons]
    pbH = rig.pose.bones[side + 'Hand']
    for Fg in FINGERS: set_finger(rig, axes, side, Fg, 0.0)
    bpy.context.view_layer.update()
    fw, palm, t, knuck, hh = hand_frame(rig, side)
    Hw = rig.matrix_world @ pbH.matrix
    V0, P0 = _mesh_world(body)
    Th = BVHTree.FromPolygons(V0, P0)
    best = None; dbg = [None]; cands = []
    for tilt in (0, 20):
        bd = (-t * math.cos(math.radians(tilt)) - fw * math.sin(math.radians(tilt))).normalized()   # out of the pinky side, a little towards the wrist
        for roll in range(0, 180, 30):
            ry = -bd; x0 = palm.cross(ry).normalized()
            rx = (Matrix.Rotation(math.radians(roll), 3, ry) @ x0).normalized(); rz = rx.cross(ry)
            Rk = Matrix((rx, ry, rz)).transposed()
            for db in (-0.045, -0.035, -0.025, -0.015):
                for dc in (0.03, 0.035, 0.04, 0.045, 0.05, 0.055, 0.06):
                    for da in (-0.01, 0.0, 0.01, 0.02):
                        org = knuck + fw * db + palm * dc + t * da
                        Kw = [org + Rk @ Vector(v) for v in KV]
                        Tk = BVHTree.FromPolygons(Kw, KP)
                        ovp = Th.overlap(Tk)
                        if ovp:
                            if dbg is not None and (dbg[0] is None or len(ovp) < dbg[0]): dbg[:] = [len(ovp), ovp, db, dc, da, roll, tilt]
                            continue
                        # snug: smallest gap between the keys and the palm (hand bone skin) wins
                        dpalm = min(Th.find_nearest(Vector(p), 0.2)[3] for p in Kw[::7])
                        score = -dpalm - 0.2 * abs(db + 0.03)
                        cands.append((score, org.copy(), Rk.copy(), tilt, roll, db, dc, da, dpalm))
                        if best is None or score > best[0]: best = cands[-1]
    if best is None:
        vg = {g.index: g.name for g in body.vertex_groups}; cnt = {}
        for pi, _ in dbg[1]:
            v = body.data.vertices[P0[pi][0]]; nm = vg.get(max(v.groups, key=lambda x: x.weight).group, '?') if v.groups else '?'
            cnt[nm] = cnt.get(nm, 0) + 1
        print('GRIP no free placement; least overlap', dbg[0], 'at db/dc/da/roll/tilt', dbg[2:], cnt, flush=True)
        raise RuntimeError('no free key placement')
    def state(Fg, Tk, rest_ov=0):
        V, P = _mesh_world(body)
        Tf, pts = _tree_of(V, P, FV[Fg])
        ov = len(Tf.overlap(Tk))
        gap = min(Tk.find_nearest(p, 0.1)[3] or 0.1 for p in pts)
        if Fg == 'Thumb':          # the thumb may not go further into the fingers than it already is at rest
            To, _ = _tree_of(V, P, FV['Index'] + FV['Middle'])
            ov += max(0, len(Tf.overlap(To)) - rest_ov)
        return ov, gap
    def close_all(Tk):
        W_ = {}; rep = {}
        for Fg in FINGERS: set_finger(rig, axes, side, Fg, 0.0)
        bpy.context.view_layer.update()
        V, P = _mesh_world(body); Tf, _ = _tree_of(V, P, FV['Thumb']); To, _ = _tree_of(V, P, FV['Index'] + FV['Middle'])
        rest_ov = len(Tf.overlap(To))
        for Fg in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb'):
            lo, hi = 0.0, 1.3
            for _ in range(7):
                mid = (lo + hi) / 2; set_finger(rig, axes, side, Fg, mid); bpy.context.view_layer.update()
                if state(Fg, Tk, rest_ov)[0] == 0: lo = mid
                else: hi = mid
            set_finger(rig, axes, side, Fg, lo); bpy.context.view_layer.update()
            ov, gap = state(Fg, Tk, rest_ov)
            W_[Fg] = lo; rep[Fg] = (round(lo, 2), round(gap * 1000, 1), ov)
        return W_, rep
    cands.sort(key=lambda c: -c[0])
    top = []; seen = set()
    for c in cands:
        k = (c[3], c[4], c[5]);
        if k in seen: continue
        seen.add(k); top.append(c)
        if len(top) >= 14: break
    chosen = None
    for c in top:
        Kw = [c[1] + c[2] @ Vector(v) for v in KV]; Tk = BVHTree.FromPolygons(Kw, KP)
        W_, rep = close_all(Tk)
        touch = sum(1 for Fg in ('Thumb', 'Index', 'Middle', 'Ring') if rep[Fg][1] <= 3.0 and rep[Fg][2] == 0)
        sc_ = touch - 0.02 * sum(min(rep[Fg][1], 20) for Fg in FINGERS)
        if verbose: print('GRIP cand tilt/roll/db/dc/da', c[3:8], 'touching', touch, rep, flush=True)
        if chosen is None or sc_ > chosen[0]: chosen = (sc_, c, W_, rep, Tk)
    _, c, W_, rep, Tk = chosen
    _, org, Rk, tilt, roll, db, dc, da, dpalm = c
    Mk = Rk.to_4x4(); Mk.translation = org
    basis = Hw.inverted() @ Mk
    for Fg in FINGERS: set_finger(rig, axes, side, Fg, W_[Fg])
    bpy.context.view_layer.update()
    V1, P1 = _mesh_world(body); Th = BVHTree.FromPolygons(V1, P1)
    pairs = Th.overlap(Tk); ov = len(pairs)
    if verbose:
        print('GRIP tilt', tilt, 'roll', roll, 'db/dc/da', db, dc, da, 'palm gap mm', round(dpalm * 1000, 1),
              'finger (curl w, gap mm, overlaps):', rep, 'hand-keys overlaps', ov, flush=True)
    return basis, W_, rep, ov
