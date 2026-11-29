"""Motion helpers for copcar_short on top of mocap.py (all body motion is CMU mocap):
- warp(res, anchors): bend the hips path so the character arrives exactly at the planned spots (small offsets,
  feet re-planted afterwards), optional yaw correction
- reach(res, side, targets, w): arm IK toward per-frame targets with an eased weight 0..1
- hand_pose(rig, side, frames, fingers, palm, w): hand bone orientation blended with the mocap one
- finger_blend(rig, side, frames, grip_angles, w): relaxed -> grip finger curl
"""
import math, bpy
import numpy as np
from mathutils import Quaternion, Vector, Matrix
import mocap, pose_cast

FPS = 30


def F(t):
    return int(round(t * FPS)) + 1


def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(n, f_in0, f_in1, f_out0=None, f_out1=None, start_frame=1):
    """eased weight per frame index (0-based array of length n) for absolute frames"""
    fr = np.arange(n) + start_frame
    w = ease((fr - f_in0) / max(1, f_in1 - f_in0))
    if f_out0 is not None:
        w = w * (1 - ease((fr - f_out0) / max(1, f_out1 - f_out0)))
    return w


def warp(res, anchors, start_frame=1, replant=True):
    """anchors: list of (frame, (x, y)) - where the hips must be at that frame. Offsets are interpolated
    (eased) between anchors and held after the last one; frames before the first anchor are untouched."""
    n = len(res.hips)
    fr = np.arange(n) + start_frame
    off = np.zeros((n, 2))
    pts = [(anchors[0][0], np.zeros(2))]
    for f, xy in anchors[1:]:
        i = f - start_frame
        pts.append((f, np.array(xy) - res.hips[i, :2]))
    # piecewise eased interpolation of the offsets
    for (fa, oa), (fb, ob) in zip(pts[:-1], pts[1:]):
        m = (fr >= fa) & (fr <= fb)
        off[m] = oa + (ob - oa) * ease((fr[m] - fa) / max(1, fb - fa))[:, None]
    off[fr > pts[-1][0]] = pts[-1][1]
    res.hips = res.hips.copy()
    res.hips[:, :2] += off
    if replant:
        res.M, res.hips, _ = mocap.foot_plant(res.T, res.M, res.hips, FPS, res.floor_z)
    return off


def yaw_fix(res, f0, f1, deg, start_frame=1):
    """turn the character by `deg` (ccw from above) progressively between frames f0..f1 (and after),
    about the hips at each frame - corrects the facing at the end of a walk"""
    n = len(res.M)
    w = ramp(n, f0, f1, start_frame=start_frame)
    R = mocap.rot_axis('Z', np.radians(deg) * w)
    res.M = np.einsum('fij,fbjk->fbik', R, res.M)
    # hips path after f0 rotates about the hips position at f0
    i0 = f0 - start_frame
    c = res.hips[i0].copy()
    d = res.hips - c
    res.hips = c + np.einsum('fij,fj->fi', R, d)
    res.hips[:i0] = c + d[:i0]


def reach(res, side, targets, w):
    """targets [n,3] wrist positions; w [n] weights. Arm IK toward lerp(current wrist, target, w)."""
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    cur = P[:, T.map[side + 'Hand']]
    tgt = cur + (np.asarray(targets) - cur) * np.asarray(w)[:, None]
    res.M = mocap.arm_ik(T, res.M, res.hips, side, tgt, P)


def _bone_q(rig, bone, frame):
    act = rig.animation_data.action
    fc = [act.fcurves.find(f'pose.bones["{bone}"].rotation_quaternion', index=i) for i in range(4)]
    if all(fc):
        return Quaternion([c.evaluate(frame) for c in fc])
    return rig.pose.bones[bone].rotation_quaternion.copy()


def hand_pose(rig, side, frames, fingers_fn, palm_fn, w):
    """per frame: world finger direction / palm direction (callables of frame); slerp with mocap by w"""
    import officer_seat
    bone = side + "Hand"
    pb = rig.pose.bones[bone]
    sc = bpy.context.scene
    for f, wi in zip(frames, w):
        if wi <= 0:
            continue
        sc.frame_set(f)
        q0 = _bone_q(rig, bone, f)
        officer_seat.set_hand_world(rig, bone, fingers_fn(f), palm_fn(f))
        q1 = pb.rotation_quaternion.copy()
        if q0.dot(q1) < 0:
            q1.negate()
        # wrist limit (CLAUDE.md 10.2): never more than 75 deg between forearm and hand - back off the blend
        fa = rig.pose.bones[side + "ForeArm"]
        fdir = (fa.tail - fa.head).normalized()
        w_ = float(wi)
        for _ in range(12):
            pb.rotation_quaternion = q0.slerp(q1, w_)
            bpy.context.view_layer.update()
            if math.degrees(fdir.angle((pb.tail - pb.head).normalized())) <= 75.0 or w_ < 0.02:
                break
            w_ *= 0.85
        pb.rotation_quaternion = q0.slerp(q1, w_)
        pb.keyframe_insert("rotation_quaternion", frame=f, group="hand")


def finger_blend(rig, side, frames, grip, w):
    """grip: {bone: degrees}; relaxed pose (pose_cast.RELAX) -> grip by weight w (per frame); keyed"""
    for f, wi in zip(frames, w):
        for F_, angs in pose_cast.RELAX.items():
            for k, a in zip((1, 2, 3), angs):
                bn = f"{side}Hand{F_}{k}"
                pb = rig.pose.bones.get(bn)
                if pb is None:
                    continue
                g = grip.get(bn, a)
                ang = a + (g - a) * float(wi)
                pb.rotation_mode = 'QUATERNION'
                pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(ang))
                pb.keyframe_insert("rotation_quaternion", frame=f, group="fingers")
