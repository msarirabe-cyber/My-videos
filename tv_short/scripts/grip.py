"""Hammer held in both hands: per frame, turn the hands so the handle runs across
both palms, curl the fingers around it, and place the hammer so its handle passes
through both grips (lower half of the handle), striking face toward the swing."""
import bpy, numpy as np, math
from mathutils import Vector, Matrix

HANDLE_R = 0.0135
CS = {'R': 1.0, 'L': -1.0}   # finger-curl sign per hand (negative degrees x CS = toward the palm)


def _palm(arm, side):
    """world palm centre and palm normal (direction the fingers curl toward)"""
    pb = arm.pose.bones['hand.' + side]
    M = arm.matrix_world @ pb.matrix
    L = pb.length * arm.matrix_world.to_scale()[0]
    y = (M.to_3x3() @ Vector((0, 1, 0))).normalized(); z = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
    return M.translation, y, z, L


def palm_normal_sign(arm, side, curl_deg=-60):
    """+1 if the fingers curl toward the hand's local +Z"""
    pbs = [arm.pose.bones[f'middle{k}.{side}'] for k in (1, 2, 3)]
    for pb in pbs: pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    t0 = arm.matrix_world @ pbs[2].tail
    for pb in pbs: pb.rotation_euler = (math.radians(curl_deg * CS[side]), 0, 0)
    bpy.context.view_layer.update()
    t1 = arm.matrix_world @ pbs[2].tail
    for pb in pbs: pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    h = arm.pose.bones['hand.' + side]; Mz = (arm.matrix_world @ h.matrix).to_3x3() @ Vector((0, 0, 1))
    return 1.0 if (t1 - t0).dot(Mz) > 0 else -1.0


def grip_points(arm, sides, nsign):
    out = {}
    for s in sides:
        o, y, z, L = _palm(arm, s)
        out[s] = o + y * (0.55 * L) + z * nsign[s] * (HANDLE_R + 0.020)
    return out


def orient_hand(arm, side, d, frame):
    """rotate hand.<side> (about the wrist) so its across-palm axis X lies along the handle d"""
    pb = arm.pose.bones['hand.' + side]
    Mw = arm.matrix_world @ pb.matrix
    R = Mw.to_3x3().normalized()
    X, Y = R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0))
    Xn = d if X.dot(d) >= 0 else -d
    Yn = (Y - Y.dot(Xn) * Xn).normalized()
    Zn = Xn.cross(Yn)
    Rn = Matrix((Xn, Yn, Zn)).transposed()
    sc = Mw.to_scale()
    Mn = Matrix.LocRotScale(Mw.translation, Rn.to_quaternion(), sc)
    pb.matrix = arm.matrix_world.inverted() @ Mn
    bpy.context.view_layer.update()
    pb.keyframe_insert('rotation_quaternion', frame=frame)


def body_frame(arm):
    sp = arm.matrix_world @ arm.pose.bones['Spine2'].head
    l = arm.matrix_world @ arm.pose.bones['upper_arm.L'].head; r = arm.matrix_world @ arm.pose.bones['upper_arm.R'].head
    right = (r - l); right.z = 0; right.normalize()
    fwd = Vector((0, 0, 1)).cross(right)          # facing direction
    return (l + r) / 2, fwd, right


def _rot(v, axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis.normalized()) @ v


def solve(arm, hammer, frames, cock, gap=-0.092, curl=(-72, -82, -58), thumb=(-25, -40, -45), iters=4):
    """frames: frame numbers he holds the hammer; cock(f) = wrist-cock degrees (handle tilted
    up/back from the arm line; ~0 at contact). Right hand grips the handle, left hand IK'd onto it `gap` along the
    handle (negative = below the right hand, at the butt end) - both on the lower half."""
    from fingers import curl as fcurl
    nsign = {s: palm_normal_sign(arm, s) for s in ('L', 'R')}
    tgt = bpy.data.objects.get('GripL_target')
    if tgt is None:
        tgt = bpy.data.objects.new('GripL_target', None); bpy.context.scene.collection.objects.link(tgt)
    pbf = arm.pose.bones['forearm.L']
    ik = pbf.constraints.get('GripIK') or pbf.constraints.new('IK')
    ik.name = 'GripIK'; ik.target = tgt; ik.chain_count = 2; ik.use_tail = True
    fset = set(frames)
    # IK only while holding
    ik.influence = 0.0; ik.keyframe_insert('influence', frame=min(frames) - 1)
    ik.influence = 0.0; ik.keyframe_insert('influence', frame=max(frames) + 1)
    for f in frames:
        ik.influence = 1.0; ik.keyframe_insert('influence', frame=f)
    for f in frames:
        bpy.context.scene.frame_set(f)
        for it in range(iters):
            g = grip_points(arm, ('L', 'R'), nsign)
            sh, fwd, right = body_frame(arm)
            d = _rot((g['R'] - sh).normalized(), right, cock(f)).normalized()
            orient_hand(arm, 'R', d, f)
            g = grip_points(arm, ('R',), nsign)
            want = g['R'] + d * gap
            # wrist target so that the left grip point lands on `want`
            pbh = arm.pose.bones['hand.L']
            wrist = (arm.matrix_world @ pbh.matrix).translation
            gl = grip_points(arm, ('L',), nsign)['L']
            tgt.location = want - (gl - wrist)
            bpy.context.view_layer.update()
            orient_hand(arm, 'L', d, f)
        tgt.keyframe_insert('location', frame=f)
        g = grip_points(arm, ('L', 'R'), nsign)
        low = min((g['R'] - g['R']).dot(d), (g['L'] - g['R']).dot(d))      # lower grip along the handle
        butt = g['R'] + d * (low - 0.035)
        face = d.cross(right)
        if face.length < 1e-3: face = fwd.copy()
        face = (face - face.dot(d) * d).normalized()
        Y = d.cross(face)
        R = Matrix((face, Y, d)).transposed()
        hammer.matrix_world = Matrix.LocRotScale(butt, R.to_quaternion(), Vector((1, 1, 1)))
        hammer.keyframe_insert('location', frame=f); hammer.keyframe_insert('rotation_euler', frame=f)
        for s in ('L', 'R'):
            fc = {k: tuple(c * CS[s] for c in curl) for k in ('index', 'middle', 'ring', 'pinky')}
            fc['thumb'] = tuple(c * CS[s] for c in thumb)
            fcurl(arm, s, fc, frame=f)
    return nsign
