"""Animation helpers on top of mocap.py: placing clips, seating a character in the
car, arm IK to a target with a chosen hand orientation, finger curls - all done on
the mocap result (res.M world bone rotations, res.hips) then rewritten as one action."""
import bpy, math, numpy as np, sys, os
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'mocap'))
import mocap


def apply_seq(root, arm, seq, start_frame, at, heading, floor_z=0.0, **kw):
    """mocap.apply, after moving the character so its hips stand at `at` (avoids the
    Cool Man start-point bug)"""
    bpy.context.view_layer.update()
    T = mocap.Target(arm)
    h = T.head('Hips')
    root.location = root.location + Vector((at[0] - h[0], at[1] - h[1], 0))
    bpy.context.view_layer.update()
    return mocap.apply(arm, seq, start_frame=start_frame, at=at, heading=heading, floor_z=floor_z, **kw)


def rewrite(res):
    mocap.write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)


def nframes(res):
    return len(res.M)


def smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def ramp(res, f0, f1):
    """weight per frame: 0 before scene frame f0, eased to 1 at f1"""
    fr = np.arange(nframes(res)) + res.frames[0]
    if f1 <= f0:
        return (fr >= f0).astype(float)
    return smoothstep((fr - f0) / (f1 - f0))


def descendants(T, i):
    d = {i}
    for j in T.order:
        if T.parent[j] in d:
            d.add(j)
    return d


def rotate_chain(res, bone, R):
    """apply world rotation R[F,3,3] to bone and all its descendants (about the bone head)"""
    T = res.T
    for j in descendants(T, T.map[bone] if bone in T.map else T.bi[bone]):
        res.M[:, j] = R @ res.M[:, j]


def basis(d, n):
    d = d / np.linalg.norm(d, axis=-1, keepdims=True)
    n = n - (n * d).sum(-1, keepdims=True) * d
    n = n / np.linalg.norm(n, axis=-1, keepdims=True)
    return np.stack([d, n, np.cross(d, n)], -1)      # columns


def set_world_dir(res, bone, frames_w, d_world, n_world, d_local, n_local):
    """blend bone `bone` (and its children rigidly) toward the world orientation that
    maps bone-local d_local->d_world, n_local->n_world; frames_w = weights[F]"""
    T = res.T
    i = T.map.get(bone, T.bi.get(bone))
    F = nframes(res)
    d_world = np.broadcast_to(d_world, (F, 3)); n_world = np.broadcast_to(n_world, (F, 3))
    Bw = basis(d_world, n_world)
    Bl = basis(np.asarray(d_local, float)[None], np.asarray(n_local, float)[None])[0]
    target = Bw @ Bl.T                                   # desired M[i]
    cur = res.M[:, i]
    q0 = mocap.mat_to_quat(cur); q1 = mocap.mat_to_quat(target)
    out = []
    for f in range(F):
        a, b = q0[f], q1[f]
        if (a * b).sum() < 0: b = -b
        w = frames_w[f]
        q = a * (1 - w) + b * w; q /= np.linalg.norm(q)
        out.append(q)
    newM = mocap.quat_to_mat(np.array(out))
    delta = newM @ np.swapaxes(cur, -1, -2)
    for j in descendants(T, i):
        res.M[:, j] = delta @ res.M[:, j]


def arm_to(res, side, target, weight):
    """arm IK so the wrist reaches target[F,3]; weight[F] blends from the clip"""
    T = res.T
    follow_twist(res, side)
    P = mocap.target_fk(T, res.M, res.hips)
    cur = P[:, T.map[side + 'Hand']]
    tgt = cur * (1 - weight[:, None]) + np.broadcast_to(target, cur.shape) * weight[:, None]
    res.M = mocap.arm_ik(T, res.M, res.hips, side, tgt, P)
    follow_twist(res, side)


def follow_twist(res, side):
    """unmapped bones between ForeArm and Hand (granny's twist bone) turn rigidly
    with the forearm, so the hand really follows the IK"""
    T = res.T
    ie, ih = T.map[side + 'ForeArm'], T.map[side + 'Hand']
    j = T.parent[ih]; chain = []
    while j != ie and j >= 0:
        chain.append(j); j = T.parent[j]
    for j in reversed(chain):
        p = T.parent[j]
        newM = res.M[:, p] @ T.R[p].T @ T.R[j]
        delta = newM @ np.swapaxes(res.M[:, j], -1, -2)
        res.M[:, j] = newM
        # the hand keeps its world rotation (as arm_ik intends)


def leg_to(res, side, target, weight):
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    cur = P[:, T.map[side + 'Foot']]
    tgt = cur * (1 - weight[:, None]) + np.broadcast_to(target, cur.shape) * weight[:, None]
    res.M = mocap.leg_ik(T, res.M, res.hips, side, tgt, P)


def bone_axis_world(res, bone, local_vec, f=0):
    T = res.T; i = T.map.get(bone, T.bi.get(bone))
    return res.M[f, i] @ np.asarray(local_vec, float)


def rest_local(T, bone, world_vec):
    """a world-space direction at rest expressed in the bone's local frame"""
    i = T.map.get(bone, T.bi.get(bone))
    return T.R[i].T @ np.asarray(world_vec, float)


def curl_fingers(res, side, curls, weight=None):
    """curls: {finger: (d1, d2, d3)} degrees about each finger bone's local X
    (closing toward the palm for rolls aligned to the palm normal: Fool fingers).
    For Mixamo hands use mixamo=True sign handled by caller."""
    T = res.T
    F = nframes(res)
    w = np.ones(F) if weight is None else weight
    for fn, degs in curls.items():
        for j in range(3):
            nm = f'{side}Hand{fn}{j + 1}'
            i = T.bi.get(nm)
            if i is None: continue
            p = T.parent[i]
            ang = np.radians(degs[j]) * w
            Q = mocap.rot_axis('X', ang)
            # local basis = R_i^T R_p M_p^T M_i ; set it to Q (replacing the relaxed curl)
            newMi = res.M[:, p] @ T.R[p].T @ T.R[i] @ Q
            delta = newMi @ np.swapaxes(res.M[:, i], -1, -2)
            for k in descendants(T, i):
                res.M[:, k] = delta @ res.M[:, k]


def shift_hips(res, offset, weight):
    res.hips = res.hips + np.asarray(offset)[None] * weight[:, None]


def hand_pos(res, side, f=None):
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    return P[:, T.map[side + 'Hand']] if f is None else P[f, T.map[side + 'Hand']]


def joint(res, name):
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    return P[:, T.map.get(name, T.bi.get(name))]


def key_visibility(objs, frame_on=None, frame_off=None):
    for o in objs:
        if frame_on is not None:
            o.hide_render = True; o.keyframe_insert('hide_render', frame=frame_on - 1)
            o.hide_render = False; o.keyframe_insert('hide_render', frame=frame_on)
        if frame_off is not None:
            o.hide_render = False; o.keyframe_insert('hide_render', frame=frame_off - 1)
            o.hide_render = True; o.keyframe_insert('hide_render', frame=frame_off)
