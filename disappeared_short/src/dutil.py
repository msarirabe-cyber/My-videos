"""small helpers on top of mocap (head layers allowed by CLAUDE.md 11: nods / small head turns)"""
import math, numpy as np, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'mocap'))
import mocap
from mocap import rot_axis, target_fk, write_action

def _interp(keys, n, f0):
    """keys: [(scene_frame, value)] -> eased per-frame array"""
    fr = np.array([k[0] - f0 for k in keys], float); vals = np.array([k[1] for k in keys], float)
    t = np.arange(n, dtype=float); out = np.empty(n)
    for i in range(n):
        if t[i] <= fr[0]: out[i] = vals[0]
        elif t[i] >= fr[-1]: out[i] = vals[-1]
        else:
            j = np.searchsorted(fr, t[i]) - 1; u = (t[i] - fr[j]) / (fr[j + 1] - fr[j])
            u = u * u * (3 - 2 * u); out[i] = vals[j] * (1 - u) + vals[j + 1] * u
    return out

def head_layer(arm, res, pitch=None, yaw=None):
    """pitch/yaw: lists of (scene_frame, degrees). pitch + = chin down; yaw + = turn left.
    Spread over neck (40%) and head (60%), eased between keys."""
    T = res.T; M = res.M.copy(); P = target_fk(T, M, res.hips); n = len(M); f0 = res.frames[0]
    side = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
    up = np.tile(np.array([0, 0, 1.0]), (n, 1))
    for keys, axis in ((pitch, side), (yaw, up)):
        if not keys: continue
        a = np.radians(_interp(keys, n, f0))
        for bone, share in (('Neck', 0.4), ('Head', 0.6)):
            ib = T.j(bone)
            if ib is None: continue
            R = rot_axis(axis, a * share)
            desc = {ib}
            for i in T.order:
                if T.parent[i] in desc: desc.add(i)
            for i in desc: M[:, i] = R @ M[:, i]
    res.M = M
    write_action(T, M, res.hips, res.frames[0], res.action.name)
    return res

def lift(arm, res, dz):
    """raise the whole motion by dz (mocap.apply's floor_z doesn't move lying/sitting clips)"""
    res.hips = res.hips.copy(); res.hips[:, 2] += dz
    write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)
    res.floor_z = dz
    return res

# ------------------------------------------------------------------ hands holding a phone
import re as _re
from mathutils import Matrix as _Mx, Quaternion as _Q, Vector as _V

PHONE_CURL = {   # degrees about the finger hinge (bone X), + = toward the palm
    'Index': (55, 90, 10), 'Middle': (55, 90, 10), 'Ring': (55, 90, 10), 'Pinky': (55, 90, 10),
    'Thumb': (5, 10, 10)}

def _bone(arm, pat):
    return [b for b in arm.pose.bones if _re.fullmatch(pat, b.name)][0]

def grip_phone(arm, side, phone, f0, f1, blend=4):
    """phone resting across the fingers/palm (portrait), fingers wrapped round its far long edge,
    thumb on the near edge; finger curl keyed onto the mocap action between f0 and f1 (eased in/out)."""
    hb = _bone(arm, rf'(mixamorig:)?{side}Hand(_\d+)?')
    phone.parent = arm; phone.parent_type = 'BONE'; phone.parent_bone = hb.name
    # bone-parented children sit at the bone TAIL; express placement from the bone head
    L = hb.bone.length
    # phone axes (X width, Y thickness with screen on -Y, Z length) -> bone axes
    R = _Mx(((0, 0, 1), (1, 0, 0), (0, -1, 0))).to_4x4()      # rows: phone X->bone Y, Y-> -Z, Z-> X
    R = _Mx((( 0, 0, 1, 0), (1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
    phone.matrix_parent_inverse = _Mx.Identity(4)
    off = _V((0.0, 0.06 - L, 0.05))   # solved so every finger joint rests on the phone (no penetration)
    phone.matrix_basis = _Mx.Translation(off) @ R
    act = arm.animation_data.action
    for fname, angs in PHONE_CURL.items():
        for j, a in enumerate(angs, start=1):
            try:
                pb = _bone(arm, rf'(mixamorig:)?{side}Hand{fname}{j}(_\d+)?')
            except IndexError:
                continue
            q = _Q((1, 0, 0), math.radians(a))
            path = f'pose.bones["{pb.name}"].rotation_quaternion'
            fcs = [act.fcurves.find(path, index=k) for k in range(4)]
            pb.rotation_mode = 'QUATERNION'
            if fcs[0] is None:
                fcs = [act.fcurves.new(path, index=k, action_group=pb.name) for k in range(4)]
            for k, fc in enumerate(fcs):
                idx = {int(round(fc.keyframe_points[i].co[0])): i for i in range(len(fc.keyframe_points))}
                new = []
                for f in range(f0 - blend, f1 + blend + 1):
                    w = 1.0 if f0 <= f <= f1 else max(0.0, 1 - min(abs(f - f0), abs(f - f1)) / blend)
                    w = w * w * (3 - 2 * w)
                    base = fc.keyframe_points[idx[f]].co[1] if f in idx else (1.0 if k == 0 else 0.0)
                    v = base * (1 - w) + q[k] * w
                    if f in idx: fc.keyframe_points[idx[f]].co[1] = v
                    else: new.append((f, v))
                for f, v in new:
                    fc.keyframe_points.insert(f, v)
                fc.update()
    return phone
