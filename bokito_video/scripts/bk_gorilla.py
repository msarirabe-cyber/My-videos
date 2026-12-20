"""Bokito video - gorilla body motion: CMU mocap (ape_crouch / bear_walk / ape_display / run ...) on the repo gorilla,
with the gorilla_burp post-processing (gorilla proportions: chest lifted so knuckles and feet both reach the ground,
fists planted flat on the floor with two-bone arm IK, flat feet, no jitter, nothing under the floor). Neck/Head stay at
rest (the skull is skinned to Spine2; turning them tears the back of the head).
usage: res = bk_gorilla.animate(g, seq, at=(x, y), heading=deg, hold=None)   (g = bk_cast.gorilla(...))"""
import bpy, sys, os, math
import numpy as np
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'gorilla_burp_short/scripts', REPO + 'gorilla_short/scripts', REPO + 'mocap']
import mocap
import bz_gorillas as BZ


def animate(g, seq, at=(0.0, 0.0), heading=0.0, hold=None, reach=0.40, down=0.15, fps=30, floor=0.0):
    """hold: per-frame 0..1 weight of crouched holds (fists may come down to the floor), or None = all hold (1)"""
    arm, me = g['arm'], g['ms'][0]
    res = mocap.apply(arm, seq, start_frame=1, at=at, heading=heading, floor_z=floor)
    T = res.T; n = len(res.M)
    lp = {'Left': BZ.limb_points(T, me, ('LeftHand', 'LeftForeArm'), 2), 'Right': BZ.limb_points(T, me, ('RightHand', 'RightForeArm'), 2),
          'feet': BZ.limb_points(T, me, ('LeftFoot', 'LeftToeBase', 'RightFoot', 'RightToeBase'), 2)}
    hw = np.ones(n) if hold is None else np.asarray(hold, float)[:n]
    res.M = BZ.ortho(mocap.smooth(res.M, 0.7))
    res.M = BZ.flat_feet(T, res.M)
    res.hips = BZ.ground(T, res.M, res.hips, lp, floor)
    res.M = BZ.posture(T, res.M, res.hips, lp, floor=floor, hold=hw, down=down)
    res.hips = BZ.ground(T, res.M, res.hips, lp, floor)
    res.M = BZ.despike(res.M)
    res.M = BZ.plant_hands(T, res.M, res.hips, lp, floor=floor, fps=fps, low=0.07 + reach * hw)
    res.M = BZ.despike(res.M)
    res.M = BZ.despike_arms(T, res.M, res.hips)
    res.M = BZ.ortho(res.M)
    res.M = force_plant(T, res.M, res.hips, lp, hw, floor)
    mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name if res.action else 'bk_gorilla')
    res.action = arm.animation_data.action
    mocap.fix_floor(arm, res, tol=0.006, every=2)
    BZ.settle(arm, res)
    act = arm.animation_data.action; res.action = act
    for fc in list(act.fcurves):
        if any(fc.data_path.startswith('pose.bones["mixamorig:%s"]' % k) for k in ('Neck', 'Head')) and 'rotation' in fc.data_path:
            act.fcurves.remove(fc)
    for k in ('Neck', 'Head'):
        pb = arm.pose.bones.get('mixamorig:' + k)
        if pb: pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
    P = mocap.target_fk(T, res.M, res.hips)
    fist = np.stack([BZ.lowest(T, res.M, P, lp[sd])[:, 2] for sd in ('Left', 'Right')], 1) - floor
    print('GORILLA fists above floor: max %.3f m, mean %.3f m' % (fist.max(), fist.mean()), flush=True)
    res.lp = lp; res.fist = fist
    return res


def lean_chest(T, M, hips, ang):
    """rotate the chest (Spine and everything above it) forward by ang[F] radians about the body's side axis"""
    P = mocap.target_fk(T, M, hips)
    isp = T.map['Spine']; sub = [i for i in T.order if i == isp or any(a == isp for a in BZ._anc(T, i))]
    ih = T.map['Hips']
    side = np.einsum('fij,j->fi', M[:, ih] @ T.R[ih].T, np.array([1.0, 0, 0])); side[:, 2] = 0
    side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
    R = BZ._rodrigues(side, ang); M2 = M.copy(); M2[:, sub] = np.einsum('fij,fbjk->fbik', R, M[:, sub])
    return M2


def force_plant(T, M, hips, lp, hw, floor=0.0, fwd_m=0.16, out_m=0.06, passes=4):
    """plant(); where an arm can't reach the floor, the chest leans forward a little more and it is tried again"""
    w = np.clip((np.asarray(hw, float) - 0.5) * 2, 0, 1)
    M0 = M; extra = np.zeros(len(M)); sgn = 1.0
    for it in range(passes):
        Mi = lean_chest(T, M0, hips, extra * sgn) if extra.any() else M0
        Mo, short = _plant(T, Mi, hips, lp, w, floor, fwd_m, out_m)
        if it == 0 and short.max() > 0.01:
            # which way is 'forward'? try a small lean and keep the sign that lowers the shoulders
            P0 = mocap.target_fk(T, M0, hips); P1 = mocap.target_fk(T, lean_chest(T, M0, hips, np.full(len(M), 0.1)), hips)
            ish = T.map['LeftArm']; sgn = 1.0 if (P1[:, ish, 2] < P0[:, ish, 2]).mean() > 0.5 else -1.0
        if short.max() < 0.01: break
        extra = np.clip(extra + mocap.smooth(short, 2.0) * 1.6 * w, 0, math.radians(35))
    print('FORCE_PLANT extra chest lean max %.1f deg, shortfall left %.3f m' % (math.degrees(extra.max()), short.max()), flush=True)
    return Mo


def _plant(T, M, hips, lp, w, floor, fwd_m, out_m):
    """in crouched holds (hw > 0.5) both arms hang straight down to the floor and the knuckles rest ON it, fixed in
    place: the hand goes to (under the shoulder + a little forward/out, at the height that puts its lowest knuckle on
    the floor). Two-bone arm IK; the weight eases in/out."""
    P = mocap.target_fk(T, M, hips); n = len(M)
    ihd, ihp = T.map['Head'], T.map['Hips']
    fwd = P[:, ihd] - P[:, ihp]; fwd[:, 2] = 0; fwd /= np.linalg.norm(fwd, axis=1, keepdims=True) + 1e-9
    for side in ('Left', 'Right'):
        ih, ish, ie = T.map[side + 'Hand'], T.map[side + 'Arm'], T.map[side + 'ForeArm']
        # wrist straight in the holds (the knuckles point down, as in a real knuckle stance)
        D = M[:, ie] @ T.R[ie].T; Hs = D @ T.R[ih]
        M = M.copy(); M[:, ih] = mocap.slerp_mats(M[:, ih], Hs, w)
        P = mocap.target_fk(T, M, hips)
        bot = BZ.lowest(T, M, P, lp[side])
        k = np.median(P[:, ih, 2] - bot[:, 2])            # hand bone height above its lowest knuckle point
        outv = P[:, ish] - P[:, T.map['Spine2']]; outv[:, 2] = 0; outv /= np.linalg.norm(outv, axis=1, keepdims=True) + 1e-9
        want = P[:, ish] + fwd * fwd_m + outv * out_m; want[:, 2] = floor + k
        on = w > 0.01; i = 0; tgt = P[:, ih].copy()
        while i < n:
            if not on[i]: i += 1; continue
            j = i
            while j + 1 < n and on[j + 1]: j += 1
            xy = np.median(want[i:j + 1, :2], 0)
            for f in range(i, j + 1):
                tgt[f] = P[f, ih] * (1 - w[f]) + np.array([xy[0], xy[1], floor + k]) * w[f]
            i = j + 1
        M = mocap.arm_ik(T, M, hips, side, tgt, P)
        P = mocap.target_fk(T, M, hips)
    after = np.stack([BZ.lowest(T, M, P, lp[s_])[:, 2] for s_ in ('Left', 'Right')], 1) - floor
    short = np.where(w > 0.5, after.max(1), 0.0)
    for k_, s_ in enumerate(('Left', 'Right')):
        ia_, ih_ = T.map[s_ + 'Arm'], T.map[s_ + 'Hand']
        L1 = np.linalg.norm(P[:, T.map[s_ + 'ForeArm']] - P[:, ia_], axis=1); L2 = np.linalg.norm(P[:, ih_] - P[:, T.map[s_ + 'ForeArm']], axis=1)
        print('  %s: fist max %.3f, shoulder z %.2f, arm len %.2f, shoulder-to-floor %.2f' % (s_, after[:, k_].max(), P[:, ia_, 2].mean(), (L1 + L2).mean(), (P[:, ia_, 2] - floor).mean()), flush=True)
    print('PLANT pass: fists in holds max %.3f / min %.3f m above floor' % (short.max(), after[w > 0.5].min() if (w > 0.5).any() else -1), flush=True)
    return M, np.clip(short, 0, None)
