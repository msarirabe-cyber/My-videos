"""Old-woman wrapper around mocap/mocap.py (does NOT change the shared file):
    import posefix
    res = posefix.apply_clean(rig, seq, start_frame=1, at=(0, 0), heading=0, name="old_woman__walk")
= mocap.apply + (1) Gaussian smoothing of every bone rotation and the hips (no shaking, UPDATES 2026-11-29 jitter scan)
  BEFORE foot planting (so planted feet stay locked), (2) her STOOP (rounded upper back, head forward - kept in every
  clip, never a sideways lean), (3) head always level: sideways roll of the head removed while upright, (4) face/finger
  fcurves stripped, relaxed hands keyed once (fingers curl toward the palm; grips are added per video).
The rig faces -Y at rest (MPFB), so mocap.apply's 'turned' branch is never needed here."""
import math
import numpy as np
import mocap
from mocap import Target, rot_axis, mat_to_quat, quat_to_mat, target_fk, fix_arms, capsule_radii, foot_plant, write_action, place

# ---- mocap.py patch (kept here, the shared file is not edited): knees always bend FORWARD in the IK
_orig_leg_ik = mocap.leg_ik


def leg_ik_forward(T, M, hips, side, target, P=None):
    """mocap.leg_ik with the pole forced in front of the leg (pelvis frame), so a locked / slightly hyperextended
    mocap knee can never be solved bending backwards (CLAUDE 10.2: knees never bend backward)."""
    if P is None:
        P = target_fk(T, M, hips)
    iu, il, ia = T.map[side + 'UpLeg'], T.map[side + 'Leg'], T.map[side + 'Foot']
    hp, kn, an = P[:, iu], P[:, il], P[:, ia]
    h = T.map['Hips']
    fwd = np.einsum('fij,j->fi', M[:, h] @ T.R[h].T, np.array([0.0, -1.0, 0.0]))     # pelvis forward, any posture
    L = an - hp
    Ln = L / (np.linalg.norm(L, axis=-1, keepdims=True) + 1e-9)
    f = fwd - (fwd * Ln).sum(-1, keepdims=True) * Ln
    f /= np.linalg.norm(f, axis=-1, keepdims=True) + 1e-9
    pv = kn - (hp + an) / 2
    pv = pv - (pv * Ln).sum(-1, keepdims=True) * Ln
    n = np.linalg.norm(pv, axis=-1, keepdims=True)
    c = (pv * f).sum(-1, keepdims=True)
    # keep the mocap's knee direction when it points forward, otherwise use the pelvis-forward direction
    pv = np.where(c > 0.3 * n, pv, f * np.maximum(n, 0.02) + (pv - c * f) * 0.5)
    out = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
    out /= np.linalg.norm(out, axis=-1, keepdims=True) + 1e-9
    if side == 'Right':
        out = -out
    co = (pv * out).sum(-1, keepdims=True)
    pv = pv - np.minimum(co, 0) * out
    pole = kn + pv * 2.0
    new_knee, new_ank = mocap.two_bone_ik(hp, kn, an, target, pole)
    M0 = M; M = M.copy()
    R1 = mocap.swing(kn - hp, new_knee - hp)
    kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp)
    an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
    R2 = mocap.swing(an1 - kn1, new_ank - kn1)
    M[:, iu] = R1 @ M[:, iu]
    M[:, il] = R2 @ R1 @ M[:, il]
    return mocap._carry_twins(T, M0, M, (iu, il))


mocap.leg_ik = leg_ik_forward

def gsmooth(x, sigma, axis=0):
    """Gaussian smoothing with odd (point-reflected) padding: keeps the slope at the clip ends, so a smoothed clip
    does not flatten out (and kink) on its first / last frames"""
    from scipy.ndimage import gaussian_filter1d
    x = np.asarray(x, float)
    n = x.shape[axis]
    k = int(min(n - 1, max(2, round(4 * sigma))))
    if k < 1:
        return x
    xs = np.moveaxis(x, axis, 0)
    a = 2 * xs[0] - xs[k:0:-1]
    b = 2 * xs[-1] - xs[-2:-k - 2:-1]
    y = gaussian_filter1d(np.concatenate([a, xs, b]), sigma, axis=0, mode='nearest')[k:k + n]
    return np.moveaxis(y, 0, axis)


# stoop (degrees, forward flexion about the body's left-right axis), applied in each bone's own frame
STOOP = {"Spine1": 5.0, "Spine2": 9.0, "Neck": -4.0, "Head": -1.0}
FINGER_RELAX = {"Index": (8, 14, 10), "Middle": (11, 17, 12), "Ring": (14, 20, 14), "Pinky": (18, 24, 16), "Thumb": (10, 10, 8)}
THUMB_AX = {1: (0.0, 0.0, 1.0), 2: (1.0, 0.0, 0.0), 3: (1.0, 0.0, 0.0)}   # thumb opposes about +Z (see hands.py)


def descendants(T, i):
    out = [i]
    for j in T.order:
        if T.parent[j] in out and j not in out:
            out.append(j)
    return out


def rotate_subtree(T, M, i, R):
    """R[F,3,3] world rotation applied about bone i's head to bone i and all its children (M = world rotations)"""
    for j in descendants(T, i):
        M[:, j] = R @ M[:, j]
    return M


def local_axis_rot(T, M, i, world_rest_axis, ang):
    """world rotation per frame = rotation about bone i's CURRENT version of world_rest_axis by ang[F] (rad)"""
    a_loc = T.R[i].T @ np.asarray(world_rest_axis, float)
    ax = np.einsum('fij,j->fi', M[:, i], a_loc)
    ang = np.broadcast_to(np.asarray(ang, float), (len(M),))
    return rot_axis(ax, ang)


def smooth_motion(M, hips, sigma=1.0, median=5):
    """Gaussian smoothing of every bone's world rotation (quaternions, sign-continuous) and the hips path"""
    from scipy.ndimage import gaussian_filter1d, median_filter
    q = mat_to_quat(M)                                    # [F,B,4]
    for t in range(1, len(q)):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    if median:
        # single-frame glitches in the CMU data (marker swaps) -> 5-frame median first, then Gaussian
        q = median_filter(q, size=(median, 1, 1), mode='nearest')
        hips = median_filter(hips, size=(median, 1), mode='nearest')
    q = gsmooth(q, sigma)
    q /= np.linalg.norm(q, axis=-1, keepdims=True)
    hips = gsmooth(hips, sigma)
    return quat_to_mat(q), hips


WATCH = ["Head", "Neck", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm",
         "LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "Hips"]


def shake_frames(T, M, hips, lim_mm=1.6, lim_deg=1.6):
    """per-frame shaking measure (same as qa_scan: >6 Hz residual, 2nd difference) -> bool mask [F]"""
    from scipy.signal import butter, filtfilt
    F = len(M)
    if F < 16:
        return np.zeros(F, bool)
    bb, ba = butter(4, 6.0 / 15.0)
    hp = lambda x: x - filtfilt(bb, ba, x, axis=0, padtype='odd', padlen=min(12, F - 2))
    P = target_fk(T, M, hips)
    bad = np.zeros(F, bool)
    q = mat_to_quat(M)
    for t in range(1, F):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    for b in WATCH:
        i = T.j(b)
        if i is None:
            continue
        jp = np.linalg.norm(np.diff(hp(P[:, i]), 2, axis=0), axis=1) * 1000
        jr = np.degrees(2 * np.linalg.norm(np.diff(hp(q[:, i]), 2, axis=0), axis=1))
        m = (jp > lim_mm) | (jr > lim_deg)
        bad[1:-1] |= m
    return bad


def despike(T, M, hips, iters=10):
    """blend only the shaking frames toward a strongly smoothed version (whole body incl. the pelvis), then put the
    ankles back exactly where they were with the forward-knee leg IK (feet stay planted, foot rotation kept)"""
    from scipy.ndimage import gaussian_filter1d, binary_dilation
    P0 = target_fk(T, M, hips)
    ank = {s_: P0[:, T.map[s_ + 'Foot']].copy() for s_ in ("Left", "Right")}
    footrot = {s_: M[:, T.map[s_ + 'Foot']].copy() for s_ in ("Left", "Right")}
    changed = False
    for it in range(iters):
        bad = shake_frames(T, M, hips)
        if not bad.any():
            break
        changed = True
        Ms, hs = smooth_motion(M, hips, 2.0 + it, median=0)
        w = gaussian_filter1d(binary_dilation(bad, iterations=3).astype(float), 1.5)
        w = np.clip(w / max(w.max(), 1e-6) * 1.3, 0, 1)
        qa, qb = mat_to_quat(M), mat_to_quat(Ms)
        sgn = np.sign((qa * qb).sum(-1, keepdims=True)); sgn[sgn == 0] = 1
        q = qa * (1 - w[:, None, None]) + qb * sgn * w[:, None, None]
        q /= np.linalg.norm(q, axis=-1, keepdims=True)
        M = quat_to_mat(q)
        hips = hips * (1 - w[:, None]) + hs * w[:, None]
        for s_ in ("Left", "Right"):
            M[:, T.map[s_ + 'Foot']] = footrot[s_]
            M = leg_ik_forward(T, M, hips, s_, ank[s_])
    return M, hips


def body_radii(T, body_name="OldWoman"):
    """mocap.capsule_radii but from the BODY mesh only (mocap.py also counts every garment of every outfit, which
    makes thighs as wide as the skirt and flags false leg overlaps)"""
    import bpy
    hidden = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name != body_name:
            for m in o.modifiers:
                if m.type == 'ARMATURE' and m.object == T.arm:
                    hidden.append(m); m.object = None
    try:
        return capsule_radii(T)
    finally:
        for m in hidden:
            m.object = T.arm


def widen_stance(T, M, hips, rad, margin=0.006):
    """legs never cross: where the shin / thigh / foot capsules of the two legs overlap, swing both legs out a
    little at the hip (about the pelvis forward axis), eased over time"""
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    P = target_fk(T, M, hips)
    need = np.zeros(len(M))
    for a, b in (("l_shin", "r_shin"), ("l_thigh", "r_thigh"), ("l_foot", "r_foot"), ("l_shin", "r_foot"), ("r_shin", "l_foot")):
        if a in rad and b in rad:
            d = mocap._seg_dist(*mocap.seg_ends(T, a, P), *mocap.seg_ends(T, b, P))
            tol = 0.035 if "thigh" in a else 0.0          # soft thighs may touch (mocap.check self_tol 3.5 cm)
            need = np.maximum(need, rad[a] + rad[b] - tol + margin - d)
    if need.max() <= 0:
        return M, 0.0
    need = gaussian_filter1d(maximum_filter1d(np.maximum(need, 0), 9), 2.0)
    leg = np.linalg.norm(T.head('LeftFoot') - T.head('LeftUpLeg'))
    ang = np.arctan2(need / 2, leg)
    h = T.map['Hips']
    fwd = np.einsum('fij,j->fi', M[:, h] @ T.R[h].T, np.array([0.0, -1.0, 0.0]))
    for s, sgn in (("Left", 1.0), ("Right", -1.0)):
        i = T.j(s + "UpLeg")
        # right-handed turn about the forward (-Y) axis by +a moves a hanging leg toward +X (her left = outward)
        R = rot_axis(fwd, sgn * ang)
        ids = descendants(T, i)
        for tw in mocap._twins(T, i):
            if tw not in ids:
                ids += descendants(T, tw)
        for j in ids:
            M[:, j] = R @ M[:, j]
    return M, float(np.degrees(ang.max()))


def knees_apart(T, M, hips, rad, margin=0.006, iters=4):
    """separate overlapping thighs / shins by swinging each knee OUT about its own hip-ankle line: the ankle (and the
    planted foot) does not move at all, only the knee goes outward"""
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    total = np.zeros(len(M))
    for _ in range(iters):
        P = target_fk(T, M, hips)
        need = np.zeros(len(M))
        for a, b, tol in (("l_shin", "r_shin", 0.0), ("l_thigh", "r_thigh", 0.035)):
            d = mocap._seg_dist(*mocap.seg_ends(T, a, P), *mocap.seg_ends(T, b, P))
            need = np.maximum(need, rad[a] + rad[b] - tol + margin - d)
        if need.max() <= 0:
            break
        need = gaussian_filter1d(maximum_filter1d(np.maximum(need, 0), 7), 1.5)
        for s, sgn in (("Left", 1.0), ("Right", -1.0)):
            iu, il, ia = T.map[s + 'UpLeg'], T.map[s + 'Leg'], T.map[s + 'Foot']
            hp, kn, an = P[:, iu], P[:, il], P[:, ia]
            axis = an - hp
            axn = axis / (np.linalg.norm(axis, axis=-1, keepdims=True) + 1e-9)
            off = kn - hp - (((kn - hp) * axn).sum(-1, keepdims=True)) * axn
            r = np.maximum(np.linalg.norm(off, axis=-1), 0.03)
            ang = np.arcsin(np.clip(need / 2 / r, 0, 0.5))
            # sign: rotate so the knee moves toward the body's outside (+X for her left in the pelvis frame)
            h = T.map['Hips']
            out = np.einsum('fij,j->fi', M[:, h] @ T.R[h].T, np.array([sgn, 0.0, 0.0]))
            test = np.cross(axn, off)                       # direction the knee moves for a + rotation
            sign = np.sign((test * out).sum(-1)); sign[sign == 0] = 1
            R = rot_axis(axn, ang * sign)
            keep = {j: M[:, j].copy() for j in descendants(T, ia)}
            ids = descendants(T, iu)
            for tw in mocap._twins(T, iu):
                if tw not in ids:
                    ids += descendants(T, tw)
            for j in ids:
                M[:, j] = R @ M[:, j]
            for j, m in keep.items():
                M[:, j] = m
        total += need
    return M


def smooth_hips_keep_feet(T, M, hips, sigma=1.5):
    """smooth the pelvis path + rotation (foot planting leaves small steps), then re-solve both legs so the ankles
    stay exactly where they were planted (foot rotations kept)"""
    from scipy.ndimage import gaussian_filter1d
    P = target_fk(T, M, hips)
    ank = {s: P[:, T.map[s + 'Foot']].copy() for s in ("Left", "Right")}
    feet = {s: {j: M[:, j].copy() for j in descendants(T, T.map[s + 'Foot'])} for s in ("Left", "Right")}
    h = T.map['Hips']
    q = mat_to_quat(M[:, h])
    for t in range(1, len(q)):
        if np.dot(q[t], q[t - 1]) < 0:
            q[t] = -q[t]
    q = gsmooth(q, sigma); q /= np.linalg.norm(q, axis=-1, keepdims=True)
    Rn = quat_to_mat(q)
    D = Rn @ np.swapaxes(M[:, h], -1, -2)
    for j in descendants(T, h):
        M[:, j] = D @ M[:, j]
    hips = gsmooth(hips, sigma)
    for s in ("Left", "Right"):
        for j, m in feet[s].items():
            M[:, j] = m
        M = leg_ik_forward(T, M, hips, s, ank[s])
    return M, hips


def knee_guard(T, M, hips, min_deg=-3.0):
    """geometric knee check on every frame (thigh line vs shin, signed about the knee's own hinge axis = Leg local +X):
    where a knee is straighter than min_deg (bent backwards), rotate the shin forward about that axis"""
    out = 0
    for s in ("Left", "Right"):
        iu, il, ia = T.map[s + 'UpLeg'], T.map[s + 'Leg'], T.map[s + 'Foot']
        P = target_fk(T, M, hips)
        u = P[:, il] - P[:, iu]; v = P[:, ia] - P[:, il]
        ax = M[:, il][:, :, 0]
        cosang = (u * v).sum(-1) / (np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1) + 1e-9)
        ang = np.degrees(np.arccos(np.clip(cosang, -1, 1)))
        sign = np.sign((np.cross(u, v) * ax).sum(-1)); sign[sign == 0] = 1
        sang = np.where((sign < 0) & (ang >= 3), -ang, ang)
        need = np.maximum(0.0, min_deg - sang)
        if need.max() <= 0:
            continue
        from scipy.ndimage import maximum_filter1d
        need = gsmooth(maximum_filter1d(need, 5), 1.0)
        R = rot_axis(ax, np.radians(need))
        for j in descendants(T, il):
            M[:, j] = R @ M[:, j]
        out = max(out, int((need > 0.01).sum()))
    return M, out


def bases_from_M(T, M):
    B = np.empty_like(M)
    for i in range(len(T.bnames)):
        p = T.parent[i]
        B[:, i] = T.R[i].T @ M[:, i] if p < 0 else T.R[i].T @ T.R[p] @ np.swapaxes(M[:, p], -1, -2) @ M[:, i]
    return B


def M_from_bases(T, B):
    M = np.empty_like(B)
    for i in T.order:
        p = T.parent[i]
        M[:, i] = T.R[i] @ B[:, i] if p < 0 else M[:, p] @ T.R[p].T @ T.R[i] @ B[:, i]
    return M


def clamp_limits(T, M, arm, only=None):
    """apply the rig's Limit Rotation constraints (LOCAL space Euler clamp) to the motion itself, so the live
    constraints never have to change a frame (no pops, feet stay planted). Returns (M, clamped-degrees dict)"""
    from mathutils import Matrix, Euler
    B = bases_from_M(T, M)
    out = {}
    for i, n in enumerate(T.bnames):
        if only is not None and n not in only:
            continue
        pb = arm.pose.bones[n]
        cs = [c for c in pb.constraints if c.type == 'LIMIT_ROTATION' and not c.mute]
        if not cs:
            continue
        c = cs[0]
        lo = [c.min_x, c.min_y, c.min_z]; hi = [c.max_x, c.max_y, c.max_z]
        worst = 0.0
        for f in range(len(B)):
            e = Matrix(B[f, i].tolist()).to_euler(c.euler_order)
            v = [e.x, e.y, e.z]
            w = [min(max(v[k], lo[k]), hi[k]) for k in range(3)]
            if w != v:
                worst = max(worst, max(abs(a - b) for a, b in zip(v, w)))
                B[f, i] = np.array(Euler(w, c.euler_order).to_matrix())
        if worst > 0:
            out[n] = round(math.degrees(worst), 1)
    return M_from_bases(T, B), out


def upright_weight(T, M, hips):
    P = target_fk(T, M, hips)
    top = P[:, T.map['Neck']] - P[:, T.map['Hips']]
    up = top[:, 2] / (np.linalg.norm(top, axis=-1) + 1e-9)
    return np.clip((up - 0.55) / 0.3, 0.0, 1.0)


def stoop(T, M, hips, scale=1.0):
    for b, deg in STOOP.items():
        i = T.j(b)
        if i is None:
            continue
        R = local_axis_rot(T, M, i, (1.0, 0, 0), math.radians(deg * scale))
        M = rotate_subtree(T, M, i, R)
    return M


def level_head(T, M, hips, max_deg=25.0):
    """remove sideways roll of the head (its left-right axis tilted out of the horizontal) while upright;
    the correction is split over Neck (60 %) and Head (40 %)"""
    w = upright_weight(T, M, hips)
    h = T.j('Head')
    lat = np.einsum('fij,j->fi', M[:, h], T.R[h].T @ np.array([1.0, 0, 0]))    # head's world left axis
    roll = np.arcsin(np.clip(lat[:, 2], -1, 1))                                 # >0 = left ear up
    roll = np.clip(roll, -math.radians(max_deg), math.radians(max_deg)) * w
    for b, part in (("Neck", 0.6), ("Head", 0.4)):
        i = T.j(b)
        fwd = np.einsum('fij,j->fi', M[:, h], T.R[h].T @ np.array([0, -1.0, 0]))
        # right-handed rotation about the forward (-Y) axis by -roll lowers a raised left (+X) ear
        R = rot_axis(fwd, -roll * part)
        M = rotate_subtree(T, M, i, R)
    return M


def apply_clean(arm, seq, start_frame=1, at=(0.0, 0.0), heading=0.0, floor_z=0.0, name=None,
                sigma=1.5, plant=True, stoop_scale=1.0, relax=True, sigma2=1.5, hips_sigma=1.5, cloth_clear=0.02):
    import bpy
    if arm.animation_data:
        arm.animation_data.action = None
        for t in list(arm.animation_data.nla_tracks):
            arm.animation_data.nla_tracks.remove(t)
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    T = Target(arm)
    assert abs(mocap.rest_heading(T)) < 1.0, "rig must face -Y at rest"
    src, local, root, marks = seq.build()
    M, hips, scale = mocap.retarget(T, src, local, root)
    M, hips = place(M, hips, at=at, heading=heading, floor_z=floor_z)
    info = {'scale': scale, 'marks': marks}
    M, hips = smooth_motion(M, hips, sigma)
    M = stoop(T, M, hips, stoop_scale)
    M = level_head(T, M, hips)
    rad = body_radii(T)
    # arms clear the CLOTHES, not just the skin: torso / thigh capsules + garment thickness for the arm push
    rad_arms = dict(rad)
    for k_ in ("torso", "l_thigh", "r_thigh"):
        if k_ in rad_arms:
            rad_arms[k_] += cloth_clear
    M = fix_arms(T, M, hips, rad_arms)
    M, info['stance_widen_deg'] = widen_stance(T, M, hips, rad)
    M, info['clamped_pre'] = clamp_limits(T, M, arm)
    if plant:
        M, hips, finfo = mocap.foot_plant(T, M, hips, seq.fps, floor_z)
        # final de-jitter (fix_arms / IK can leave single-frame kinks), then lock the feet again
        M, hips = smooth_motion(M, hips, sigma2, median=0)
        M, hips, finfo = mocap.foot_plant(T, M, hips, seq.fps, floor_z)
        info.update(finfo)
        M, hips = smooth_hips_keep_feet(T, M, hips, hips_sigma)
        M = knees_apart(T, M, hips, rad, margin=0.01, iters=8)
        M = fix_arms(T, M, hips, rad_arms)     # hands resting on thighs after planting: push the arm out, feet untouched
        # the push can switch on/off between frames: smooth the arm chains (world rotations) only
        Ms, _ = smooth_motion(M, hips, 2.5, median=0)
        for side_ in ("Left", "Right"):
            ia_ = T.j(side_ + "Shoulder")
            if ia_ is not None:
                for j_ in descendants(T, ia_):
                    M[:, j_] = Ms[:, j_]
    M, info['clamped_post'] = clamp_limits(T, M, arm)
    M, info['knee_guard_frames'] = knee_guard(T, M, hips)
    act = write_action(T, M, hips, start_frame, name or ('mocap_' + '+'.join(i['clip'] for i in seq.items)))
    clean_action(arm, act, start_frame, relax)
    smooth_action_upper(arm, act, 1.2, 1.6)
    r = mocap.Result()
    r.action, r.M, r.hips, r.T, r.info, r.rad = act, M, hips, T, info, rad
    r.frames = (start_frame, start_frame + len(M) - 1)
    r.floor_z = floor_z
    return r


def smooth_action_upper(arm, act, sigma=1.2, arm_sigma=None, bones=None):
    """Gaussian-smooth the keyed rotation curves of every bone above the pelvis (spine, neck, head, arms, hands);
    hips + legs are left exactly as planted"""
    from scipy.ndimage import gaussian_filter1d
    legs = {b.name for s in ("Left", "Right") for b0 in (s + "UpLeg",) for b in [arm.data.bones[b0]] + list(arm.data.bones[b0].children_recursive)}
    legs |= {b.name for b in arm.data.bones if b.name.startswith(("pelvis",))}
    legs |= {"Hips"}
    groups = {}
    for fc in act.fcurves:
        if fc.data_path.endswith("rotation_quaternion"):
            bn = fc.data_path.split('"')[1]
            if bn not in legs and (bones is None or bn in bones):
                groups.setdefault(bn, [None] * 4)[fc.array_index] = fc
    for bn, fcs in groups.items():
        if None in fcs or len(fcs[0].keyframe_points) < 8:
            continue
        n = len(fcs[0].keyframe_points)
        co = [np.empty(n * 2) for _ in range(4)]
        for k in range(4):
            fcs[k].keyframe_points.foreach_get("co", co[k])
        q = np.stack([c.reshape(n, 2)[:, 1] for c in co], 1)
        for t in range(1, n):
            if np.dot(q[t], q[t - 1]) < 0:
                q[t] = -q[t]
        sg = arm_sigma if (arm_sigma and any(k in bn for k in ("Arm", "Hand", "arm"))) else sigma
        q = gsmooth(q, sg)
        q /= np.linalg.norm(q, axis=1, keepdims=True)
        for k in range(4):
            c = co[k].reshape(n, 2); c[:, 1] = q[:, k]
            fcs[k].keyframe_points.foreach_set("co", c.ravel())
            fcs[k].update()


ARM_CHAIN = {"Left": ["LeftShoulder", "shoulder01.L", "LeftArm", "upperarm02.L", "LeftForeArm", "lowerarm02.L", "LeftHand"],
             "Right": ["RightShoulder", "shoulder01.R", "RightArm", "upperarm02.R", "RightForeArm", "lowerarm02.R", "RightHand"]}


def smooth_action_local(arm, act, frames, bones, sigma=4.0, radius=6, loc=False):
    """blend a strongly smoothed version of the given bones' rotation (and optionally location) curves in ONLY
    around the listed frames (eased window), for shaking left after the global pass"""
    if not frames:
        return
    groups = {}
    for fc in act.fcurves:
        if fc.data_path.startswith('pose.bones["'):
            bn = fc.data_path.split('"')[1]
            kind = fc.data_path.rsplit(".", 1)[1]
            if bn in bones and (kind == "rotation_quaternion" or (loc and kind == "location")):
                groups.setdefault((bn, kind), {})[fc.array_index] = fc
    for (bn, kind), d in groups.items():
        fcs = [d[i] for i in sorted(d)]
        n = len(fcs[0].keyframe_points)
        if n < 8:
            continue
        co = [np.empty(n * 2) for _ in fcs]
        for c, fc in zip(co, fcs):
            fc.keyframe_points.foreach_get("co", c)
        fr = co[0].reshape(n, 2)[:, 0]
        v = np.stack([c.reshape(n, 2)[:, 1] for c in co], 1)
        if kind == "rotation_quaternion":
            for t in range(1, n):
                if np.dot(v[t], v[t - 1]) < 0:
                    v[t] = -v[t]
        sm = gsmooth(v, sigma)
        w = np.zeros(n)
        for f in frames:
            w = np.maximum(w, np.clip(1.0 - np.abs(fr - f) / radius, 0, 1))
        w = 0.5 - 0.5 * np.cos(np.pi * w)
        v = v * (1 - w[:, None]) + sm * w[:, None]
        if kind == "rotation_quaternion":
            v /= np.linalg.norm(v, axis=1, keepdims=True)
        for k, (c, fc) in enumerate(zip(co, fcs)):
            cc = c.reshape(n, 2); cc[:, 1] = v[:, k]
            fc.keyframe_points.foreach_set("co", cc.ravel()); fc.update()


def face_bones(arm):
    import face
    s = set()
    for u in face.load_units().values():
        s |= set(u)
    s |= {b.name for b in arm.data.bones if b.name.startswith(("eye.", "jaw", "tongue", "orbicularis", "oculi", "levator",
                                                                   "oris", "risorius", "temporalis", "special", "nose"))}
    return s


def finger_bones(arm):
    return [b.name for b in arm.data.bones if "Hand" in b.name and any(f in b.name for f in FINGER_RELAX)
            or b.name.startswith(("metacarpal", "finger"))]


def clean_action(arm, act, start_frame=1, relax=True):
    strip = face_bones(arm) | set(finger_bones(arm))
    for fc in list(act.fcurves):
        if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] in strip:
            act.fcurves.remove(fc)
    for pb in arm.pose.bones:
        if pb.name in strip:
            pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    if relax:
        relax_hands(arm, frame=start_frame)


def relax_hands(arm, scale=1.0, frame=None, group="fingers"):
    """relaxed curl (CLAUDE.md 10.3/10.8): pinky curls most, thumb resting by the index.
    MakeHuman finger bones: +local X rotation curls toward the palm."""
    from mathutils import Quaternion
    for s in ("Left", "Right"):
        for F, angs in FINGER_RELAX.items():
            for k, a in zip((1, 2, 3), angs):
                pb = arm.pose.bones.get(f"{s}Hand{F}{k}")
                if pb is None:
                    continue
                pb.rotation_mode = 'QUATERNION'
                pb.rotation_quaternion = Quaternion(THUMB_AX[k] if F == "Thumb" else (1, 0, 0), math.radians(a * scale))
                if frame is not None:
                    pb.keyframe_insert("rotation_quaternion", frame=frame, group=group)


def head_yaw_deg(rig):
    """head facing vs pelvis facing (degrees, + = looking to her left), current frame"""
    import bpy
    from mathutils import Vector
    def fwd(bn):
        m = rig.matrix_world.to_3x3() @ rig.pose.bones[bn].matrix.to_3x3() @ rig.pose.bones[bn].bone.matrix_local.to_3x3().inverted()
        v = m @ Vector((0, -1, 0)); v.z = 0
        return v.normalized()
    a, b = fwd("Head"), fwd("Hips")
    return math.degrees(math.atan2(b.cross(a).z, b.dot(a)))


def best_front_frame(rig, res):
    """frame of the clip where the head looks straight ahead (for stills)"""
    import bpy
    sc = bpy.context.scene
    best = None
    for f in range(res.frames[0], res.frames[1] + 1, 2):
        sc.frame_set(f)
        y = abs(head_yaw_deg(rig))
        if best is None or y < best[0]:
            best = (y, f)
    return best[1]


# ---- mocap.py patch: vertex labels from the EVALUATED mesh (the body has Mask modifiers - helper geometry and the
# outfit mask - so the evaluated vertex count differs from mesh.vertices and mocap.check/fit_chair mis-index)
def _vertex_parts_evaluated(objs, step=1):
    import bpy
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in objs:
        bones = set(b.name for b in o.find_armature().data.bones) if o.find_armature() else set()
        g = {x.index: mocap.canonical(x.name) for x in o.vertex_groups if x.name in bones}
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        lab = []
        for v in me.vertices:
            gs = [q for q in v.groups if q.group in g]
            lab.append(g[max(gs, key=lambda q: q.weight).group] if gs else '?')
        e.to_mesh_clear()
        out.append(np.array(lab, dtype=object)[::step])
    return np.concatenate(out) if out else np.zeros(0, dtype=object)


mocap.vertex_parts = _vertex_parts_evaluated


def fit_seat(arm, res, material=None):
    """seat for seated clips mocap.fit_chair does not fit well (CMU stool / desk clips): a 4 cm seat slab whose top is
    exactly at the lowest the buttocks/thighs get, under the pelvis, front edge 6 cm behind the knees, so the shins
    and tucked feet stay clear. Returns [slab] (the only obstacle; stool legs are for the picture only)."""
    import bpy
    T = res.T
    P = target_fk(T, res.M, res.hips)
    meshes = mocap.body_meshes(arm)
    labels = mocap.vertex_parts(meshes, step=1)
    seatp = np.array([mocap._part_group(l) in ('hips', 'thigh') for l in labels])
    sc = bpy.context.scene
    hips_z = P[:, T.map['Hips'], 2]
    frames = np.argsort(hips_z)[:max(5, len(hips_z) // 3)]
    low, xy, fronts = np.inf, [], []
    fwd = mocap._facing(T, P, int(frames[0]))
    for f in frames[::2]:
        sc.frame_set(res.frames[0] + int(f))
        pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=1)
        hp = P[f, T.map['Hips']]
        near = seatp & (np.linalg.norm(pts[:, :2] - hp[:2], axis=1) < 0.12)
        if near.any():
            low = min(low, pts[near, 2].min())
        xy.append(hp[:2])
        kn = (P[f, T.map['LeftLeg']] + P[f, T.map['RightLeg']]) / 2
        fronts.append((kn[:2] - hp[:2]) @ fwd[:2])
    c = np.mean(xy, 0)
    front = max(0.05, min(fronts) - 0.06)
    back = 0.20
    depth = front + back
    cen = c + fwd[:2] * (front - back) / 2
    top = low - 0.002
    yaw = math.atan2(fwd[1], fwd[0]) - math.pi / 2
    slab = mocap._cube('Seat', np.array([cen[0], cen[1], top - 0.02]), (0.40, depth, 0.04), yaw, material)
    return [slab]
