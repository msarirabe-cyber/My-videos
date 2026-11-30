"""Kid motion helpers on top of mocap/mocap.py (world-rotation arrays M[F,B,3,3]).
- smooth_M(M, sigma)        : quaternion Gaussian smoothing (no frame-to-frame shake), installed before foot planting
- upright(T, M, hips)       : remove sideways lean of spine/neck/head (owner rule: head level, posture straight)
- fit_steps(arm, res)       : blocks under elevated foot contacts (stairs clips) - the stair prop the motion needs
- relax_fingers(rig, frame) : natural relaxed hand (CLAUDE 10.3/10.8), keyed once
"""
import math
import numpy as np
from scipy.ndimage import gaussian_filter1d


LIMITS = {}


_SOLE = {}


def _foot_ok(T, Mf, Mp, i, p, tol=0.5):
    """is this foot world rotation (vs its parent) inside the ankle limits?"""
    ax = LIMITS.get(T.bnames[i])
    if not ax:
        return True
    import rig_kid
    from mathutils import Matrix as _Mx
    loc = T.R[i].T @ T.R[p] @ Mp.T @ Mf
    _, ch = rig_kid.clamp_quat(_Mx(loc.tolist()).to_quaternion(), ax)
    return ch <= tol


def sole_points(T):
    """rest-pose shoe sole points of each foot (world), from the visible shoes (all outfits share one sole level)"""
    import bpy
    key = T.arm.name
    if key in _SOLE:
        return _SOLE[key]
    arm = T.arm
    pp = arm.data.pose_position
    arm.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in bpy.data.objects:
        if o.parent == arm and o.type == 'MESH' and "shoes" in o.name and o.visible_get():
            e = o.evaluated_get(dg); me = e.to_mesh()
            c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', c)
            c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
            e.to_mesh_clear(); pts.append(c)
    arm.data.pose_position = pp
    bpy.context.view_layer.update()
    c = np.concatenate(pts)
    c = c[c[:, 2] < c[:, 2].min() + 0.02]
    out = {}
    for s in ('Left', 'Right'):
        h = T.H[T.j(s + 'Foot')]
        sel = c[(np.sign(c[:, 0] - (T.H[T.j('LeftUpLeg')][0] + T.H[T.j('RightUpLeg')][0]) / 2) == (1 if s == 'Left' else -1))]
        out[s] = sel[::max(1, len(sel) // 120)]
    _SOLE[key] = out
    return out


def soles_down(mocap, T, M, hips, contacts, floor_z=0.0, margin=0.001):
    """a planted foot whose sole hovers above the floor (uneven CMU floor heights) is lowered onto it
    (leg IK, eased in/out around each contact)"""
    if not contacts:
        return M
    S = sole_points(T)
    for s in ('Left', 'Right'):
        P = mocap.target_fk(T, M, hips)
        fa = T.j(s + 'Foot')
        rel = S[s] - T.H[fa]
        G = M[:, fa] @ T.R[fa].T
        z = (np.einsum('fij,nj->fni', G, rel) + P[:, fa][:, None])[:, :, 2].min(1)
        c = np.asarray(contacts[s], bool)
        down = np.where(c, np.clip(z - floor_z - margin, 0, 0.08), 0.0)
        if down.max() < 5e-4:
            continue
        # only contacts that start near the floor (not ladder rungs / steps)
        down = np.where(down < 0.05, down, 0.0)
        kk = 2                                        # cover the contact edges fully, then ease
        pad = np.concatenate([np.zeros(kk), down, np.zeros(kk)])
        down = gaussian_filter1d(np.max([pad[i:i + len(down)] for i in range(2 * kk + 1)], axis=0), 1.0)
        tgt = P[:, fa].copy(); tgt[:, 2] -= down
        M = mocap.leg_ik(T, M, hips, s, tgt)
    return M


def pin_soles(mocap, T, M, hips, floor_z=0.0, on=0.0025):
    """sole points touching the floor must not move: per frame a 2-D rigid fit (yaw about the ankle + shift)
    brings the touching points back to where they first touched down; yaw is applied to the foot, the shift
    through leg IK (both eased)"""
    S = sole_points(T)
    for s in ('Left', 'Right'):
        P = mocap.target_fk(T, M, hips)
        fa = T.j(s + 'Foot')
        rel = S[s] - T.H[fa]
        G = M[:, fa] @ T.R[fa].T
        W = np.einsum('fij,nj->fni', G, rel) + P[:, fa][:, None]
        touch = W[:, :, 2] < floor_z + on
        anchor = np.full((W.shape[1], 2), np.nan)
        yaw = np.zeros(len(M)); sh = np.zeros((len(M), 2))
        for f in range(len(M)):
            t = touch[f]
            anchor[~t] = np.nan
            new = t & np.isnan(anchor[:, 0])
            held = t & ~new
            a2 = P[f, fa, :2]
            if held.sum() >= 3:
                X = W[f, held, :2] - a2; Y = anchor[held] - a2
                Xc, Yc = X - X.mean(0), Y - Y.mean(0)
                th = math.atan2((Xc[:, 0] * Yc[:, 1] - Xc[:, 1] * Yc[:, 0]).sum(), (Xc * Yc).sum())
                c_, s_ = math.cos(th), math.sin(th)
                Xr = X @ np.array([[c_, s_], [-s_, c_]])
                yaw[f] = th; sh[f] = (Y - Xr).mean(0)
            elif held.any():
                sh[f] = (anchor[held] - W[f, held, :2]).mean(0)
            # new anchors where the corrected points will be
            if new.any():
                c_, s_ = math.cos(yaw[f]), math.sin(yaw[f])
                X = W[f, new, :2] - a2
                anchor[new] = X @ np.array([[c_, s_], [-s_, c_]]) + a2 + sh[f]
        if np.abs(sh).max() < 3e-4 and np.abs(yaw).max() < 1e-3:
            continue
        yaw = gaussian_filter1d(yaw, 0.5); sh = gaussian_filter1d(sh, 0.5, axis=0)
        pa = T.parent[fa]
        for f in range(len(M)):
            if yaw[f] == 0:
                continue
            for k in range(5):
                R1 = mocap.rot_axis('Z', yaw[f])
                if _foot_ok(T, R1 @ M[f, fa], M[f, pa], fa, pa):
                    break
                yaw[f] *= 0.5
            else:
                yaw[f] = 0.0
        R = mocap.rot_axis('Z', yaw)
        for i in _subtree(T, fa):
            M[:, i] = R @ M[:, i]
        tgt = P[:, fa].copy(); tgt[:, :2] += sh
        M = mocap.leg_ik(T, M, hips, s, tgt)
    return M


def soles_on_floor(mocap, T, M, hips, floor_z=0.0, margin=0.001):
    """no shoe sole below the floor (heel strike / toe-off): per frame pitch the foot about the ankle (<= 25 deg)
    to best clear the floor, then raise the ankle (leg IK) by whatever is still below; eased over time"""
    S = sole_points(T)
    P = mocap.target_fk(T, M, hips)
    lat = P[:, T.j('LeftUpLeg')] - P[:, T.j('RightUpLeg')]
    lat[:, 2] = 0; lat /= np.linalg.norm(lat, axis=1, keepdims=True) + 1e-9
    angs = np.radians(np.arange(-25, 26, 1.0))
    for s in ('Left', 'Right'):
        fa = T.j(s + 'Foot')
        rel = S[s] - T.H[fa]
        G = M[:, fa] @ T.R[fa].T
        W = np.einsum('fij,nj->fni', G, rel) + P[:, fa][:, None]           # [F,N,3]
        th = np.zeros(len(M)); up = np.zeros(len(M))
        for f in range(len(M)):
            low = floor_z + margin - W[f, :, 2].min()
            if low <= 0:
                continue
            best = (low, 0.0)
            d = W[f] - P[f, fa]
            pa = T.parent[fa]
            for a_ in angs:
                R = mocap.rot_axis(lat[f], a_)
                if a_ != 0 and not _foot_ok(T, R @ M[f, fa], M[f, pa], fa, pa):
                    continue
                z = (d @ R.T)[:, 2] + P[f, fa, 2]
                need = floor_z + margin - z.min()
                if need < best[0] - 1e-4 or (abs(need - best[0]) < 1e-4 and abs(a_) < abs(best[1])):
                    best = (need, a_)
            th[f] = best[1]; up[f] = max(0.0, best[0])
        if not th.any() and not up.any():
            continue
        th = gaussian_filter1d(th, 1.0)
        kk = 2
        pad = np.concatenate([np.zeros(kk), up, np.zeros(kk)])
        up = gaussian_filter1d(np.max([pad[i:i + len(up)] for i in range(2 * kk + 1)], axis=0), 1.0)
        R = mocap.rot_axis(lat, th)
        for i in _subtree(T, fa):
            M[:, i] = R @ M[:, i]
        if up.max() > 1e-4:
            tgt = P[:, fa].copy(); tgt[:, 2] += up
            M = mocap.leg_ik(T, M, hips, s, tgt)
            P = mocap.target_fk(T, M, hips)
    return M


def fix_legs(mocap, T, M, hips, rad, max_deg=14, tol=0.004):
    """child hips are narrow: where the thigh / shin capsules of the two legs overlap, turn both legs outward
    about the hip (abduction, eased in time); the feet are planted again afterwards"""
    M = M.copy()
    pairs = [('l_thigh', 'r_thigh'), ('l_shin', 'r_shin')]
    ang = np.zeros(len(M))
    step = math.radians(1.0)
    for it in range(int(max_deg)):
        P = mocap.target_fk(T, _abduct_legs(mocap, T, M, ang), hips)
        pen = np.zeros(len(M))
        for s1, s2 in pairs:
            if s1 in rad and s2 in rad:
                d = mocap._seg_dist(*mocap.seg_ends(T, s1, P), *mocap.seg_ends(T, s2, P))
                pen = np.maximum(pen, rad[s1] + rad[s2] - d - tol)
        bad = pen > 0
        if not bad.any():
            break
        ang = ang + np.where(bad, step, 0)
    if ang.any():
        kk = 3
        pad = np.concatenate([np.zeros(kk), ang, np.zeros(kk)])
        ang = gaussian_filter1d(np.max([pad[i:i + len(ang)] for i in range(2 * kk + 1)], axis=0), 2.0)
        M = _abduct_legs(mocap, T, M, ang)
    return M


def _abduct_legs(mocap, T, M, ang):
    if not np.any(ang):
        return M
    M2 = M.copy()
    P = mocap.target_fk(T, M, np.zeros((len(M), 3)))
    for s, sg in (('Left', 1.0), ('Right', -1.0)):
        iu = T.j(s + 'UpLeg')
        fwd = np.cross(P[:, T.j('LeftUpLeg')] - P[:, T.j('RightUpLeg')], [0, 0, 1.0])
        fwd /= np.linalg.norm(fwd, axis=1, keepdims=True) + 1e-9
        R = mocap.rot_axis(fwd, sg * ang)        # rotate the leg outward about the forward axis
        for i in _subtree(T, iu):
            M2[:, i] = R @ M[:, i]
    return M2


def install(mocap, sigma=1.2, hip_sigma=1.0, limits=None):
    """smooth the retargeted rotations + hips right before foot planting (planting then locks the feet exactly)"""
    if getattr(mocap, "_kid_smooth", False):
        return
    orig = mocap.foot_plant

    def foot_plant(T, M, hips, fps, floor_z=0.0, blend=4):
        M = smooth_M(mocap, M, sigma)
        M = twist_to_forearm(mocap, T, M)
        if LIMITS:
            M = clamp_M(mocap, T, M, LIMITS)
            rad = mocap.capsule_radii(T)
            M = mocap.fix_arms(T, M, hips, rad, max_deg=60)
            M = fix_legs(mocap, T, M, hips, rad)
        hips = gaussian_filter1d(hips, hip_sigma, axis=0, mode='nearest')
        M, hips, info = orig(T, M, hips, fps, floor_z, blend)
        M = soles_down(mocap, T, M, hips, info.get('contacts'), floor_z)
        M = soles_on_floor(mocap, T, M, hips, floor_z)
        for _ in range(6):
            M = pin_soles(mocap, T, M, hips, floor_z)
        M = soles_on_floor(mocap, T, M, hips, floor_z)
        if LIMITS:
            M = clamp_M(mocap, T, M, LIMITS)
        return M, hips, info
    mocap.foot_plant = foot_plant
    mocap._kid_smooth = True
    if limits:
        LIMITS.update(limits)


def smooth_M(mocap, M, sigma):
    F, B = M.shape[:2]
    q = mocap.mat_to_quat(M.reshape(-1, 3, 3)).reshape(F, B, 4)
    for t in range(1, F):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    q = gaussian_filter1d(q, sigma, axis=0, mode='nearest')
    q /= np.linalg.norm(q, axis=-1, keepdims=True) + 1e-12
    return mocap.quat_to_mat(q.reshape(-1, 4)).reshape(F, B, 3, 3)


LEG_WORDS = ("UpLeg", "Leg", "Foot", "Toe", "toe", "upperleg", "lowerleg", "pelvis")


def _locals(T, M):
    L = np.empty_like(M)
    for i in T.order:
        p = T.parent[i]
        L[:, i] = (T.R[i].T @ M[:, i]) if p < 0 else (T.R[i].T @ T.R[p] @ np.swapaxes(M[:, p], -1, -2) @ M[:, i])
    return L


def _fk_rot(T, L):
    M = np.empty_like(L)
    for i in T.order:
        p = T.parent[i]
        M[:, i] = (T.R[i] @ L[:, i]) if p < 0 else (M[:, p] @ T.R[p].T @ T.R[i] @ L[:, i])
    return M


def smooth_upper(mocap, T, M, sigma):
    """smooth the LOCAL rotations of the pelvis, spine, neck, head, arms and hands (legs keep their world
    rotations exactly; the caller re-solves the legs onto the planted ankles). Local-space smoothing keeps
    every child's relation to its parent (no bending of hand/finger bones)."""
    L = _locals(T, M)
    idx = [i for i, n in enumerate(T.bnames) if not any(w in n for w in LEG_WORDS)]
    L[:, idx] = smooth_M(mocap, L[:, idx], sigma)
    M2 = _fk_rot(T, L)
    legs = [i for i, n in enumerate(T.bnames) if any(w in n for w in LEG_WORDS)]
    M2[:, legs] = M[:, legs]
    return M2


def smooth_hips(mocap, T, M, hips, sigma=1.5):
    """smooth the hips path, then re-solve both legs so the ankles stay exactly where the planting put them"""
    P = mocap.target_fk(T, M, hips)
    ank = {s: P[:, T.map[s + 'Foot']].copy() for s in ('Left', 'Right')}
    hips = gaussian_filter1d(hips, sigma, axis=0, mode='nearest')
    for s in ('Left', 'Right'):
        M = mocap.leg_ik(T, M, hips, s, ank[s])
    return M, hips


def _children(T, i):
    return [k for k in range(len(T.parent)) if T.parent[k] == i]


def _subtree(T, i):
    out = [i]
    for c in _children(T, i):
        out += _subtree(T, c)
    return out


def upright(mocap, T, M, hips, bones=('Spine', 'Spine1', 'Spine2', 'Neck', 'Head'), keep=0.0):
    """remove the SIDEWAYS lean (left/right) of spine, neck and head on every frame (forward/back lean and turns
    stay), bone by bone from the hips up. The bone's own axis (head->tail, world Y column of M) is made to lie in the
    body's sagittal plane. Skipped on frames where the body is not upright (lying, falling)."""
    M = M.copy()
    for b in bones:
        i = T.j(b)
        if i is None:
            continue
        sub = _subtree(T, i)
        P = mocap.target_fk(T, M, hips)
        for f in range(len(M)):
            top = P[f, T.j('Head')] - P[f, T.j('Hips')]
            if top[2] / (np.linalg.norm(top) + 1e-9) < 0.75:
                continue
            l = P[f, T.j('LeftUpLeg')] - P[f, T.j('RightUpLeg')]
            l[2] = 0; l /= np.linalg.norm(l) + 1e-9
            d = M[f, i][:, 1].copy()
            d2 = d - l * (d @ l) * (1 - keep); d2 /= np.linalg.norm(d2) + 1e-9
            Rk = mocap.swing(d[None], d2[None])[0]
            for k in sub:
                M[f, k] = Rk @ M[f, k]
    return M


def _rot_y(ang):
    c, s = np.cos(ang), np.sin(ang)
    R = np.zeros(ang.shape + (3, 3))
    R[..., 0, 0] = c; R[..., 0, 2] = s; R[..., 1, 1] = 1; R[..., 2, 0] = -s; R[..., 2, 2] = c
    return R


def twist_to_forearm(mocap, T, M, share=0.5):
    """anatomy: the wrist cannot twist - turning the hand (pronation/supination) happens in the forearm.
    The hand's twist about the forearm axis is moved into ForeArm + its twist bone (share each); the hand keeps
    its world orientation and the wrist/elbow positions do not move."""
    M = M.copy()
    for side, sfx in (('Left', 'L'), ('Right', 'R')):
        f_, h_ = T.j(side + 'ForeArm'), T.j(side + 'Hand')
        tw_ = T.bi.get(f'lowerarm02.{sfx}')
        if f_ is None or h_ is None:
            continue
        p = T.parent[h_]
        # hand local (relative to its parent) in the parent's bone frame
        B = np.einsum('ij,fjk->fik', T.R[h_].T @ T.R[p], np.swapaxes(M[:, p], -1, -2) @ M[:, h_])
        # express in the PARENT frame (rest offset hand-vs-parent) and take the twist about the parent's Y
        O = T.R[p].T @ T.R[h_]                      # rest hand frame in parent frame
        Q = O[None] @ B @ O.T[None]                 # rotation in parent frame
        ang = np.arctan2(Q[:, 0, 2] - Q[:, 2, 0], Q[:, 0, 0] + Q[:, 2, 2])   # twist about Y (parent axis)
        ang = np.clip(ang, -math.radians(140), math.radians(140))
        bones = [f_] + ([tw_] if tw_ is not None else [])
        parts = [share, 1 - share] if tw_ is not None else [1.0]
        hand_world = {k: M[:, k].copy() for k in _subtree(T, h_)}
        acc = np.zeros_like(ang)
        for b, w in zip(bones, parts):
            acc = acc + w * ang
            sub = [k for k in _subtree(T, b) if k not in hand_world]
            # rotate b's subtree (minus the hand) about b's own axis by w*ang
            Rb = M[:, b] @ _rot_y(w * ang) @ np.swapaxes(M[:, b], -1, -2)
            for k in sub:
                M[:, k] = Rb @ M[:, k]
        for k, v in hand_world.items():
            M[:, k] = v
    return M


def clamp_M(mocap, T, M, limits):
    """bake joint limits (rig_kid, same decomposition as the Limit Rotation constraints) into world rotations,
    keeping every other bone's LOCAL rotation (children follow the clamped parent)"""
    import rig_kid
    from mathutils import Matrix as _Mx
    F, Bn = M.shape[:2]
    loc = np.empty_like(M)
    for i in T.order:
        p = T.parent[i]
        loc[:, i] = (T.R[i].T @ M[:, i]) if p < 0 else (T.R[i].T @ T.R[p] @ np.swapaxes(M[:, p], -1, -2) @ M[:, i])
    for i in T.order:
        ax = limits.get(T.bnames[i])
        if ax is None:
            continue
        for f in range(F):
            q = _Mx(loc[f, i].tolist()).to_quaternion()
            q2, ch = rig_kid.clamp_quat(q, ax)
            if ch > 1e-4:
                loc[f, i] = np.array(q2.to_matrix())
    out = np.empty_like(M)
    for i in T.order:
        p = T.parent[i]
        out[:, i] = (T.R[i] @ loc[:, i]) if p < 0 else (out[:, p] @ T.R[p].T @ T.R[i] @ loc[:, i])
    return out


def fit_steps(mocap, arm, res, material=None):
    """a foot-sized block under every elevated foot contact (stairs): top = the lowest shoe point during that
    contact, so the sole stands ON it and toes do not stub into it"""
    import bpy
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    flags = res.info['contacts']
    rest_ank = T.head('LeftFoot')[2] - res.floor_z
    shoes = {s: [o for o in bpy.data.objects if o.parent == arm and "shoes" in o.name and not o.hide_viewport] for s in ('Left', 'Right')}
    parts = []
    col = bpy.data.collections.new('Steps'); bpy.context.scene.collection.children.link(col)
    dg = None
    for s in ('Left', 'Right'):
        sgn = 1 if s == 'Left' else -1
        for a, b in mocap._intervals(flags[s]):
            ank = P[a:b, T.map[s + 'Foot']].mean(0)
            if ank[2] - rest_ank - res.floor_z < 0.06:
                continue
            pts = []
            for f in range(a, b, max(1, (b - a) // 4)):
                bpy.context.scene.frame_set(res.frames[0] + f)
                dg = bpy.context.evaluated_depsgraph_get()
                for o in shoes[s]:
                    e = o.evaluated_get(dg); me = e.to_mesh()
                    c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', c)
                    c = c.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]
                    e.to_mesh_clear()
                    # this foot's shoe only: same side of the body as the ankle
                    c = c[np.linalg.norm(c[:, :2] - P[f, T.map[s + 'Foot'], :2], axis=1) < 0.18]
                    pts.append(c)
            pts = np.concatenate(pts)
            top = pts[:, 2].min() - 0.001
            lo, hi = pts[:, :2].min(0), pts[:, :2].max(0)
            c = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (res.floor_z + top) / 2])
            parts.append(mocap._cube(f'Step{len(parts)}', c, (hi[0] - lo[0] + 0.03, hi[1] - lo[1] + 0.03, top - res.floor_z),
                                     0.0, material, col))
    return parts


def lift_floor(arm, act, f0, f1, floor_z=0.0, tol=0.002):
    """final floor pass on the finished action: raise the Hips location where any skinned vertex is below the
    floor (eased, never a snap)"""
    import bpy
    import mocap as _m
    meshes = _m.body_meshes(arm)
    sc = bpy.context.scene
    lift = np.zeros(f1 - f0 + 1)
    for k, f in enumerate(range(f0, f1 + 1)):
        sc.frame_set(f)
        pts = _m._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=2)
        lift[k] = max(0.0, floor_z - pts[:, 2].min() + tol)
    if lift.max() <= tol:
        return 0.0
    kk = 4
    pad = np.concatenate([np.zeros(kk), lift, np.zeros(kk)])
    lift = gaussian_filter1d(np.max([pad[i:i + len(lift)] for i in range(2 * kk + 1)], axis=0), 1.5)
    hb = arm.pose.bones["Hips"]
    # world z offset -> Hips local location offset (local axes of the Hips bone)
    R = (arm.matrix_world.to_3x3() @ hb.bone.matrix_local.to_3x3()).inverted()
    from mathutils import Vector
    d = R @ Vector((0, 0, 1))
    for i in range(3):
        fc = act.fcurves.find('pose.bones["Hips"].location', index=i)
        if fc is None:
            continue
        for kp in fc.keyframe_points:
            k = int(round(kp.co.x)) - f0
            if 0 <= k < len(lift):
                kp.co.y += d[i] * lift[k]
        fc.update()
    return float(lift.max())


RELAX = {"Index": (14, 22, 14), "Middle": (19, 28, 16), "Ring": (24, 33, 18), "Pinky": (29, 38, 20), "Thumb": (0, 10, 14)}   # pinky curls most (CLAUDE 10.3/10.8)


def relax_fingers(rig, frame=1):
    """strip mocap finger keys, key one relaxed hand pose (positive local X curls MakeHuman fingers to the palm)"""
    from mathutils import Quaternion
    act = rig.animation_data.action
    names = {f"{s}Hand{F}{k}" for s in ("Left", "Right") for F in RELAX for k in (1, 2, 3)}
    for fc in list(act.fcurves):
        if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] in names:
            act.fcurves.remove(fc)
    for s in ("Left", "Right"):
        for F, angs in RELAX.items():
            for k, a in zip((1, 2, 3), angs):
                pb = rig.pose.bones.get(f"{s}Hand{F}{k}")
                if pb is None:
                    continue
                pb.rotation_mode = 'QUATERNION'
                pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(a))
                pb.keyframe_insert("rotation_quaternion", frame=frame, group="fingers")


def strip_bones(rig, bones):
    act = rig.animation_data.action
    bones = set(bones)
    for fc in list(act.fcurves):
        if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] in bones:
            act.fcurves.remove(fc)


def smooth_action(rig, act, sigma=1.5, skip_words=LEG_WORDS + ("Hips",), loc_bones=()):
    """Gaussian-smooth the WRITTEN quaternion curves (sign-continuous, renormalised) of every non-leg bone,
    so the evaluated rig is smooth by construction (no frame-to-frame shake)."""
    for pb in rig.pose.bones:
        n = pb.name
        if any(w in n for w in skip_words):
            continue
        fcs = [act.fcurves.find(f'pose.bones["{n}"].rotation_quaternion', index=i) for i in range(4)]
        if not all(fcs):
            continue
        k = len(fcs[0].keyframe_points)
        if k < 5 or any(len(f.keyframe_points) != k for f in fcs):
            continue
        co = [np.empty(k * 2) for _ in range(4)]
        for f, c in zip(fcs, co):
            f.keyframe_points.foreach_get("co", c)
        q = np.stack([c[1::2] for c in co], 1)
        for t in range(1, k):
            if (q[t] * q[t - 1]).sum() < 0:
                q[t] *= -1
        q = gaussian_filter1d(q, sigma, axis=0, mode='nearest')
        q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-12
        for i, (f, c) in enumerate(zip(fcs, co)):
            c[1::2] = q[:, i]
            f.keyframe_points.foreach_set("co", c)
            f.update()


def rekey_relaxed_fingers(act, frame=1):
    """replace the finger curves of a stored action by one relaxed-hand key (no rig needed)"""
    from mathutils import Quaternion
    names = {f"{s}Hand{F}{k}" for s in ("Left", "Right") for F in RELAX for k in (1, 2, 3)}
    for fc in list(act.fcurves):
        if fc.data_path.startswith('pose.bones["') and fc.data_path.split('"')[1] in names:
            act.fcurves.remove(fc)
    for s in ("Left", "Right"):
        for F, angs in RELAX.items():
            for k, a in zip((1, 2, 3), angs):
                bn = f"{s}Hand{F}{k}"
                q = Quaternion((1, 0, 0), math.radians(a))
                for i in range(4):
                    fc = act.fcurves.new(f'pose.bones["{bn}"].rotation_quaternion', index=i, action_group="fingers")
                    fc.keyframe_points.insert(frame, q[i])
