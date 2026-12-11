"""Mesh-based contact fixes on a mocap Result (rewrite the action from res.M / res.hips):
fix_feet_floor - a shoe that dips below the floor (heel strike / toe roll) gets its ankle raised by exactly that much
                 (leg IK, smoothed) -> soles ON the floor, never inside it.
fix_seat       - glutes/thighs that sink into a seat: hips raised by the depth, legs re-solved to the SAME ankle
                 positions (feet stay planted)."""
import bpy
import numpy as np
import mocap
from scipy.ndimage import gaussian_filter1d, maximum_filter1d


def _labels(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in objs:
        bones = set(o.parent.data.bones.keys()) if o.parent and o.parent.type == 'ARMATURE' else set()
        g = {x.index: x.name for x in o.vertex_groups if x.name in bones}
        e = o.evaluated_get(dg); me = e.to_mesh()
        for v in me.vertices:
            gs = [q for q in v.groups if q.group in g]
            out.append(g[max(gs, key=lambda q: q.weight).group] if gs else '?')
        e.to_mesh_clear()
    return np.array(out, dtype=object)


def _side_of(lab):
    if lab.endswith(".L") or lab.startswith("Left"):
        return "Left"
    if lab.endswith(".R") or lab.startswith("Right"):
        return "Right"
    return None


def _rewrite(rig, res):
    old = rig.animation_data.action
    res.action = mocap.write_action(res.T, res.M, res.hips, res.frames[0], old.name)
    if old != res.action:
        bpy.data.actions.remove(old)
        res.action.name = res.action.name.split(".")[0]


def _smooth_lift(x, n=7, s=1.5):
    return np.maximum(gaussian_filter1d(maximum_filter1d(x, n), s), x)


def foot_lows(rig, res):
    shoes = [o for o in mocap.body_meshes(rig) if "shoes" in o.name]
    lab = _labels(shoes)
    side = np.array([_side_of(l) for l in lab], dtype=object)
    sc = bpy.context.scene
    f0, f1 = res.frames
    low = {"Left": np.zeros(f1 - f0 + 1), "Right": np.zeros(f1 - f0 + 1)}
    for k, f in enumerate(range(f0, f1 + 1)):
        sc.frame_set(f)
        pts = mocap._eval_points(shoes, bpy.context.evaluated_depsgraph_get(), step=1)
        for s in ("Left", "Right"):
            m = side == s
            low[s][k] = pts[m, 2].min() if m.any() else 0.0
    return low


def fix_feet_floor(rig, res, floor_z=0.0, margin=0.001):
    low = foot_lows(rig, res)
    T = res.T
    total = 0.0
    P = mocap.target_fk(T, res.M, res.hips)
    for s in ("Left", "Right"):
        lift = np.maximum(0, floor_z + margin - low[s])
        if lift.max() <= margin:
            continue
        lift = _smooth_lift(lift)
        tgt = P[:, T.map[s + 'Foot']] + np.stack([0 * lift, 0 * lift, lift], 1)
        res.M = mocap.leg_ik(T, res.M, res.hips, s, tgt, P)
        P = mocap.target_fk(T, res.M, res.hips)
        total = max(total, float(lift.max()))
    if total > 0:
        _rewrite(rig, res)
    return total


def fix_seat(rig, res, seat, margin=0.001):
    """seat: the seat object (top = max z of its bounds)"""
    import mathutils
    mw = seat.matrix_world
    bb = [mw @ mathutils.Vector(c) for c in seat.bound_box]
    top = max(v.z for v in bb)
    bot = min(v.z for v in bb)
    xmin, xmax = min(v.x for v in bb), max(v.x for v in bb)
    ymin, ymax = min(v.y for v in bb), max(v.y for v in bb)
    meshes = mocap.body_meshes(rig)
    lab = _labels(meshes)
    seatpart = np.array([mocap._part_group(mocap.canonical(l)) in ('hips', 'thigh', 'torso') or l.startswith(('pelvis', 'spine'))
                         for l in lab])
    sc = bpy.context.scene
    f0, f1 = res.frames
    lift = np.zeros(f1 - f0 + 1)
    for k, f in enumerate(range(f0, f1 + 1)):
        sc.frame_set(f)
        pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=1)
        inside = seatpart & (pts[:, 0] > xmin) & (pts[:, 0] < xmax) & (pts[:, 1] > ymin) & (pts[:, 1] < ymax) & (pts[:, 2] > bot) & (pts[:, 2] < top + margin)
        if inside.any():
            lift[k] = max(0.0, top + margin - pts[inside, 2].min())
    if lift.max() <= margin:
        return 0.0
    lift = _smooth_lift(lift)
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    ank = {s: P[:, T.map[s + 'Foot']].copy() for s in ("Left", "Right")}
    res.hips = res.hips + np.stack([0 * lift, 0 * lift, lift], 1)
    P = mocap.target_fk(T, res.M, res.hips)
    for s in ("Left", "Right"):
        res.M = mocap.leg_ik(T, res.M, res.hips, s, ank[s], P)
        P = mocap.target_fk(T, res.M, res.hips)
    _rewrite(rig, res)
    return float(lift.max())
