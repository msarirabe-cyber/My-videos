"""helpers taken from gator_short/scripts/core.py"""
import bpy, math
import numpy as np
import mocap
from mocap import target_fk, arm_ik, write_action, rot_axis, swing, smooth

def rewrite(res):
    write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)

def P_of(res):
    return target_fk(res.T, res.M, res.hips)

def bone_rot(res, bone, axis_fn, ang, include_children=True):
    """rotate canonical `bone` (and its children) by ang[F] radians about axis_fn(P)->[F,3] (world), pivot = bone head"""
    T = res.T; ib = T.j(bone) if T.j(bone) is not None else T.bi.get(bone)
    P = P_of(res)
    ax = axis_fn(P)
    R = rot_axis(ax, ang)
    desc = {ib}
    if include_children:
        for i in T.order:
            if T.parent[i] in desc: desc.add(i)
    for i in desc:
        res.M[:, i] = R @ res.M[:, i]

def side_axis(T):
    return lambda P: P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]

def up_axis(F):
    return lambda P: np.tile([0, 0, 1.0], (F, 1))

def smoothstep(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)

def ramp(F, a, b, c=None, d=None):
    """weight over local frames: 0 before a, ramps to 1 at b, stays, ramps down c->d"""
    w = np.zeros(F)
    for i in range(F):
        x = 1.0
        if i < a: x = 0.0
        elif i < b: x = smoothstep((i - a) / max(b - a, 1))
        if c is not None:
            if i >= d: x = 0.0
            elif i >= c: x = min(x, 1 - smoothstep((i - c) / max(d - c, 1)))
        w[i] = x
    return w

