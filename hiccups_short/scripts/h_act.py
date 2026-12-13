"""hiccups_short: acting on top of the mocap (h_anim.build): the glass held in Jake's right hand (Child-Of style follow,
fingers auto-curled to touch it), the drinking contact (arm IK correction: the far rim of the glass touches his lips),
faces (CC shape keys + jaw bone), head looks / eyes, and the x-ray parts (throat, swallow, nerve, diaphragm).
Everything here is either a contact correction, a finger pose, a face, a head turn or a prop - no hand-keyed body motion."""
import bpy, bmesh, sys, os, math
import numpy as np
sys.path[:0] = ['/home/user/My-videos/hiccups_short/scripts', '/home/user/My-videos/mocap', '/home/user/My-videos/assets/characters/cc_cast']
import h_anim as A, h_set as S, mocap, load_cc
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
FPS = A.FPS; NF = A.NF


def tw(w, k=0): return A.word(w, k)
def fr(t): return int(round(t * FPS)) + 1
def ss(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def ramp(f, a, b): return ss((f - a) / max(1e-6, b - a))
def pulse(f, a, b, c, d): return ramp(f, a, b) * (1 - ramp(f, c, d))


# ------------------------------------------------------------------ beats (frames)
F_GRAB = fr(tw('grab') + 0.12)            # fingers close on the glass
F_GLASS = fr(tw('glass'))
F_UPSIDE = fr(tw('upside'))
F_DRINK = fr(tw('drink'))
F_FAR = fr(tw('far'))
F_SWALLOW = fr(tw('swallow'))
F_RESET = fr(tw('reset'))
F_NERVE = fr(tw('nerve'))
F_HICCUP = fr(tw('hiccup'))
F_ALLOW = fr(tw('allowing'))
F_DATE2 = fr(tw('date', 1))
IK_IN = (fr(4.05), fr(4.6))               # glass rim reaches the lips while he goes upside down
IK_OUT = (fr(8.5), fr(8.95))             # glass leaves the lips right after the swallow (8.2 s), before he straightens and turns back
X_IN = (fr(7.45), fr(7.85)); X_OUT = (fr(10.7), fr(11.05))     # x-ray cutaway on / off


def bone_w(arm, name):
    return arm.matrix_world @ arm.pose.bones[name].matrix


def palm_frame(arm):
    """palm centre + palm normal (points out of the palm) + along (wrist->fingers), world"""
    pb = arm.pose.bones; W = arm.matrix_world
    h0 = W @ pb['CC_Base_R_Hand'].head
    mid = W @ pb['CC_Base_R_Mid1'].head; idx = W @ pb['CC_Base_R_Index1'].head; pky = W @ pb['CC_Base_R_Pinky1'].head
    thb = W @ pb['CC_Base_R_Thumb1'].head
    along = (mid - h0).normalized(); across = (idx - pky).normalized()
    n = along.cross(across).normalized()
    if n.dot(thb - (h0 + mid) / 2) < 0: n = -n       # the thumb sits on the palm side
    c = h0 + (mid - h0) * 0.62
    return c, n, along


def mouth_local(arm):
    """lip point (front of the closed lips) in the Head bone's frame, from the rest mesh"""
    body = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('CC_Base_Body') and o.find_armature() == arm)
    me = body.data; W = body.matrix_world
    bpy.context.scene.frame_set(1)
    hd = bone_w(arm, 'CC_Base_Head'); uj = arm.matrix_world @ arm.pose.bones['CC_Base_UpperJaw'].head
    P = lambda b: arm.matrix_world @ arm.pose.bones[b].head
    right = (P('CC_Base_R_Eye') - P('CC_Base_L_Eye')).normalized(); up = Vector((0, 0, 1)); fwd = up.cross(right).normalized()
    side = right
    # front-most skin vertex near the upper-jaw height, within 1.2 cm sideways of the middle (evaluated mesh)
    best, bv = -1e9, None
    dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg); me = be.to_mesh()
    for v in me.vertices:
        p = W @ v.co; d = p - uj
        if abs(d.dot(side)) < 0.012 and -0.03 < d.dot(up) < 0.0:
            s = d.dot(fwd)
            if s > best: best, bv = s, p
    be.to_mesh_clear()
    return hd.inverted() @ bv


def glass_rim_far(g, toward):
    """rim point of glass g farthest from the world point `toward` (the drinker's body)"""
    M = g.matrix_world; c = M @ Vector((0, 0, GH)); ax = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
    d = c - toward; d -= ax * d.dot(ax); d.normalize()
    return c + d * 0.0365


# ------------------------------------------------------------------ faces
B = lambda v, *ks: {f'{k}_{s}': v for k in ks for s in 'LR'}
EXPR = {
    'jake': {
        'neutral': {},
        'jolt': {**B(1.0, 'Eye_Wide', 'Brow_Raise'), 'Mouth_Lips_Part': 1.0, 'Mouth_Open': 0.7, 'Nose_Nostrils_Flare': 0.6, 'JAW': 17},
        'embarrassed': {**B(1.0, 'Brow_Raise_Inner', 'Cheek_Raise'), 'Mouth_Smile': 1.0, 'Mouth_Lips_Tight': 0.6, **B(0.35, 'Eye_Squint')},
        'focus': {**B(0.6, 'Brow_Drop'), 'Mouth_Lips_Tight': 0.5},
        'gulp': {**B(1.0, 'Cheek_Blow', 'Brow_Drop'), **B(0.7, 'Eye_Squint'), 'Mouth_Lips_Tight': 0.8},
        'grin': {'Mouth_Smile': 1.0, **B(1.0, 'Cheek_Raise'), **B(0.6, 'Brow_Raise'), 'Mouth_Open': 0.6, 'JAW': 5}},
    'mj': {
        'neutral': {},
        'amused': {'Mouth_Smile': 1.0, **B(1.0, 'Cheek_Raise'), 'Brow_Raise_L': 0.9, 'Brow_Raise_Inner_R': 0.6, 'Mouth_Smile_L': 0.5},
        'surprised': {**B(1.0, 'Eye_Wide', 'Brow_Raise'), 'Mouth_Lips_Part': 1.0, 'JAW': 11},
        'confused': {'Brow_Drop_L': 1.0, 'Brow_Raise_R': 1.0, 'Mouth_Frown_L': 0.8, 'Mouth_L': 0.6, 'Eye_Squint_L': 0.5},
        'laugh': {'Mouth_Smile': 1.0, **B(1.0, 'Cheek_Raise'), **B(0.6, 'Eye_Squint'), 'Mouth_Open': 0.8, 'JAW': 10},
        'curious': {**B(0.8, 'Brow_Raise'), 'Brow_Raise_Inner_L': 0.5, 'Mouth_Smile': 0.35, 'Mouth_Lips_Part': 0.5, 'JAW': 3},
        'impressed': {**B(1.0, 'Brow_Raise'), 'Mouth_Smile': 0.6, 'Mouth_Lips_Part': 0.8, **B(0.5, 'Eye_Wide'), 'JAW': 6}}}
# (time s, expression, weight) keys; between keys the face eases (keys ~0.15-0.3 s apart for a change)
FACE_KEYS = {
    'jake': [(0.0, 'neutral', 1), (A.HIC[0] - 0.02, 'neutral', 1), (A.HIC[0] + 0.07, 'jolt', 1), (A.HIC[0] + 0.32, 'jolt', 1),
             (0.8, 'embarrassed', 1), (A.HIC[1] - 0.03, 'embarrassed', 1),
             (A.HIC[1] + 0.07, 'jolt', 1), (A.HIC[1] + 0.34, 'jolt', 1), (2.1, 'embarrassed', 1), (2.3, 'focus', 1), (4.6, 'focus', 1),
             (5.0, 'gulp', 1), (10.3, 'gulp', 1), (10.7, 'neutral', 1), (11.05, 'grin', 1), (14.5, 'grin', 1)],
    'mj': [(0.0, 'amused', 0.6), (A.HIC[0] + 0.18, 'amused', 0.6), (A.HIC[0] + 0.30, 'surprised', 1), (0.62, 'surprised', 0.8),
           (0.85, 'laugh', 0.8), (1.25, 'laugh', 0.8), (A.HIC[1] + 0.18, 'amused', 0.8), (A.HIC[1] + 0.30, 'surprised', 1),
           (2.0, 'amused', 1), (2.35, 'amused', 1), (2.6, 'curious', 1), (2.95, 'curious', 1), (3.2, 'surprised', 0.8),
           (3.6, 'surprised', 0.8), (3.95, 'confused', 1), (5.2, 'confused', 1), (5.55, 'laugh', 0.9), (7.1, 'laugh', 0.9),
           (7.5, 'curious', 1), (8.1, 'curious', 1), (8.4, 'impressed', 1), (9.4, 'impressed', 1), (9.7, 'curious', 1),
           (10.9, 'curious', 1), (11.3, 'laugh', 1), (14.5, 'laugh', 1)]}


def key_faces(arm, meshes, who):
    names = sorted({k for e in EXPR[who].values() for k in e if k != 'JAW'})
    jb = arm.pose.bones['CC_Base_JawRoot']; jb.rotation_mode = 'QUATERNION'
    q0 = jb.rotation_quaternion.copy()
    act = arm.animation_data.action if arm.animation_data else None
    if act:     # the mocap pass keys the jaw on every frame: drop those, or the face keys only show on their own frames
        for fc in [fc for fc in act.fcurves if fc.data_path.startswith('pose.bones["CC_Base_JawRoot"]')]:
            act.fcurves.remove(fc)
    for t, ex, wgt in FACE_KEYS[who]:
        f = fr(t); vals = {k: 0.0 for k in names}
        e = EXPR[who][ex]
        for k, v in e.items():
            if k != 'JAW': vals[k] = v * wgt
        load_cc.face(meshes, vals, frame=f)
        jb.rotation_quaternion = q0 @ Quaternion((0, 0, 1), math.radians(e.get('JAW', 0) * wgt))
        jb.keyframe_insert('rotation_quaternion', frame=f)
    for o in meshes:
        sk = o.data.shape_keys
        if sk and sk.animation_data and sk.animation_data.action:
            for fc in sk.animation_data.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.easing = 'EASE_IN_OUT'


# ------------------------------------------------------------------ head looks (upright, eyes lead) + eye targets
def head_yaw_to(arm, frames, target_fn, max_yaw=70.0, weight_fn=lambda f: 1.0):
    """per frame: no sideways tilt, face turned (yaw only, clamped) toward target_fn(f); keyed on CC_Base_Head"""
    sc = bpy.context.scene; pb = arm.pose.bones['CC_Base_Head']; W = arm.matrix_world
    prev = None
    for f in frames:
        sc.frame_set(f); W = arm.matrix_world
        P = lambda b: W @ arm.pose.bones[b].head
        hipv = P('CC_Base_L_Thigh') - P('CC_Base_R_Thigh'); hipv.z = 0; hipv.normalize()
        fwd = Matrix.Rotation(math.radians(-90), 3, 'Z') @ hipv      # facing of the hips
        tg = target_fn(f) - P('CC_Base_Head'); tg.z = 0
        yaw = math.degrees(math.atan2(fwd.cross(tg.normalized()).z, fwd.dot(tg.normalized())))
        wt = weight_fn(f); yaw = max(-max_yaw, min(max_yaw, yaw))
        if prev is not None: yaw = prev + max(-4.0, min(4.0, yaw - prev))     # no snaps: max 4 deg/frame
        prev = yaw
        e = (P('CC_Base_L_Eye') - P('CC_Base_R_Eye')).normalized()
        want = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ hipv
        R = Quaternion().slerp(e.rotation_difference(want), wt).to_matrix().to_4x4()
        Mw = W @ pb.matrix; piv = Mw.translation.copy()
        pb.matrix = W.inverted() @ (Matrix.Translation(piv) @ R @ Matrix.Translation(-piv) @ Mw)
        bpy.context.view_layer.update()
        pb.keyframe_insert('rotation_quaternion', frame=f)


def eye_rig(arm):
    tgt = S.link(bpy.data.objects.new('look_' + arm.name, None))
    for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
        pb = arm.pose.bones[e]
        M = (arm.matrix_world @ pb.matrix).to_3x3().normalized()
        hd = bone_w(arm, 'CC_Base_Head').to_3x3() @ Vector((0, 0, 1))
        axes = {'TRACK_X': M.col[0], 'TRACK_Y': M.col[1], 'TRACK_Z': M.col[2], 'TRACK_NEGATIVE_X': -M.col[0], 'TRACK_NEGATIVE_Y': -M.col[1], 'TRACK_NEGATIVE_Z': -M.col[2]}
        k = max(axes, key=lambda k: axes[k].dot(hd))
        if e == 'CC_Base_L_Eye':   # the eyes' rest look direction in head space (for the look-angle clamp)
            arm['eye_fwd'] = tuple(bone_w(arm, 'CC_Base_Head').to_3x3().inverted() @ axes[k].normalized())
        c = pb.constraints.new('DAMPED_TRACK'); c.target = tgt; c.track_axis = k
    return tgt


EYE_MAX = 25.0   # eyes never turn further than this from the head's forward (no rolled-up white eyes)


def aim_eyes(arm, tgt, p):
    hw = bone_w(arm, 'CC_Base_Head'); e = (bone_w(arm, 'CC_Base_L_Eye').translation + bone_w(arm, 'CC_Base_R_Eye').translation) * 0.5
    fwd = (hw.to_3x3() @ Vector(arm['eye_fwd'])).normalized(); d = p - e; L = max(d.length, 0.3); d.normalize()
    ang = fwd.angle(d, 0.0); lim = math.radians(EYE_MAX)
    if ang > lim:
        side = d - fwd * fwd.dot(d)
        if side.length > 1e-6: d = fwd * math.cos(lim) + side.normalized() * math.sin(lim)
        else: d = fwd
    tgt.location = e + d * L


# ------------------------------------------------------------------ the grip (power grip: thumb up, palm on the glass side)
GH = 0.115
GR = 0.0335 + 0.015        # glass radius at mid height + palm half-thickness (palm bone line -> skin)
MAX_DEV = 25.0             # wrist sideways (radial/ulnar) deviation allowed; beyond that the glass tilts instead


def hand_axes(arm):
    pb = arm.pose.bones; W = arm.matrix_world
    wr = W @ pb['CC_Base_R_Hand'].head; mid = W @ pb['CC_Base_R_Mid1'].head
    idx = W @ pb['CC_Base_R_Index1'].head; pky = W @ pb['CC_Base_R_Pinky1'].head
    al = (mid - wr).normalized(); ac = idx - pky; ac = (ac - al * ac.dot(al)).normalized()
    n = ac.cross(al).normalized()          # right hand: palm normal = across x along
    return wr, al, ac, n, (mid - wr).length


def grip_target(arm, f, tilt_to=None, tilt=0.0):
    """target hand axes for frame f (current pose evaluated): across = glass axis (near vertical), along = forearm
    direction made perpendicular to it (wrist deviation <= MAX_DEV, the glass tilts for the rest)"""
    pb = arm.pose.bones; W = arm.matrix_world
    el = W @ pb['CC_Base_R_Forearm'].head; wr = W @ pb['CC_Base_R_Hand'].head
    fd = (wr - el).normalized()
    ax = Vector((0, 0, 1))
    if tilt_to is not None and tilt > 0:
        d = tilt_to - wr; d.z = 0
        if d.length > 1e-4: ax = Matrix.Rotation(math.radians(tilt), 3, Vector((0, 0, 1)).cross(d.normalized()).normalized()) @ ax
    dev = math.degrees(math.asin(max(-1, min(1, fd.dot(ax)))))
    if abs(dev) > MAX_DEV:   # tilt the glass axis toward the forearm so the wrist bends only MAX_DEV
        side = fd.cross(ax).normalized()
        ax = Matrix.Rotation(math.radians(-(abs(dev) - MAX_DEV) * (1 if dev > 0 else -1)), 3, side) @ ax
        ax.normalize()
    al = (fd - ax * fd.dot(ax)).normalized()
    n = ax.cross(al).normalized()
    return al, ax, n


def glass_matrix(wr, al, ac, n, hl, h_off):
    """glass base matrix from the hand axes: axis = across, centre line one radius off the palm"""
    pc = wr + al * hl * 0.55
    base = pc + n * GR - ac * h_off
    Z = ac; X = n; Y = Z.cross(X).normalized()
    return Matrix.Translation(base) @ Matrix((X, Y, Z)).transposed().to_4x4()


class Grip:
    """the glass rests on the table until the fingers close on it at f_grab; from then on it is rigid in the hand's grip
    frame (Child-Of behaviour, computed per frame). Hand orientation = grip orientation, eased in during the reach."""
    def __init__(self, o):
        self.o = o; self.arm = o['jake']; self.g = o['glass']; self.fg = o['grab_frame']
        sc = bpy.context.scene; sc.frame_set(self.fg)
        wr, al, ac, n, hl = hand_axes(self.arm); al2, ac2, n2 = grip_target(self.arm, self.fg)
        pc = wr + al2 * hl * 0.55
        self.h_off = max(0.04, min(0.08, pc.z - o['tz']))     # palm height above the glass base
        self.hl = hl
        self.rest = glass_matrix(wr, al2, ac2, n2, hl, self.h_off)
        self.rest.translation.z = o['tz']
        self.Rkeys = {}

    def weight(self, f):
        return ramp(f, self.fg - 10, self.fg - 1)

    def tilt(self, f):
        # drinking from the far side: the glass tips AWAY from his body so the water runs to the far rim at his lips
        return 34.0 * pulse(f, IK_IN[0], IK_IN[1] + 8, IK_OUT[0] - 6, IK_OUT[1])

    def target_axes(self, f):
        hip = self.arm.matrix_world @ self.arm.pose.bones['CC_Base_Hip'].head
        wr = self.arm.matrix_world @ self.arm.pose.bones['CC_Base_R_Hand'].head
        return grip_target(self.arm, f, tilt_to=wr + (wr - hip), tilt=self.tilt(f))

    def glass_at(self, f):
        """call after frame_set(f) with the final keys"""
        if f < self.fg: return self.rest
        wr, al, ac, n, hl = hand_axes(self.arm)
        M = glass_matrix(wr, al, ac, n, self.hl, self.h_off)
        if f < self.fg + 5:      # the hand closes on the glass at the table, then lifts it (no pop)
            u = ss((f - self.fg + 1) / 6.0); q = self.rest.to_quaternion().slerp(M.to_quaternion(), u)
            M = Matrix.Translation(self.rest.translation.lerp(M.translation, u)) @ q.to_matrix().to_4x4()
        return M

    def predicted_glass(self, f):
        """glass matrix if the hand had its grip orientation (used while solving the IK)"""
        wr, *_ = hand_axes(self.arm); al, ac, n = self.target_axes(f)
        return glass_matrix(wr, al, ac, n, self.hl, self.h_off)

    def key_hand(self, frames):
        """rotate the hand bone (world) from its mocap orientation to the grip orientation (weighted), key every frame"""
        sc = bpy.context.scene; pb = self.arm.pose.bones['CC_Base_R_Hand']; pb.rotation_mode = 'QUATERNION'
        worst = 0.0
        for f in frames:
            sc.frame_set(f); W = self.arm.matrix_world
            w = self.weight(f)
            if w > 0:
                wr, al, ac, n, hl = hand_axes(self.arm); al2, ac2, n2 = self.target_axes(f)
                Rc = Matrix((al, ac, n)).transposed(); Rt = Matrix((al2, ac2, n2)).transposed()
                q = (Rt @ Rc.inverted()).to_quaternion()
                ang = math.degrees(q.angle)
                if ang * w > worst: worst = ang * w; self.worst_f = f
                R = Quaternion().slerp(q, w).to_matrix().to_4x4()
                Mw = W @ pb.matrix; piv = Mw.translation.copy()
                pb.matrix = W.inverted() @ (Matrix.Translation(piv) @ R @ Matrix.Translation(-piv) @ Mw)
                bpy.context.view_layer.update()
            pb.keyframe_insert('rotation_quaternion', frame=f)
        print('HAND grip rotation max', round(worst, 1), 'deg at frame', getattr(self, 'worst_f', None))
        self.key_twist(frames)

    def key_twist(self, frames):
        """share the hand's roll about the forearm axis with the forearm-twist bone (like a real radius/ulna), so the
        sleeve and skin of the forearm turn with the hand instead of wringing at the wrist"""
        sc = bpy.context.scene; arm = self.arm
        tb = arm.pose.bones['CC_Base_R_ForearmTwist01']; tb.rotation_mode = 'QUATERNION'
        worst = 0.0
        for f in frames:
            sc.frame_set(f)
            tb.rotation_quaternion = Quaternion(); bpy.context.view_layer.update()
            Fa = bone_w(arm, 'CC_Base_R_ForearmTwist01').to_3x3().normalized(); Hd = bone_w(arm, 'CC_Base_R_Hand').to_3x3().normalized()
            rel = (Fa.inverted() @ Hd).to_quaternion()          # hand relative to the twist bone
            ax = Vector((0, 1, 0))                                # bone axis
            p = Vector((rel.x, rel.y, rel.z)).dot(ax)
            tw = Quaternion((rel.w, 0, p, 0)).normalized()        # swing-twist: twist part about Y
            ang = 2 * math.atan2(p, rel.w)
            if ang > math.pi: ang -= 2 * math.pi
            if ang < -math.pi: ang += 2 * math.pi
            share = 0.5 * ang
            if abs(math.degrees(ang)) > worst: worst = abs(math.degrees(ang)); wf = f
            tb.rotation_quaternion = Quaternion(ax, share)
            tb.keyframe_insert('rotation_quaternion', frame=f)
        print('FOREARM twist max', round(worst, 1), 'deg at frame', locals().get('wf'), '(half given to the twist bone)')

    def apply(self, f):
        self.g.matrix_world = self.glass_at(f)


def drink_ik(o, gp):
    """contact correction: while he drinks upside down the right hand is moved (arm IK, eased in/out) so the glass's far
    rim touches his lips. The mocap stays underneath; only the wrist target is offset (like mocap.fix_hands)."""
    jake = o['jake']; res = o['jres']; T = res.T; sc = bpy.context.scene
    ml = o['mouth_local']
    locs = {}
    for f in range(1, NF + 1):
        sc.frame_set(f); locs[f] = jake.location.copy()
    for it in range(7):
        F = len(res.M); delta = np.zeros((F, 3))
        # keep the glass off his right thigh while he folds forward (a hand would carry it clear)
        for f in range(gp.fg, IK_OUT[1] + 6):
            sc.frame_set(f)
            G = gp.predicted_glass(f); c = G @ Vector((0, 0, GH * 0.4))
            a = bone_w(jake, 'CC_Base_R_Thigh').translation; b = bone_w(jake, 'CC_Base_R_Calf').translation
            ab = b - a; t = max(0.0, min(1.0, (c - a).dot(ab) / ab.length_squared)); q = a + ab * t
            need = 0.085 + 0.045 - (c - q).length
            if need > 0: delta[f - res.frames[0]] += np.array((c - q).normalized() * need)
        # after the sip the glass comes away from his face as he straightens and turns: never through his head
        for f in range(IK_OUT[0] - 4, min(NF, IK_OUT[1] + 48)):
            sc.frame_set(f)
            G = gp.predicted_glass(f); c = G @ Vector((0, 0, GH * 0.5))
            hb = bone_w(jake, 'CC_Base_Head'); a = hb.translation; b = a + (hb.to_3x3() @ Vector((0, 1, 0))).normalized() * 0.19
            ab = b - a; t = max(0.0, min(1.0, (c - a).dot(ab) / ab.length_squared)); q = a + ab * t
            need = (0.105 + 0.045 + 0.012 - (c - q).length) * (1.0 - pulse(f, IK_IN[0], IK_IN[1], IK_OUT[0], IK_OUT[1]))
            if need > 0: delta[f - res.frames[0]] += np.array((c - q).normalized() * need)
        for f in range(IK_IN[0] - 2, IK_OUT[1] + 3):
            w = pulse(f, IK_IN[0], IK_IN[1], IK_OUT[0], IK_OUT[1])
            if w <= 0: continue
            sc.frame_set(f)
            mouth = bone_w(jake, 'CC_Base_Head') @ ml
            hip = jake.matrix_world @ jake.pose.bones['CC_Base_Hip'].head
            G = gp.predicted_glass(f); c = G @ Vector((0, 0, GH)); ax = G.to_3x3().col[2].normalized()
            d = c - hip; d -= ax * d.dot(ax); d.normalize(); rim = c + d * 0.0365
            delta[f - res.frames[0]] += np.array((mouth - rim) * w)
        if np.abs(delta).max() < 0.004: break
        P = mocap.target_fk(T, res.M, res.hips)
        res.M = mocap.arm_ik(T, res.M, res.hips, 'Right', P[:, T.map['RightHand']] + delta, P)
        res.action = mocap.write_action(T, res.M, res.hips, res.frames[0], 'jake_ik%d' % it)
        for f in range(1, NF + 1):
            jake.location = locs[f]; jake.keyframe_insert('location', frame=f)
        for fc in res.action.fcurves:
            if fc.data_path == 'location':
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        print('IK pass', it, 'max', round(float(np.abs(delta).max()), 3), flush=True)


def finger_chains():
    return {n: [f'CC_Base_R_{n}1', f'CC_Base_R_{n}2'] for n in ('Index', 'Mid', 'Ring', 'Pinky', 'Thumb')}


def auto_grip(arm, glass, frame, only=None):
    """curl each finger joint (0-95 deg, flexion axis found per bone) until its segment touches the glass (<= 2 mm)"""
    sc = bpy.context.scene; sc.frame_set(frame); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    tree = BVHTree.FromObject(glass, dg); Mi = glass.matrix_world.inverted()
    pb = arm.pose.bones; W = arm.matrix_world
    wr, al, ac, n, hl = hand_axes(arm)
    out = {}

    def seg_gap(bn):
        """skin-to-glass gap of a finger segment: the glass is a cone (r 30 -> 37 mm over GH), the finger a capsule
        around its bone line (skin radius ~8.5 mm, thumb 10 mm). negative = through the wall"""
        b = pb[bn]; a = W @ b.head; z = W @ b.tail; best = 1e9
        rs = 0.0105 if 'Thumb' in bn else 0.0095
        for u in (0.0, 0.35, 0.7, 1.0):
            lp = Mi @ a.lerp(z, u)
            if lp.z > GH + rs or lp.z < -rs: continue
            ro = 0.030 + 0.007 * max(0.0, min(1.0, lp.z / GH))
            best = min(best, lp.xy.length - ro - rs)
        return best, best < -0.0005
    for fn, chain in finger_chains().items():
        if only and fn not in only: continue
        want = n if fn != 'Thumb' else (n * 0.75 + al * 0.55 + ac * 0.15).normalized()   # thumb wraps the glass opposite the fingers, pointing up-forward
        for ci, bn in enumerate(chain):
            b = pb[bn]; b.rotation_mode = 'QUATERNION'; base = b.rotation_quaternion.copy()
            tip0 = W @ b.tail; best_ax, best_s = None, -1e9
            for ax in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 0, 1)), Vector((0, 0, -1)), Vector((0, 1, 0)), Vector((0, -1, 0))):
                b.rotation_quaternion = base @ Quaternion(ax, math.radians(25)); bpy.context.view_layer.update()
                s = ((W @ b.tail) - tip0).dot(want)
                if s > best_s: best_s, best_ax = s, ax
            b.rotation_quaternion = base; bpy.context.view_layer.update()
            ang = 0
            # already through the glass before curling (e.g. the thumb base over the rim): open the joint until clear
            for a_ in range(0, -31, -2):
                b.rotation_quaternion = base @ Quaternion(best_ax, math.radians(a_)); bpy.context.view_layer.update()
                if not any(seg_gap(x)[0] < 0.001 for x in chain[ci:]): break
            if a_ < 0:
                base = base @ Quaternion(best_ax, math.radians(a_))
                b.rotation_quaternion = base; bpy.context.view_layer.update()
            for a_ in range(0, (46 if ci == 0 and fn != "Thumb" else 96), 3):   # knuckle ~45 deg max, the rest of the finger wraps (cylinder grasp)
                b.rotation_quaternion = base @ Quaternion(best_ax, math.radians(a_)); bpy.context.view_layer.update()
                gs = [seg_gap(x) for x in chain[ci:]]
                d = min(g_[0] for g_ in gs); inside = any(g_[1] for g_ in gs)
                if inside: break
                ang = a_
                if d <= 0.0015: break
            b.rotation_quaternion = base @ Quaternion(best_ax, math.radians(ang)); bpy.context.view_layer.update()
            out[bn] = (base.copy(), best_ax.copy(), ang)
    return out


def fit_grip(o, gp):
    """the grip, fitted at the grab frame in the hand's own frame (it is rigid after that):
    1. fingers straight, glass axis along the index->pinky line (index on top, pinky at the base)
    2. glass centre line moved toward the palm until the palm skin just touches the glass (no gap, not inside)
    3. thumb (CMC swing + curl) searched so it wraps the near side of the glass, pointing up and around - never down
    4. each finger curled (knuckle, then the rest) until its skin touches the glass
    Reference: cylindrical power grasp (palm + finger pads touch, thumb pad flat on the glass) - written sources, see QA_REPORT"""
    global GR
    jake = o['jake']; sc = bpy.context.scene; pb = jake.pose.bones
    sc.frame_set(gp.fg); gp.key_hand([gp.fg]); sc.frame_set(gp.fg)
    chains = finger_chains()
    for ch in chains.values():
        for bn in ch:
            pb[bn].rotation_mode = 'QUATERNION'; pb[bn].rotation_quaternion = Quaternion()
    bpy.context.view_layer.update()
    wr, al, ac, n, hl = hand_axes(jake)
    body = next(m for m in o['jms'] if m.name.startswith('CC_Base_Body'))
    gi = {g.name: g.index for g in body.vertex_groups}
    ih, it1 = gi['CC_Base_R_Hand'], gi['CC_Base_R_Thumb1']
    dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg); me = be.to_mesh(); Wb = body.matrix_world
    pc = wr + al * hl * 0.55; h_off = gp.h_off
    pts = []
    for v in body.data.vertices:
        w = {g.group: g.weight for g in v.groups}
        if w.get(ih, 0) < 0.5 or w.get(it1, 0) > 0.15: continue
        p = Wb @ me.vertices[v.index].co; r_ = p - pc
        pts.append((r_.dot(al), r_.dot(ac) + h_off, r_.dot(n)))     # along fingers, height above the glass base, toward the glass
    be.to_mesh_clear()
    def ok(d):
        for a, z, m in pts:
            if not (0 <= z <= GH) or m > d: continue
            if math.hypot(a, m - d) < 0.030 + 0.007 * z / GH + 0.0008: return False
        return True
    lo, hi = 0.0, 0.10
    for _ in range(30):
        mid = (lo + hi) / 2
        if ok(mid): hi = mid
        else: lo = mid
    GR = hi; print('GRIP glass axis %.1f mm from the palm bone line (palm skin touching)' % (GR * 1000))
    wr_, al_, ac_, n_, _ = hand_axes(jake)      # the glass exactly where it will sit in the hand (not its eased hand-over pose)
    o["glass"].matrix_world = glass_matrix(wr_, al_, ac_, n_, gp.hl, gp.h_off); bpy.context.view_layer.update()
    G = o['glass'].matrix_world; Gi = G.inverted(); W = jake.matrix_world
    def rad(z): return 0.030 + 0.007 * max(0.0, min(1.0, z / GH))
    def cap_gap(bn, rs):
        a = Gi @ (W @ pb[bn].head); b = Gi @ (W @ pb[bn].tail); best = 1e9
        for u in (0.0, 0.25, 0.5, 0.75, 1.0):
            q = a.lerp(b, u)
            if -rs < q.z < GH + rs: best = min(best, q.xy.length - rad(q.z) - rs)
        return best
    zi = min((Gi @ (W @ pb['CC_Base_R_Index1'].head)).z, GH - 0.032)     # thumb pad well below the rim (never over it)
    def surf(deg, z, rs):
        t = math.radians(deg); r = rad(z) + rs; return Vector((r * math.cos(t), r * math.sin(t), z))
    # 3. thumb: local X = palm normal (palm at -X), fingers run toward -Y; the thumb comes from +Y and wraps toward +X
    t1, t2 = pb['CC_Base_R_Thumb1'], pb['CC_Base_R_Thumb2']
    tip_t, mid_t = surf(35, zi + 0.004, 0.0095), surf(80, zi - 0.004, 0.0105)
    t2ax, bs = None, -1e9; tip0 = W @ t2.tail
    for ax in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 0, 1)), Vector((0, 0, -1))):
        t2.rotation_quaternion = Quaternion(ax, math.radians(25)); bpy.context.view_layer.update()
        s_ = ((W @ t2.tail) - tip0).dot(n)
        if s_ > bs: bs, t2ax = s_, ax
    best = None
    for rx in range(-50, 51, 10):
        for rz in range(-50, 51, 10):
            t1.rotation_quaternion = Quaternion((1, 0, 0), math.radians(rx)) @ Quaternion((0, 0, 1), math.radians(rz))
            for c2 in range(0, 71, 10):
                t2.rotation_quaternion = Quaternion(t2ax, math.radians(c2)); bpy.context.view_layer.update()
                if cap_gap('CC_Base_R_Thumb1', 0.012) < -0.0005 or cap_gap('CC_Base_R_Thumb2', 0.0095) < -0.0005: continue
                tip = Gi @ (W @ t2.tail); md = Gi @ ((W @ t2.head).lerp(W @ t2.tail, 0.5))
                up = ((W @ t2.tail) - (W @ t2.head)).normalized().dot(ac)
                sc_ = (tip - tip_t).length + (md - mid_t).length + (0.05 if up < 0 else 0.0) + (0.2 if tip.z > GH - 0.012 else 0.0)
                if best is None or sc_ < best[0]: best = (sc_, rx, rz, c2)
    print('THUMB search best', best)
    _, rx, rz, c2 = best
    # refine +-5 deg
    for rx_ in (rx - 5, rx, rx + 5):
        for rz_ in (rz - 5, rz, rz + 5):
            for c2_ in range(max(0, c2 - 8), c2 + 9, 2):
                t1.rotation_quaternion = Quaternion((1, 0, 0), math.radians(rx_)) @ Quaternion((0, 0, 1), math.radians(rz_))
                t2.rotation_quaternion = Quaternion(t2ax, math.radians(c2_)); bpy.context.view_layer.update()
                if cap_gap('CC_Base_R_Thumb1', 0.012) < -0.0005 or cap_gap('CC_Base_R_Thumb2', 0.0095) < -0.0005: continue
                tip = Gi @ (W @ t2.tail); md = Gi @ ((W @ t2.head).lerp(W @ t2.tail, 0.5))
                up = ((W @ t2.tail) - (W @ t2.head)).normalized().dot(ac)
                sc_ = (tip - tip_t).length + (md - mid_t).length + (0.05 if up < 0 else 0.0) + (0.2 if tip.z > GH - 0.012 else 0.0)
                if sc_ < best[0]: best = (sc_, rx_, rz_, c2_)
    _, rx, rz, c2 = best
    q1 = Quaternion((1, 0, 0), math.radians(rx)) @ Quaternion((0, 0, 1), math.radians(rz))
    t1.rotation_quaternion = q1; t2.rotation_quaternion = Quaternion(t2ax, math.radians(c2)); bpy.context.view_layer.update()
    print('THUMB rx %d rz %d curl %d  score %.3f  gaps %.1f / %.1f mm' % (rx, rz, c2, best[0], cap_gap('CC_Base_R_Thumb1', 0.012) * 1000, cap_gap('CC_Base_R_Thumb2', 0.0095) * 1000))
    grip = {'CC_Base_R_Thumb1': (Quaternion(), Vector((1, 0, 0)), 0.0, q1), 'CC_Base_R_Thumb2': (Quaternion(), t2ax, float(c2), None)}
    # 4. fingers: curl to contact
    fg_ = auto_grip(jake, o['glass'], gp.fg, only=('Index', 'Mid', 'Ring', 'Pinky'))
    for bn, (base, ax, ang) in fg_.items(): grip[bn] = (base, ax, ang, None)
    # ring / pinky sit lower where the glass is narrower: if the curled finger still floats, close the knuckle further
    for fn in ('Index', 'Mid', 'Ring', 'Pinky'):
        b1, b2 = f'CC_Base_R_{fn}1', f'CC_Base_R_{fn}2'
        base, ax, ang, _ = grip[b1]
        gap = lambda: min(cap_gap(b1, 0.0095), cap_gap(b2, 0.0095))
        while gap() > 0.0015 and ang < 85:
            ang += 3; pb[b1].rotation_quaternion = base @ Quaternion(ax, math.radians(ang)); bpy.context.view_layer.update()
            if gap() < -0.0005:
                ang -= 3; pb[b1].rotation_quaternion = base @ Quaternion(ax, math.radians(ang)); bpy.context.view_layer.update(); break
        grip[b1] = (base, ax, ang, None)
    # 5. exact check on the skinned mesh (the capsule model misses the curled fingertip past the bone tail):
    #    open the finger's outer joint (then its knuckle) until no skin vertex is inside the glass wall
    body = next(m for m in o['jms'] if m.name.startswith('CC_Base_Body'))
    gnames = {g.index: g.name for g in body.vertex_groups}
    own = {}
    for v in body.data.vertices:
        if v.groups:
            gm = gnames.get(max(v.groups, key=lambda x: x.weight).group, '')
            if gm.startswith('CC_Base_R_') and gm[10:].rstrip('12') in ('Index', 'Mid', 'Ring', 'Pinky', 'Thumb'):
                own.setdefault(gm[10:].rstrip('12'), []).append(v.index)
    def skin_pen(fn):
        dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg); me = be.to_mesh()
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); be.to_mesh_clear()
        co = co.reshape(-1, 3)[own[fn]]
        Mi = np.array(o['glass'].matrix_world.inverted() @ body.matrix_world)
        lp = co @ Mi[:3, :3].T + Mi[:3, 3]
        m = (lp[:, 2] > 0.0) & (lp[:, 2] < GH)
        if not m.any(): return 0.0
        r = np.hypot(lp[m, 0], lp[m, 1]) - (0.030 + 0.007 * np.clip(lp[m, 2] / GH, 0, 1))
        return float(max(0.0, -r.min()))
    # the thumb ball: swing the thumb's base joint (small steps, the way that clears the glass fastest) before opening its tip
    q1 = grip['CC_Base_R_Thumb1'][3]; tsteps = 0
    while skin_pen('Thumb') > 0.0006 and tsteps < 25:
        tsteps += 1; cur = skin_pen('Thumb'); best = None
        for ax in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 0, 1)), Vector((0, 0, -1)), Vector((0, 1, 0)), Vector((0, -1, 0))):
            pb['CC_Base_R_Thumb1'].rotation_quaternion = q1 @ Quaternion(ax, math.radians(3)); bpy.context.view_layer.update()
            pv = skin_pen('Thumb')
            if best is None or pv < best[0]: best = (pv, ax)
        if best[0] >= cur - 1e-5:
            pb['CC_Base_R_Thumb1'].rotation_quaternion = q1; bpy.context.view_layer.update(); break
        q1 = q1 @ Quaternion(best[1], math.radians(3)); pb['CC_Base_R_Thumb1'].rotation_quaternion = q1; bpy.context.view_layer.update()
    grip['CC_Base_R_Thumb1'] = grip['CC_Base_R_Thumb1'][:3] + (q1,)
    print('SKINFIT thumb base swung %d steps, thumb skin in glass %.1f mm' % (tsteps, skin_pen('Thumb') * 1000), flush=True)
    for fn in ('Index', 'Mid', 'Ring', 'Pinky', 'Thumb'):
        b1, b2 = f'CC_Base_R_{fn}1', f'CC_Base_R_{fn}2'
        n = 0
        while skin_pen(fn) > 0.0006 and n < 60:
            n += 1
            base, ax, ang, qf = grip[b2]
            if ang > 1:
                ang -= 2; grip[b2] = (base, ax, ang, qf); pb[b2].rotation_quaternion = base @ Quaternion(ax, math.radians(ang))
            elif fn != 'Thumb':
                base, ax, ang, qf = grip[b1]; ang -= 2; grip[b1] = (base, ax, ang, qf)
                pb[b1].rotation_quaternion = base @ Quaternion(ax, math.radians(ang))
            else:
                break
            bpy.context.view_layer.update()
        print('SKINFIT', fn, 'opened %d steps, skin in glass %.1f mm' % (n, skin_pen(fn) * 1000), flush=True)
    for fn in ('Index', 'Mid', 'Ring', 'Pinky'):
        print('FINGER', fn, 'knuckle %d deg, rest %d deg' % (grip[f'CC_Base_R_{fn}1'][2], grip[f'CC_Base_R_{fn}2'][2]),
              'gap %.1f mm' % (min(cap_gap(f'CC_Base_R_{fn}{k}', 0.0095) for k in (1, 2)) * 1000))
    return grip


def key_grip(arm, grip, f_close):
    """every frame (overrides any finger keys): relaxed curl (35%) before the reach, closing over 6 frames, held"""
    pb = arm.pose.bones
    for f in range(1, NF + 1):
        k = 0.35 + 0.65 * ramp(f, f_close - 6, f_close)
        for bn, (base, ax, ang, qfix) in grip.items():
            b = pb[bn]; b.rotation_mode = 'QUATERNION'
            q = base @ Quaternion(ax, math.radians(ang * k)) if qfix is None else Quaternion().slerp(qfix, k)
            b.rotation_quaternion = q; b.keyframe_insert('rotation_quaternion', frame=f)


# ------------------------------------------------------------------ water: level surface, volume drops as he drinks
class Water:
    """the water inside the glass, rebuilt every frame: the glass's inner frustum cut by a HORIZONTAL plane (world)
    at the height that holds the current volume, and by the rim plane (what reaches the rim runs into his mouth)"""
    def __init__(self, g):
        self.g = g
        old = [c for c in g.children if c.name.startswith(g.name + '_water')]
        mat = old[0].data.materials[0] if old else None
        for c in old: bpy.data.objects.remove(c)
        self.o = S.link(bpy.data.objects.new('water_dyn', bpy.data.meshes.new('water_dyn')))
        if mat: self.o.data.materials.append(mat)
        Hh, R1, R0, w, base = 0.115, 0.037, 0.030, 0.0025, 0.009
        self.base, self.top = base + 0.0002, Hh - 0.0006
        self.rz = lambda z: (R0 - w) + (R1 - R0) * z / Hh - 0.0003
        self.V0 = self._vol(Matrix.Identity(4), base + (Hh - base) * 0.72)
        print('WATER V0 %.1f ml' % (self.V0 * 1e6))

    def _frustum(self, M):
        bm = bmesh.new(); n = 40
        rings = []
        for z in (self.base, self.top):
            r = self.rz(z); rings.append([bm.verts.new(M @ Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z))) for i in range(n)])
        for i in range(n):
            bm.faces.new((rings[0][i], rings[0][(i + 1) % n], rings[1][(i + 1) % n], rings[1][i]))
        bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return bm

    def _cut(self, M, h):
        bm = self._frustum(M)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, h), plane_no=(0, 0, 1), clear_outer=True)
        edges = [e for e in bm.edges if e.is_boundary]
        if edges: bmesh.ops.holes_fill(bm, edges=edges)
        return bm

    def _vol(self, M, h):
        bm = self._cut(M, h); v = abs(bm.calc_volume()); bm.free(); return v

    def update(self, frac):
        """frac = remaining volume / full (0.72 fill)"""
        M = self.g.matrix_world.copy(); V = self.V0 * frac
        zs = [(M @ Vector((self.rz(z) * math.cos(a), self.rz(z) * math.sin(a), z))).z for z in (self.base, self.top) for a in (0, 1.57, 3.14, 4.71)]
        lo, hi = min(zs), max(zs)
        for _ in range(22):
            mid = (lo + hi) / 2
            if self._vol(M, mid) < V: lo = mid
            else: hi = mid
        bm = self._cut(M, (lo + hi) / 2)
        for fc in bm.faces: fc.smooth = False
        bm.to_mesh(self.o.data); bm.free()


def water_left(f):
    """72% full until he starts drinking; then sip by sip (the sip sounds in make_audio.py) and the big swallow"""
    t = (f - 1) / FPS; d = tw('drink')
    steps = [d + 0.05 + 0.75 * k for k in range(3)] + [tw('swallow') - 0.15]
    return 1.0 - sum(0.13 * ss((t - a) / 0.4) for a in steps)


# ------------------------------------------------------------------ x-ray anatomy (built props; anchored to bones)
def _emit(name, rgb, strength, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*rgb, 1); em.inputs['Strength'].default_value = strength
    if alpha < 1:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    else:
        nt.links.new(em.outputs[0], out.inputs[0])
    return m


class XRay:
    """throat (pink tube), the swallowed water (blue gulp moving through it), the nerve (yellow line neck->diaphragm with a
    bright pulse) and the diaphragm (red dome). Control points are fixed in bone frames, rebuilt per frame."""
    def __init__(self, arm):
        bpy.context.scene.frame_set(1)
        self.arm = arm; self.objs = []
        H = lambda b: bone_w(arm, b)
        hd, nk, s2, s1 = H('CC_Base_Head'), H('CC_Base_NeckTwist01'), H('CC_Base_Spine02'), H('CC_Base_Spine01')
        ml = mouth_local(arm)
        mouth = hd @ ml
        # body axes at rest (character faces -Y at rest after load? use the hips)
        P = lambda b: arm.matrix_world @ arm.pose.bones[b].head
        right = (P('CC_Base_R_Thigh') - P('CC_Base_L_Thigh')).normalized(); up = Vector((0, 0, 1)); fwd = up.cross(right).normalized()
        nkp = P('CC_Base_NeckTwist01'); s2p = P('CC_Base_Spine02'); s1p = P('CC_Base_Spine01'); hp = P('CC_Base_Head')
        throat_pts = [(hd, mouth - fwd * 0.035), (hd, hp + fwd * 0.03 - up * 0.02), (nk, nkp + fwd * 0.035 + up * 0.05),
                      (nk, nkp + fwd * 0.03 - up * 0.02), (s2, s2p + fwd * 0.03 + up * 0.10), (s2, s2p + fwd * 0.03 - up * 0.04),
                      (s1, s1p + fwd * 0.06 - right * 0.03 + up * 0.05)]
        side = -right    # his left side
        nerve_pts = [(nk, nkp + side * 0.035 + fwd * 0.02 + up * 0.04), (nk, nkp + side * 0.045 + fwd * 0.03 - up * 0.04),
                     (s2, s2p + side * 0.07 + fwd * 0.07 + up * 0.10), (s2, s2p + side * 0.08 + fwd * 0.08 - up * 0.04),
                     (s1, s1p + side * 0.08 + fwd * 0.07 + up * 0.09)]
        self.throat = [(b, b.inverted() @ p) for b, p in throat_pts]
        self.bones_t = ['CC_Base_Head', 'CC_Base_Head', 'CC_Base_NeckTwist01', 'CC_Base_NeckTwist01', 'CC_Base_Spine02', 'CC_Base_Spine02', 'CC_Base_Spine01']
        self.throat = [(bn, H(bn).inverted() @ p) for bn, (b, p) in zip(self.bones_t, throat_pts)]
        bones_n = ['CC_Base_NeckTwist01', 'CC_Base_NeckTwist01', 'CC_Base_Spine02', 'CC_Base_Spine02', 'CC_Base_Spine01']
        self.nerve = [(bn, H(bn).inverted() @ p) for bn, (b, p) in zip(bones_n, nerve_pts)]
        self.tube = self._curve('xr_throat', len(self.throat), 0.017, _emit('xr_throat', (1.0, 0.35, 0.42), 3.2, 0.9))
        self.nline = self._curve('xr_nerve', len(self.nerve), 0.0075, _emit('xr_nerve', (1.0, 0.85, 0.2), 9.0))
        # diaphragm dome under the lungs, in Spine01's frame
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=14, radius=1.0)
        for v in bm.verts:
            if v.co.z < 0: v.co.z *= 0.05
        bmesh.ops.scale(bm, vec=(0.13, 0.085, 0.06), verts=bm.verts)
        me = bpy.data.meshes.new('xr_diaphragm'); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        self.dia = S.link(bpy.data.objects.new('xr_diaphragm', me)); me.materials.append(_emit('xr_dia', (0.95, 0.18, 0.2), 2.8, 0.9))
        c = s1p + fwd * 0.04 + up * 0.07
        M0 = Matrix.Translation(c) @ Matrix((right, fwd, up)).transposed().to_4x4()
        self.dia_local = H('CC_Base_Spine01').inverted() @ M0
        self.gulp = S.link(bpy.data.objects.new('xr_gulp', self._sphere(0.026)))
        self.gulp.data.materials.append(_emit('xr_gulp', (0.45, 0.8, 1.0), 5.0))
        self.spark = S.link(bpy.data.objects.new('xr_spark', self._sphere(0.02)))
        self.spark.data.materials.append(_emit('xr_spark', (1.0, 0.97, 0.8), 25.0))
        self.objs = [self.tube, self.nline, self.dia, self.gulp, self.spark]
        for ob in self.objs: ob.visible_shadow = False

    def _sphere(self, r):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=r)
        me = bpy.data.meshes.new('sph'); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        return me

    def _curve(self, name, n, r, mat):
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4
        sp = cu.splines.new('BEZIER'); sp.bezier_points.add(n - 1)
        for p in sp.bezier_points: p.handle_left_type = p.handle_right_type = 'AUTO'
        ob = S.link(bpy.data.objects.new(name, cu)); cu.materials.append(mat); return ob

    def pts(self, lst):
        return [bone_w(self.arm, bn) @ p for bn, p in lst]

    def along(self, pts, u):
        L = [0.0]
        for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
        s = u * L[-1]
        for i in range(len(pts) - 1):
            if s <= L[i + 1]: return pts[i].lerp(pts[i + 1], (s - L[i]) / max(1e-6, L[i + 1] - L[i]))
        return pts[-1]

    def update(self, f):
        vis = pulse(f, X_IN[0], X_IN[1], X_OUT[0], X_OUT[1])
        for ob in self.objs: ob.hide_render = vis < 0.6      # organs only while the body is clearly see-through (no pink patch on the shirt)
        for ob in self.hair: ob.hide_render = vis > 0.5      # his hair would read as a dark blob inside the ghost
        if vis < 0.6: return vis
        for ob, lst in ((self.tube, self.throat), (self.nline, self.nerve)):
            for bp, p in zip(ob.data.splines[0].bezier_points, self.pts(lst)): bp.co = p
        # tubes grow in with the fade
        for ob in (self.tube, self.nline): ob.data.bevel_factor_end = max(0.0, min(1.0, (vis - 0.6) / 0.4))
        k_ = max(0.05, min(1.0, (vis - 0.6) / 0.4))
        self.dia.matrix_world = bone_w(self.arm, 'CC_Base_Spine01') @ self.dia_local @ Matrix.Diagonal((k_, k_, k_, 1.0))
        # diaphragm: a small spasm on "making you hiccup" before the reset? no - calm after reset; a twitch at the nerve word
        tw_ = pulse(f, F_NERVE, F_NERVE + 2, F_NERVE + 3, F_NERVE + 6) * 0.0
        # swallow: the gulp travels from the mouth down the throat (= up, he's upside down) on "swallow"
        a, b = F_SWALLOW - 2, F_SWALLOW + 20
        self.gulp.hide_render = not (a <= f <= b + 2)
        self.gulp.location = self.along(self.pts(self.throat), ss((f - a) / (b - a)))
        # nerve pulse: neck -> diaphragm on "reset the nerve"
        a2, b2 = F_RESET - 1, F_NERVE + 6
        self.spark.hide_render = not (a2 <= f <= b2)
        self.spark.location = self.along(self.pts(self.nerve), ss((f - a2) / (b2 - a2)))
        return vis


def xray_materials(meshes, key):
    """the x-ray look: during the cutaway Jake's skin and clothes turn into a see-through glass body with soft cool edges
    (Mix(original, ghost) by scene['xray']); hair, eyes, teeth, tongue and shoes simply fade out"""
    sc = bpy.context.scene; sc['xray'] = 0.0
    done = set()
    for o in meshes:
        for m in o.data.materials:
            if not m or m.name in done or not m.use_nodes: continue
            done.add(m.name); nt = m.node_tree
            out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
            if not out or not out.inputs['Surface'].links: continue
            src = out.inputs['Surface'].links[0].from_socket
            tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
            # only his skin becomes the ghost; clothes, hair, eyes, teeth, shoes, nails fade out (one clean layer)
            fade_only = not m.name.startswith('Std_Skin')
            if fade_only:
                ghost = tr.outputs[0]
            else:
                em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.45, 0.72, 1.0, 1); em.inputs['Strength'].default_value = 1.8
                lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
                g2 = nt.nodes.new('ShaderNodeMixShader')
                pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.8
                nt.links.new(lw.outputs['Facing'], pw.inputs[0])
                nt.links.new(pw.outputs[0], g2.inputs[0]); nt.links.new(tr.outputs[0], g2.inputs[1]); nt.links.new(em.outputs[0], g2.inputs[2])
                ghost = g2.outputs[0]
            val = nt.nodes.new('ShaderNodeValue'); val.name = 'XRAY'
            d = val.outputs[0].driver_add('default_value'); d.driver.type = 'AVERAGE'
            v = d.driver.variables.new(); v.type = 'SINGLE_PROP'; v.targets[0].id_type = 'SCENE'; v.targets[0].id = sc; v.targets[0].data_path = '["xray"]'
            nt.links.new(val.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[1]); nt.links.new(ghost, mx.inputs[2])
            nt.links.new(mx.outputs[0], out.inputs['Surface'])


def hide_covered_skin(arm, meshes):
    """skin that is fully under the shirt / trousers can poke through the cloth when he bends (cloth and skin are
    skinned separately). Those faces get a copy of the skin material that is invisible - except in the x-ray, where
    the whole body becomes the ghost. Covered = a ray from the skin along its normal hits cloth within 4 cm (rest pose)."""
    from mathutils.bvhtree import BVHTree
    bpy.context.scene['xray'] = 0.0
    body = next(m for m in meshes if m.name.startswith('CC_Base_Body'))
    cloth = [m for m in meshes if any(k in m.name for k in ('Shirt', 'Pants'))]
    arm.data.pose_position = 'REST'; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    trees = []
    for c in cloth:
        ce = c.evaluated_get(dg); me = ce.to_mesh()
        trees.append(BVHTree.FromPolygons([c.matrix_world @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons]))
        ce.to_mesh_clear()
    be = body.evaluated_get(dg); bm = be.to_mesh(); W = body.matrix_world; N = W.to_3x3().inverted().transposed()
    cov = []
    for v in bm.vertices:
        p = W @ v.co; n = (N @ v.normal).normalized(); hit = False
        for t in trees:
            r = t.ray_cast(p + n * 0.0005, n, 0.04)
            if r[0] is not None: hit = True; break
        cov.append(hit)
    be.to_mesh_clear(); arm.data.pose_position = 'POSE'; bpy.context.view_layer.update()
    src = body.data.materials['Std_Skin_Body']; m2 = src.copy(); m2.name = 'Std_Skin_Covered'; nt = m2.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    srcs = out.inputs['Surface'].links[0].from_socket
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); val = nt.nodes.new('ShaderNodeValue')
    d = val.outputs[0].driver_add('default_value'); d.driver.type = 'AVERAGE'
    v_ = d.driver.variables.new(); v_.type = 'SINGLE_PROP'; v_.targets[0].id_type = 'SCENE'; v_.targets[0].id = bpy.context.scene; v_.targets[0].data_path = '["xray"]'
    nt.links.new(val.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(srcs, mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    body.data.materials.append(m2); idx = len(body.data.materials) - 1
    skin_idx = {i for i, m in enumerate(body.data.materials) if m and m.name in ('Std_Skin_Body', 'Std_Skin_Arm', 'Std_Skin_Leg')}
    k = 0
    for p in body.data.polygons:
        if p.material_index in skin_idx and all(cov[i] for i in p.vertices): p.material_index = idx; k += 1
    print('COVERED skin faces hidden:', k)


def smooth_hair(meshes):
    for m in meshes:
        if 'Hair' in m.name:
            for p in m.data.polygons: p.use_smooth = True
            sub = m.modifiers.new('hair_smooth', 'SUBSURF'); sub.levels = 0; sub.render_levels = 1


# ------------------------------------------------------------------ everything
def smooth_action(arm, ranges, sigma=1.5):
    """remove frame-to-frame shake left by clip blends / IK passes: Gaussian over every keyed channel of the rig
    (bone rotations + object location) inside the given frame ranges, faded in/out at the range ends"""
    import numpy as np
    acts = [arm.animation_data.action]
    r = int(3 * sigma); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    n = 0
    for act in acts:
        for fc in act.fcurves:
            kp = fc.keyframe_points
            if len(kp) < 2 * r + 2: continue
            xs = np.array([p.co[0] for p in kp]); ys = np.array([p.co[1] for p in kp])
            pad = np.pad(ys, r, mode='edge'); sm = np.convolve(pad, k, mode='valid')
            for a, b in ranges:
                w = np.clip(np.minimum(xs - a, b - xs) / 4.0, 0, 1)
                ys = ys * (1 - w) + sm * w
            for p, y in zip(kp, ys): p.co[1] = y; p.handle_left[1] = y; p.handle_right[1] = y
            fc.update(); n += 1
    print('SMOOTH', arm.name, n, 'channels', ranges)


def despike(arm, a, b, bones, win=5):
    """remove 1-2 frame pops (an IK elbow flip) inside [a, b]: per-channel running median, then the usual Gaussian"""
    act = arm.animation_data.action; h = win // 2; n = 0
    for fc in act.fcurves:
        if not any(f'"{bn}"' in fc.data_path for bn in bones): continue
        kp = {int(round(p.co[0])): p for p in fc.keyframe_points}
        vals = {f: kp[f].co[1] for f in kp}
        for f in range(a, b + 1):
            if f not in kp: continue
            win_ = [vals[g] for g in range(f - h, f + h + 1) if g in vals]
            m = sorted(win_)[len(win_) // 2]; kp[f].co[1] = m; kp[f].handle_left[1] = kp[f].handle_right[1] = m
        fc.update(); n += 1
    print('DESPIKE', arm.name, n, 'channels', a, b)


def palm_clearance(o, gp, gap_mode=False, keep_pose=False):
    """how far (m) the palm/finger-base skin reaches inside the glass wall at the grab (rigid hand frame), 0 if clear"""
    jake = o['jake']; body = next(m for m in o['jms'] if m.name.startswith('CC_Base_Body'))
    sc = bpy.context.scene
    if not keep_pose: sc.frame_set(gp.fg)
    bpy.context.view_layer.update()
    wr, al, ac, n, hl = hand_axes(jake); G = glass_matrix(wr, al, ac, n, gp.hl, gp.h_off); Mi = G.inverted()
    dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg); me = be.to_mesh()
    names = {i: g.name for i, g in enumerate(body.vertex_groups)}
    worst = -1.0
    for v in me.vertices:
        ov = body.data.vertices[v.index]
        if not ov.groups: continue
        gm = max(ov.groups, key=lambda x: x.weight)
        if names.get(gm.group) not in ('CC_Base_R_Hand', 'CC_Base_R_Thumb1'): continue   # palm + thumb ball; fingers curl onto it later
        lp = Mi @ (body.matrix_world @ v.co)
        if not (0.0 < lp.z < GH): continue
        rw = 0.030 + 0.007 * lp.z / GH + 0.0015
        worst = max(worst, rw - lp.xy.length)
    be.to_mesh_clear()
    return (-worst - 0.0015) if gap_mode else max(0.0, worst)      # gap mode: skin-to-outer-wall gap of the closest point


def setup():
    o = A.build()
    sc = bpy.context.scene; jake, mj = o['jake'], o['mj']
    o['mouth_local'] = mouth_local(jake)
    gp = Grip(o)
    o['gp'] = gp
    grip = fit_grip(o, gp)                     # palm on the glass, thumb wrapped, fingers curled (hand frame, rigid)
    drink_ik(o, gp)
    smooth_action(jake, [(1, 52), (55, 105), (222, 268), (320, 348)])
    smooth_action(jake, [(54, 130), (222, 276), (292, 348)], sigma=2.5)        # standing up / straightening: no residual wobble
    despike(jake, IK_IN[0] - 6, IK_OUT[1] + 6, ['CC_Base_R_Clavicle', 'CC_Base_R_Upperarm', 'CC_Base_R_Forearm', 'CC_Base_R_Hand'])
    smooth_action(jake, [(IK_IN[0] - 6, IK_OUT[1] + 6)], sigma=1.5)
    smooth_action(mj, [(1, NF)], sigma=2.2)                                    # her laugh / startle: lively but no shake
    A.lift_arms_off_table(jake, o['jms'], 1, gp.fg, clear=0.009, passes=4)
    smooth_action(jake, [(44, 82), (196, 236)], sigma=2.5)                       # reach/lift and glass-off-the-lips: no hand jerk
    gp.key_hand(range(1, NF + 1))
    sc.frame_set(gp.fg); wr_, al_, ac_, n_, _ = hand_axes(jake)
    Gf = glass_matrix(wr_, al_, ac_, n_, gp.hl, gp.h_off); dz = Gf.translation.z - o['tz']      # exactly the in-hand pose
    Gf.translation.z = o['tz']; gp.rest = Gf     # on the table, exactly where the hand closes on it
    print('GLASS rest: in-hand base was %.1f mm above the table at the grab' % (dz * 1000))
    key_grip(jake, grip, gp.fg); o['grip'] = grip
    key_faces(jake, o['jms'], 'jake'); key_faces(mj, o['mms'], 'mj')
    J, M = {}, {}
    for f in range(1, NF + 1):
        sc.frame_set(f); J[f] = bone_w(jake, 'CC_Base_Head').translation.copy(); M[f] = bone_w(mj, 'CC_Base_Head').translation.copy()
    head_yaw_to(mj, range(1, NF + 1), lambda f: J[f], max_yaw=65)
    wj = lambda f: 1.0 - pulse(f, fr(2.9), fr(3.3), fr(10.6), fr(11.3))
    head_yaw_to(jake, range(1, NF + 1), lambda f: M[f], max_yaw=70, weight_fn=wj)
    o['look_j'] = eye_rig(jake); o['look_m'] = eye_rig(mj); o['J'] = J; o['M'] = M
    hide_covered_skin(jake, o['jms']); smooth_hair(o['mms'])
    o['water'] = Water(o['glass'])
    xray_materials(o['jms'], 'xray'); o['xr'] = XRay(jake); o['xr'].hair = [m for m in o['jms'] if 'Hair' in m.name]
    return o


def eyes_update(o, f):
    J, M = o['J'], o['M']; gl = o['glass'].matrix_world.translation
    # Jake looks at MJ, at the glass from the reach to the drink, then at MJ again; MJ at Jake's face (or the glass)
    bpy.context.view_layer.update()
    aim_eyes(o['jake'], o['look_j'], gl if fr(2.2) <= f < fr(10.6) else M[f])
    aim_eyes(o['mj'], o['look_m'], J[f])


def per_frame(o, f):
    sc = bpy.context.scene; sc.frame_set(f)
    o['gp'].apply(f)
    bpy.context.view_layer.update(); o['water'].update(water_left(f))
    eyes_update(o, f)
    sc['xray'] = pulse(f, X_IN[0], X_IN[1], X_OUT[0], X_OUT[1])
    o['xr'].update(f)
    bpy.context.view_layer.update()
