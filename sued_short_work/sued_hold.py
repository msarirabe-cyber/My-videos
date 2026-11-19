"""holding props: hand bone frames (marine-layout autorig fingers), fist / pinch grips"""
import bpy, math
from mathutils import Vector, Matrix, Quaternion
from chars import finger_curl, reach, nz

# per-grip offsets in the hand bone frame (X across the hand, Y along the fingers, Z back of the hand)
GRIPS = {
    'bottle': dict(off=(0.0, 0.075, -0.045), rot=(0, 90, 0), curl=1.35, c1=1.2, thumb=1.0),
    'pencil': dict(off=(0.005, 0.085, -0.028), rot=(0, 90, -20), curl=1.05, c1=0.9, thumb=0.9),
    'gavel': dict(off=(0.0, 0.075, -0.035), rot=(-90, 0, 0), curl=1.4, c1=1.25, thumb=1.0),
    'paper': dict(off=(0.0, 0.07, -0.02), rot=(0, 0, 0), curl=0.5, c1=0.35, thumb=0.5),
    'pole': dict(off=(0.0, 0.07, -0.06), rot=(0, 90, 0), curl=1.3, c1=1.15, thumb=1.0),
    'stamp': dict(off=(0.0, 0.07, -0.04), rot=(0, 90, 0), curl=1.35, c1=1.2, thumb=1.0),
}


def hand_matrix(arm, side, bone='hand'):
    bpy.context.view_layer.update()
    return arm.matrix_world @ arm.pose.bones[f'{bone}.{side}'].matrix


def grip_local(name, side):
    g = GRIPS[name]; sx = 1 if side == 'L' else -1
    rx, ry, rz = (math.radians(a) for a in g['rot'])
    R = Matrix.Rotation(rx, 4, 'X') @ Matrix.Rotation(ry * sx, 4, 'Y') @ Matrix.Rotation(rz * sx, 4, 'Z')
    o = g['off']
    return Matrix.Translation((o[0] * sx, o[1], o[2])) @ R


def grip_fingers(name, side, pose, amount=1.0):
    g = GRIPS[name]
    loc = finger_curl(side, g['curl'] * amount, g['thumb'] * amount)
    for f in ('index', 'middle', 'ring', 'pinky'):
        a = loc[f'{f}1.{side}']; loc[f'{f}1.{side}'] = (-g['c1'] * amount, a[1], a[2])
    pose.setdefault('local', {}).update(loc)
    return pose


def hold(obj, arm, side, name, frame=None, extra=Matrix.Identity(4)):
    """place obj in the hand per its grip; key it"""
    obj.rotation_mode = 'QUATERNION'
    obj.matrix_world = hand_matrix(arm, side) @ grip_local(name, side) @ extra
    if frame is not None:
        obj.keyframe_insert('location', frame=frame); obj.keyframe_insert('rotation_quaternion', frame=frame)


def wrist_for(obj_matrix, arm, side, name):
    """inverse of hold: where the hand bone frame must be so the object sits at obj_matrix"""
    return obj_matrix @ grip_local(name, side).inverted()


def hand_frame(arm, side, N=lambda n: n, n_off=0.022, f_off=1.05):
    """rig-independent palm frame from the finger joints: c (grip centre, in front of the palm), n (out of the palm),
    f (toward the knuckles), a (pinky -> index side). Works for marine-layout and RPM rigs."""
    bpy.context.view_layer.update()
    M = arm.matrix_world; pb = arm.pose.bones
    def hp(n): return M @ pb[N(n)].head
    def tp(n): return M @ pb[N(n)].tail
    W = hp(f'hand.{side}'); M1 = hp(f'middle1.{side}'); I1 = hp(f'index1.{side}'); P1 = hp(f'pinky1.{side}')
    f = (M1 - W); L = f.length; f.normalize()
    a = (I1 - P1); a = (a - f * a.dot(f)).normalized()
    n = f.cross(a).normalized()
    tip = tp(f'middle3.{side}')
    if (tip - M1).dot(n) < 0: n = -n                      # the palm faces where the fingers curl
    c = W + f * (L * f_off) + n * n_off
    return dict(c=c, n=n, f=f, a=a, W=W, L=L)


def hold_in_fist(obj, arm, side, axis_local=Vector((0, -1, 0)), grip_local=Vector((0, -0.2, 0)), N=lambda n: n, roll=0.0, frame=None,
                 toward='index'):
    """put obj so that its local axis (axis_local, from grip toward the far end) runs across the fist (toward the index/thumb
    side, or the pinky side), with grip_local at the grip centre"""
    hf = hand_frame(arm, side, N)
    ax = hf['a'] if toward == 'index' else -hf['a']
    ax = (Matrix.Rotation(roll, 3, hf['f']) @ ax).normalized()
    # build the object's rotation: local axis -> ax, local Z -> palm normal (projected)
    al = Vector(axis_local).normalized()
    q1 = al.rotation_difference(ax)
    zl = q1 @ Vector((0, 0, 1)); want = hf['n'] - ax * hf['n'].dot(ax)
    if want.length > 1e-6 and (zl - ax * zl.dot(ax)).length > 1e-6:
        zl_p = (zl - ax * zl.dot(ax)).normalized(); want.normalize()
        ang = math.atan2(ax.dot(zl_p.cross(want)), zl_p.dot(want)); q1 = Quaternion(ax, ang) @ q1
    obj.rotation_mode = 'QUATERNION'; obj.rotation_quaternion = q1
    obj.location = hf['c'] - (q1 @ Vector(grip_local))
    if frame is not None:
        obj.keyframe_insert('location', frame=frame); obj.keyframe_insert('rotation_quaternion', frame=frame)
    return hf


def fist_on_handle(P, arm, pose, side, grip_pt, handle_dir, finger_hint, pole, N=lambda n: n, iters=4, extra_apply=None, radius=None):
    """solve the arm so the fist closes around a handle at grip_pt running along handle_dir (pinky -> index side),
    fingers wrapping roughly along finger_hint. Iterates: reach the wrist, then roll the hand about its finger axis."""
    hd = Vector(handle_dir).normalized()
    f = Vector(finger_hint); f = (f - hd * f.dot(hd)).normalized()
    names = (N(f'upper_arm.{side}'), N(f'forearm.{side}'), N(f'hand.{side}'))
    hb = N(f'hand.{side}')
    pose.setdefault('wup', {})
    n_off = 0.022 if radius is None else 0.017 + radius
    f_off = 1.05 if radius is None else 0.95
    hf = None
    for k in range(iters):
        if hf is None:
            wrist = Vector(grip_pt) - f * 0.09
        else:
            wrist = wrist + (Vector(grip_pt) - hf['c'])
        reach(P, pose, side, wrist, pole, f, names=names, max_bend=70.0)
        if hf is not None:
            # roll: rotate the current bone Z about the hand axis by the angle from the measured pinky->index axis to hd
            Mb = arm.matrix_world @ arm.pose.bones[hb].matrix
            zc = Mb.col[2].xyz.normalized(); yb = Mb.col[1].xyz.normalized()
            a_now = hf['a'] - yb * hf['a'].dot(yb); a_want = hd - yb * hd.dot(yb)
            if a_now.length > 1e-6 and a_want.length > 1e-6:
                a_now.normalize(); a_want.normalize()
                ang = math.atan2(yb.dot(a_now.cross(a_want)), a_now.dot(a_want))
                pose['wup'][hb] = Matrix.Rotation(ang, 3, yb) @ zc
        P.apply(pose)
        if extra_apply: extra_apply(pose)
        hf = hand_frame(arm, side, N, n_off, f_off)
    return hf


def place_handle(obj, grip_pt, handle_dir, up_hint=Vector((0, 0, 1)), axis_local=Vector((0, 1, 0)), grip_local=Vector((0, -0.2, 0)), frame=None):
    """object pose from its handle: local axis_local -> handle_dir, local grip point at grip_pt"""
    hd = Vector(handle_dir).normalized(); al = Vector(axis_local).normalized()
    q = al.rotation_difference(hd)
    zl = q @ Vector((0, 0, 1)); zl = zl - hd * zl.dot(hd); uh = Vector(up_hint) - hd * Vector(up_hint).dot(hd)
    if zl.length > 1e-6 and uh.length > 1e-6:
        zl.normalize(); uh.normalize(); q = Quaternion(hd, math.atan2(hd.dot(zl.cross(uh)), zl.dot(uh))) @ q
    obj.rotation_mode = 'QUATERNION'; obj.rotation_quaternion = q; obj.location = Vector(grip_pt) - q @ Vector(grip_local)
    if frame is not None:
        obj.keyframe_insert('location', frame=frame); obj.keyframe_insert('rotation_quaternion', frame=frame)
