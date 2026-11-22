"""Layers on top of the mocap (allowed by CLAUDE.md 11): hands on props (arm IK via mocap.arm_ik),
finger poses for holding objects, props parented to hands, small head turns."""
import bpy, math, sys, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, "/home/user/My-videos/mocap")
import mocap


def _unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def ease(u):
    u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)


def weight_curve(n, f_in, f_full, f_out=None, f_end=None):
    """0 before f_in, eases to 1 at f_full, (optionally) back to 0 between f_out and f_end. 0-based frame indices."""
    f = np.arange(n, dtype=float)
    w = ease((f - f_in) / max(f_full - f_in, 1e-6))
    if f_out is not None:
        w = w * (1 - ease((f - f_out) / max(f_end - f_out, 1e-6)))
    return w


def hand_frame(T, side):
    """rest-pose hand axes (world): fingers direction f, palm normal n (pointing out of the palm)"""
    h = T.H[T.map[side + 'Hand']]; m1 = T.H[T.map[side + 'HandMiddle1']]
    i1 = T.H[T.map[side + 'HandIndex1']]; p1 = T.H[T.map[side + 'HandPinky1']]
    f = _unit(m1 - h)
    sgn = 1 if side == 'Left' else -1
    n = _unit(np.cross(i1 - h, p1 - h)) * sgn          # same convention as mocap._finger_curl
    # make sure n is the palm side: in a palms-down rest pose the palm faces down
    if n[2] > 0: n = -n
    n = _unit(n - (n @ f) * f)
    return f, n


def frame_rot(f0, n0, f1, n1):
    """rotation taking the orthonormal frame (f0, n0) to (f1, n1)"""
    f1 = _unit(np.asarray(f1, float)); n1 = np.asarray(n1, float); n1 = _unit(n1 - (n1 @ f1) * f1)
    A = np.stack([f0, n0, np.cross(f0, n0)], 1); B = np.stack([f1, n1, np.cross(f1, n1)], 1)
    return B @ A.T


def delta(T, M, name):
    i = T.map[name]
    return M[:, i] @ T.R[i].T


def set_delta_subtree(T, M, name, D, w=None):
    """give bone `name` the world delta rotation D[F,3,3] (blend weight w[F]); children follow rigidly"""
    i = T.map[name]
    cur = M[:, i] @ T.R[i].T
    if w is not None:
        D = mocap.slerp_mats(cur, D, w) if hasattr(mocap, 'slerp_mats') else D
    rel = D @ np.swapaxes(cur, -1, -2)
    desc = {i}
    for k in T.order:
        if T.parent[k] in desc: desc.add(k)
    M = M.copy()
    for k in desc:
        M[:, k] = rel @ M[:, k]
    return M


def curl_fingers(T, M, side, curl, w=None, thumb=None):
    """finger pose for gripping: curl = dict finger -> (deg1, deg2, deg3) flexion toward the palm (rest = straight)"""
    f0, n0 = hand_frame(T, side)
    ih = T.map[side + 'Hand']
    Dh = M[:, ih] @ T.R[ih].T
    F = len(M); M = M.copy()
    if w is None: w = np.ones(F)
    for fname, angs in curl.items():
        acc = np.repeat(np.eye(3)[None], F, 0)
        for k in (1, 2, 3):
            b = T.j(f'{side}Hand{fname}{k}'); c = T.j(f'{side}Hand{fname}{k + 1}')
            if b is None: continue
            d = _unit(T.H[c] - T.H[b]) if c is not None else f0
            ax = np.cross(d, n0)                               # rotating about this moves the tip toward the palm side
            if fname == 'Thumb':
                ax = _unit(np.cross(d, n0)) * 0.5 + f0 * (-0.85 if side == 'Left' else 0.85)   # thumb closes across the palm
            Rk = mocap.rot_axis(_unit(ax), math.radians(angs[k - 1]))
            acc = acc @ Rk
            # world = hand delta * accumulated local curls * rest
            tgt = Dh @ acc @ T.R[b]
            M[:, b] = mocap.slerp_mats(M[:, b], tgt, w)
    return M


def reach(T, M, hips, side, wrist_target, w, pole=(0.95, -0.40, 0.20)):
    """blend arm IK so the wrist goes to wrist_target[F,3] with weight w[F].
    pole = where the elbow points in the body frame (outward, up, forward): default out and down, like a real arm
    holding something to the head - never through the chest."""
    P = mocap.target_fk(T, M, hips)
    ia, ie, ih = T.map[side + 'Arm'], T.map[side + 'ForeArm'], T.map[side + 'Hand']
    sh, el, wr = P[:, ia], P[:, ie], P[:, ih]
    tgt = wr + (wrist_target - wr) * w[:, None]
    left = _unit(P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]); up = np.array([0, 0, 1.0])
    fwd = np.cross(left, up); out = left * (1 if side == 'Left' else -1)
    pdir = out * pole[0] + up * pole[1] + fwd * pole[2]
    cur = _unit(el - (sh + wr) / 2)
    pd = _unit(cur * (1 - w[:, None]) + _unit(pdir) * w[:, None])
    new_el, new_wr = mocap.two_bone_ik(sh, el, wr, tgt, sh + pd * 2.0 + (tgt - sh) * 0.5)
    M = M.copy()
    R1 = mocap.swing(el - sh, new_el - sh)
    el1 = sh + np.einsum('fij,fj->fi', R1, el - sh)
    wr1 = el1 + np.einsum('fij,fj->fi', R1, wr - el)
    R2 = mocap.swing(wr1 - el1, new_wr - el1)
    M[:, ia] = R1 @ M[:, ia]
    M[:, ie] = R2 @ R1 @ M[:, ie]
    return M


def head_axes(T, M, hips):
    """per-frame head centre, and world axes (left, forward, up) of the head"""
    P = mocap.target_fk(T, M, hips)
    ih = T.map['Head']; D = M[:, ih] @ T.R[ih].T
    psi = math.radians(mocap.rest_heading(T))
    fwd0 = np.array([math.sin(psi), -math.cos(psi), 0.0]); left0 = np.array([math.cos(psi), math.sin(psi), 0.0]) * 1.0
    left0 = np.cross(np.array([0, 0, 1.0]), fwd0)
    hh = 0.145 * float(T.H[ih][2] - min(T.H[T.map['LeftFoot']][2], T.H[T.map['RightFoot']][2]) + 0.09)
    return P[:, ih], D, fwd0, left0, hh, P


def phone_to_ear(arm, res, side, w, phone=None, tilt=0.0):
    """hold a phone to the ear on `side` ('Left'/'Right') with blend weight w[F].
    Wrist placed by arm IK relative to the head, hand turned palm-to-head, fingers wrapped; phone parented to the hand."""
    T = res.T; M = res.M; hips = res.hips
    hp, Dh, fwd0, left0, hh, P = head_axes(T, M, hips)
    sg = 1.0 if side == 'Left' else -1.0
    out0 = left0 * sg                                             # outward from that ear (rest frame)
    up0 = np.array([0, 0, 1.0])
    f0, n0 = hand_frame(T, side)
    # hand orientation in the head frame: fingers up and a little back, palm facing the head
    f1 = _unit(up0 * 0.90 - fwd0 * 0.34 + out0 * 0.12); n1 = -out0 * 0.96 + fwd0 * 0.25
    R_hand_head = frame_rot(f0, n0, f1, n1)
    Dhand = Dh @ R_hand_head
    M = set_delta_subtree(T, M, side + 'Hand', Dhand, w)
    # where the palm must be: phone flat against the ear / cheek
    ih = T.map[side + 'Hand']; m1 = T.map[side + 'HandMiddle1']
    hand_len = float(np.linalg.norm(T.H[m1] - T.H[ih]))
    palm_rest = (T.H[m1] - T.H[ih]) * 0.80 + n0 * 0.030           # palm centre relative to the wrist (rest)
    ear_local = out0 * (0.325 * hh + 0.016) + up0 * (0.36 * hh) + fwd0 * (0.02 * hh)   # phone centre, head frame
    phone_c = hp + np.einsum('fij,j->fi', Dh, ear_local)
    wrist = phone_c - np.einsum('fij,j->fi', Dhand, palm_rest)
    M = reach(T, M, hips, side, wrist, w)
    M = set_delta_subtree(T, M, side + 'Hand', Dhand, w)          # IK keeps the hand's world rotation; re-assert
    grip = {'Index': (38, 42, 25), 'Middle': (42, 45, 28), 'Ring': (46, 46, 28), 'Pinky': (50, 48, 30), 'Thumb': (18, 14, 10)}
    M = curl_fingers(T, M, side, grip, w)
    res.M = M
    mocap.write_action(T, M, hips, res.frames[0], res.action.name)
    if phone is not None:
        attach_to_hand(arm, T, side, phone, palm_rest, f0, n0)
    return res


def attach_to_hand(arm, T, side, obj, palm_rest, f0, n0, thickness=0.0095, roll=0.0):
    """parent a phone-like object (long axis +Z, screen -Y) into the palm: back against the palm, top toward the fingers.
    Must be called while the armature is evaluated at REST (we place it with rest matrices)."""
    ih = T.map[side + 'Hand']; bname = T.bnames[ih]
    c = T.H[ih] + palm_rest + n0 * (thickness / 2 + 0.002)
    z = f0; y = n0                                 # screen (-Y of the phone) faces away from the palm => phone +Y = -n0 ... screen out
    yv = -n0 * -1.0                                # phone -Y (screen) should point along +n0 (away from the palm, toward the head)
    Y = -n0
    X = np.cross(Y, z)
    Rm = Matrix(np.stack([X, Y, z], 1).tolist()).to_4x4()
    Mw = Matrix.Translation(Vector(c)) @ Rm
    bone = arm.data.bones[bname]
    rest_world = arm.matrix_world @ bone.matrix_local
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = bname
    # bone-parent space = bone matrix translated to the tail
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = (rest_world @ Matrix.Translation((0, bone.length, 0))).inverted() @ Mw
    return obj


def head_turn(arm, res, yaw_deg, pitch_deg=None, w=None):
    """small extra head turn (deg arrays or scalars per frame), shared neck 35% / head 65%"""
    T = res.T; M = res.M.copy(); F = len(M)
    yaw = np.broadcast_to(np.radians(yaw_deg), (F,)).astype(float)
    pitch = np.broadcast_to(np.radians(0.0 if pitch_deg is None else pitch_deg), (F,)).astype(float)
    if w is not None: yaw = yaw * w; pitch = pitch * w
    P = mocap.target_fk(T, M, res.hips)
    side = _unit(P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']])
    for bone, share in (('Neck', 0.35), ('Head', 0.65)):
        ib = T.j(bone)
        if ib is None: continue
        R = mocap.rot_axis('Z', yaw * share) @ mocap.rot_axis(side, pitch * share)
        desc = {ib}
        for i in T.order:
            if T.parent[i] in desc: desc.add(i)
        for i in desc: M[:, i] = R @ M[:, i]
    res.M = M
    mocap.write_action(T, M, res.hips, res.frames[0], res.action.name)
    return res


def apply_at(arm, seq, at, heading, start_frame=1, **kw):
    """mocap.apply, but the heading is given by turning the character's top object first
    (rigs with an extra root bone, like Mr Man, end up in the wrong place if heading is passed to apply directly)."""
    top = arm
    while top.parent is not None: top = top.parent
    if arm.animation_data: arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    psi = mocap.rest_heading(mocap.Target(arm))
    top.matrix_world = Matrix.Rotation(math.radians(heading - psi), 4, 'Z') @ top.matrix_world
    bpy.context.view_layer.update()
    return mocap.apply(arm, seq, start_frame=start_frame, at=at, **kw)


def fix_knees(arm, res):
    """a knee that the retarget leaves slightly bent backwards (hyper-extended) is mirrored to the same small
    forward bend: hip and ankle stay exactly where they are (feet stay planted), only the knee moves forward."""
    T = res.T; M = res.M.copy(); hips = res.hips
    P = mocap.target_fk(T, M, hips)
    left = _unit(P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']])
    fwd = np.cross(left, np.array([0, 0, 1.0])); fwd[:, 2] = 0; fwd = _unit(fwd)
    n_fixed = 0
    for side in ('Left', 'Right'):
        iu, il, ia = T.map[side + 'UpLeg'], T.map[side + 'Leg'], T.map[side + 'Foot']
        hp, kn, an = P[:, iu], P[:, il], P[:, ia]
        axis = _unit(an - hp)
        off = kn - (hp + axis * ((kn - hp) * axis).sum(-1, keepdims=True))      # knee offset from the hip-ankle line
        f_perp = _unit(fwd - axis * (fwd * axis).sum(-1, keepdims=True))
        back = (off * f_perp).sum(-1)                                            # < 0 : knee behind the line
        bad = back < 0
        if not bad.any(): continue
        n_fixed += int(bad.sum())
        new_kn = np.where(bad[:, None], kn - 2 * back[:, None] * f_perp, kn)
        R1 = mocap.swing(kn - hp, new_kn - hp)
        R2 = mocap.swing(an - kn, an - new_kn)
        M[:, iu] = np.where(bad[:, None, None], R1 @ M[:, iu], M[:, iu])
        M[:, il] = np.where(bad[:, None, None], R2 @ M[:, il], M[:, il])
    res.M = M
    mocap.write_action(T, M, hips, res.frames[0], res.action.name)
    return n_fixed
