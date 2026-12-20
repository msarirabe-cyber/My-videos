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


def force_plant(T, M, hips, lp, hw, floor=0.0, fwd_m=0.16, out_m=0.06):
    """in crouched holds (hw > 0.5) both arms hang straight down to the floor and the knuckles rest ON it, fixed in
    place: the hand goes to (under the shoulder + a little forward/out, at the height that puts its lowest knuckle on
    the floor). Two-bone arm IK; the weight eases in/out."""
    P = mocap.target_fk(T, M, hips); n = len(M)
    w = np.clip((np.asarray(hw, float) - 0.5) * 2, 0, 1)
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
    print('FORCE_PLANT fists in holds: max %.3f / min %.3f m above floor' % ((after[w > 0.99].max(), after[w > 0.99].min()) if (w > 0.99).any() else (-1, -1)), flush=True)
    return M
