"""Animation helpers: finger grips on top of mocap, ballistic props, eased camera paths, chunked renders."""
import bpy, math, os, sys, numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
from lib import *
import mocap

FPS = 30


def ease(t):        # smooth in/out
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def ease_out(t):    # fast start, soft landing (camera travel)
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def grip(arm, res, side, ramp, deg=55.0, fingers=('Index', 'Middle', 'Ring', 'Pinky'), thumb=25.0, release=None):
    """close the fingers of one hand (on top of the mocap relaxed curl) between ramp=(f0, f1),
    then hold. Curl axis per bone from the rig's rest pose (fingers curl toward the palm only)."""
    T = res.T
    h = T.j(side + 'Hand'); i1 = T.j(side + 'HandIndex1'); p1 = T.j(side + 'HandPinky1')
    if h is None or i1 is None or p1 is None:
        return
    sgn = 1 if side == 'Left' else -1
    n = sgn * np.cross(T.H[i1] - T.H[h], T.H[p1] - T.H[h]); n /= np.linalg.norm(n) + 1e-9
    act = arm.animation_data.action
    f0, f1 = ramp
    for f in list(fingers) + ['Thumb']:
        for k in (1, 2, 3):
            b = T.j(f'{side}Hand{f}{k}'); c = T.j(f'{side}Hand{f}{k + 1}')
            if b is None or c is None: continue
            d = T.H[c] - T.H[b]
            if k == 3 or np.linalg.norm(d) > 0.08:      # tip bones are unreliable on some rigs
                pb_ = T.j(f'{side}Hand{f}{k - 1}') if k > 1 else None
                if pb_ is not None: d = T.H[b] - T.H[pb_]
            if np.linalg.norm(d) < 1e-6: continue
            ax_w = np.cross(n, d); ax_w /= np.linalg.norm(ax_w) + 1e-9
            ax_l = T.R[b].T @ ax_w
            amt = deg * (0.8 if k == 3 else 1.0) if f != 'Thumb' else thumb * (0.5 if k == 1 else 1.0)
            name = T.bnames[b]
            fcs = [act.fcurves.find(f'pose.bones["{name}"].rotation_quaternion', index=i) for i in range(4)]
            pb = arm.pose.bones[name]
            if any(fc is None for fc in fcs):
                # bone had no keys (identity): create flat keys over the range
                fcs = []
                for i in range(4):
                    fc = act.fcurves.new(f'pose.bones["{name}"].rotation_quaternion', index=i, action_group=name)
                    fc.keyframe_points.add(res.frames[1] - res.frames[0] + 1)
                    fr = np.arange(res.frames[0], res.frames[1] + 1, dtype=float)
                    fc.keyframe_points.foreach_set('co', np.stack([fr, np.full_like(fr, 1.0 if i == 0 else 0.0)], 1).ravel())
                    fcs.append(fc)
            for kp in range(len(fcs[0].keyframe_points)):
                fr = fcs[0].keyframe_points[kp].co[0]
                w = ease((fr - f0) / max(1, f1 - f0))
                if release is not None:
                    w *= 1 - ease((fr - release[0]) / max(1, release[1] - release[0]))
                if w <= 0: continue
                q = Quaternion([fcs[i].keyframe_points[kp].co[1] for i in range(4)])
                qx = Quaternion(Vector(ax_l), math.radians(amt * w))
                q2 = q @ qx
                for i in range(4):
                    fcs[i].keyframe_points[kp].co[1] = q2[i]
            for fc in fcs: fc.update()


def hand_point(c, side, f=None):
    """centre of the palm (between wrist and middle-finger knuckle), world"""
    if f is not None: bpy.context.scene.frame_set(f)
    from chars import bone_head
    w = bone_head(c, side + 'Hand')[0]; m = bone_head(c, side + 'HandMiddle1')[0]
    return w * 0.45 + m * 0.55


def palm_normal(c, side, f=None):
    if f is not None: bpy.context.scene.frame_set(f)
    from chars import bone_head
    w = bone_head(c, side + 'Hand')[0]; i = bone_head(c, side + 'HandIndex1')[0]; p = bone_head(c, side + 'HandPinky1')[0]
    n = (i - w).cross(p - w).normalized()
    return n if side == 'Left' else -n


def key_obj(o, f, loc=None, rot=None):
    if loc is not None:
        o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None:
        o.rotation_mode = 'XYZ'; o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)


def ballistic(o, p0, p1, f0, f1, spin=(9.0, 4.0, 0.0), rot0=(0, 0, 0)):
    """key a thrown object along a gravity arc from p0 (frame f0) to p1 (frame f1)"""
    T = (f1 - f0) / FPS; g = Vector((0, 0, -9.81))
    v = (Vector(p1) - Vector(p0) - 0.5 * g * T * T) / T
    for f in range(f0, f1 + 1):
        t = (f - f0) / FPS
        key_obj(o, f, Vector(p0) + v * t + 0.5 * g * t * t,
                (rot0[0] + spin[0] * t, rot0[1] + spin[1] * t, rot0[2] + spin[2] * t))
    return v


def follow_bone(o, c, bone_key, frames, offset_world=None):
    """bake an object's world transform to follow a bone over frames (keeps the offset it had
    to the bone at frames[0])"""
    from chars import bone
    arm = c['arm']; pb = arm.pose.bones[bone(c, bone_key)]
    bpy.context.scene.frame_set(frames[0]); bpy.context.view_layer.update()
    B0 = arm.matrix_world @ pb.matrix
    rel = B0.inverted() @ o.matrix_world
    for f in range(frames[0], frames[1] + 1):
        bpy.context.scene.frame_set(f)
        B = arm.matrix_world @ pb.matrix
        M = B @ rel
        loc, rot, sca = M.decompose()
        o.rotation_mode = 'QUATERNION'
        o.location = loc; o.rotation_quaternion = rot
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)


def cam_path(cam, keys, f_start, f_end, lens=None):
    """keys: list of (frame, location, target[, lens, roll]). Smooth (Catmull-Rom on eased time)
    keyed on every frame so the camera is never still."""
    fr = [k[0] for k in keys]
    def interp(i, attr):
        return [Vector(k[attr]) if attr in (1, 2) else k[attr] for k in keys]
    L = [Vector(k[1]) for k in keys]; Tg = [Vector(k[2]) for k in keys]
    Ls = [k[3] if len(k) > 3 else cam.data.lens for k in keys]
    for f in range(f_start, f_end + 1):
        j = max(0, min(len(fr) - 2, max(i for i in range(len(fr)) if fr[i] <= f) if f >= fr[0] else 0))
        t = (f - fr[j]) / max(1, fr[j + 1] - fr[j]); t = min(max(t, 0), 1)
        e = ease(t)
        def cr(P):
            p0 = P[max(0, j - 1)]; p1 = P[j]; p2 = P[j + 1]; p3 = P[min(len(P) - 1, j + 2)]
            tt = e
            return 0.5 * ((2 * p1) + (-p0 + p2) * tt + (2 * p0 - 5 * p1 + 4 * p2 - p3) * tt * tt + (-p0 + 3 * p1 - 3 * p2 + p3) * tt ** 3)
        loc = cr(L); tg = cr(Tg)
        cam.location = loc
        cam.rotation_mode = 'XYZ'
        cam.rotation_euler = (tg - loc).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = Ls[j] + (Ls[j + 1] - Ls[j]) * e
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('lens', frame=f)


def render_frames(out_dir, f0, f1, budget_s=int(os.environ.get('RBUDGET', '470'))):
    """render frames f0..f1 that don't exist yet; stop before the time budget runs out"""
    import time
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time(); scn = bpy.context.scene; done = 0; last = 0
    for f in range(f0, f1 + 1):
        p = os.path.join(out_dir, 'f%04d.png' % f)
        if os.path.exists(p): continue
        if time.time() - t0 + last * 1.2 > budget_s:
            print('BUDGET stop before', f); break
        a = time.time()
        scn.frame_set(f); scn.render.filepath = p
        bpy.ops.render.render(write_still=True)
        last = time.time() - a; done += 1
        print('FRAME', f, '%.1fs' % last, flush=True)
    left = [f for f in range(f0, f1 + 1) if not os.path.exists(os.path.join(out_dir, 'f%04d.png' % f))]
    print('LEFT', len(left))


def ik_wrist(arm, res, side, targets, ramp=6):
    """move one wrist to world targets {frame: Vector} with two-bone arm IK (hand keeps its
    world rotation); eased in/out over `ramp` frames around the keyed range. Rewrites the action."""
    T = res.T; M = res.M; hips = res.hips
    P = mocap.target_fk(T, M, hips)
    ih = T.map[side + 'Hand']
    F = len(M); f0 = res.frames[0]
    tg = P[:, ih].copy()
    ks = sorted(targets)
    want = np.array([tuple(targets[k]) for k in ks])
    lo, hi = ks[0], ks[-1]
    for i in range(F):
        f = f0 + i
        if f < lo - ramp or f > hi + ramp: continue
        fc = min(max(f, lo), hi)
        p = np.array([np.interp(fc, ks, want[:, j]) for j in range(3)])
        w = 1.0
        if f < lo: w = ease((f - (lo - ramp)) / ramp)
        if f > hi: w = 1 - ease((f - hi) / ramp)
        tg[i] = P[i, ih] * (1 - w) + p * w
    res.M = mocap.arm_ik(T, M, hips, side, tg, P)
    name = res.action.name
    res.action = mocap.write_action(T, res.M, hips, f0, name)
    return res


def fix_knees(arm, res):
    """re-solve both legs with the knee pointing FORWARD (body facing + toes), ankles unchanged.
    Fixes knees that the retarget left bent backwards. Returns remaining flagged frames."""
    T = res.T; M = res.M; hips = res.hips
    for side in ('Left', 'Right'):
        P = mocap.target_fk(T, M, hips)
        iu, il, ia = T.map[side + 'UpLeg'], T.map[side + 'Leg'], T.map[side + 'Foot']
        hp, kn, an = P[:, iu], P[:, il], P[:, ia]
        fwd = np.cross(P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']], np.array([0, 0, 1.0]))
        fwd[:, 2] = 0; fwd /= np.linalg.norm(fwd, axis=-1, keepdims=True) + 1e-9
        # toes direction helps when the hips are turned
        it = T.j(side + 'ToeBase')
        if it is not None:
            toe = P[:, it] - an; toe[:, 2] = 0; toe /= np.linalg.norm(toe, axis=-1, keepdims=True) + 1e-9
            fwd = fwd * 0.6 + toe * 0.4; fwd /= np.linalg.norm(fwd, axis=-1, keepdims=True) + 1e-9
        out = P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']]
        out /= np.linalg.norm(out, axis=-1, keepdims=True) + 1e-9
        if side == 'Right': out = -out
        pole = (hp + an) / 2 + fwd * 0.6 + out * 0.08
        new_knee, new_ank = mocap.two_bone_ik(hp, kn, an, an.copy(), pole)
        R1 = mocap.swing(kn - hp, new_knee - hp)
        kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp)
        an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
        R2 = mocap.swing(an1 - kn1, new_ank - kn1)
        M = M.copy()
        # foot keeps its world rotation: compensate the foot bone
        Mf_before = M[:, ia].copy()
        M[:, iu] = R1 @ M[:, iu]
        M[:, il] = R2 @ R1 @ M[:, il]
        M[:, ia] = Mf_before
    res.M = M
    res.action = mocap.write_action(T, M, hips, res.frames[0], res.action.name)
    P = mocap.target_fk(T, M, hips)
    return sum(int(v.sum()) for k, v in mocap.joint_limits(T, P, M).items() if 'Knee' in k)


def soften_knees(arm, res, drop=0.03, fps=FPS):
    """CMU standing clips lock the knees slightly past straight on these rigs: lower the hips a
    little and re-plant the feet (leg IK) so both knees bend forward a few degrees."""
    T = res.T
    P = mocap.target_fk(T, res.M, res.hips)
    flags = mocap.joint_limits(T, P, res.M)
    bad = np.zeros(len(res.M), bool)
    for k, v in flags.items():
        if 'Knee' in k: bad |= v
    if not bad.any():
        return 0
    w = np.convolve(bad.astype(float), np.ones(15) / 15, 'same')
    w = np.clip(w * 3, 0, 1)
    hips = res.hips.copy(); hips[:, 2] -= drop * w
    M, hips, _ = mocap.foot_plant(T, res.M, hips, fps, res.floor_z)
    res.M, res.hips = M, hips
    res.action = mocap.write_action(T, M, hips, res.frames[0], res.action.name)
    P = mocap.target_fk(T, M, hips)
    left = sum(int(v.sum()) for k, v in mocap.joint_limits(T, P, M).items() if 'Knee' in k)
    return left


# every mocap.apply in this video gets the forward-knee pass (CLAUDE.md 10.2: knees never bend backwards)
if not getattr(mocap, '_knee_patched', False):
    _orig_apply = mocap.apply
    def _apply_fixed(arm, seq, *a, **k):
        r = _orig_apply(arm, seq, *a, **k)
        fix_knees(arm, r)
        mocap.fix_floor(arm, r, every=2)      # nothing below the floor (shoes / dress)
        return r
    mocap.apply = _apply_fixed
    mocap._knee_patched = True
