"""hand helpers on top of mocap.py world-rotation arrays (M[F,B,3,3])

    set_hand(T, M, side, frames, fwd, palm)  - aim a hand: fingers along `fwd`,
                                              palm normal along `palm` (world)
    curl(T, M, side, frames, angs)            - curl fingers toward the palm
    reach(T, M, hips, side, target)           - two-bone IK so the wrist reaches target
"""
import os, sys, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'mocap'))
import mocap  # noqa: E402

FINGERS = ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb')


def _children(T, i):
    return [k for k in range(len(T.parent)) if T.parent[k] == i]


def _subtree(T, i):
    out = [i]
    for c in _children(T, i):
        out += _subtree(T, c)
    return out


def rest_palm(T, side):
    """rest-pose (world) finger direction d and palm normal n of a hand.
    n points OUT OF THE PALM (the mocap.py cross product gives the back of the
    hand on these Mixamo rigs - checked on Cool Man A-pose and Teen T-pose)."""
    h = T.j(side + 'Hand'); i1 = T.j(side + 'HandIndex1'); p1 = T.j(side + 'HandPinky1')
    m1 = T.j(side + 'HandMiddle1') or i1
    d = T.H[m1] - T.H[h]; d /= np.linalg.norm(d)
    sgn = 1 if side == 'Left' else -1
    n = -sgn * np.cross(T.H[i1] - T.H[h], T.H[p1] - T.H[h])
    n -= d * (n @ d); n /= np.linalg.norm(n)
    return d, n


def _frame(d, n):
    d = d / np.linalg.norm(d)
    n = n - d * (n @ d); n /= np.linalg.norm(n)
    return np.stack([d, n, np.cross(d, n)], 1)


def set_hand(T, M, side, frames, fwd, palm, palm_sign=1.0):
    """rotate the hand (and its fingers, rigidly) so fingers point along fwd and
    the palm faces `palm`. palm_sign flips if the rig's palm normal is inverted."""
    h = T.j(side + 'Hand')
    d0, n0 = rest_palm(T, side)
    n0 = n0 * palm_sign
    A0 = _frame(d0, n0)
    A1 = _frame(np.asarray(fwd, float), np.asarray(palm, float))
    Rw = A1 @ A0.T                         # world rotation rest-hand -> target hand
    sub = _subtree(T, h)
    for f in frames:
        old = M[f, h].copy()
        new = Rw @ T.R[h]
        delta = new @ old.T
        for k in sub:
            M[f, k] = delta @ M[f, k]
    return M


def curl(T, M, side, frames, angs, thumb=(20, 25, 15), spread=0.0):
    """curl each finger joint by angs=(a1,a2,a3) degrees toward the palm"""
    h = T.j(side + 'Hand')
    for f in frames:
        # palm normal at this frame = rest normal carried by the hand's rotation
        d0, n0 = rest_palm(T, side)
        Rh = M[f, h] @ T.R[h].T
        n = Rh @ n0
        for fg in FINGERS:
            a = thumb if fg == 'Thumb' else angs
            for k in (1, 2, 3):
                b = T.j(f'{side}Hand{fg}{k}'); c = T.j(f'{side}Hand{fg}{k + 1}')
                if b is None:
                    continue
                if c is None:
                    kids = _children(T, b)
                    if not kids:
                        continue
                    c = kids[0]
                # current world bone direction
                pb = M[f, b] @ T.R[b].T
                d = pb @ (T.H[c] - T.H[b]); d /= np.linalg.norm(d) + 1e-9
                ax = np.cross(d, n)          # rotating d about this moves it toward the palm
                if np.linalg.norm(ax) < 1e-6:
                    continue
                Rk = mocap.rot_axis(ax / np.linalg.norm(ax), math.radians(a[k - 1]))
                for s in _subtree(T, b):
                    # rotate about the bone's head
                    M[f, s] = Rk @ M[f, s]
    return M


def reach(T, M, hips, side, target, pole=None):
    """two-bone arm IK; `pole` (world point or offset-from-shoulder callable) sets
    where the elbow points; default keeps the mocap elbow direction"""
    target = np.broadcast_to(np.asarray(target, float), (len(M), 3)).copy()
    if pole is None:
        return mocap.arm_ik(T, M, hips, side, target)
    P = mocap.target_fk(T, M, hips)
    ia, ie, ih = T.map[side + 'Arm'], T.map[side + 'ForeArm'], T.map[side + 'Hand']
    sh, el, wr = P[:, ia], P[:, ie], P[:, ih]
    pl = np.broadcast_to(np.asarray(pole, float), (len(M), 3))
    new_el, new_wr = mocap.two_bone_ik(sh, el, wr, target, pl)
    M = M.copy()
    R1 = mocap.swing(el - sh, new_el - sh)
    el1 = sh + np.einsum('fij,fj->fi', R1, el - sh)
    wr1 = el1 + np.einsum('fij,fj->fi', R1, wr - el)
    R2 = mocap.swing(wr1 - el1, new_wr - el1)
    M[:, ia] = R1 @ M[:, ia]
    M[:, ie] = R2 @ R1 @ M[:, ie]
    return M


def hand_pos(T, M, hips, side):
    P = mocap.target_fk(T, M, hips)
    return P[:, T.j(side + 'Hand')]


def shrug(T, M, hips, side, frames, deg):
    """lift the shoulder (clavicle) so the arm root rises - what a real shoulder
    blade does when the arm goes overhead"""
    s = T.j(side + 'Shoulder'); a = T.j(side + 'Arm')
    if s is None:
        return M
    P = mocap.target_fk(T, M, hips)
    for f in frames:
        d = P[f, a] - P[f, s]
        ax = np.cross(d, [0, 0, 1.0]); ax /= np.linalg.norm(ax) + 1e-9
        Rk = mocap.rot_axis(ax, math.radians(deg))
        for k in _subtree(T, s):
            M[f, k] = Rk @ M[f, k]
    return M


def upright(T, M, hips, frames=None, bones=('Spine', 'Spine1', 'Spine2', 'Neck', 'Head')):
    """owner rule: posture straight, head level - remove every SIDEWAYS lean
    (left/right) of the spine, neck and head on every frame; forward/back lean
    and head turns stay. Works bone by bone from the hips up."""
    F = range(len(M)) if frames is None else frames
    for b in bones:
        i = T.j(b)
        if i is None:
            continue
        kids = _children(T, i)
        if not kids:
            continue
        c = max(kids, key=lambda k: np.linalg.norm(T.H[k] - T.H[i]) if any(x in T.bnames[k] for x in ('Spine', 'Neck', 'Head')) else -1)
        P = mocap.target_fk(T, M, hips)
        for f in F:
            l = P[f, T.j('LeftUpLeg')] - P[f, T.j('RightUpLeg')]
            l[2] = 0; l /= np.linalg.norm(l) + 1e-9            # body's lateral axis
            d = P[f, c] - P[f, i]; n = np.linalg.norm(d)
            if n < 1e-6:
                continue
            d /= n
            d2 = d - l * (d @ l); d2 /= np.linalg.norm(d2) + 1e-9
            if d @ l == 0:
                continue
            Rk = mocap.swing(d[None], d2[None])[0]
            for k in _subtree(T, i):
                M[f, k] = Rk @ M[f, k]
    return M


def tilt_head_back(T, M, hips, frames, deg):
    """look up: pitch neck+head back about the body's lateral axis (split 40/60)"""
    P = mocap.target_fk(T, M, hips)
    for b, share in (('Neck', 0.4), ('Head', 0.6)):
        i = T.j(b)
        if i is None:
            continue
        for f in frames:
            l = P[f, T.j('LeftUpLeg')] - P[f, T.j('RightUpLeg')]
            l[2] = 0; l /= np.linalg.norm(l) + 1e-9
            Rk = mocap.rot_axis(l, math.radians(-deg * share))
            for k in _subtree(T, i):
                M[f, k] = Rk @ M[f, k]
    return M


def _signed(tree, mwi, mw, p):
    """signed distance (m) of world point p to a mesh (BVH in local space); <0 = inside"""
    from mathutils import Vector
    lp = Vector(mwi @ np.append(p, 1.0))[:3] if False else Vector((mwi[:3, :3] @ p + mwi[:3, 3]))
    loc, nrm, _, d = tree.find_nearest(lp)
    if loc is None:
        return 1.0
    sc = float(np.linalg.norm(mw[:3, 0]))
    return d * sc * (1 if (lp - loc).dot(nrm) >= 0 else -1)


def grip_surface(T, M, hips, side, frames, obj, radius=0.0085, step=3.0, max_deg=(75, 95, 70), thumb_max=(35, 45, 40)):
    """curl each finger toward the palm a few degrees at a time and stop it as
    soon as any finger point comes within `radius` (finger half-thickness) of the
    object's surface - fingers wrap AROUND the object and never enter it"""
    import bpy
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    e = obj.evaluated_get(dg)
    tree = BVHTree.FromObject(e, dg)
    mw = np.array(e.matrix_world); mwi = np.linalg.inv(mw)
    h = T.j(side + 'Hand')
    for f in frames:
        for fg in FINGERS:
            chain = [T.j(f'{side}Hand{fg}{k}') for k in (1, 2, 3, 4)]
            chain = [c for c in chain if c is not None]
            if len(chain) < 2:
                continue
            lim = thumb_max if fg == 'Thumb' else max_deg
            done = [0.0, 0.0, 0.0]

            def pts(MM):
                P = mocap.target_fk(T, MM[f:f + 1], hips[f:f + 1])[0]
                q = [P[c] for c in chain]
                tip = q[-1] + (q[-1] - q[-2]) * 0.9
                q.append(tip)
                out = []
                for a_, b_ in zip(q[:-1], q[1:]):
                    out += [a_ + (b_ - a_) * t for t in (0.33, 0.66, 1.0)]
                return out
            while True:
                trial = M.copy()
                moved = False
                for k in range(min(3, len(chain) - 1)):
                    if done[k] + step > lim[k]:
                        continue
                    one = np.zeros(3); one[k] = step
                    trial = _curl_one(T, trial, side, f, fg, k, step)
                    moved = True
                if not moved:
                    break
                if min(_signed(tree, mwi, mw, p) for p in pts(trial)) < radius:
                    break
                M[:] = trial
                done = [d + step for d in done]
    return M


def _curl_one(T, M, side, f, fg, k, deg):
    """rotate joint k (0..2) of one finger toward the palm by deg, frame f"""
    h = T.j(side + 'Hand')
    d0, n0 = rest_palm(T, side)
    n = (M[f, h] @ T.R[h].T) @ n0
    b = T.j(f'{side}Hand{fg}{k + 1}')
    kids = _children(T, b)
    if b is None or not kids:
        return M
    # finger joints are hinges about the knuckle axis across the hand (constant per hand
    # orientation): axis = hand direction x palm normal, so every joint bends toward the palm
    Rh = M[f, h] @ T.R[h].T
    if fg == 'Thumb':
        c = kids[0]
        d = (M[f, b] @ T.R[b].T) @ (T.H[c] - T.H[b]); d /= np.linalg.norm(d) + 1e-9
        ax = np.cross(d, n)
        if np.linalg.norm(ax) < 1e-3:
            return M
    else:
        ax = np.cross(Rh @ d0, n)
    Rk = mocap.rot_axis(ax / np.linalg.norm(ax), math.radians(deg))
    M = M.copy()
    for s in _subtree(T, b):
        M[f, s] = Rk @ M[f, s]
    return M


def palm_point(T, M, hips, side, f, depth=0.045, skin=0.014):
    """world point on the palm skin (centre of the palm)"""
    P = mocap.target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
    h = T.j(side + 'Hand')
    d0, n0 = rest_palm(T, side)
    R = M[f, h] @ T.R[h].T
    return P[h] + (R @ d0) * depth + (R @ n0) * skin, R @ n0


# ---------------------------------------------------------------- mesh-based fitting (one still frame)
def _bvh(obj):
    import bpy
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    e = obj.evaluated_get(dg)
    mw = np.array(e.matrix_world)
    return BVHTree.FromObject(e, dg), np.linalg.inv(mw), mw


def _finger_vertex_sets(meshes, side):
    """per mesh: {finger: vertex indices whose strongest group is that finger}, plus palm"""
    out = []
    for o in meshes:
        names = {g.index: g.name for g in o.vertex_groups}
        sets = {}
        for v in o.data.vertices:
            best, bw = None, 0
            for g in v.groups:
                if g.weight > bw:
                    best, bw = names.get(g.group), g.weight
            if not best:
                continue
            c = mocap.canonical(best) if hasattr(mocap, 'canonical') else best
            for fg in FINGERS:
                if f'{side}Hand{fg}' in (c or '') or f'{side}Hand{fg}' in best:
                    sets.setdefault(fg, []).append(v.index); break
            else:
                if (c == side + 'Hand') or best.endswith(side + 'Hand') or (side + 'Hand_') in best:
                    sets.setdefault('palm', []).append(v.index)
        out.append((o, sets))
    return out


def _eval_verts(o, idx):
    import bpy
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg); me = e.to_mesh()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    mw = np.array(e.matrix_world); e.to_mesh_clear()
    return co[idx] @ mw[:3, :3].T + mw[:3, 3]


def _depth_all(trees, pts):
    return min(_depth(t, a, b, pts) for t, a, b in trees)


def _depth(tree, mwi, mw, pts):
    """min signed distance of pts to the mesh (negative = inside)"""
    if len(pts) == 0:
        return 1.0
    return min(_signed(tree, mwi, mw, p) for p in pts)


def fit_hold(T, res, side, obj, push_dir, frame, write, max_iter=8, clearance=0.0015, curl_fingers=True):
    """single-frame fit: (1) push the hand out along push_dir until no hand/glove
    vertex is inside obj, (2) curl every finger joint by joint, stopping each
    finger when its own vertices touch the surface. `write()` re-keys the action."""
    import bpy
    meshes = mocap.body_meshes(T.arm)
    sets = _finger_vertex_sets(meshes, side)
    if isinstance(obj, dict) and 'trees' in obj:      # prebuilt (tree, mwi, mw) list
        trees = obj['trees']
    else:
        objs = obj if isinstance(obj, (list, tuple)) else [obj]
        trees = [_bvh(o) for o in objs]
    all_idx = [(o, sum(s.values(), [])) for o, s in sets]
    push_dir = np.asarray(push_dir, float); push_dir /= np.linalg.norm(push_dir)
    h = T.j(side + 'Hand')
    for it in range(max_iter):
        bpy.context.scene.frame_set(frame)
        pal = [(o, s.get('palm', [])) for o, s in sets if s.get('palm')]
        d = min(_depth_all(trees, _eval_verts(o, idx)) for o, idx in all_idx if idx)
        dp = min((_depth_all(trees, _eval_verts(o, idx)) for o, idx in pal), default=d)
        if d >= clearance and dp <= clearance + 0.003:
            break
        P = mocap.target_fk(T, res.M, res.hips)
        move = (clearance - d + 0.001) if d < clearance else -(dp - clearance - 0.001)   # out of / onto the surface
        tgt = P[:, h] + push_dir * move
        res.M = reach(T, res.M, res.hips, side, tgt)
        write()
    # fingers: step all joints of one finger together; stop that finger at contact
    for fg in (FINGERS if curl_fingers else ()):
        lim = (40, 50, 40) if fg == 'Thumb' else (80, 95, 70)
        done = 0
        # a finger that starts INSIDE the object first opens (up to 45 deg) until it is clear
        bpy.context.scene.frame_set(frame)
        for _ in range(15):
            pts = [_eval_verts(o, s.get(fg, [])) for o, s in sets if s.get(fg)]
            if min((_depth_all(trees, p) for p in pts), default=1.0) >= clearance:
                break
            for k in range(3):
                res.M = _curl_one(T, res.M, side, 0, fg, k, -3.0)
            write(); bpy.context.scene.frame_set(frame)
        while done < max(lim):
            trial = res.M.copy()
            for k in range(3):
                if done + 4 <= lim[k]:
                    trial = _curl_one(T, trial, side, 0, fg, k, 4.0)
            if np.allclose(trial, res.M):
                break
            old = res.M; res.M = trial; write()
            bpy.context.scene.frame_set(frame)
            pts = [_eval_verts(o, s.get(fg, [])) for o, s in sets if s.get(fg)]
            dd = min((_depth_all(trees, p) for p in pts), default=1.0)
            if dd < clearance:
                res.M = old; write(); break
            done += 4
    bpy.context.scene.frame_set(frame)
    return min(_depth_all(trees, _eval_verts(o, idx)) for o, idx in all_idx if idx)


def aim_head(T, M, hips, targets, weights=None, max_yaw=70, max_pitch=35):
    """people look at what they interact with: per frame turn neck (40%) + head (60%)
    so the FACE points at targets[F,3]. The current face direction is exact: the rig's
    rest-pose facing (level, forward) carried by the head bone's world rotation.
    Clamped to human limits; sideways roll removed with upright()."""
    F = len(M)
    w = np.ones(F) if weights is None else np.asarray(weights, float)
    hb = T.j('Head')
    f0 = np.cross(T.H[T.j('LeftUpLeg')] - T.H[T.j('RightUpLeg')], [0, 0, 1.0]); f0[2] = 0; f0 /= np.linalg.norm(f0)
    for it in range(4):
        if it:
            M = upright(T, M, hips, bones=('Neck', 'Head'))
        P = mocap.target_fk(T, M, hips)
        for f in range(F):
            if w[f] <= 0:
                continue
            face = (M[f, hb] @ T.R[hb].T) @ f0
            h = P[f, hb] + np.array([0, 0, 0.07])
            d = np.asarray(targets[f], float) - h; d /= np.linalg.norm(d)
            body = np.cross(P[f, T.j('LeftUpLeg')] - P[f, T.j('RightUpLeg')], [0, 0, 1.0]); body[2] = 0; body /= np.linalg.norm(body)
            # desired yaw/pitch relative to the body, clamped
            yaw_d = math.atan2(np.cross(body, d)[2], body @ d); pit_d = math.asin(np.clip(d[2], -1, 1))
            yaw_d = float(np.clip(yaw_d, -math.radians(max_yaw), math.radians(max_yaw)))
            pit_d = float(np.clip(pit_d, -math.radians(max_pitch), math.radians(max_pitch)))
            yaw_c = math.atan2(np.cross(body, face)[2], body @ face); pit_c = math.asin(np.clip(face[2], -1, 1))
            dyaw = (yaw_d - yaw_c) * w[f]; dpit = (pit_d - pit_c) * w[f]
            for b, share in (('Neck', 0.4), ('Head', 0.6)):
                Rk = mocap.rot_axis(np.array([0, 0, 1.0]), dyaw * share)
                lat = np.cross([0, 0, 1.0], Rk @ face); lat /= np.linalg.norm(lat) + 1e-9
                Rp = mocap.rot_axis(lat, -dpit * share)
                for k in _subtree(T, T.j(b)):
                    M[f, k] = Rp @ Rk @ M[f, k]
    return upright(T, M, hips, bones=('Neck', 'Head'))


def lock_to(T, M, hips, parent, ref, subtrees):
    """make everything in `subtrees` (bone names) move rigidly with `parent` bone,
    holding its pose from frame `ref` - used so hands stay exactly on a held prop
    on every frame while the rest of the body idles"""
    ip = T.j(parent)
    for name in subtrees:
        i0 = T.j(name)
        for k in _subtree(T, i0):
            # rotation relative to the parent bone at the reference frame
            Lk = M[ref, ip].T @ M[ref, k]
            M[:, k] = M[:, ip] @ Lk
    return M


def bone_world(T, M, hips, name, f):
    """4x4 world matrix of a bone (rotation relative to rest + head position) at frame f"""
    P = mocap.target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
    i = T.j(name)
    W = np.eye(4); W[:3, :3] = M[f, i] @ T.R[i].T; W[:3, 3] = P[i]
    return W


def hand_tree(T, side):
    """world-space BVH of one hand (palm + fingers polygons only) at the current frame"""
    import bpy
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    verts, polys = [], []
    for o, sets in _finger_vertex_sets(mocap.body_meshes(T.arm), side):
        idx = set(sum(sets.values(), []))
        if not idx:
            continue
        dg = bpy.context.evaluated_depsgraph_get()
        e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        base = len(verts); remap = {}
        for p in me.polygons:
            if all(v in idx for v in p.vertices):
                ids = []
                for v in p.vertices:
                    if v not in remap:
                        remap[v] = base + len(remap); verts.append(mw @ me.vertices[v].co)
                    ids.append(remap[v])
                polys.append(ids)
        e.to_mesh_clear()
    return BVHTree.FromPolygons([Vector(v) for v in verts], polys), np.eye(4), np.eye(4)


def palm_extent(T, side, axis, sign):
    """max (sign=+1) or min (sign=-1) coordinate along world `axis` of the palm vertices"""
    vals = []
    for o, sets in _finger_vertex_sets(mocap.body_meshes(T.arm), side):
        if sets.get('palm'):
            vals.append(_eval_verts(o, sets['palm'])[:, axis])
    v = np.concatenate(vals)
    return v.max() if sign > 0 else v.min()


def clear_thumb(T, res, side, trees, frame, write, clearance=0.0015):
    """thumb inside the other hand: swing the whole thumb (from Thumb1) about the
    hand's finger axis - over the top of the other hand like a real handshake -
    by the smallest angle that clears it"""
    import bpy
    meshes = mocap.body_meshes(T.arm)
    sets = _finger_vertex_sets(meshes, side)
    def depth():
        bpy.context.scene.frame_set(frame)
        pts = [_eval_verts(o, s_.get('Thumb', [])) for o, s_ in sets if s_.get('Thumb')]
        return min((_depth_all(trees, p) for p in pts), default=1.0)
    d0 = depth()
    if d0 >= clearance:
        return d0
    h = T.j(side + 'Hand'); t1 = T.j(side + 'HandThumb1')
    dd, _ = rest_palm(T, side)
    axis = (res.M[0, h] @ T.R[h].T) @ dd
    base = res.M.copy(); best = (d0, 0)
    for ang in (8, -8, 16, -16, 24, -24, 32, -32, 40, -40, 50, -50, 60, -60):
        res.M = base.copy()
        Rk = mocap.rot_axis(axis, math.radians(ang))
        for k in _subtree(T, t1):
            res.M[0, k] = Rk @ res.M[0, k]
        write(); d = depth()
        if d >= clearance:
            return d
        if d > best[0]:
            best = (d, ang)
    res.M = base.copy()
    Rk = mocap.rot_axis(axis, math.radians(best[1]))
    for k in _subtree(T, t1):
        res.M[0, k] = Rk @ res.M[0, k]
    write()
    return depth()


def write_exact(res, start_frame=1, samples=4):
    """write the action, then make the POSED hips match res.hips exactly: turned
    glTF rigs come out with the hip motion rotated (mocap.apply quirk). Measure posed
    vs wanted hips on a few frames, solve the rigid 2D map (R, c), invert it."""
    import bpy
    T = res.T
    name = res.action.name.split('#')[0]
    mocap.write_action(T, res.M, res.hips, start_frame, name)
    hb = T.arm.pose.bones[T.bnames[T.j('Hips')]]
    F = len(res.M)
    fr = np.linspace(0, F - 1, samples).astype(int)
    got = []
    for f in fr:
        bpy.context.scene.frame_set(start_frame + int(f)); bpy.context.view_layer.update()
        got.append(np.array(T.arm.matrix_world @ hb.head))
    got = np.array(got); want = res.hips[fr]
    err = np.abs(got - want).max()
    if err < 5e-4:
        return err
    if F < 3 and getattr(T, '_hipfix', None) is not None:   # reuse the map solved on the full clip
        R, c, dz = T._hipfix
        hw = res.hips.copy(); hw[:, :2] = (res.hips[:, :2] - c) @ R; hw[:, 2] = res.hips[:, 2] - dz
        mocap.write_action(T, res.M, hw, start_frame, name)
        bpy.context.scene.frame_set(start_frame); bpy.context.view_layer.update()
        return float(np.abs(np.array(T.arm.matrix_world @ hb.head) - want[0]).max())
    if F < 3:                                   # one frame: a translation correction is exact
        hw = res.hips.copy()
        for _ in range(3):
            hw = hw - (got[:1] - want[:1])
            mocap.write_action(T, res.M, hw, start_frame, name)
            bpy.context.scene.frame_set(start_frame); bpy.context.view_layer.update()
            got = np.array([np.array(T.arm.matrix_world @ hb.head)])
            if np.abs(got - want[:1]).max() < 2e-4:
                break
        return float(np.abs(got - want[:1]).max())
    # posed = R @ written + c  (written = want here); solve on xy (z is fine)
    A = want[:, :2] - want[:, :2].mean(0); B = got[:, :2] - got[:, :2].mean(0)
    U, S, Vt = np.linalg.svd(A.T @ B)
    R = (U @ Vt).T
    if np.linalg.det(R) < 0:
        Vt[-1] *= -1; R = (U @ Vt).T
    c = got[:, :2].mean(0) - want[:, :2].mean(0) @ R.T
    hw = res.hips.copy()
    hw[:, :2] = (res.hips[:, :2] - c) @ R                    # R^T (want - c)
    hw[:, 2] = res.hips[:, 2] - (got[:, 2] - want[:, 2]).mean()
    T._hipfix = (R, c, float((got[:, 2] - want[:, 2]).mean()))
    mocap.write_action(T, res.M, hw, start_frame, name)
    got2 = []
    for f in fr:
        bpy.context.scene.frame_set(start_frame + int(f)); bpy.context.view_layer.update()
        got2.append(np.array(T.arm.matrix_world @ hb.head))
    return float(np.abs(np.array(got2) - want).max())


def _segment_sets(meshes, side):
    """per mesh: {(finger, k): vertex indices} with k = 1..4 from the strongest group name"""
    import re
    out = []
    for o in meshes:
        names = {g.index: g.name for g in o.vertex_groups}
        sets = {}
        for v in o.data.vertices:
            best, bw = None, 0
            for g in v.groups:
                if g.weight > bw:
                    best, bw = names.get(g.group), g.weight
            if not best:
                continue
            for fg in FINGERS:
                m = re.search(side + 'Hand' + fg + r'(\d)', best)
                if m:
                    sets.setdefault((fg, int(m.group(1))), []).append(v.index); break
        out.append((o, sets))
    return out


def grip_joints(T, res, side, obj, frame, write, clearance=0.002, step=4.0,
                limits=((90, 100, 80), (50, 60, 60))):
    """UPDATES 2026-11-29 auto-grip: for each finger curl joint 1, then 2, then 3, step by
    step within the joint limits; each joint stops the moment the finger part beyond it
    touches the object (<= clearance). Thumb closes from the other side the same way."""
    import bpy
    if isinstance(obj, dict) and 'trees' in obj:
        trees = obj['trees']
    else:
        trees = [_bvh(o) for o in (obj if isinstance(obj, (list, tuple)) else [obj])]
    segs = _segment_sets(mocap.body_meshes(T.arm), side)

    def depth(fg, kmin):
        bpy.context.scene.frame_set(frame)
        d = 1.0
        for o, s in segs:
            idx = sum((v for (f, k), v in s.items() if f == fg and k >= kmin), [])
            if idx:
                d = min(d, _depth_all(trees, _eval_verts(o, idx)))
        return d
    report = {}
    for fg in FINGERS:
        lim = limits[1] if fg == 'Thumb' else limits[0]
        for k in (1, 2, 3):
            done = 0.0
            if depth(fg, k) < clearance:          # this part already touches: joint stays
                report[f'{fg}{k}'] = 'touch'
                continue
            while done + step <= lim[k - 1]:
                old = res.M.copy()
                res.M = _curl_one(T, res.M, side, 0, fg, k - 1, step); write()
                if depth(fg, k) < clearance:       # the part this joint moves touches -> stop the joint
                    res.M = old; write(); break
                done += step
            report[f'{fg}{k}'] = done
        report[fg] = round(float(depth(fg, 1)), 4)
    return report


def set_hand_w(T, M, side, f, fwd, palm, w):
    """set_hand blended by weight w (0..1) on one frame (slerp of the hand rotation)"""
    if w <= 0:
        return M
    h = T.j(side + 'Hand')
    d0, n0 = rest_palm(T, side)
    A1 = _frame(np.asarray(fwd, float), np.asarray(palm, float)); A0 = _frame(d0, n0)
    new = (A1 @ A0.T) @ T.R[h]
    old = M[f, h].copy()
    tgt = mocap.slerp_mats(old[None], new[None], np.array([[min(w, 1.0)]]))[0] if w < 1 else new
    delta = tgt @ old.T
    for k in _subtree(T, h):
        M[f, k] = delta @ M[f, k]
    return M


def point_pose(T, M, hips, side, frames, weights, target, reach_frac=0.92):
    """pointing: arm reaches toward `target`, index straight, other fingers curled into the
    palm, thumb resting on the middle finger; weights ease it in/out per frame"""
    P = mocap.target_fk(T, M, hips)
    L = np.linalg.norm(T.H[T.j(side + 'ForeArm')] - T.H[T.j(side + 'Arm')]) + np.linalg.norm(T.H[T.j(side + 'Hand')] - T.H[T.j(side + 'ForeArm')])
    tg = P[:, T.j(side + 'Hand')].copy()
    for f, w in zip(frames, weights):
        sh = P[f, T.j(side + 'Arm')]
        d = np.asarray(target, float) - sh; d /= np.linalg.norm(d)
        want = sh + d * L * reach_frac
        tg[f] = tg[f] * (1 - w) + want * w
    M = mocap.arm_ik(T, M, hips, side, tg, P)
    P = mocap.target_fk(T, M, hips)
    for f, w in zip(frames, weights):
        if w <= 0:
            continue
        sh = P[f, T.j(side + 'Arm')]
        d = np.asarray(target, float) - sh; d /= np.linalg.norm(d)
        palm = np.array([0, 0, -1.0]) - d * (-d[2])
        M = set_hand_w(T, M, side, f, d, palm, w)
        for fg, angs in (('Middle', (85, 95, 60)), ('Ring', (88, 95, 60)), ('Pinky', (90, 95, 60)), ('Index', (2, 2, 2)), ('Thumb', (15, 25, 20))):
            for k, a in enumerate(angs):
                M = _curl_one(T, M, side, f, fg, k, a * w)
    return M


def clap_pose(T, M, hips, frames, weights, fwd_dist=0.32):
    """one clap: both hands meet palm to palm in front of the chest"""
    P = mocap.target_fk(T, M, hips)
    tl = P[:, T.j('LeftHand')].copy(); tr = P[:, T.j('RightHand')].copy()
    for f, w in zip(frames, weights):
        ch = P[f, T.j('Spine2')]
        fwd = np.cross(P[f, T.j('LeftUpLeg')] - P[f, T.j('RightUpLeg')], [0, 0, 1.0]); fwd[2] = 0; fwd /= np.linalg.norm(fwd)
        lat = np.cross([0, 0, 1.0], fwd)
        c = ch + fwd * fwd_dist + np.array([0, 0, 0.05])
        tl[f] = tl[f] * (1 - w) + (c + lat * 0.035 - fwd * 0.05) * w
        tr[f] = tr[f] * (1 - w) + (c - lat * 0.035 - fwd * 0.05) * w
    M = mocap.arm_ik(T, M, hips, 'Left', tl, P)
    M = mocap.arm_ik(T, M, hips, 'Right', tr, mocap.target_fk(T, M, hips))
    P = mocap.target_fk(T, M, hips)
    for f, w in zip(frames, weights):
        fwd = np.cross(P[f, T.j('LeftUpLeg')] - P[f, T.j('RightUpLeg')], [0, 0, 1.0]); fwd[2] = 0; fwd /= np.linalg.norm(fwd)
        lat = np.cross([0, 0, 1.0], fwd)
        up = np.array([0.2, 0, 1.0]); up = fwd * 0.3 + np.array([0, 0, 1.0])
        M = set_hand_w(T, M, 'Left', f, up, -lat, w)
        M = set_hand_w(T, M, 'Right', f, up, lat, w)
    return M
