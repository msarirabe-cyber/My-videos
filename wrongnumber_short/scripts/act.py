"""wrongnumber_short - animation helpers on top of mocap (CMU) results: idle loops, phone hold (pose B),
duffel carry by the handles, finger bones for The Fool, look-at, smoothing."""
import bpy, math, sys
import numpy as np
from mathutils import Vector, Matrix
import lib, rig, mocap, fingers
from mocap import target_fk, rot_axis, arm_ik

FPS = 30
HOLD_CURL = {'Index': (10, 12, 8), 'Middle': (10, 12, 8), 'Ring': (12, 14, 8), 'Pinky': (40, 40, 25)}
HANDLE_CURL = {'Index': (38, 62, 40), 'Middle': (40, 62, 40), 'Ring': (42, 62, 40), 'Pinky': (45, 62, 40), 'Thumb': (8, 12, 8)}
RELAX = {'Index': (15, 20, 12), 'Middle': (18, 22, 12), 'Ring': (22, 25, 14), 'Pinky': (26, 28, 16), 'Thumb': (5, 10, 8)}


# ------------------------------------------------------------------ The Fool: real finger bones with mixamo names
def fool_fingers(c):
    arm = c.arm
    lp = [m for m in c.meshes if m.name.startswith('LP')][0]
    made, _ = fingers.add(arm, lp)
    side_name = {'L': 'Left', 'R': 'Right'}
    fname = {'index': 'Index', 'middle': 'Middle', 'ring': 'Ring', 'pinky': 'Pinky', 'thumb': 'Thumb'}
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    for (side, nm), names in made.items():
        last = None
        for k, n in enumerate(names):
            e = eb[n]
            e.name = '%sHand%s%d' % (side_name[side], fname[nm], k + 1)
            last = e
        t = eb.new('%sHand%s4' % (side_name[side], fname[nm]))
        d = (last.tail - last.head)
        t.head = last.tail; t.tail = last.tail + d * 0.5
        t.roll = last.roll; t.parent = last; t.use_connect = True; t.use_deform = False
    bpy.ops.object.mode_set(mode='OBJECT')
    # vertex groups follow the bone renames automatically? (they don't) -> rename groups too
    for (side, nm), names in made.items():
        for k, n in enumerate(names):
            g = lp.vertex_groups.get(n)
            if g:
                g.name = '%sHand%s%d' % (side_name[side], fname[nm], k + 1)
    bpy.context.view_layer.update()


# ------------------------------------------------------------------ sequences
def loop_seq(clip, t0, t1, dur, speed=1.0, blend=0.5, lead=None):
    """clip section [t0,t1] repeated (cross-faded) to cover dur seconds; lead = list of (clip,a,b,speed) first"""
    seq = mocap.Sequence()
    tot = 0.0
    for it in (lead or []):
        seq.add(it[0], it[1], it[2], speed=it[3] if len(it) > 3 else 1.0, blend=blend)
        tot += (it[2] - it[1]) / (it[3] if len(it) > 3 else 1.0)
    while tot < dur + 0.5:
        seq.add(clip, t0, t1, speed=speed, blend=blend)
        tot += (t1 - t0) / speed - blend
    return seq


def apply_at(c, seq, start, at, heading, floor_z=0.0, plant=True, grounded=True):
    lib.place_char(c, at[0], at[1], floor_z)
    res = mocap.apply(c.arm, seq, start_frame=start, at=at, heading=heading, floor_z=floor_z, plant_feet=plant)
    smooth_all(res, 1.0, legs=True)
    if grounded:
        print('GROUND', c.name, 'max correction mm', round(ground(c, res, floor_z) * 1000, 1))
    return res


def F(res):
    return len(res.M)


def P(res):
    return target_fk(res.T, res.M, res.hips)


def body_axes(res):
    """per frame: fwd (horizontal facing), left, up"""
    T = res.T; Pp = P(res)
    lr = Pp[:, T.map['LeftUpLeg']] - Pp[:, T.map['RightUpLeg']]
    lr[:, 2] = 0; lr /= np.linalg.norm(lr, axis=1, keepdims=True)
    up = np.tile([0, 0, 1.0], (len(lr), 1))
    fwd = np.cross(lr, up)            # left x up = forward? (left=+x, up=z -> fwd = -y) ok for heading 0
    fwd /= np.linalg.norm(fwd, axis=1, keepdims=True)
    return fwd, lr, up


LEGS = ('Hips', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase')


def smooth_all(res, sigma=1.2, legs=False):
    """rotations only; legs are smoothed once before grounding (later smoothing would lift/sink the feet)"""
    T = res.T
    if legs:
        rig.smooth_M(res, sigma)
        return
    keep = set(T.map[b] for b in LEGS if T.j(b) is not None)
    # every bone of the leg chains (twist bones too)
    for i in range(len(T.bnames)):
        j = i
        while j >= 0:
            if j in keep and j != T.map['Hips']: keep.add(i); break
            j = T.parent[j]
    _smooth_some(res, sigma, [i for i in range(len(T.bnames)) if i not in keep])


def _smooth_some(res, sigma, idx):
    from mocap import mat_to_quat, quat_to_mat, smooth
    for i in idx:
        q = mat_to_quat(res.M[:, i])
        for t in range(1, len(q)):
            if (q[t] * q[t - 1]).sum() < 0: q[t] *= -1
        q = smooth(q, sigma); q /= np.linalg.norm(q, axis=1, keepdims=True)
        res.M[:, i] = quat_to_mat(q)


# ------------------------------------------------------------------ phone pose B (left hand holds, thumb taps)
def phone_frames(res, dist=0.27, drop=0.12, side_off=0.03, tilt_deg=None):
    """phone centre c[F,3] and rotation R[F,3,3] (cols: x right, y top, z screen) in front of the chest,
    screen facing the eyes"""
    T = res.T; Pp = P(res)
    fwd, left, up = body_axes(res)
    chest = Pp[:, T.map['Spine2'] if T.j('Spine2') is not None else T.map['Spine1']]
    head = Pp[:, T.map['Head']]
    c = chest + fwd * dist - up * drop + left * side_off
    eye = head + up * 0.07 + fwd * 0.09
    s = eye - c; s /= np.linalg.norm(s, axis=1, keepdims=True)
    if tilt_deg is not None:                       # nuggets pose B: screen tilted tilt_deg from flat toward the face
        t = math.radians(tilt_deg); s = up * math.cos(t) - fwd * math.sin(t); s /= np.linalg.norm(s, axis=1, keepdims=True)
    a = fwd - s * (fwd * s).sum(1, keepdims=True); a /= np.linalg.norm(a, axis=1, keepdims=True)
    x = np.cross(a, s)
    R = np.stack([x, a, s], 2)
    from mocap import smooth
    c = smooth(c, 3.0)
    return c, R


def straighten(res, side, fing, w, keep_deg=6.0):
    """distal finger bones lined up with their parent (minus a few degrees of natural curl) - the rest pose
    of some rigs is pre-curled, which would push fingertips through a flat object"""
    from mocap import swing, slerp_mats
    T = res.T
    for k in (2, 3):
        b = T.j('%sHand%s%d' % (side, fing, k))
        if b is None: continue
        p = T.parent[b]
        db = res.M[:, b][:, :, 1]; dp = res.M[:, p][:, :, 1]
        R = swing(db, dp)
        I = np.broadcast_to(np.eye(3), R.shape)
        R = slerp_mats(I, R, np.asarray(w) * 1.0)
        res.M = rig.rotate_subtree(T, res.M, b, R)


def hold_phone(res, c, R, w, side='Left', theta=40.0):
    """grip guide 'Phone in front': palm on the back, the 4 fingers lying diagonally across the back
    (tips short of the far edge, resting ON the back), pinky under the bottom edge, thumb along the near side"""
    x, a, s = R[:, :, 0], R[:, :, 1], R[:, :, 2]
    sg = 1 if side == 'Left' else -1
    th = math.radians(theta)
    d = x * sg * math.cos(th) + a * math.sin(th)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    palm = c - s * 0.0045 - x * sg * 0.016 - a * 0.040
    rig.grip(res, side, palm, s, d, w, thick=0.010)
    T = res.T
    hw, hh, hd = PHONE_DIM[0] / 2, PHONE_DIM[1] / 2, PHONE_DIM[2] / 2
    for k, fing in enumerate(('Index', 'Middle', 'Ring', 'Pinky')):
        if T.j(side + 'Hand' + fing + '1') is None: continue
        if fing != 'Pinky': straighten(res, side, fing, w)
        Pp = P(res)
        K = Pp[:, T.map[side + 'Hand' + fing + '1']]
        L = (K - c)
        lx, ly = (L * x).sum(1) * sg, (L * a).sum(1)
        if fing == 'Pinky':      # under the bottom edge, just behind it
            tx, ty, tz = lx + 0.020, -hh - 0.008, -hd - 0.004
        else:                    # across the back, tip ~8 mm short of the far edge
            tx = np.minimum(lx + 0.075 * math.cos(th), hw - 0.008); ty = ly + 0.075 * math.sin(th) - 0.006 * k; tz = -hd - 0.0075
        n_ = len(c); tx = np.broadcast_to(np.asarray(tx, float), (n_,)); ty = np.broadcast_to(np.asarray(ty, float), (n_,))
        tgt = c + x * (sg * tx)[:, None] + a * ty[:, None] + s * tz
        rig.aim_finger(res, side, fing, tgt, w)
    # thumb lies along the near side edge, outside the phone (the phone placement is then fitted around it)
    thumb_side(res, c, R, side)


def aim_bone(res, bone, child, target, w):
    """swing `bone` (with its subtree) so the head of `child` points at target[F,3]"""
    from mocap import swing, slerp_mats
    T = res.T
    ib, ic = T.map[bone], T.map[child]
    Pp = P(res)
    R = swing(Pp[:, ic] - Pp[:, ib], target - Pp[:, ib])
    I = np.broadcast_to(np.eye(3), R.shape)
    res.M = rig.rotate_subtree(T, res.M, ib, slerp_mats(I, R, np.asarray(w, float)))


def thumb_taps(res, c, R, w_tap, pts, side='Left', first='Thumb1'):
    """thumb wraps round the near side edge (knuckle just outside the edge, at glass level) and its tip goes to
    screen points pts[F,2] (screen-local x,y m); w_tap[F] 0 = hovering 7 mm, 1 = pad on the glass"""
    x, a, s = R[:, :, 0], R[:, :, 1], R[:, :, 2]
    sg = 1 if side == 'Left' else -1
    hw, hd = PHONE_DIM[0] / 2, PHONE_DIM[2] / 2
    F_ = len(res.M)
    # 1) the thumb's middle knuckle just outside the near edge, slightly above the glass, beside the touch point
    ty = np.clip(pts[:, 1] - 0.025, -0.07, 0.06)
    knuckle = c - x * sg * (hw + 0.009) + a * ty[:, None] + s * (hd + 0.006)
    aim_bone(res, side + 'HandThumb1', side + 'HandThumb2', knuckle, np.ones(F_))
    # 2) the last two segments reach over the glass to the touch point
    tgt = c + x * pts[:, :1] + a * pts[:, 1:2] + s * (hd + THUMB_LIFT + 0.007 * (1 - w_tap[:, None]))
    aim_bone(res, side + 'HandThumb2', side + 'HandThumb3', tgt, np.ones(F_))


def attach_at(obj, res, bone_canon, frame, world):
    """parent obj to the bone keeping `world` (4x4) at scene frame `frame`"""
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    bn = res.T.bnames[res.T.map[bone_canon]]
    lib.attach_to_bone(obj, res.T.arm, bn, world_matrix=Matrix(world))


def mat4(c, R):
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = c
    return M


# ------------------------------------------------------------------ duffel by the handles
def carry_bag(res, side, w, drop=0.0):
    """arm hangs straight down beside the body, fingers hooked through both handles (palm faces the leg),
    returns the grip point [F,3] (where the bag's handle wrap sits, under the fingers)"""
    T = res.T
    Pp = P(res)
    fwd, left, up = body_axes(res)
    sg = 1 if side == 'Left' else -1
    sh = Pp[:, T.map[side + 'Arm']]
    # hand hangs below the shoulder, a little out from the thigh (bag weight pulls the arm straight)
    wrist = sh + left * sg * 0.19 - up * 0.53 + fwd * 0.02 - up * drop      # held a little away from the leg (bag width)
    Pw = Pp[:, T.map[side + 'Hand']]
    tgt = Pw + (wrist - Pw) * w[:, None]
    res.M = arm_ik(T, res.M, res.hips, side, tgt, Pp)
    # palm faces the leg (inward), fingers point down/forward slightly
    d = -up * 0.9 + fwd * 0.25; d /= np.linalg.norm(d, axis=1, keepdims=True)
    n = -left * sg
    rig.hand_align_w = None
    hand_dir(res, side, d, n, w)
    rig.curl(res, side, HANDLE_CURL, w)
    Pp = P(res)
    hb = Pp[:, T.map[side + 'Hand']]
    return hb + d * 0.085 - n * 0.0   # handle wrap sits in the curled fingers ~8.5 cm below the wrist


def hand_dir(res, side, d, n, w):
    """rotate the hand so fingers point d[F,3], palm faces n[F,3] (blended by w)"""
    T = res.T
    W0, palm0, n0, d0 = rig.hand_rest(T, side)
    Rt = rig.frame_rot(n0, d0, n, d)
    ih = T.map[side + 'Hand']
    from mocap import slerp_mats
    Mh_t = Rt @ T.R[ih]
    Mh_new = slerp_mats(res.M[:, ih], Mh_t, w)
    D = Mh_new @ np.swapaxes(res.M[:, ih], -1, -2)
    res.M = rig.rotate_subtree(T, res.M, ih, D)


def look_at(res, target, w, max_deg=60):
    rig.look_at(res, np.asarray(target, float) if np.ndim(target) == 2 else np.tile(target, (F(res), 1)), w, max_deg)


def commit(res):
    rig.commit(res)


def phone_world(ph, f0, f1):
    """actual phone centre / rotation per frame (after parenting to the hand)"""
    sc = bpy.context.scene
    C, R = [], []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        M = np.array(ph.matrix_world)
        C.append(M[:3, 3].copy()); R.append(M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0))
    return np.array(C), np.array(R)


# ------------------------------------------------------------------ faces (MakeHuman man: face units + ARKit keys)
EXPR = {
    'sly': ({'MouthLeftPullUp': 0.85, 'MouthRightPullUp': 0.35, 'LeftCheekUp': 0.5, 'RightCheekUp': 0.2,
             'LeftLowerLidUp': 0.45, 'RightLowerLidUp': 0.3, 'LeftBrowDown': 0.25, 'RightOuterBrowUp': 0.35},
            {'mouthSmileLeft': 0.8, 'mouthSmileRight': 0.3, 'eyeSquintLeft': 0.45, 'eyeSquintRight': 0.3,
             'cheekSquintLeft': 0.4, 'mouthDimpleLeft': 0.4, 'browOuterUpRight': 0.3, 'browDownLeft': 0.2}),
    'focus': ({'LeftBrowDown': 0.25, 'RightBrowDown': 0.25, 'LeftLowerLidUp': 0.2, 'RightLowerLidUp': 0.2},
              {'browDownLeft': 0.25, 'browDownRight': 0.25, 'eyeLookDownLeft': 0.35, 'eyeLookDownRight': 0.35,
               'mouthPressLeft': 0.2, 'mouthPressRight': 0.2}),
    'joy': ({'MouthLeftPullUp': 1.0, 'MouthRightPullUp': 1.0, 'LeftCheekUp': 0.9, 'RightCheekUp': 0.9,
             'JawDrop': 0.35, 'LeftLowerLidUp': 0.6, 'RightLowerLidUp': 0.6, 'UpperLipUp': 0.4},
            {'mouthSmileLeft': 1.0, 'mouthSmileRight': 1.0, 'cheekSquintLeft': 0.8, 'cheekSquintRight': 0.8,
             'eyeSquintLeft': 0.6, 'eyeSquintRight': 0.6, 'jawOpen': 0.2, 'mouthUpperUpLeft': 0.4, 'mouthUpperUpRight': 0.4}),
    'smug': ({'MouthLeftPullUp': 0.55, 'MouthRightPullUp': 0.45, 'LeftUpperLidClosed': 0.2, 'RightUpperLidClosed': 0.2},
             {'mouthSmileLeft': 0.5, 'mouthSmileRight': 0.4, 'eyeSquintLeft': 0.2, 'eyeSquintRight': 0.2}),
    'shock': ({'LeftUpperLidOpen': 1.0, 'RightUpperLidOpen': 1.0, 'LeftInnerBrowUp': 1.0, 'RightInnerBrowUp': 1.0,
               'LeftOuterBrowUp': 0.9, 'RightOuterBrowUp': 0.9, 'JawDrop': 0.8},
              {'eyeWideLeft': 1.0, 'eyeWideRight': 1.0, 'browInnerUp': 1.0, 'browOuterUpLeft': 0.8,
               'browOuterUpRight': 0.8, 'jawOpen': 0.35, 'mouthFunnel': 0.2}),
    'busted': None,   # = 'sad' from face.py
    'blink': ({'LeftUpperLidClosed': 1.0, 'RightUpperLidClosed': 1.0}, {'eyeBlinkLeft': 1.0, 'eyeBlinkRight': 1.0}),
}


def face_track(c, keys, blinks=()):
    """keys: [(frame, expr_name_or_tuple, strength)] eased by Bezier keyframes; blinks: frames (4-frame blink)
    expr names from EXPR or face.EXPRESSIONS ('neutral', 'shocked', 'laughing', 'sad')"""
    fc = c.face
    def ex(name):
        if isinstance(name, tuple): return name
        if name in EXPR and EXPR[name] is not None: return EXPR[name]
        return fc.EXPRESSIONS['sad' if name == 'busted' else name]
    allk = []
    for f, name, s in keys:
        allk.append((f, ex(name), s))
    # blinks layered: before/after a blink re-key the current expression
    for b in blinks:
        cur = None
        for f, e, s in allk:
            if f <= b: cur = (e, s)
        if cur is None: continue
        e, s = cur
        uw = dict((k, v * s) for k, v in e[0].items()); aw = dict((k, v * s) for k, v in e[1].items())
        bu, ba = EXPR['blink']
        mid = ({**uw, **bu}, {**aw, **ba})
        allk += [(b - 2, (uw, aw), 1.0), (b, mid, 1.0), (b + 2, (uw, aw), 1.0)]
    allk.sort(key=lambda k: k[0])
    for f, e, s in allk:
        fc.key_expression(c.arm, e, f, c.units, s)


# ------------------------------------------------------------------ posture (UPDATES 2026-11-27 A)
def upright(res, max_down=20.0, max_up=15.0, max_yaw=60.0, neck_share=0.4):
    """head upright: no side roll relative to the chest, pitch clamped (down max_down deg), yaw clamped.
    Applied on Neck (share) + Head (rest)."""
    T = res.T
    ic = T.map['Spine2'] if T.j('Spine2') is not None else T.map['Spine1']
    ih = T.map['Head']
    F_ = len(res.M)
    md = np.radians(max_down) if np.ndim(max_down) == 0 else np.radians(np.asarray(max_down))
    md = np.broadcast_to(md, (F_,))
    for bone, share in (('Neck', neck_share), ('Head', 1.0)):
        if T.j(bone) is None:
            continue
        Dc = res.M[:, ic] @ T.R[ic].T
        Dh = res.M[:, ih] @ T.R[ih].T
        up_c = Dc @ np.array([0, 0, 1.0]); left_c = Dc @ np.array([1.0, 0, 0]); fwd_c = Dc @ np.array([0, -1.0, 0])
        # chest up but kept near vertical (people keep their head level even when the chest leans)
        up_w = np.tile([0, 0, 1.0], (F_, 1))
        upr = up_c * 0.3 + up_w * 0.7; upr /= np.linalg.norm(upr, axis=1, keepdims=True)
        fh = Dh @ np.array([0, -1.0, 0]); uh = Dh @ np.array([0, 0, 1.0])
        # yaw / pitch of the face direction in a level frame around the chest
        fl = fwd_c - upr * (fwd_c * upr).sum(1, keepdims=True); fl /= np.linalg.norm(fl, axis=1, keepdims=True)
        ll = np.cross(upr, fl)
        x, y, z = (fh * fl).sum(1), (fh * ll).sum(1), (fh * upr).sum(1)
        yaw = np.arctan2(y, x); pitch = np.arcsin(np.clip(z, -1, 1))
        yaw = np.clip(yaw, -np.radians(max_yaw), np.radians(max_yaw))
        pitch = np.clip(pitch, -md, np.radians(max_up))
        fd = (fl * np.cos(yaw)[:, None] + ll * np.sin(yaw)[:, None]) * np.cos(pitch)[:, None] + upr * np.sin(pitch)[:, None]
        ud = upr - fd * (upr * fd).sum(1, keepdims=True); ud /= np.linalg.norm(ud, axis=1, keepdims=True)
        Rd = rig.frame_rot(np.array([0, -1.0, 0]), np.array([0, 0, 1.0]), fd, ud)   # rest(fwd,up) -> desired
        Rc = rig.frame_rot(np.array([0, -1.0, 0]), np.array([0, 0, 1.0]), fh, uh)
        delta = Rd @ np.swapaxes(Rc, -1, -2)
        from mocap import slerp_mats
        I = np.broadcast_to(np.eye(3), delta.shape)
        D = slerp_mats(I, delta, np.full(F_, share))
        res.M = rig.rotate_subtree(T, res.M, T.map[bone], D)


def head_roll_report(res):
    """max head roll vs shoulder line (deg) and max shoulder tilt (deg) - scripted check E"""
    T = res.T; Pp = P(res)
    ih = T.map['Head']
    Dh = res.M[:, ih] @ T.R[ih].T
    lh = Dh @ np.array([1.0, 0, 0])
    sh = Pp[:, T.map['LeftArm']] - Pp[:, T.map['RightArm']]
    sh_n = sh / np.linalg.norm(sh, axis=1, keepdims=True)
    roll = np.degrees(np.arcsin(np.clip(np.abs(lh[:, 2] - sh_n[:, 2]), 0, 1)))
    tilt = np.degrees(np.arcsin(np.clip(np.abs(sh_n[:, 2]), 0, 1)))
    return float(roll.max()), float(tilt.max())


def thumb_clear(c, res, ph, side, f0, f1, margin=0.0025, step=0.0015, iters=10):
    """swing the thumb (Thumb1 subtree) out of the held phone, only on frames where a thumb skin vertex is
    inside the phone's box; pushed along the phone-local axis of shallowest exit, eased over neighbours"""
    from mocap import smooth
    F_ = f1 - f0 + 1; T = res.T
    hd = np.array(PHONE_DIM) / 2 + margin
    push = np.zeros((F_, 3))
    i1, i2 = T.map[side + 'HandThumb1'], T.map[side + 'HandThumb2']
    M0 = res.M.copy()
    for it in range(iters):
        commit(res); bad = 0; add = np.zeros((F_, 3))
        for i in range(F_):
            f = f0 + i
            pts, th = hand_pts_thumb(c.arm, c.meshes, side, f)
            tp = pts[th]
            Mw = np.array(ph.matrix_world); R = Mw[:3, :3] / np.linalg.norm(Mw[:3, :3], axis=0)
            loc = (tp - Mw[:3, 3]) @ R
            ins = np.all(np.abs(loc) < hd, axis=1)
            if not ins.any(): continue
            bad += 1
            q = loc[ins]; ex = hd - np.abs(q)                  # exit distance per axis
            k = int(np.argmin(ex.mean(0)))
            sgn = np.sign(q[:, k].mean()) or 1.0
            add[i] = R[:, k] * sgn * (ex[:, k].max() + step)
        if not bad: break
        push += add
        res.M = M0.copy()
        Pp = P(res)
        tgt = Pp[:, i2] + smooth(push, 1.0)
        aim_bone(res, side + 'HandThumb1', side + 'HandThumb2', tgt, np.ones(F_))
    commit(res)
    print('THUMBCLEAR', side, 'iters', it, 'bad frames left', bad, 'max push mm', round(np.linalg.norm(push, axis=1).max() * 1000, 1))

import ikfix
ikfix.install()


# ------------------------------------------------------------------ zero-penetration fit of a held phone (UPDATES 2026-11-27 SCAN)
PHONE_DIM = (0.072, 0.150, 0.008)
THUMB_LIFT = 0.009          # aim point (last thumb bone head) above the glass so the pad just touches it


def _hand_points(arm, meshes, side, f):
    """evaluated skin vertices near the hand bone (world) at frame f"""
    sc = bpy.context.scene; sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    T = mocap.Target(arm)
    hb = arm.pose.bones[T.bnames[T.map[side + 'Hand']]]
    hc = np.array(arm.matrix_world @ hb.head)
    pts = []
    for m in meshes:
        if any(k in m.name.lower() for k in ('eyebrow', 'eyelash', 'high-poly', 'teeth', 'tongue', 'short02', 'sphere')): continue
        e = m.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        mw = np.array(e.matrix_world); co = co @ mw[:3, :3].T + mw[:3, 3]
        e.to_mesh_clear()
        pts.append(co[np.linalg.norm(co - hc, axis=1) < 0.22])
    return np.concatenate(pts)


def phone_pen(ph, pts):
    """max depth of points inside the phone box + min gap of points behind the phone (palm contact)"""
    M = np.array(ph.matrix_world); R = M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0)
    L = (pts - M[:3, 3]) @ R
    w, h, d = PHONE_DIM
    inside = (np.abs(L[:, 0]) < w / 2) & (np.abs(L[:, 1]) < h / 2) & (np.abs(L[:, 2]) < d / 2)
    dep = 0.0
    if inside.any():
        q = L[inside]
        dep = float(np.min(np.stack([w / 2 - np.abs(q[:, 0]), h / 2 - np.abs(q[:, 1]), d / 2 - np.abs(q[:, 2])], 1), axis=1).max())
    behind = (np.abs(L[:, 0]) < w / 2) & (np.abs(L[:, 1]) < h / 2) & (L[:, 2] < 0)
    gap = float((-d / 2 - L[behind, 2]).min()) if behind.any() else 1.0
    return dep, gap, L


def fit_phone(ph, arm, meshes, side, frames):
    """ONE fixed offset of the phone in the hand for the whole hold: grid-search a shift (x across, y along,
    z through the phone) so that no skin vertex is inside the phone (> 1 mm) on any sampled frame and the
    palm/fingers touch its back within 0-3 mm"""
    from mathutils import Matrix as Mx
    no_subsurf_objs(meshes)
    Ls = []
    for f in frames:
        pts = _hand_points(arm, meshes, side, f)
        Ls.append(phone_pen(ph, pts)[2])
    w, h, d = PHONE_DIM
    best = None
    for sx in np.arange(-0.02, 0.0201, 0.002):
        for sy in np.arange(-0.02, 0.0201, 0.004):
            for sz in np.arange(-0.004, 0.0121, 0.0005):
                worst = 0.0; gmin = 1.0
                for L in Ls:
                    q = L - np.array([sx, sy, sz])
                    ins = (np.abs(q[:, 0]) < w / 2) & (np.abs(q[:, 1]) < h / 2) & (np.abs(q[:, 2]) < d / 2)
                    if ins.any():
                        qi = q[ins]
                        worst = max(worst, float(np.min(np.stack([w / 2 - np.abs(qi[:, 0]), h / 2 - np.abs(qi[:, 1]), d / 2 - np.abs(qi[:, 2])], 1), axis=1).max()))
                    beh = (np.abs(q[:, 0]) < w / 2) & (np.abs(q[:, 1]) < h / 2) & (q[:, 2] <= -d / 2)
                    g = float((-d / 2 - q[beh, 2]).min()) if beh.any() else 1.0
                    gmin = min(gmin, g)
                score = (worst > 0.0009) * 10 + max(0.0, gmin - 0.003) * 100 + (abs(sx) + abs(sy) + abs(sz)) * 0.01
                if best is None or score < best[0]:
                    best = (score, sx, sy, sz, worst, gmin)
    _, sx, sy, sz, worst, gmin = best
    ph.matrix_basis = ph.matrix_basis @ Mx.Translation((float(sx), float(sy), float(sz)))
    bpy.context.view_layer.update()
    print('FIT phone', ph.name, 'shift mm', round(sx * 1000, 1), round(sy * 1000, 1), round(sz * 1000, 1),
          'max depth mm', round(worst * 1000, 2), 'min gap mm', round(gmin * 1000, 2))
    return worst, gmin


def no_subsurf_objs(objs):
    """checks evaluate the viewport mesh: no subdivision (speed), but every render-time mask ON
    (MakeHuman helper geometry / hidden body parts must not count)"""
    for m in objs:
        bound = any(md.type == 'SURFACE_DEFORM' and md.target == m for o in bpy.data.objects if o.type == 'MESH' for md in o.modifiers)
        for md in getattr(m, 'modifiers', []):
            if md.type == 'SUBSURF' and not bound: md.show_viewport = False      # a body other meshes are bound to keeps it
            if md.type == 'MASK': md.show_viewport = md.show_render


# ------------------------------------------------------------------ contacts: feet on the floor, seat, attached props
def eval_pts(objs, f=None, skip=('eyebrow', 'eyelash', 'high-poly', 'teeth', 'tongue', 'short02')):
    if f is not None: bpy.context.scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for m in objs:
        if m.type != 'MESH' or m.hide_render or any(k in m.name.lower() for k in skip): continue
        e = m.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        mw = np.array(e.matrix_world); out.append(co @ mw[:3, :3].T + mw[:3, 3])
        e.to_mesh_clear()
    return np.concatenate(out) if out else np.zeros((0, 3))


def skinned(c):
    return [m for m in c.meshes if any(md.type == 'ARMATURE' for md in m.modifiers) and not m.hide_render]


def no_subsurf(c):
    no_subsurf_objs(c.meshes)


def ground(c, res, floor_z, gap=0.001, sigma=1.0):
    """per frame: the lowest skin/shoe vertex touches the floor (0-3 mm) - one foot is always on the ground
    while standing or walking. Moves the hips up/down by the measured amount (smoothed)."""
    no_subsurf(c)
    commit(res)
    f0 = res.frames[0]
    dz = np.zeros(len(res.M))
    for i in range(len(res.M)):
        pts = eval_pts(skinned(c), f0 + i)
        dz[i] = floor_z + gap - pts[:, 2].min()
    from mocap import smooth
    dz = np.maximum(smooth(dz, sigma), dz)        # smooth, but never let a foot sink below the floor
    res.hips[:, 2] += dz
    commit(res)
    return float(np.abs(dz).max())


def seat_clear(c, res, seat_objs, floor_z, frames_step=3):
    """seated: raise the hips in 1.5 mm steps until no body triangle overlaps the seat on any sampled frame
    (the body rests ON the cushion), then plant the feet on the floor by leg IK (soles 1 mm above it)."""
    from mathutils.bvhtree import BVHTree
    no_subsurf(c)
    dg = bpy.context.evaluated_depsgraph_get()
    trees = []
    for o in seat_objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); me.transform(e.matrix_world)
        trees.append(BVHTree.FromPolygons([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]))
        e.to_mesh_clear()
    f0 = res.frames[0]
    body = [m for m in skinned(c) if m.name.startswith('LP') or m.name == 'MH_Man']
    lift = 0.0
    for step in range(60):
        commit(res)
        hit = False
        for i in range(0, len(res.M), frames_step * 4):
            bpy.context.scene.frame_set(f0 + i); dg = bpy.context.evaluated_depsgraph_get()
            for m in body:
                e = m.evaluated_get(dg); me = e.to_mesh(); me.transform(e.matrix_world)
                tb = BVHTree.FromPolygons([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
                e.to_mesh_clear()
                if any(tb.overlap(t) for t in trees): hit = True; break
            if hit: break
        if not hit: break
        res.hips[:, 2] += 0.0015; lift += 0.0015
    commit(res)
    # feet: lowest foot vertex 1 mm above the floor, by moving each ankle with leg IK
    T = res.T
    for i in range(len(res.M)):
        pts = eval_pts(skinned(c), f0 + i)
        Pp = target_fk(T, res.M[i:i + 1], res.hips[i:i + 1])[0]
        for side in ('Left', 'Right'):
            ft = Pp[T.map[side + 'Foot']]
            sel = pts[np.linalg.norm(pts[:, :2] - ft[:2], axis=1) < 0.16]
            sel = sel[sel[:, 2] < ft[2] + 0.05]
            if not len(sel): continue
            dz = floor_z + 0.001 - sel[:, 2].min()
            tgt = ft + np.array([0, 0, dz])
            res.M[i:i + 1] = mocap.leg_ik(T, res.M[i:i + 1], res.hips[i:i + 1], side, tgt[None], target_fk(T, res.M[i:i + 1], res.hips[i:i + 1]))
    commit(res)
    print('SEAT lift mm', round(lift * 1000, 1))
    return lift


def fit_along_normal(obj, body_objs, f, max_gap=0.003):
    """flat prop stuck on a body (badge): slide it along its own +Z until no body vertex is inside its footprint
    deeper than 1 mm and the gap is <= max_gap"""
    from mathutils import Matrix as Mx
    pts = eval_pts(body_objs, f)
    M = np.array(obj.matrix_world); R = M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0)
    L = (pts - M[:3, 3]) @ R
    lo = np.array([v[:] for v in obj.bound_box]).min(0); hi = np.array([v[:] for v in obj.bound_box]).max(0)
    foot = (L[:, 0] > lo[0]) & (L[:, 0] < hi[0]) & (L[:, 1] > lo[1]) & (L[:, 1] < hi[1]) & (np.abs(L[:, 2]) < 0.05)
    if not foot.any(): return
    zmax = L[foot, 2].max()              # body surface height under the badge (badge back is at z=0)
    obj.matrix_basis = obj.matrix_basis @ Mx.Translation((0, 0, zmax + 0.0008))


def hand_pts_thumb(arm, meshes, side, f):
    """evaluated skin verts near the hand, split: (all, whole-thumb mask: Thumb1-3)"""
    pts = _hand_points(arm, meshes, side, f)
    segs = []
    for pb in arm.pose.bones:
        if not pb.bone.use_deform: continue
        c_ = mocap.canonical(pb.name)
        segs.append((c_.startswith(side + 'HandThumb'), np.array(arm.matrix_world @ pb.head), np.array(arm.matrix_world @ pb.tail)))
    best = np.full(len(pts), 1e9); th = np.zeros(len(pts), bool)
    for is_t, A, Bv in segs:
        AB = Bv - A; t = np.clip(((pts - A) @ AB) / max(AB @ AB, 1e-12), 0, 1)
        dd = np.linalg.norm(pts - (A + t[:, None] * AB), axis=1)
        m = dd < best; best[m] = dd[m]; th[m] = is_t
    return pts, th


def own_hand_points(arm, meshes, side, f):
    """skin verts of THIS hand only (nearest deform bone is one of its hand/finger bones)"""
    pts = _hand_points(arm, meshes, side, f)
    segs = []
    for pb in arm.pose.bones:
        if not pb.bone.use_deform: continue
        segs.append((_label(pb.name) == 'arm' + side[0] and any(k in pb.name.lower() for k in ('hand', 'finger', 'thumb', 'index', 'middle', 'ring', 'pinky', 'metacarpal', 'wrist')),
                     np.array(arm.matrix_world @ pb.head), np.array(arm.matrix_world @ pb.tail)))
    best = np.full(len(pts), 1e9); mine = np.zeros(len(pts), bool)
    for is_m, A, Bv in segs:
        AB = Bv - A; t = np.clip(((pts - A) @ AB) / max(AB @ AB, 1e-12), 0, 1)
        dd = np.linalg.norm(pts - (A + t[:, None] * AB), axis=1)
        m = dd < best; best[m] = dd[m]; mine[m] = is_m
    return pts[mine]


def hand_pts_parts(arm, meshes, side, f):
    """evaluated skin verts near the hand, split: (all, thumb mask)"""
    pts = _hand_points(arm, meshes, side, f)
    T = mocap.Target(arm)
    segs = []
    for pb in arm.pose.bones:
        if not pb.bone.use_deform: continue
        c_ = mocap.canonical(pb.name)
        segs.append((c_ == side + 'HandThumb3', np.array(arm.matrix_world @ pb.head), np.array(arm.matrix_world @ pb.tail)))   # only the tip segment is 'free' (it taps)
    best = np.full(len(pts), 1e9); th = np.zeros(len(pts), bool)
    for is_t, A, Bv in segs:
        AB = Bv - A; t = np.clip(((pts - A) @ AB) / max(AB @ AB, 1e-12), 0, 1)
        dd = np.linalg.norm(pts - (A + t[:, None] * AB), axis=1)
        m = dd < best; best[m] = dd[m]; th[m] = is_t
    return pts, th


def fit_phone6(ph, arm, meshes, side, frames, eye_fn, n_samples=6000, seed=3):
    """place the phone (ONE fixed offset in the hand) by search over rotation + translation:
    no non-thumb skin vertex inside it (> 0.5 mm) on any frame, the back resting on the hand (gap <= 2.5 mm),
    screen facing the eyes, close to where it was put"""
    from mathutils import Matrix as Mx, Euler
    no_subsurf_objs(meshes)
    rng = np.random.default_rng(seed)
    M0 = np.array(ph.matrix_world); R0 = M0[:3, :3] / np.linalg.norm(M0[:3, :3], axis=0); c0 = M0[:3, 3]
    data = []
    for f in frames:
        pts, th = hand_pts_parts(arm, meshes, side, f)
        bpy.context.scene.frame_set(f)
        Mf = np.array(ph.matrix_world); Rf = Mf[:3, :3] / np.linalg.norm(Mf[:3, :3], axis=0)
        L = (pts - Mf[:3, 3]) @ Rf                   # hand points in the CURRENT phone frame (fixed offset world->phone)
        eye_l = (np.asarray(eye_fn(f)) - Mf[:3, 3]) @ Rf
        data.append((L, eye_l))          # the whole hand incl. the thumb is solid (taps are done by the other hand)
    w, h, d = PHONE_DIM
    def score(rv, tv):
        Rq = Euler(rv).to_matrix(); Rq = np.array(Rq)
        worst = 0.0; gmax = 0.0; face = 1.0
        for L, eye in data:
            q = (L - tv) @ Rq                        # points in the moved phone frame
            ins = (np.abs(q[:, 0]) < w / 2) & (np.abs(q[:, 1]) < h / 2) & (np.abs(q[:, 2]) < d / 2)
            if ins.any():
                qi = q[ins]
                worst = max(worst, float(np.min(np.stack([w / 2 - np.abs(qi[:, 0]), h / 2 - np.abs(qi[:, 1]), d / 2 - np.abs(qi[:, 2])], 1), axis=1).max()))
            beh = (np.abs(q[:, 0]) < w / 2 - 0.004) & (np.abs(q[:, 1]) < h / 2 - 0.004) & (q[:, 2] <= -d / 2)
            g = float((-d / 2 - q[beh, 2]).min()) if beh.sum() > 3 else 0.05
            gmax = max(gmax, g)
            e = (eye - tv) @ Rq; e = e / np.linalg.norm(e)
            face = min(face, e[2])
        return (max(0.0, worst - 0.0005) * 400 + max(0.0, gmax - 0.0025) * 200 + max(0.0, 0.75 - face) * 3
                + np.linalg.norm(tv) * 0.5 + np.linalg.norm(rv) * 0.05), worst, gmax, face
    best = (score(np.zeros(3), np.zeros(3)), np.zeros(3), np.zeros(3))
    for i in range(n_samples):
        if i < n_samples // 2:
            rv = rng.uniform(-0.6, 0.6, 3); tv = rng.uniform([-0.04, -0.05, -0.02], [0.04, 0.05, 0.03])
        else:
            rv = best[1] + rng.normal(0, 0.05, 3); tv = best[2] + rng.normal(0, 0.003, 3)
        sc_ = score(rv, tv)
        if sc_[0] < best[0][0]: best = (sc_, rv, tv)
    (sval, worst, gmax, face), rv, tv = best
    Rq = np.array(Euler(rv).to_matrix())
    # world change: new phone frame = old frame moved by tv (old-local) and rotated by Rq
    ph.matrix_basis = ph.matrix_basis @ Mx.Translation(tuple(tv)) @ Mx(Rq.tolist()).to_4x4()
    bpy.context.view_layer.update()
    print('FIT6 phone', ph.name, 'depth mm', round(worst * 1000, 2), 'max back gap mm', round(gmax * 1000, 2), 'facing', round(face, 2),
          'move mm', np.round(tv * 1000, 1).tolist(), 'rot deg', np.round(np.degrees(rv), 1).tolist())
    return worst, gmax


def thumb_calibrated(c, res, ph, pc, pR, wt, pts, side, tap_idx):
    """aim the thumb at the glass; measure on tap frames how deep / how far the thumb pad is from the glass and
    correct the aim height until the pad touches it (0-1 mm), then commit (keeps the nod etc. already in res)"""
    global THUMB_LIFT
    M0 = res.M.copy()
    f0 = res.frames[0]
    w, h, d = PHONE_DIM
    for it in range(4):
        res.M = M0.copy()
        thumb_taps(res, pc, pR, wt, pts, side)
        commit(res)
        errs = []
        for i in list(tap_idx) + [5]:
            q, th = hand_pts_parts(c.arm, c.meshes, side, f0 + i)
            Mw = np.array(ph.matrix_world); Rw = Mw[:3, :3] / np.linalg.norm(Mw[:3, :3], axis=0)
            L = (q[th] - Mw[:3, 3]) @ Rw
            foot = (np.abs(L[:, 0]) < w / 2) & (np.abs(L[:, 1]) < h / 2)
            if foot.any():
                errs.append(L[foot, 2].min() - d / 2)     # >0: above the glass, <0: inside
        if not errs: break
        tap_gap = min(errs[:-1]) if len(errs) > 1 else errs[0]
        inside = min(errs)
        print('THUMB it', it, 'lift', round(THUMB_LIFT * 1000, 1), 'tap gap mm', round(tap_gap * 1000, 2), 'min mm', round(inside * 1000, 2))
        if inside >= -0.0005 and tap_gap <= 0.0015:
            break
        THUMB_LIFT += -(tap_gap - 0.0005) if inside >= -0.0005 else (-inside + 0.0005)


def thumb_side(res, c, R, side='Left'):
    """thumb lies along the near side edge, outside the phone, pointing up the phone (grip guide: thumb on the side)"""
    x, a, s = R[:, :, 0], R[:, :, 1], R[:, :, 2]
    sg = 1 if side == 'Left' else -1
    hw = PHONE_DIM[0] / 2
    Pp = P(res)
    t1 = Pp[:, res.T.map[side + 'HandThumb1']]
    ly = ((t1 - c) * a).sum(1)
    knuckle = c - x * sg * (hw + 0.010) + a * (ly + 0.030)[:, None]
    aim_bone(res, side + 'HandThumb1', side + 'HandThumb2', knuckle, np.ones(len(c)))
    tip = c - x * sg * (hw + 0.008) + a * (ly + 0.060)[:, None]
    aim_bone(res, side + 'HandThumb2', side + 'HandThumb3', tip, np.ones(len(c)))


POINT_CURL = {'Middle': (80, 95, 60), 'Ring': (85, 95, 60), 'Pinky': (85, 95, 60), 'Thumb': (25, 35, 20)}
TAP_LIFT = 0.006


def index_taps(res, c, R, w_on, w_tap, pts, side='Right', w_pose=None):
    """the other hand's index fingertip taps the glass: pointing hand (index straight, others curled), arm IK
    moves the fingertip to screen points pts[F,2]; w_on[F] blends the arm in, w_tap[F] 0 hover 8 mm / 1 touch"""
    x, a, s = R[:, :, 0], R[:, :, 1], R[:, :, 2]
    T = res.T
    hd = PHONE_DIM[2] / 2
    w_pose = w_on if w_pose is None else w_pose      # the pointing hand shape stays until the hand is well clear
    rig.curl(res, side, POINT_CURL, w_pose)
    straighten(res, side, 'Index', w_pose)
    # hand orientation: fingers point down onto the glass at ~50 deg, palm facing the screen-ish
    # the hand comes in from its own side (forearm out in front, never between the phone and the chest)
    sx = 1.0 if side == 'Right' else -1.0
    d = -s * 0.80 + a * 0.30 - x * sx * 0.30; d /= np.linalg.norm(d, axis=1, keepdims=True)     # down onto the glass
    n = -a * 0.80 - s * 0.30 - x * sx * 0.20; n /= np.linalg.norm(n, axis=1, keepdims=True)
    hand_dir(res, side, d, n, w_pose)
    ib3 = T.map[side + 'HandIndex3']
    L3 = np.linalg.norm(T.H[T.map[side + 'HandIndex3']] - T.H[T.map[side + 'HandIndex2']]) * 0.85
    want = c + x * pts[:, :1] + a * pts[:, 1:2] + s * (hd + TAP_LIFT + 0.008 * (1 - w_tap[:, None]))
    stage = want + s * 0.08 + x * (1.0 if side == 'Right' else -1.0) * 0.13   # comes in from beside and above the phone, never through it
    Pp = P(res)
    tip0 = Pp[:, ib3] + res.M[:, ib3][:, :, 1] * L3       # where the fingertip is without the reach
    wa = np.asarray(w_on, float)
    b1 = np.clip(wa * 2, 0, 1); b1 = b1 * b1 * (3 - 2 * b1)
    b2 = np.clip(wa * 2 - 1, 0, 1); b2 = b2 * b2 * (3 - 2 * b2)
    path = tip0 * (1 - b1)[:, None] + stage * b1[:, None]
    path = path * (1 - b2)[:, None] + want * b2[:, None]
    for it in range(3):
        Pp = P(res)
        tip = Pp[:, ib3] + res.M[:, ib3][:, :, 1] * L3
        wr = Pp[:, T.map[side + 'Hand']]
        tgt = wr + (path - tip)
        res.M = arm_ik(T, res.M, res.hips, side, tgt, Pp)


def tip_gap(c, res, ph, side, f, finger='Index'):
    """distance of that hand's finger skin to the screen plane inside the phone footprint (m; <0 = inside)"""
    pts = _hand_points(c.arm, c.meshes, side, f)
    arm = c.arm
    segs = [(mocap.canonical(pb.name).startswith(side + 'Hand'), np.array(arm.matrix_world @ pb.head), np.array(arm.matrix_world @ pb.tail))
            for pb in arm.pose.bones if pb.bone.use_deform]
    best = np.full(len(pts), 1e9); mine = np.zeros(len(pts), bool)
    for is_m, A, Bv in segs:
        AB = Bv - A; t = np.clip(((pts - A) @ AB) / max(AB @ AB, 1e-12), 0, 1)
        dd = np.linalg.norm(pts - (A + t[:, None] * AB), axis=1)
        m = dd < best; best[m] = dd[m]; mine[m] = is_m
    pts = pts[mine]
    Mw = np.array(ph.matrix_world); Rw = Mw[:3, :3] / np.linalg.norm(Mw[:3, :3], axis=0)
    L = (pts - Mw[:3, 3]) @ Rw
    w, h, d = PHONE_DIM
    foot = (np.abs(L[:, 0]) < w / 2) & (np.abs(L[:, 1]) < h / 2) & (L[:, 2] > -d / 2)
    return float(L[foot, 2].min() - d / 2) if foot.any() else None



def clear_along(objs, body_objs, frames, axis=(0, 0, 1), step=0.0005, max_steps=16, back_off=True):
    """move objs (in their own local axis) away from body_objs until no triangle overlaps on any frame, then
    stop - the first clear position is a resting contact (gap < step). Returns the distance moved (m)."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Matrix as Mx
    def tree(o):
        dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh(); me.transform(e.matrix_world)
        t = BVHTree.FromPolygons([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear(); return t
    moved = 0.0
    for k in range(max_steps):
        hit = False
        for f in frames:
            bpy.context.scene.frame_set(f)
            bt = [tree(b) for b in body_objs]
            for o in objs:
                to = tree(o)
                if any(to.overlap(b) for b in bt): hit = True; break
            if hit: break
        if not hit: break
        for o in objs:
            if o.parent in objs: continue
            o.matrix_basis = o.matrix_basis @ Mx.Translation(tuple(np.asarray(axis) * step))
        moved += step
    for o in objs:                      # one more half step: resting contact, never a graze on frames between samples
        if o.parent in objs: continue
        o.matrix_basis = o.matrix_basis @ Mx.Translation(tuple(np.asarray(axis) * step))
    bpy.context.view_layer.update()
    return moved + step


def overlaps(objs_a, objs_b):
    """True if any evaluated triangle of objs_a intersects one of objs_b (current frame)"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    def tree(o):
        e = o.evaluated_get(dg); me = e.to_mesh()
        if me is None or not len(me.polygons):
            e.to_mesh_clear(); return None
        me.transform(e.matrix_world)
        t = BVHTree.FromPolygons([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear(); return t
    tb = [t for t in (tree(o) for o in objs_b) if t is not None]
    for o in objs_a:
        ta = tree(o)
        if ta is None: continue
        if any(ta.overlap(t) for t in tb): return True
    return False


def _label(name):
    cn = mocap.canonical(name)
    sd = 'L' if cn.startswith('Left') else ('R' if cn.startswith('Right') else '')
    nl = name.lower()
    if not sd and (nl.endswith('.l') or nl.endswith('.r')):
        if any(k in nl for k in ('arm', 'wrist', 'finger', 'thumb', 'hand', 'metacarpal')): sd = nl[-1].upper(); cn = 'Arm'
        elif any(k in nl for k in ('leg', 'foot', 'toe')): sd = nl[-1].upper(); cn = 'Leg'
    return 'arm' + sd if (sd and ('Arm' in cn or 'Hand' in cn) and 'Shoulder' not in cn) else ('leg' + sd if sd and any(k in cn for k in ('UpLeg', 'Leg', 'Foot', 'Toe')) else 'torso')


def _parts_vg(m):
    """part label per vertex from the dominant deform vertex group (stable even when limbs press on the body)"""
    names = [g.name for g in m.vertex_groups]; lab = [_label(n) for n in names]
    out = np.empty(len(m.data.vertices), dtype=object); out[:] = 'torso'
    for v in m.data.vertices:
        if v.groups:
            g = max(v.groups, key=lambda x: x.weight); out[v.index] = lab[g.group]
    return out


def _parts(arm, co):
    segs, lab = [], []
    for pb in arm.pose.bones:
        if not pb.bone.use_deform: continue
        cn = mocap.canonical(pb.name)
        sd = 'L' if cn.startswith('Left') else ('R' if cn.startswith('Right') else '')
        nl = pb.name.lower()
        if not sd and (nl.endswith('.l') or nl.endswith('.r')):          # MakeHuman twist / wrist / finger bones
            if any(k in nl for k in ('arm', 'wrist', 'finger', 'thumb', 'hand', 'metacarpal')): sd = nl[-1].upper(); cn = 'Arm'
            elif any(k in nl for k in ('leg', 'foot', 'toe')): sd = nl[-1].upper(); cn = 'Leg'
        p = 'arm' + sd if (sd and ('Arm' in cn or 'Hand' in cn) and 'Shoulder' not in cn) else ('leg' + sd if sd and any(k in cn for k in ('UpLeg', 'Leg', 'Foot', 'Toe')) else 'torso')
        segs.append((np.array(arm.matrix_world @ pb.head), np.array(arm.matrix_world @ pb.tail))); lab.append(p)
    best = np.full(len(co), 1e9); part = np.empty(len(co), dtype=object)
    for (A, Bv), l in zip(segs, lab):
        AB = Bv - A; t = np.clip(((co - A) @ AB) / max(AB @ AB, 1e-12), 0, 1)
        d = np.linalg.norm(co - (A + t[:, None] * AB), axis=1); m = d < best; best[m] = d[m]; part[m] = l
    return part.astype(str)


def arm_in_torso(c, side, f):
    """True if the arm's skin intersects the torso's (away from the shoulder joint) at frame f"""
    from mathutils.bvhtree import BVHTree
    bpy.context.scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    cos, trs, off, pts_ = [], [], 0, []
    for m in skinned(c):
        if any(k in m.name.lower() for k in ('eyebrow', 'eyelash', 'high-poly', 'teeth', 'tongue', 'short02')): continue
        e = m.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        mw = np.array(e.matrix_world); co = co @ mw[:3, :3].T + mw[:3, 3]
        t = np.empty(len(me.loop_triangles) * 3, dtype=np.int32); me.loop_triangles.foreach_get('vertices', t)
        e.to_mesh_clear(); cos.append(co); trs.append(t.reshape(-1, 3) + off); off += len(co)
        pv = _parts_vg(m) if len(me_n := m.data.vertices) == len(co) else _parts(c.arm, co)
        pts_.append(pv)
    co = np.concatenate(cos); tris = np.concatenate(trs)
    part = np.concatenate(pts_).astype(str)
    sd = 'L' if side == 'Left' else 'R'
    def tree(p):
        msk = part == p; tt = tris[msk[tris].all(1)]
        return BVHTree.FromPolygons([tuple(x) for x in co], [tuple(x) for x in tt], all_triangles=True), tt
    ta, tta = tree('arm' + sd); tb, ttb = tree('torso')
    sh = np.array(c.arm.matrix_world @ c.arm.pose.bones[mocap.Target(c.arm).bnames[mocap.Target(c.arm).map[side + 'Arm']]].head)
    for ia, ib in ta.overlap(tb):
        if np.linalg.norm(co[tta[ia]].mean(0) - sh) > 0.10: return True
    return False


def arm_clear(c, res, side, frames=None, step_deg=2.0, max_deg=16.0, protect=None):
    """swing the upper arm (with everything below it) outward, only on frames where it touches the torso,
    eased in/out over neighbouring frames"""
    from mocap import smooth
    T = res.T
    F_ = len(res.M); f0 = res.frames[0]
    frames = range(F_) if frames is None else frames
    no_subsurf(c)
    ang = np.zeros(F_)
    ia = T.map[side + 'Arm']
    M0 = res.M.copy()
    for it in range(int(max_deg / step_deg)):
        commit(res)
        bad = [i for i in frames if arm_in_torso(c, side, f0 + i)]
        if not bad: break
        for i in bad: ang[i] += math.radians(step_deg)
        a2 = np.max([np.roll(ang, k) for k in range(-3, 4)], axis=0); a2 = np.maximum(smooth(a2, 1.5), ang)
        if protect is not None: a2[np.asarray(protect, int)] = 0.0          # e.g. tap frames: the fingertip stays on its key
        res.M = M0.copy()
        Pp = P(res)
        outward = Pp[:, ia] - (Pp[:, T.map['Hips']] + Pp[:, T.map['Neck'] if T.j('Neck') is not None else T.map['Head']]) / 2
        outward[:, 2] = 0; outward /= np.linalg.norm(outward, axis=1, keepdims=True) + 1e-9
        arm_dir = Pp[:, T.map[side + 'ForeArm']] - Pp[:, ia]; arm_dir /= np.linalg.norm(arm_dir, axis=1, keepdims=True)
        axis = np.cross(arm_dir, outward); axis /= np.linalg.norm(axis, axis=1, keepdims=True) + 1e-9
        R = np.stack([rot_axis(axis[k], a2[k]) for k in range(F_)])
        res.M = rig.rotate_subtree(T, res.M, ia, R)
    commit(res)
    print('ARMCLEAR', c.name, side, 'max deg', round(math.degrees(ang.max()), 1))


def elbow_out(c, res, side, frames=None, step_deg=3.0, max_deg=30.0):
    """swing the elbow outward around the shoulder-wrist line (hand and whatever it holds stay exactly put),
    only on frames where the arm touches the torso/clothes, eased over neighbouring frames"""
    from mocap import smooth
    T = res.T; F_ = len(res.M)
    frames = range(F_) if frames is None else frames
    no_subsurf(c)
    ia, ie, ih = T.map[side + 'Arm'], T.map[side + 'ForeArm'], T.map[side + 'Hand']
    ang = np.zeros(F_); M0 = res.M.copy(); f0 = res.frames[0]
    for it in range(int(max_deg / step_deg)):
        commit(res)
        bad = [i for i in frames if arm_in_torso(c, side, f0 + i)]
        if not bad: break
        for i in bad: ang[i] += math.radians(step_deg)
        a2 = np.max([np.roll(ang, k) for k in range(-3, 4)], axis=0); a2 = np.maximum(smooth(a2, 1.5), ang)
        res.M = M0.copy(); Pp = P(res)
        sh, el, wr = Pp[:, ia], Pp[:, ie], Pp[:, ih]
        u = wr - sh; u /= np.linalg.norm(u, axis=1, keepdims=True)
        e = el - sh; e -= u * (e * u).sum(1, keepdims=True)
        mid = (Pp[:, T.map['Hips']] + Pp[:, T.map['Neck'] if T.j('Neck') is not None else T.map['Head']]) / 2
        o = el - mid; o[:, 2] = 0; o /= np.linalg.norm(o, axis=1, keepdims=True) + 1e-9
        sg = np.sign((np.cross(u, e) * o).sum(1)); sg[sg == 0] = 1
        R = np.stack([rot_axis(u[k], sg[k] * a2[k]) for k in range(F_)])
        res.M = rig.rotate_subtree(T, res.M, ia, R)
        res.M = rig.rotate_subtree(T, res.M, ih, np.swapaxes(R, -1, -2))     # hand keeps its world orientation
    commit(res)
    print('ELBOWOUT', c.name, side, 'max deg', round(math.degrees(ang.max()), 1), 'iters', it)


def hand_off_body(c, res, side, frames=None, step=0.003, max_off=0.03):
    """a hand resting on the body (hip, thigh): move the wrist outward (horizontal, away from the body axis)
    on frames where the arm sinks into the torso/clothes, until it rests on the surface; eased"""
    from mocap import smooth
    T = res.T; F_ = len(res.M); f0 = res.frames[0]
    frames = range(F_) if frames is None else frames
    no_subsurf(c)
    ih = T.map[side + 'Hand']
    off = np.zeros(F_); M0 = res.M.copy()
    for it in range(int(max_off / step)):
        commit(res)
        bad = [i for i in frames if arm_in_torso(c, side, f0 + i)]
        if not bad: break
        for i in bad: off[i] += step
        o2 = np.max([np.roll(off, k) for k in range(-3, 4)], axis=0); o2 = np.maximum(smooth(o2, 1.5), off)
        res.M = M0.copy(); Pp = P(res)
        mid = (Pp[:, T.map['Hips']] + Pp[:, T.map['Neck'] if T.j('Neck') is not None else T.map['Head']]) / 2
        wr = Pp[:, ih]; o = wr - mid; o[:, 2] = 0; o /= np.linalg.norm(o, axis=1, keepdims=True) + 1e-9
        Mh = res.M[:, ih].copy()
        res.M = arm_ik(T, res.M, res.hips, side, wr + o * o2[:, None], Pp)
        D = Mh @ np.swapaxes(res.M[:, ih], -1, -2)
        res.M = rig.rotate_subtree(T, res.M, ih, D)                       # hand keeps its orientation
    commit(res)
    print('HANDOFF', c.name, side, 'max mm', round(off.max() * 1000, 1), 'iters', it)


def lift_off_phone(c, res, ph, side, f0, f1, margin=0.0005, iters=6):
    """the free (tapping) hand: on frames where any of its skin is inside the phone, lift the whole hand along the
    screen normal until it is above the glass (fingertip touching at most), eased over neighbouring frames"""
    from mocap import smooth
    T = res.T; F_ = f1 - f0 + 1
    ih = T.map[side + 'Hand']
    hd = np.array(PHONE_DIM) / 2
    lift = np.zeros(F_); M0 = res.M.copy()
    import os
    if os.environ.get('LIFTDBG'):
        commit(res)
        for f in [int(v) for v in os.environ['LIFTDBG'].split(',')]:
            pts = own_hand_points(c.arm, c.meshes, side, f)
            Mw = np.array(ph.matrix_world); R = Mw[:3, :3] / np.linalg.norm(Mw[:3, :3], axis=0)
            loc = (pts - Mw[:3, 3]) @ R
            ins = np.all(np.abs(loc[:, :2]) < hd[:2] + 0.0025, axis=1) & (np.abs(loc[:, 2]) < hd[2] - 0.0003)
            arm = c.arm; q = pts[ins]; lab = []
            for p_ in q:
                best = min(((pb.name, np.linalg.norm(p_ - np.array(arm.matrix_world @ pb.head))) for pb in arm.pose.bones if pb.bone.use_deform), key=lambda t: t[1])
                lab.append(best[0])
            from collections import Counter
            print('LIFTDBG', f, int(ins.sum()), Counter(lab).most_common(5), np.round(loc[ins].min(0) * 1000, 1) if ins.any() else None, np.round(loc[ins].max(0) * 1000, 1) if ins.any() else None)
    for it in range(iters):
        commit(res); add = np.zeros(F_); nrm = np.zeros((F_, 3))
        for i in range(F_):
            f = f0 + i
            pts = own_hand_points(c.arm, c.meshes, side, f)
            Mw = np.array(ph.matrix_world); R = Mw[:3, :3] / np.linalg.norm(Mw[:3, :3], axis=0)
            nrm[i] = R[:, 2]
            loc = (pts - Mw[:3, 3]) @ R
            ins = np.all(np.abs(loc[:, :2]) < hd[:2], axis=1) & (np.abs(loc[:, 2]) < hd[2] - 0.0003)
            if ins.any(): add[i] = (hd[2] + margin - loc[ins, 2]).max()      # real penetration only (a light touch is fine)
        if not add.any(): break
        lift += add
        l2 = np.maximum(smooth(lift, 1.0), lift)
        res.M = M0.copy(); Pp = P(res)
        wr = Pp[:, ih]; Mh = res.M[:, ih].copy()
        res.M = arm_ik(T, res.M, res.hips, side, wr + nrm * l2[:, None], Pp)
        D = Mh @ np.swapaxes(res.M[:, ih], -1, -2)
        res.M = rig.rotate_subtree(T, res.M, ih, D)
    commit(res)
    print('LIFTOFF', side, 'iters', it, 'max lift mm', round(lift.max() * 1000, 1), 'frames', [(f0 + i, round(lift[i] * 1000, 1)) for i in np.nonzero(lift)[0]])


def phone_clear(ph, c, frames, step=0.0005, iters=12):
    """nudge the held phone (in its own frame, one fixed offset for all frames) away from skin it cuts into -
    catches thin edges slicing between skin vertices (triangle overlap, masked/real skin only)"""
    from mathutils.bvhtree import BVHTree
    from mathutils import Matrix as Mx
    no_subsurf(c)
    body = [m for m in skinned(c) if m.name == 'MH_Man'] or skinned(c)[:1]
    tot = np.zeros(3)
    for it in range(iters):
        push = np.zeros(3); n = 0
        for f in frames:
            bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            e = body[0].evaluated_get(dg); me = e.to_mesh(); me.transform(e.matrix_world)
            bco = np.array([v.co[:] for v in me.vertices]); bp = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear()
            e = ph.evaluated_get(dg); me = e.to_mesh(); me.transform(e.matrix_world)
            pco = [v.co[:] for v in me.vertices]; pp = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear()
            pairs = BVHTree.FromPolygons(bco.tolist(), bp).overlap(BVHTree.FromPolygons(pco, pp))
            if not pairs: continue
            Mw = np.array(ph.matrix_world); R = Mw[:3, :3] / np.linalg.norm(Mw[:3, :3], axis=0)
            hd = np.array(PHONE_DIM) / 2
            for a_, b_ in pairs:
                q = (bco[list(bp[a_])].mean(0) - Mw[:3, 3]) @ R
                k = int(np.argmax(np.abs(q) / hd))                # the face it comes through
                d = np.zeros(3); d[k] = -np.sign(q[k]); push += d; n += 1
        if n == 0: break
        dv = push / max(np.linalg.norm(push), 1e-9) * step; tot += dv
        ph.matrix_basis = ph.matrix_basis @ Mx.Translation(tuple(dv))
    print('PHONECLEAR', ph.name, 'iters', it, 'moved mm', np.round(tot * 1000, 2), 'pairs left', n)


def body_trees(objs):
    """BVH trees of evaluated objs at the current frame (build once, test many)"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        if me is None or not len(me.polygons): e.to_mesh_clear(); continue
        me.transform(e.matrix_world)
        out.append(BVHTree.FromPolygons([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons])); e.to_mesh_clear()
    return out


def overlaps_trees(objs_a, trees_b):
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs_a:
        e = o.evaluated_get(dg); me = e.to_mesh()
        if me is None or not len(me.polygons): e.to_mesh_clear(); continue
        me.transform(e.matrix_world)
        t = BVHTree.FromPolygons([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear()
        if any(t.overlap(b) for b in trees_b): return True
    return False


def freeze_arms(res, i_from, sides=('Left', 'Right'), blend=8, i_to=None, src=None):
    """from frame index i_from on, the arms keep their pose relative to the chest (no idle-clip gestures),
    eased in over `blend` frames"""
    from mocap import slerp_mats
    T = res.T
    F_ = len(res.M)
    ic = T.map['Spine2'] if T.j('Spine2') is not None else T.map['Spine1']
    for side in sides:
        root = T.map[side + 'Shoulder'] if T.j(side + 'Shoulder') is not None else T.map[side + 'Arm']
        idx = [root] + rig.descendants(T, root)
        i_s = i_from if src is None else src             # pose to hold: this frame's, or an earlier calm one
        rel = {b: res.M[i_s, ic].T @ res.M[i_s, b] for b in idx}
        for i in range(i_from, F_ if i_to is None else i_to):
            w = min(1.0, (i - i_from) / max(blend, 1)); w = w * w * (3 - 2 * w)
            for b in idx:
                tgt = res.M[i, ic] @ rel[b]
                res.M[i, b] = slerp_mats(res.M[i:i + 1, b], tgt[None], np.array([1.0]))[0] if w >= 1 else slerp_mats(res.M[i:i + 1, b], tgt[None], np.array([w]))[0]


def skin_through_cloth(c, f, hem_rings=2):
    """number of non-hem triangle overlaps between the visible skin and the clothes at frame f"""
    import bmesh
    from mathutils.bvhtree import BVHTree
    bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    def tree(o):
        e = o.evaluated_get(dg); me = e.to_mesh(); me.transform(e.matrix_world)
        t = BVHTree.FromPolygons([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
        polys = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear(); return t, polys
    body = [m for m in c.meshes if m.name == 'MH_Man']
    if not body: return 0
    tb, _ = tree(body[0]); n = 0
    for m in c.meshes:
        if 'casualsuit' not in m.name: continue
        bm = bmesh.new(); bm.from_mesh(m.data); bm.verts.ensure_lookup_table()
        cur = set(v.index for e in bm.edges if e.is_boundary for v in e.verts); allv = set(cur)
        for _ in range(hem_rings):
            nx = set()
            for i in cur:
                for e in bm.verts[i].link_edges: nx.add(e.other_vert(bm.verts[i]).index)
            cur = nx - allv; allv |= nx
        bm.free()
        tc, polys = tree(m)
        n += sum(1 for a, b in tb.overlap(tc) if not any(v in allv for v in polys[b]))
    return n


def arms_clear_cloth(c, res, frames, step_deg=1.5, max_deg=15.0):
    """swing both upper arms outward (constant small angle) until the skin no longer meets the shirt"""
    T = res.T
    no_subsurf(c)
    M0 = res.M.copy()
    ang = 0.0
    while ang <= max_deg:
        res.M = M0.copy()
        if ang > 0:
            Pp = P(res)
            for side in ('Left', 'Right'):
                ia = T.map[side + 'Arm']
                outward = Pp[:, ia] - (Pp[:, T.map['Hips']] + Pp[:, T.map['Neck']]) / 2
                outward[:, 2] = 0; outward /= np.linalg.norm(outward, axis=1, keepdims=True) + 1e-9
                ad = Pp[:, T.map[side + 'ForeArm']] - Pp[:, ia]; ad /= np.linalg.norm(ad, axis=1, keepdims=True)
                axis = np.cross(ad, outward); axis /= np.linalg.norm(axis, axis=1, keepdims=True) + 1e-9
                R = np.stack([rot_axis(axis[k], math.radians(ang)) for k in range(len(res.M))])
                res.M = rig.rotate_subtree(T, res.M, ia, R)
        commit(res)
        bad = sum(skin_through_cloth(c, res.frames[0] + i) for i in frames)
        if bad == 0: break
        ang += step_deg
    print('ARMS CLEAR CLOTH deg', ang)


def hide_poke_through(c, frames, max_dist=0.05):
    """skin that pokes out through the clothes on any of `frames` lies under the clothes (the garment surface is
    right there), so it is never meant to be seen: add it to the hidden 'UnderCloth' group (no hole can show)"""
    from mathutils.bvhtree import BVHTree
    body = [m for m in c.meshes if m.name == 'MH_Man']
    cloth = [m for m in c.meshes if 'casualsuit' in m.name]
    if not body or not cloth: return 0
    body = body[0]
    masks = [md for md in body.modifiers if md.type == 'MASK']
    subs = [md for md in body.modifiers if md.type == 'SUBSURF']
    st = [(md, md.show_viewport) for md in masks + subs]
    for md in masks + subs: md.show_viewport = False            # original vertex indices
    for m in cloth:
        for md in m.modifiers:
            if md.type == 'SUBSURF': md.show_viewport = False
    add = set()
    for f in frames:
        bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        e = body.evaluated_get(dg); me = e.to_mesh(); me.transform(e.matrix_world)
        bco = [tuple(v.co) for v in me.vertices]; bpolys = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear()
        tb = BVHTree.FromPolygons(bco, bpolys)
        for m in cloth:
            e = m.evaluated_get(dg); me = e.to_mesh(); me.transform(e.matrix_world)
            tc = BVHTree.FromPolygons([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear()
            for a, b in tb.overlap(tc):
                for vi in bpolys[a]:
                    loc, nrm, idx, dist = tc.find_nearest(Vector(bco[vi]))
                    if loc is not None and dist < max_dist: add.add(vi)
    for md, v in st: md.show_viewport = v
    _sh = lambda S: sum(1 for i in S if any(body.vertex_groups[g.group].name == 'upperarm02.L' and g.weight > 0.5 for g in body.data.vertices[i].groups))
    print('POKEDBG raw', _sh(add))
    # never hide skin near a garment's open edge (collar, sleeve ends): that skin is visible - holes would show
    import bmesh
    from mathutils.kdtree import KDTree
    hem_pts = []
    for m in cloth:
        bmh = bmesh.new(); bmh.from_mesh(m.data)
        hem_pts += [m.matrix_world @ v.co for e in bmh.edges if e.is_boundary for v in e.verts]
        bmh.free()
    kd = KDTree(len(hem_pts))
    for i, p in enumerate(hem_pts): kd.insert(p, i)
    kd.balance()
    mwb = body.matrix_world
    add = set(i for i in add if kd.find(mwb @ body.data.vertices[i].co)[2] > 0.035)
    print('POKEDBG hem', _sh(add))
    import chars as _ch
    gname = {gr.index: gr.name.lower() for gr in body.vertex_groups}
    def _prot(v):
        best = None
        for gg in v.groups:
            n = gname.get(gg.group, '')
            if n.startswith(('joint', 'helper', 'body', 'left', 'right', 'mid', 'delete', 'undercloth', 'hems')): continue
            if best is None or gg.weight > best[1]: best = (n, gg.weight)
        return best is not None and any(k in best[0] for k in ('hand', 'finger', 'thumb', 'index', 'middle', 'ring', 'pinky', 'metacarpal', 'lowerarm', 'head', 'neck', 'jaw', 'eye', 'ear', 'oris', 'levator', 'risorius', 'oculi', 'orbicularis', 'temporalis', 'special'))
    add = set(i for i in add if not _prot(body.data.vertices[i]))
    print('POKEDBG prot', _sh(add))
    # only skin the garment really covers (in the rest pose): bare arms/legs that touch clothes stay visible
    arm_mods = [(o, md, md.show_viewport) for o in [body] + cloth for md in o.modifiers if md.type in ('ARMATURE', 'SUBSURF', 'MASK')]
    for o, md, v in arm_mods: md.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get(); trees = []
    for m in cloth:
        e = m.evaluated_get(dg); me = e.to_mesh(); me.transform(e.matrix_world)
        trees.append(BVHTree.FromPolygons([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons])); e.to_mesh_clear()
    for o, md, v in arm_mods: md.show_viewport = v
    def _covered(i):
        p = mwb @ body.data.vertices[i].co
        return any((t.find_nearest(p)[3] or 1.0) < 0.05 for t in trees)
    add = set(i for i in add if _covered(i))
    print('POKEDBG covered', _sh(add))
    g = body.vertex_groups.get('UnderCloth') or body.vertex_groups.new(name='UnderCloth')
    # grow by one ring so the cut edge also sits under the cloth
    import bmesh
    bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
    grown = set(add)
    for _r in range(2):                                   # two rings: the cut edge sits well under the cloth
        for i in list(grown):
            for ed in bm.verts[i].link_edges: grown.add(ed.other_vert(bm.verts[i]).index)
    grown = set(i for i in grown if i in add or kd.find(mwb @ body.data.vertices[i].co)[2] > 0.025)   # growth never reaches the visible band at a hem
    bm.free()
    g.add(list(grown), 1.0, 'REPLACE')
    print('POKE hidden verts', len(grown))
    return len(grown)
