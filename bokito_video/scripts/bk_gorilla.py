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
    res.M = force_plant(T, res.M, res.hips, lp, hw, floor, passes=5)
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


def lean_chest(T, M, hips, ang, bone='Spine'):
    """rotate the chest (bone, default Spine, and everything above it) forward by ang[F] radians about the body's side axis"""
    isp = T.map[bone]; sub = [i for i in T.order if i == isp or any(a == isp for a in BZ._anc(T, i))]
    ih = T.map['Hips']
    side = np.einsum('fij,j->fi', M[:, ih] @ T.R[ih].T, np.array([1.0, 0, 0])); side[:, 2] = 0
    side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
    R = BZ._rodrigues(side, ang); M2 = M.copy(); M2[:, sub] = np.einsum('fij,fbjk->fbik', R, M[:, sub])
    return M2


LEAN_MAX = float(os.environ.get('GLEAN', 24.0))   # deg of extra lower-back lean at most (the head is lifted back by HEAD_UP)
HEAD_LEVEL = float(os.environ.get('GHEAD', 8.0))  # deg the face may look down from level (rest pose = level)


def head_pitch(T, M, hips, sgn):
    """how far (radians, + = down) the upper chest - which carries the whole head on this model - is pitched from rest"""
    ih, i2 = T.map['Hips'], T.map['Spine2']
    side = np.einsum('fij,j->fi', M[:, ih] @ T.R[ih].T, np.array([1.0, 0, 0])); side[:, 2] = 0
    side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
    D = M[:, i2] @ T.R[i2].T
    up = np.einsum('fij,j->fi', D, np.array([0, 0, 1.0]))      # where the rest 'up' of the chest points now
    up -= side * np.einsum('fi,fi->f', up, side)[:, None]; up /= np.linalg.norm(up, axis=1, keepdims=True) + 1e-9
    ang = np.arccos(np.clip(up[:, 2], -1, 1))
    # sign: leaning 'sgn' way counts as down
    test = lean_chest(T, M, hips, np.full(len(M), 0.05 * sgn), 'Spine2')
    D2 = test[:, i2] @ T.R[i2].T; up2 = np.einsum('fij,j->fi', D2, np.array([0, 0, 1.0]))
    up2 -= side * np.einsum('fi,fi->f', up2, side)[:, None]; up2 /= np.linalg.norm(up2, axis=1, keepdims=True) + 1e-9
    grows = np.arccos(np.clip(up2[:, 2], -1, 1)) > ang
    return np.where(grows, ang, -ang)


def lift_head(T, M, hips, sgn):
    """turn the upper chest (and the head on it) back up until the face looks at most HEAD_LEVEL deg down"""
    pitch = head_pitch(T, M, hips, sgn)
    back = np.clip(pitch - math.radians(HEAD_LEVEL), 0, None)
    return lean_chest(T, M, hips, -back * sgn, 'Spine2'), back


def drop_shoulders(T, M, hips, lp, w, floor, fwd_m, out_m, max_deg=28.0):
    """a gorilla's shoulder blades slide down when it leans on its arms: turn each clavicle down (about the body's
    forward axis) as far as the arm still falls short of the floor"""
    _, short_side = _plant(T, M, hips, lp, w, floor, fwd_m, out_m, per_side=True)
    P = mocap.target_fk(T, M, hips)
    ihd, ihp = T.map['Head'], T.map['Hips']
    fwd = P[:, ihd] - P[:, ihp]; fwd[:, 2] = 0; fwd /= np.linalg.norm(fwd, axis=1, keepdims=True) + 1e-9
    for k, side in enumerate(('Left', 'Right')):
        isd = T.map.get(side + 'Shoulder')
        if isd is None: continue
        sub = [i for i in T.order if i == isd or any(a == isd for a in BZ._anc(T, i))]
        clav = np.linalg.norm(P[:, T.map[side + 'Arm']] - P[:, isd], axis=1) + 1e-6
        ang = np.clip(mocap.smooth(short_side[:, k], 2.0) / clav, 0, math.radians(max_deg)) * w
        # rotate so the arm end goes DOWN: axis = fwd for one side, -fwd for the other; test the sign
        for sgn in (1.0, -1.0):
            R = BZ._rodrigues(fwd * sgn, ang)
            piv = P[:, isd]
            M2 = M.copy(); M2[:, sub] = np.einsum('fij,fbjk->fbik', R, M[:, sub])
            P2 = mocap.target_fk(T, M2, hips)
            if (P2[:, T.map[side + 'Arm'], 2] <= P[:, T.map[side + 'Arm'], 2] + 1e-6).mean() > 0.9: M = M2; P = P2; break
    return M


def force_plant(T, M, hips, lp, hw, floor=0.0, fwd_m=0.16, out_m=0.06, passes=4):
    """plant(); where an arm can't reach the floor, the chest leans forward a little more and it is tried again"""
    w = np.clip((np.asarray(hw, float) - 0.5) * 2, 0, 1)
    M0 = M; extra = np.zeros(len(M)); sgn = 1.0
    for it in range(passes):
        Mi = lean_chest(T, M0, hips, extra * sgn) if extra.any() else M0
        if it >= 1: Mi, lifted = lift_head(T, Mi, hips, sgn)
        if it >= 2: Mi = drop_shoulders(T, Mi, hips, lp, w, floor, fwd_m, out_m)
        Mo, short = _plant(T, Mi, hips, lp, w, floor, fwd_m, out_m)
        if it == 0 and short.max() > 0.01:
            # which way is 'forward'? try a small lean and keep the sign that lowers the shoulders
            P0 = mocap.target_fk(T, M0, hips); P1 = mocap.target_fk(T, lean_chest(T, M0, hips, np.full(len(M), 0.1)), hips)
            ish = T.map['LeftArm']; sgn = 1.0 if (P1[:, ish, 2] < P0[:, ish, 2]).mean() > 0.5 else -1.0
        if short.max() < 0.01: break
        extra = np.clip(extra + mocap.smooth(short, 2.0) * 1.6 * w, 0, math.radians(LEAN_MAX))
    if passes > 1:
        Mo2, lifted = lift_head(T, Mo, hips, sgn)
        if lifted.max() > 0.01: Mo, short = _plant(T, Mo2, hips, lp, w, floor, fwd_m, out_m)
        print('FORCE_PLANT head lifted max %.1f deg, head pitch now max %.1f deg down' % (math.degrees(lifted.max()), math.degrees(head_pitch(T, Mo, hips, sgn).max())), flush=True)
    print('FORCE_PLANT extra chest lean max %.1f deg, shortfall left %.3f m' % (math.degrees(extra.max()), short.max()), flush=True)
    return Mo


def _plant(T, M, hips, lp, w, floor, fwd_m, out_m, per_side=False):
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
    if per_side: return M, np.clip(np.where(w[:, None] > 0.5, after, 0.0), 0, None)
    return M, np.clip(short, 0, None)


def light_rig(g, cam, name='bokito', key=50.0, rim=300.0, bone='mixamorig:Spine2'):
    """Solo, Dec 21: Bokito must always read as a gorilla. A light rig that follows him and the camera on every frame:
    a soft key from the camera side (face, eyes, chest), two rim lights beside-behind him and a top light behind (left and right of the camera's
    view, above) that outline the fur edges and the silver back. Light-linked to the gorilla only, so the set's
    lighting is unchanged; invisible to camera, glossy and glass. Strength: key/rim watts, scaled by env GKEY / GRIM."""
    sc = bpy.context.scene; arm = g['arm']
    key *= float(os.environ.get('GKEY', 1.0)); rim *= float(os.environ.get('GRIM', 1.0))
    piv = bpy.data.objects.new(name + '_light_pivot', None); sc.collection.objects.link(piv)
    c = piv.constraints.new('COPY_LOCATION'); c.target = arm
    if arm.pose.bones.get(bone): c.subtarget = bone
    c = piv.constraints.new('LOCKED_TRACK'); c.target = cam; c.track_axis = 'TRACK_Y'; c.lock_axis = 'LOCK_Z'   # +Y toward the camera, upright
    coll = bpy.data.collections.new(name + '_light_receivers'); sc.collection.children.link(coll)
    for m in g['ms'] + [arm]:
        if m.name not in coll.objects: coll.objects.link(m)
    out = []
    for nm, loc, watts, size, col in (('key', (0.9, 2.2, 0.8), key, 1.6, (1.0, 0.96, 0.9)),
                                      ('rimL', (-1.7, -0.9, 0.55), rim, 0.6, (1.0, 0.98, 0.95)),   # grazes the left/right edges
                                      ('rimR', (1.7, -0.9, 0.55), rim, 0.6, (1.0, 0.98, 0.95)),
                                      ('top', (0.0, -1.3, 1.7), rim * 0.6, 0.8, (1.0, 0.98, 0.95))):   # head and silver back
        L = bpy.data.lights.new('%s_%s' % (name, nm), 'AREA'); L.energy = watts; L.size = size; L.color = col
        o = bpy.data.objects.new(L.name, L); sc.collection.objects.link(o)
        o.parent = piv; o.location = loc
        t = o.constraints.new('TRACK_TO'); t.target = piv; t.track_axis = 'TRACK_NEGATIVE_Z'; t.up_axis = 'UP_Y'
        o.visible_camera = False; o.visible_glossy = False; o.visible_transmission = False
        try:
            o.light_linking.receiver_collection = coll
        except Exception as e:
            print('LIGHT LINKING not available:', e, flush=True)
        out.append(o)
    return out
