"""wrongnumber_short - animation helpers on top of mocap (CMU) results: idle loops, phone hold (pose B),
duffel carry by the handles, finger bones for The Fool, look-at, smoothing."""
import bpy, math, sys
import numpy as np
from mathutils import Vector, Matrix
import lib, rig, mocap, fingers
from mocap import target_fk, rot_axis, arm_ik

FPS = 30
HOLD_CURL = {'Index': (18, 22, 12), 'Middle': (20, 22, 12), 'Ring': (22, 24, 14), 'Pinky': (28, 26, 16)}
HANDLE_CURL = {'Index': (70, 80, 40), 'Middle': (72, 80, 40), 'Ring': (75, 80, 40), 'Pinky': (78, 80, 40), 'Thumb': (25, 35, 20)}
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


def apply_at(c, seq, start, at, heading, floor_z=0.0, plant=True):
    lib.place_char(c, at[0], at[1], floor_z)
    return mocap.apply(c.arm, seq, start_frame=start, at=at, heading=heading, floor_z=floor_z, plant_feet=plant)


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


def smooth_all(res, sigma=1.2):
    rig.smooth_M(res, sigma)
    from mocap import smooth
    res.hips = smooth(res.hips, sigma)


# ------------------------------------------------------------------ phone pose B (left hand holds, thumb taps)
def phone_frames(res, dist=0.27, drop=0.12, side_off=0.03):
    """phone centre c[F,3] and rotation R[F,3,3] (cols: x right, y top, z screen) in front of the chest,
    screen facing the eyes"""
    T = res.T; Pp = P(res)
    fwd, left, up = body_axes(res)
    chest = Pp[:, T.map['Spine2'] if T.j('Spine2') is not None else T.map['Spine1']]
    head = Pp[:, T.map['Head']]
    c = chest + fwd * dist - up * drop + left * side_off
    eye = head + up * 0.07 + fwd * 0.09
    s = eye - c; s /= np.linalg.norm(s, axis=1, keepdims=True)
    a = fwd - s * (fwd * s).sum(1, keepdims=True); a /= np.linalg.norm(a, axis=1, keepdims=True)
    x = np.cross(a, s)
    R = np.stack([x, a, s], 2)
    from mocap import smooth
    c = smooth(c, 3.0)
    return c, R


def hold_phone(res, c, R, w, side='Left'):
    """pose B grip: phone lies on the fingers/palm of `side` hand, fingers wrap the far edge, thumb on the near edge"""
    x, a, s = R[:, :, 0], R[:, :, 1], R[:, :, 2]
    sg = 1 if side == 'Left' else -1
    palm = c - s * 0.0045 - x * sg * 0.030 - a * 0.010
    rig.grip(res, side, palm, -s, x * sg, w, thick=-0.012)   # rig.hand_rest's palm normal points out of the BACK of the hand on these rigs
    rig.curl(res, side, HOLD_CURL, w)


def thumb_taps(res, c, R, w_tap, pts, side='Left'):
    """thumb tip to screen points; pts[F,2] screen-local (x,y) m, w_tap[F] 0 = hover 7 mm, 1 = touching"""
    x, a, s = R[:, :, 0], R[:, :, 1], R[:, :, 2]
    tgt = c + x * pts[:, :1] + a * pts[:, 1:2] + s * (0.0045 + 0.0035 + 0.007 * (1 - w_tap[:, None]))
    rig.curl(res, side, {'Thumb': (10, 25, 20)}, np.ones(F(res)))
    # aim the thumb, but never swing it more than ~35 deg (no stretched thumbs)
    T = res.T
    Pp = P(res)
    b = T.j(side + 'HandThumb1'); e = T.j(side + 'HandThumb4') or T.j(side + 'HandThumb3')
    v1 = Pp[:, e] - Pp[:, b]; v2 = tgt - Pp[:, b]
    cosang = (v1 * v2).sum(1) / (np.linalg.norm(v1, axis=1) * np.linalg.norm(v2, axis=1) + 1e-9)
    ang = np.degrees(np.arccos(np.clip(cosang, -1, 1)))
    wlim = np.clip(35.0 / np.maximum(ang, 1e-6), 0, 1)
    rig.aim_finger(res, side, 'Thumb', tgt, wlim)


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
    wrist = sh + left * sg * 0.10 - up * 0.56 + fwd * 0.02 - up * drop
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


import ikfix
ikfix.install()
