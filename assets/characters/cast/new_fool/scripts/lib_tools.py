"""Mocap library helpers for the New Fool (wrapping mocap/mocap.py, which is NOT modified):
apply_clean(rig, seq, ...)  = mocap.apply + (1) Gaussian smoothing of every bone's world rotation and the hips path BEFORE
                              foot planting (no shaking, feet still planted after), (2) head/spine kept level (sideways
                              lean of spine/neck/head removed - owner rule) for upright clips, (3) face + finger keys
                              stripped (fingers get the relaxed pose, the face stays on the face controls).
jitter(rig, frames)         = UPDATES 2026-11-29 scan 1: per bone 2nd difference of the residual from a smooth path,
                              rotation > 2 deg/frame^2 or position > 2 mm = spike (head, spine, shoulders, arms, hands, hips, feet).
joint_scan(rig, frames)     = CLAUDE 10.2 anatomical angles on the evaluated pose (constraints included).
feet_scan(rig, res)         = sole height of planted feet (sink / float) + slide."""
import math, os, sys
import numpy as np
import bpy
from mathutils import Vector, Quaternion
from scipy.ndimage import gaussian_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, *[".."] * 5))
sys.path.insert(0, REPO + "/mocap")
import mocap
import face_ctl, joint_limits, pose_cast

BODY_KEEP_PREFIX = ("Hips", "Spine", "spine0", "Neck", "neck0", "Head", "Left", "Right", "shoulder01", "upperarm02",
                    "lowerarm02", "upperleg02", "lowerleg02", "clavicle")
FINGERS = [f"{s}Hand{F}{k}" for s in ("Left", "Right") for F in ("Thumb", "Index", "Middle", "Ring", "Pinky") for k in (1, 2, 3)]
LEVEL_BONES = ("Spine", "spine04", "Spine1", "spine02", "Spine2", "Neck", "neck02", "neck03", "Head")


SIGMA_EXTRA = {"Hand": 1.6, "ForeArm": 1.0, "lowerarm02": 1.0, "Arm": 0.8, "upperarm02": 0.8, "Head": 0.6, "neck": 0.6, "Neck": 0.6}


def _smooth_rots(M, sigma, T=None):
    """M[F,B,3,3] world rotations -> Gaussian-smoothed (quaternion space, sign-continuous). Hands/forearms/neck get
    extra smoothing (mocap hand data is the noisiest; UPDATES: hands and heads must be steady)."""
    q = mocap.mat_to_quat(M)                      # [F,B,4]
    for t in range(1, len(q)):
        flip = (q[t] * q[t - 1]).sum(-1) < 0
        q[t, flip] *= -1
    qs = gaussian_filter1d(q, sigma, axis=0, mode="nearest")
    if T is not None:
        for i, n in enumerate(T.bnames):
            ex = [v for k, v in SIGMA_EXTRA.items() if k in n]
            if ex:
                qs[:, i] = gaussian_filter1d(q[:, i], sigma + max(ex), axis=0, mode="nearest")
    qs /= np.linalg.norm(qs, axis=-1, keepdims=True)
    return mocap.quat_to_mat(qs)


SOLE = {}


def sole_points(rig):
    """shoe-sole sample points per foot (world REST offsets from the Foot bone head)"""
    if SOLE:
        return SOLE
    pp = rig.data.pose_position; rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in shoes(rig):
        lab = mocap.vertex_parts([o], step=1)
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.array([e.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear()
        if len(co) != len(lab):
            continue
        cx = np.array(rig.matrix_world @ rig.data.bones["Hips"].head_local)[0]
        for s in ("Left", "Right"):
            m = (co[:, 0] > cx) if s == "Left" else (co[:, 0] < cx)      # character's left = +X (incl. the toes)
            pts = co[m]
            sole = pts[pts[:, 2] < pts[:, 2].min() + 0.015]
            # sole outline + toe cap: also the lowest points of each 1 cm slice along the foot
            ys = np.round(pts[:, 1] / 0.01)
            extra = [pts[ys == y][np.argmin(pts[ys == y][:, 2])] for y in np.unique(ys)]
            sole = np.concatenate([sole[np.linspace(0, len(sole) - 1, min(80, len(sole))).astype(int)], np.array(extra)])
            head = np.array(rig.matrix_world @ rig.data.bones[s + "Foot"].head_local)
            SOLE[s] = sole - head
    rig.data.pose_position = pp
    bpy.context.view_layer.update()
    return SOLE


def apply_clean(rig, seq, start_frame=1, sigma=2.0, level=True, plant=True, name=None, floor_only=True):
    """same contract as mocap.apply (character faces -Y at the origin here)"""
    if rig.animation_data:
        rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    T = mocap.Target(rig)
    base = T.head("Hips").copy()
    src, local, root, marks = seq.build()
    M, hips, scale = mocap.retarget(T, src, local, root)
    M, hips = mocap.place(M, hips, at=(base[0], base[1]), heading=0.0)
    if sigma:
        M = _smooth_rots(M, sigma, T)
        hips = gaussian_filter1d(hips, sigma, axis=0, mode="nearest")
    info = {"scale": scale, "marks": marks}
    rad = mocap.capsule_radii(T)
    M = mocap.fix_arms(T, M, hips, rad)
    if sigma:
        # fix_arms decides frame by frame -> re-smooth the arm chains so the push-out is a smooth move, not a buzz
        arm_idx = [i for i, n in enumerate(T.bnames) if any(k in n for k in ("Shoulder", "shoulder01", "Arm", "upperarm02",
                                                                              "lowerarm02", "ForeArm"))
                   or n in ("LeftHand", "RightHand")]
        Ms = _smooth_rots(M[:, arm_idx], 1.2)
        M[:, arm_idx] = Ms
    if plant:
        M_pre = M.copy()
        M, hips, finfo = mocap.foot_plant(T, M, hips, seq.fps, 0.0)
        info.update(finfo)
        M, hips = stable_legs(T, M_pre, M, hips, contacts=finfo.get("contacts"), sole=sole_points(rig),
                              floor_only=floor_only)
        M = separate_legs(T, M, hips, rad, finfo.get("contacts"))
    act = write_action_exact(T, M, hips, start_frame, name or ("mocap_" + "+".join(i["clip"] for i in seq.items)))
    r = mocap.Result()
    r.action, r.M, r.hips, r.T, r.info, r.rad = act, M, hips, T, info, rad
    r.frames = (start_frame, start_frame + len(M) - 1)
    r.floor_z = 0.0
    tidy(rig, act, level=level)
    return r


def stable_legs(T, M_pre, M_p, hips, max_ext=0.992, contacts=None, sole=None, floor_only=True):
    """mocap.foot_plant solves the knee with pole = knee - mid(hip, ankle), which is noise for a nearly straight leg
    (standing clips -> knee pops of several cm). Re-solve both legs to the SAME planted ankle targets with a stable
    pole (smoothed mocap knee direction + bias toward where the toes point) and a soft limit: a leg never extends past
    `max_ext` of its length (~14 deg knee bend minimum, a relaxed human stance) - the missing reach is taken by
    lowering the hips a few mm (smoothed). Feet stay exactly where they were planted. Returns (M, hips)."""
    P = mocap.target_fk(T, M_p, hips)
    targets = {s: P[:, T.map[s + "Foot"]].copy() for s in ("Left", "Right")}
    # swing-phase ankle path smoothed (the planting ease-in/out is only 4 frames -> tiny pops at heel strike);
    # frames in contact keep their exact locked position
    for s in ("Left", "Right"):
        tg = targets[s]
        sm = gaussian_filter1d(tg, 2.0, axis=0, mode="nearest")
        c = np.asarray(contacts[s], float) if contacts is not None else np.zeros(len(tg))
        w = np.clip(gaussian_filter1d(c, 1.0) * 1.0 + c, 0, 1)[:, None]
        new = w * tg + (1 - w) * sm
        new[:, 2] = np.maximum(new[:, 2], tg[:, 2])          # smoothing may lift a foot, never push it lower (toes/floor)
        if sole is not None and s in sole and contacts is not None:
            # sole ON the surface during a contact: the lowest sole point (heel, ball or toes, with the planted foot's
            # pitch) is put exactly on the contact level (floor, or the rung/step height) - no hovering, no sinking
            ia = T.map[s + "Foot"]
            Rw = M_p[:, ia] @ T.R[ia].T
            low = np.einsum("fij,pj->fpi", Rw, sole[s])[:, :, 2].min(1)        # lowest sole z relative to the ankle
            sole_z = new[:, 2] + low
            dz = np.zeros(len(new))
            for a_, b_ in mocap._intervals(c > 0.5):
                level_z = 0.0 if (floor_only or sole_z[a_:b_].min() < 0.06) else np.percentile(sole_z[a_:b_], 10)
                dz[a_:b_] = level_z - sole_z[a_:b_]
            # ease in/out over 4 frames around each contact
            w8 = gaussian_filter1d((c > 0.5).astype(float), 1.5)
            dz = gaussian_filter1d(dz, 1.0) * np.clip(w8 * 2, 0, 1)
            dz[c > 0.5] = np.array([d for d in (dz[c > 0.5])])
            new[:, 2] += dz
            # outside contacts: never let the sole go below the floor
            sole_z = new[:, 2] + low
            new[:, 2] += np.maximum(0, -sole_z)
        targets[s] = new
    need = np.zeros(len(hips))
    for s in ("Left", "Right"):
        iu, il, ia = T.map[s + "UpLeg"], T.map[s + "Leg"], T.map[s + "Foot"]
        L = np.linalg.norm(T.H[il] - T.H[iu]) + np.linalg.norm(T.H[ia] - T.H[il])
        d = targets[s] - P[:, iu]
        dxy2 = (d[:, :2] ** 2).sum(1)
        allowed = np.sqrt(np.maximum((max_ext * L) ** 2 - dxy2, 0))
        need = np.maximum(need, np.maximum(0, -d[:, 2] - allowed))
    k = 4
    pad = np.concatenate([np.zeros(k), need, np.zeros(k)])
    need = np.max([pad[i:i + len(need)] for i in range(2 * k + 1)], axis=0)
    need = gaussian_filter1d(need, 3.0)
    hips = hips.copy(); hips[:, 2] -= need
    M = M_p.copy()
    for s in ("Left", "Right"):
        iu, il, ia = T.map[s + "UpLeg"], T.map[s + "Leg"], T.map[s + "Foot"]
        target = targets[s]
        M0 = M.copy()
        M[:, iu] = M_pre[:, iu]; M[:, il] = M_pre[:, il]
        M = mocap._carry_twins(T, M0, M, (iu, il))
        Q = mocap.target_fk(T, M, hips)
        hp, kn, an = Q[:, iu], Q[:, il], Q[:, ia]
        # knee bias = pelvis forward (the foot direction flips when the toes point down)
        lr = Q[:, T.map["LeftUpLeg"]] - Q[:, T.map["RightUpLeg"]]
        toe = np.cross(lr, np.array([0, 0, 1.0]))
        toe[:, 2] = 0
        toe /= np.linalg.norm(toe, axis=-1, keepdims=True) + 1e-9
        toe = gaussian_filter1d(toe, 2.0, axis=0, mode="nearest")
        pv = kn - (hp + an) / 2
        pv = gaussian_filter1d(pv, 2.0, axis=0, mode="nearest") + 0.15 * toe
        new_knee, new_ank = mocap.two_bone_ik(hp, kn, an, target, kn + pv * 2.0)
        M1 = M.copy()
        R1 = mocap.swing(kn - hp, new_knee - hp)
        kn1 = hp + np.einsum("fij,fj->fi", R1, kn - hp)
        an1 = kn1 + np.einsum("fij,fj->fi", R1, an - kn)
        R2 = mocap.swing(an1 - kn1, new_ank - kn1)
        M1[:, iu] = R1 @ M[:, iu]
        M1[:, il] = R2 @ R1 @ M[:, il]
        M1[:, ia] = M_p[:, ia]                      # planted foot orientation
        M = mocap._carry_twins(T, M, M1, (iu, il))
    return M, hips


def _quat_exact(m):
    from scipy.spatial.transform import Rotation
    sh = m.shape[:-2]
    q = Rotation.from_matrix(m.reshape(-1, 3, 3)).as_quat()        # x, y, z, w (Shepperd's method - exact)
    return np.concatenate([q[:, 3:], q[:, :3]], 1).reshape(sh + (4,))


def write_action_exact(T, M, hips, start_frame=1, name="mocap"):
    """mocap.write_action with an exact matrix->quaternion conversion (mocap.mat_to_quat's copysign formula loses
    ~0.1-0.2 deg near small components = mm-level buzz after the chain). Same data layout as mocap.write_action."""
    _orig = mocap.mat_to_quat
    mocap.mat_to_quat = _quat_exact
    try:
        return mocap.write_action(T, M, hips, start_frame, name)
    finally:
        mocap.mat_to_quat = _orig


LEG_PAIRS = [("l_shin", "r_shin"), ("l_foot", "r_foot"), ("l_shin", "r_foot"), ("r_shin", "l_foot"), ("l_thigh", "r_thigh")]


def _subtree(T, root):
    out = [root]
    for i in T.order:
        if T.parent[i] in out and i not in out:
            out.append(i)
    return out


def separate_legs(T, M, hips, rad, contacts, allow=0.02, iters=4):
    """legs must not pass through each other: where the shin/foot/thigh capsules overlap by more than `allow`, the leg
    that is in the air (not planted; else the higher one) is swung outward from the hip just enough, eased over time"""
    M = M.copy()
    F = len(M)
    for _ in range(iters):
        P = mocap.target_fk(T, M, hips)
        col = mocap.self_collisions(T, P, rad)
        over = np.zeros(F)
        for pr in LEG_PAIRS:
            if pr in col:
                over = np.maximum(over, col[pr])
        need = np.maximum(0, over - allow)
        if need.max() < 1e-3:
            break
        k = 4
        pad = np.concatenate([np.zeros(k), need, np.zeros(k)])
        need = gaussian_filter1d(np.max([pad[i:i + F] for i in range(2 * k + 1)], axis=0), 2.0) * 1.3
        side_v = P[:, T.map["LeftUpLeg"]] - P[:, T.map["RightUpLeg"]]
        side_v /= np.linalg.norm(side_v, axis=1, keepdims=True) + 1e-9
        for s, sg in (("Left", 1.0), ("Right", -1.0)):
            other = "Right" if s == "Left" else "Left"
            c_me = np.asarray(contacts[s], bool) if contacts else np.zeros(F, bool)
            c_ot = np.asarray(contacts[other], bool) if contacts else np.zeros(F, bool)
            higher = P[:, T.map[s + "Foot"], 2] > P[:, T.map[other + "Foot"], 2]
            mine = (~c_me & (c_ot | higher)) | (~c_me & ~c_ot & higher)
            w = gaussian_filter1d(mine.astype(float), 1.5) * need
            if w.max() < 1e-4:
                continue
            iu = T.map[s + "UpLeg"]
            leg = P[:, T.map[s + "Foot"]] - P[:, iu]
            R = mocap.swing(leg, leg + side_v * sg * w[:, None])
            for j in _subtree(T, iu):
                M[:, j] = R @ M[:, j]
    return M


def tidy(rig, act, level=True):
    """strip face/finger/non-body curves, remove sideways spine/neck/head lean, relaxed fingers (constant)"""
    keep_face = set(face_ctl.face_bones())
    for fc in list(act.fcurves):
        if not fc.data_path.startswith('pose.bones["'):
            continue
        bn = fc.data_path.split('"')[1]
        if bn in keep_face or bn in FINGERS or not bn.startswith(BODY_KEEP_PREFIX) or bn.startswith(("LeftHand", "RightHand")) and bn not in ("LeftHand", "RightHand"):
            act.fcurves.remove(fc)
    if level:
        upright(rig, act)
    smooth_action(act)
    pose_cast.relax_hands(rig)           # finger pose (not keyed: fingers stay relaxed unless a grip is keyed)
    for bn in keep_face:
        pb = rig.pose.bones.get(bn)
        if pb:
            pb.rotation_quaternion = (1, 0, 0, 0)


LEG_CHAIN = ("Hips", "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg", "LeftFoot", "RightFoot",
             "upperleg02.L", "upperleg02.R", "lowerleg02.L", "lowerleg02.R")


def smooth_action(act, sigma=1.2):
    """final pass on the stored keys (what Blender actually plays): Gaussian-smooth every upper-body rotation curve
    (sign-continuous quaternions, renormalised). Leg chain + hips are left exactly as planted (feet must not slide)."""
    bones = {}
    for fc in act.fcurves:
        if fc.data_path.endswith("rotation_quaternion"):
            bones.setdefault(fc.data_path.split('"')[1], {})[fc.array_index] = fc
    for bn, fcs in bones.items():
        if bn in LEG_CHAIN or len(fcs) != 4:
            continue
        n = len(fcs[0].keyframe_points)
        if n < 5:
            continue
        co = np.empty((4, n * 2))
        for i in range(4):
            fcs[i].keyframe_points.foreach_get("co", co[i])
        q = co[:, 1::2].T.copy()
        for t in range(1, n):
            if np.dot(q[t], q[t - 1]) < 0:
                q[t] = -q[t]
        q = gaussian_filter1d(q, sigma, axis=0, mode="nearest")
        q /= np.linalg.norm(q, axis=1, keepdims=True)
        for i in range(4):
            co[i, 1::2] = q[:, i]
            fcs[i].keyframe_points.foreach_set("co", co[i]); fcs[i].update()


def upright(rig, act, bones=LEVEL_BONES):
    """drop the twist about each bone's forward axis (= sideways lean) on every key (copied from mh_cast stills_cast)"""
    for bn in bones:
        pb = rig.pose.bones.get(bn)
        if pb is None:
            continue
        fc = [act.fcurves.find(f'pose.bones["{bn}"].rotation_quaternion', index=i) for i in range(4)]
        if not all(fc):
            continue
        mat = (rig.matrix_world.to_3x3() @ pb.bone.matrix_local.to_3x3())
        axes = [mat.col[i].normalized() for i in range(3)]
        k = max(range(3), key=lambda i: abs(axes[i].dot(Vector((0, -1, 0)))))
        ax = Vector([1.0 if i == k else 0.0 for i in range(3)])
        n = len(fc[0].keyframe_points)
        vals = np.empty((4, n * 2))
        for i in range(4):
            fc[i].keyframe_points.foreach_get("co", vals[i])
        frames = vals[0, 0::2]; q = vals[:, 1::2].T.copy()
        for j in range(n):
            qq = Quaternion(q[j]).normalized()
            p = Vector((qq.x, qq.y, qq.z)).project(ax)
            tw = Quaternion((qq.w, p.x, p.y, p.z)).normalized()
            sw = qq @ tw.inverted()
            q[j] = tuple(sw)
        for i in range(4):
            arr = np.stack([frames, q[:, i]], 1).ravel()
            fc[i].keyframe_points.foreach_set("co", arr)
            fc[i].update()


# ------------------------------------------------------------------ scans
WATCH = ["Head", "Neck", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm",
         "LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "Hips", "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg",
         "LeftFoot", "RightFoot"]


def sample(rig, f0, f1):
    sc = bpy.context.scene
    pos = {b: [] for b in WATCH}; rot = {b: [] for b in WATCH}; ang = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        mw = rig.matrix_world
        for b in WATCH:
            m = mw @ rig.pose.bones[b].matrix
            pos[b].append(tuple(m.translation)); rot[b].append(tuple(m.to_quaternion()))
        ang.append(joint_limits.angles(rig))
    return pos, rot, ang


UPPER = ("Head", "Neck", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder", "LeftArm", "RightArm",
         "LeftForeArm", "RightForeArm", "LeftHand", "RightHand")


def _qcont(q):
    q = np.array(q)
    for i in range(1, len(q)):
        if np.dot(q[i], q[i - 1]) < 0:
            q[i] = -q[i]
    return q


def _buzz(d2):
    """size of a +/-/+ buzz: 2nd differences that reverse direction on TWO consecutive frames (a single reversal is
    just a curved fast move, e.g. a knee swinging round). value = smallest of the three magnitudes"""
    n = np.linalg.norm(d2, axis=1)
    if len(d2) < 3:
        return np.zeros(1)
    r1 = (d2[:-2] * d2[1:-1]).sum(1) < 0
    r2 = (d2[1:-1] * d2[2:]).sum(1) < 0
    return np.where(r1 & r2, np.minimum(np.minimum(n[:-2], n[1:-1]), n[2:]), 0.0)


def jitter(pos, rot, thr_rot=2.0, thr_pos=2.0, sigma=1.2):
    """UPDATES 2026-11-29 scan 1.
    accel: 2nd difference of the residual from a smooth path (as copcar qa_scans) - rotation > 2 deg/frame^2 on
           head, neck, spine, shoulders, arms, hands.
    shake: frame-to-frame buzz (2nd differences that flip direction on two consecutive frames, +/-/+) of position
           (> 2 mm) or rotation (> 2 deg) on EVERY watched bone incl. legs/feet. (A heel strike or a fast curved
           swing is one large/one reversing 2nd difference, not a buzz, so normal motion is not flagged.)"""
    out = {}
    acc_bad = shake_bad = 0
    acc_max = shake_mm = shake_deg = 0.0
    for b in pos:
        p = np.array(pos[b]); q = _qcont(rot[b])
        if len(p) < 6:
            continue
        rq = q - gaussian_filter1d(q, sigma, axis=0, mode="nearest")
        jr = np.degrees(2 * np.linalg.norm(np.diff(rq, 2, axis=0), axis=1))
        na = int((jr > thr_rot).sum()) if b in UPPER else 0
        d2p = np.diff(p, 2, axis=0) * 1000.0
        d2q = np.diff(q, 2, axis=0)
        alt_p = _buzz(d2p)
        alt_q = np.degrees(2 * _buzz(d2q))
        ns = int(((alt_p > thr_pos) | (alt_q > thr_rot)).sum())
        out[b] = dict(acc_deg=round(float(jr.max()), 2), shake_mm=round(float(alt_p.max()), 2),
                      shake_deg=round(float(alt_q.max()), 2), bad=na + ns)
        acc_bad += na; shake_bad += ns
        if b in UPPER:
            acc_max = max(acc_max, float(jr.max()))
        shake_mm = max(shake_mm, float(alt_p.max())); shake_deg = max(shake_deg, float(alt_q.max()))
    return {"bones": out, "acc_max_deg": round(acc_max, 2), "shake_max_mm": round(shake_mm, 2),
            "shake_max_deg": round(shake_deg, 2), "spikes": acc_bad + shake_bad}


def joint_scan(ang):
    bad = []
    mx = {}
    for i, a in enumerate(ang):
        for k, v in a.items():
            mx[k] = (min(mx.get(k, (v, v))[0], v), max(mx.get(k, (v, v))[1], v))
        for v in joint_limits.violations(a):
            bad.append((i, v))
    return {"violations": len(bad), "first": bad[:6], "range": {k: (round(a, 1), round(b, 1)) for k, (a, b) in mx.items()}}


# ------------------------------------------------------------------ floor + feet (evaluated mesh)
def fix_floor_keys(rig, res, tol=0.003):
    """like mocap.fix_floor (lift the hips on frames where any skinned vertex is below the floor) but it only edits the
    Hips location keys - so the exact quaternions, smoothing and level fixes are kept"""
    scn = bpy.context.scene
    meshes = mocap.body_meshes(rig)
    f0, f1 = res.frames
    lift = np.zeros(f1 - f0 + 1)
    for k, f in enumerate(range(f0, f1 + 1)):
        scn.frame_set(f)
        pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=2)
        lift[k] = max(0.0, res.floor_z - pts[:, 2].min() + tol)
    if lift.max() <= tol:
        return 0.0
    kk = 4
    pad = np.concatenate([np.zeros(kk), lift, np.zeros(kk)])
    lift = gaussian_filter1d(np.max([pad[i:i + len(lift)] for i in range(2 * kk + 1)], axis=0), 1.5)
    T = res.T; hi = T.map["Hips"]
    dz_local = (np.linalg.inv(T.W[:3, :3]) @ np.array([0, 0, 1.0])) @ T.Rl[hi]     # world +Z in the Hips' local frame
    act = res.action
    for k in range(3):
        fc = act.fcurves.find(f'pose.bones["{T.bnames[hi]}"].location', index=k)
        n = len(fc.keyframe_points); co = np.empty(n * 2); fc.keyframe_points.foreach_get("co", co)
        co[1::2] += lift[:n] * dz_local[k]
        fc.keyframe_points.foreach_set("co", co); fc.update()
    res.hips = res.hips + np.stack([0 * lift, 0 * lift, lift], 1)
    return float(lift.max())


def shoes(rig):
    return [o for o in bpy.data.objects if o.parent == rig and o.type == 'MESH' and "shoes" in o.name and not o.hide_render]


def feet_scan(rig, res, every=1, floor_tol=0.0105):
    """planted feet: lowest shoe vertex during floor contacts must be within +-1 cm of the floor; the planted ankle
    may not slide (> 1 cm) while in contact. Uses the evaluated rig/mesh."""
    T = res.T
    flags = res.info.get("contacts", {})
    sh = shoes(rig)
    scn = bpy.context.scene
    f0 = res.frames[0]
    out = {"float_frames": [], "sink_frames": [], "slide_cm": 0.0}
    side_obj = {}
    for o in sh:
        side_obj["Left"] = o; side_obj["Right"] = o
    for s in ("Left", "Right"):
        c = np.asarray(flags.get(s, []), bool)
        if not c.any():
            continue
        anks = {}
        for f in np.nonzero(c)[0][::every]:
            scn.frame_set(f0 + int(f))
            anks[int(f)] = np.array(rig.matrix_world @ rig.pose.bones[s + "Foot"].head)
        for a, b in mocap._intervals(c):
            seg = np.array([anks[i] for i in range(a, b) if i in anks])
            if len(seg) and seg[:, 2].min() < 0.2:                       # floor contact (not a ladder rung)
                out["slide_cm"] = max(out["slide_cm"], float(np.linalg.norm(seg[:, :2] - seg[0, :2], axis=1).max() * 100))
    # sole height vs floor on floor-contact frames (lowest vertex of that foot's shoe)
    dg = None
    lr = [shoe_side_labels(o) for o in sh]
    sides = {"Left": np.concatenate([x[0] for x in lr]), "Right": np.concatenate([x[1] for x in lr])}
    for f in range(len(next(iter(flags.values()), []))):
        both = [s for s in ("Left", "Right") if len(flags.get(s, [])) and flags[s][f]]
        if not both or f % every:
            continue
        scn.frame_set(f0 + f)
        dg = bpy.context.evaluated_depsgraph_get()
        pts = mocap._eval_points(sh, dg, step=1)
        for s in both:
            ank = np.array(rig.matrix_world @ rig.pose.bones[s + "Foot"].head)
            if ank[2] > 0.25:
                continue
            near = pts[sides[s]]
            if not len(near):
                continue
            z = near[:, 2].min()
            if z > floor_tol:
                out["float_frames"].append((f0 + f, s, round(z * 100, 1)))
            if z < -floor_tol:
                out["sink_frames"].append((f0 + f, s, round(z * 100, 1)))
    return out


def fix_hands_exact(rig, res, props):
    """mocap.fix_hands (hands lifted out of a prop by arm IK) with the exact quaternion writer, then re-tidied"""
    if not props:
        return 0.0
    old = res.action
    _orig = mocap.mat_to_quat
    mocap.mat_to_quat = _quat_exact
    try:
        worst = mocap.fix_hands(rig, res, props)
    finally:
        mocap.mat_to_quat = _orig
    act = rig.animation_data.action
    if act is not old:
        nm = old.name
        bpy.data.actions.remove(old)
        act.name = nm
        res.action = act
        tidy(rig, act, level=True)
    return worst


def check_mode(rig):
    """make the scene safe for mocap.check / fit_chair: no viewport subdivision (vertex counts = mesh data), and the
    MakeHuman body (masked: helpers + skin under the clothes) replaced by 'NewFool.checkbody', a copy with those
    vertices really deleted (same armature skinning). Returns the check body."""
    import bmesh
    for o in bpy.data.objects:
        for md in getattr(o, "modifiers", []):
            if md.type == 'SUBSURF':
                md.show_viewport = False
    body = bpy.data.objects["NewFool"]
    old = bpy.data.objects.get("NewFool.checkbody")
    if old:
        bpy.data.objects.remove(old)
    cb = body.copy(); cb.data = body.data.copy(); cb.name = "NewFool.checkbody"
    bpy.context.scene.collection.objects.link(cb)
    keep_groups = [md.vertex_group for md in body.modifiers if md.type == 'MASK' and md.show_viewport]
    gi = {g.name: g.index for g in cb.vertex_groups}
    dele = set()
    body_g = gi.get("body")
    for v in cb.data.vertices:
        gs = {g.group: g.weight for g in v.groups}
        if body_g is not None and gs.get(body_g, 0) <= 0:
            dele.add(v.index); continue
        for gname in keep_groups:
            if gname.startswith("Delete.") and gs.get(gi.get(gname, -1), 0) > 0:
                dele.add(v.index); break
    # shape keys must be applied before deleting (keep the current mix)
    if cb.data.shape_keys:
        mix = cb.shape_key_add(name="mix", from_mix=True)
        co = [v.co.copy() for v in mix.data]
        cb.shape_key_clear()
        for v, c in zip(cb.data.vertices, co):
            v.co = c
    bm = bmesh.new(); bm.from_mesh(cb.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in dele], context='VERTS')
    bm.to_mesh(cb.data); bm.free()
    for md in list(cb.modifiers):
        if md.type != 'ARMATURE':
            cb.modifiers.remove(md)
    cb.hide_render = True
    body.hide_viewport = True
    # body-part labels for the reports: drop MakeHuman's non-bone vertex groups (Left/Right/Mid/helpers/Delete.*)
    bones = {b.name for b in rig.data.bones}
    for o in [cb] + [o for o in bpy.data.objects if o.parent == rig and o.type == 'MESH']:
        for g in list(o.vertex_groups):
            if g.name not in bones:
                o.vertex_groups.remove(g)
    return cb


def shoe_side_labels(o):
    lab = mocap.vertex_parts([o], step=1)
    left = np.array([("Left" in l) or l.endswith(".L") for l in lab])
    right = np.array([("Right" in l) or l.endswith(".R") for l in lab])
    return left, right


def lift_over(rig, res, boxes, clear=0.012):
    """swing feet clear the props (stairs): where a sole point would be inside a step/rung block while the foot is in
    the air, the ankle target is raised just enough (eased), the leg re-solved by IK; action rewritten + tidied"""
    if not boxes:
        return 0.0
    T = res.T
    M, hips = res.M.copy(), res.hips
    P = mocap.target_fk(T, M, hips)
    sole = sole_points(rig)
    F = len(M)
    worst = 0.0
    for s in ("Left", "Right"):
        ia = T.map[s + "Foot"]
        pts = P[:, ia][:, None, :] + np.einsum("fij,pj->fpi", M[:, ia] @ T.R[ia].T, sole[s])
        need = np.zeros(F)
        for b in boxes:
            mwi = np.linalg.inv(np.array(b.matrix_world)); mw = np.array(b.matrix_world)
            lo = np.array(b.bound_box).min(0); hi = np.array(b.bound_box).max(0)
            lp = pts @ mwi[:3, :3].T + mwi[:3, 3]
            inside = np.all((lp[..., :2] > lo[:2] - 0.01) & (lp[..., :2] < hi[:2] + 0.01), axis=-1)
            top = (mw @ np.array([0, 0, hi[2], 1.0]))[2]
            dz = np.where(inside, top + clear - pts[..., 2], -1)
            need = np.maximum(need, dz.max(1))
        need = np.maximum(need, 0)
        if need.max() < 1e-3:
            continue
        k = 3
        pad = np.concatenate([np.zeros(k), need, np.zeros(k)])
        need = gaussian_filter1d(np.max([pad[i:i + F] for i in range(2 * k + 1)], axis=0), 1.5)
        worst = max(worst, float(need.max()))
        target = P[:, ia] + np.stack([0 * need, 0 * need, need], 1)
        iu, il = T.map[s + "UpLeg"], T.map[s + "Leg"]
        hp, kn, an = P[:, iu], P[:, il], P[:, ia]
        pv = gaussian_filter1d(kn - (hp + an) / 2, 2.0, axis=0, mode="nearest")
        nk, na = mocap.two_bone_ik(hp, kn, an, target, kn + pv * 2.0)
        M1 = M.copy()
        R1 = mocap.swing(kn - hp, nk - hp)
        kn1 = hp + np.einsum("fij,fj->fi", R1, kn - hp)
        an1 = kn1 + np.einsum("fij,fj->fi", R1, an - kn)
        R2 = mocap.swing(an1 - kn1, na - kn1)
        M1[:, iu] = R1 @ M[:, iu]; M1[:, il] = R2 @ R1 @ M[:, il]
        M = mocap._carry_twins(T, M, M1, (iu, il))
        P = mocap.target_fk(T, M, hips)
    if worst > 0:
        res.M = M
        old = res.action; nm = old.name
        act = write_action_exact(T, M, hips, res.frames[0], nm + "_tmp")
        bpy.data.actions.remove(old); act.name = nm; res.action = act
        tidy(rig, act, level=True)
    return worst
