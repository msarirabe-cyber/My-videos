"""rare_eyes_short - who stands where and what they do. Times are VOICE time (re_words.json).
Six people stand in a line across the front of the town square, about 2.8 m apart, all facing south (-Y, the low sun
behind the camera); the crowd fills the square behind them. Each line of the voice is a NEW person (Solo: "each one
anew"), left to right:
  AMB  Jake, amber eyes                       "amber eyes, one in twenty"
  GRY  the grey-eyed woman (daisy bob)        "grey eyes, one in thirty"
  HET  the teen boy, one blue + one brown eye "two different colored eyes, one in two hundred"
  SIX  blonde Jake, waves his six-fingered right hand   "born with six fingers, one in a thousand"
  SUB  the young man with his phone: taps Subscribe on Solo's channel page   "subscribed ... one in four million"
  REA  the blonde woman: lifts her left arm up and over and reaches back for her left shoulder (CMU 114_10 stretch)
                                                         "touch your left shoulder with your left palm ... extremely rare" """
import bpy, os, sys, os, math, json
from mathutils import Vector, Matrix
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'rare_eyes_short/scripts', REPO + 'hazel_eyes_short/scripts', REPO + 'six_million_short/scripts',
                REPO + 'blue_eyes_short/scripts', REPO + 'one_in_a_million_short/scripts', REPO + 'mocap',
                REPO + 'assets/characters/cc_cast']
import om_common as C, mocap, mixseq
import be_scene as BS                     # helpers only (idle pieces, knees, faces, level head, phone thumb)

FPS = 24
WORDS = json.load(open(REPO + 'rare_eyes_short/re_words.json'))


def word(w, n=1):
    k = 0
    for a, b, x in WORDS:
        if x.strip('.,!?').lower() == w:
            k += 1
            if k == n: return a, b
    raise KeyError((w, n))


AN = dict(amber=word('amber'), eyes1=word('eyes', 1), one1=word('one', 1), twenty=word('twenty'),
          if2=word('if', 2), grey=word('grey'), eyes2=word('eyes', 2), one2=word('one', 2), thirty=word('thirty'),
          if3=word('if', 3), two=word('two', 1), different=word('different'), colored=word('colored'), eyes3=word('eyes', 3),
          one3=word('one', 3), hundred=word('hundred'),
          if4=word('if', 4), born=word('born'), six=word('six'), fingers=word('fingers'), one4=word('one', 4),
          thousand=word('thousand'),
          if5=word('if', 5), subscribed=word('subscribed'), channel=word('channel'), one5=word('one', 5), four=word('four'),
          million=word('million'),
          and_=word('and'), touch=word('touch'), left=word('left', 1), shoulder=word('shoulder'), left2=word('left', 2),
          palm=word('palm'), you_are=word('you', 6), extremely=word('extremely'), rare=word('rare'))
VOICE_END = WORDS[-1][1]
END = VOICE_END + 1.6
LAST = int(round(END * FPS)) + 1


def T(t): return int(round(t * FPS)) + 1


def F_(f): return (f - 1) / FPS


Y0 = -6.0
AMB, GRY, HET, SIX, SUB, REA = (-7.0, Y0), (-4.2, Y0 + 0.5), (-1.4, Y0), (1.4, Y0 + 0.5), (4.2, Y0), (7.0, Y0 + 0.5)
SPOTS = dict(amb=AMB, gry=GRY, het=HET, six=SIX, sub=SUB, rea=REA)
TAP = AN['subscribed'][0] + 0.35            # right index on the button inside "subscribed"; the button turns grey
WAVE = AN['born'][0]                        # the hand is up from "six"
REACH = AN['touch'][0] - 0.70               # the left hand is up at the shoulder by "left shoulder"


def calm(total, k0=0):
    import hz_scene
    s, _ = hz_scene.calm_idle(total, k0=k0); return s


def _ground(arm, res, rb=False):
    import om_fix
    om_fix.dejitter(res, 1.0); BS.fix_knees(res)
    (om_fix.ground if rb else mocap.fix_floor)(arm, res, tol=0.006 if rb else 0.008)


def _ease(objs, name):
    for o in objs:
        sk = o.data.shape_keys if o.type == 'MESH' else None
        if sk and sk.animation_data and sk.animation_data.action:
            for fc in sk.animation_data.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'


# ------------------------------------------------------------------ 1 amber Jake
def amber():
    import re_cast
    arm, ms = re_cast.load_amber_jake('Amber')
    BS._under_shirt(ms)
    seq = calm(END, k0=0)
    res = mocap.apply(arm, seq, start_frame=1, at=AMB, heading=0.0)
    _ground(arm, res)
    BS.level_head(arm, 'CC_Base_Head', (AMB[0], AMB[1] - 5.0), 'amb', z=1.68)
    # eyes open and still through the eye close-up; smooth blinks after it
    BS.cc_face(ms, {'Eye_Blink': BS.blinks([2.75, 6.1, 9.8, 13.6, 17.2, 21.0])})
    return dict(arm=arm, ms=ms, res=res)


# ------------------------------------------------------------------ 2 grey-eyed woman
def grey():
    import re_cast
    rig, body, H = re_cast.load_grey_woman()
    seq = calm(END, k0=2)
    res = mocap.apply(rig, seq, start_frame=1, at=GRY, heading=0.0)
    _ground(rig, res, rb=True)
    # relaxed lids for her close-up (not wide open), a small friendly smile on "one in thirty"
    h = 0.085; lid = 0.18; t0 = AN['if2'][0] - 0.4; t1 = AN['thirty'][1] + 0.5
    b = [(0.0, 0.0), (1.5 - h, 0.0), (1.5, 1.0), (1.5 + h, 0.0), (t0, 0.0), (t0 + 0.3, lid), (t1, lid), (t1 + 0.3, 0.0),
         (8.4 - h, 0.0), (8.4, 1.0), (8.4 + h, 0.0), (14.5 - h, 0.0), (14.5, 1.0), (14.5 + h, 0.0)]
    sm = [(AN['one2'][0] - 0.3, 0.0), (AN['one2'][0] + 0.1, 0.25), (t1, 0.25), (t1 + 0.4, 0.0)]
    BS.rb_face(body[0], {'AK_09_EyeBlinkLeft': b, 'AK_10_EyeBlinkRight': b,
                         'AK_44_MouthSmileLeft': sm, 'AK_45_MouthSmileRight': sm})
    _ease(body, 'g')
    return dict(arm=rig, ms=list(body) + [H['scalp']] + list(H['hair']), body=body[0], res=res)


# ------------------------------------------------------------------ 3 the teen boy, blue + brown eye
def hetero():
    import re_cast
    root, arm, ms = re_cast.load_hetero_teen()
    seq = calm(END, k0=1)
    res = mocap.apply(arm, seq, start_frame=1, at=HET, heading=0.0)
    _ground(arm, res)
    BS.level_head(arm, 'mixamorig:Head', (HET[0], HET[1] - 5.0), 'het', z=1.60)
    head = [o for o in ms if o.name.startswith('AvatarHead')][0]
    lash = [o for o in ms if o.name.startswith('AvatarEyelashes')]
    bl = [(0.0, 0.0)]
    for tb in (1.2, 4.4, 9.6, 14.0, 18.6):          # none while the camera is on his eyes
        bl += [(tb - 0.085, 0.0), (tb, 1.0), (tb + 0.085, 0.0)]
    for o in [head] + lash:
        kb = o.data.shape_keys.key_blocks if o.data.shape_keys else {}
        for nm in ('eyeBlinkLeft', 'eyeBlinkRight'):
            if nm in kb:
                for t, v in bl: kb[nm].value = v; kb[nm].keyframe_insert('value', frame=T(t))
    _ease([head] + lash, 'h')
    return dict(root=root, arm=arm, ms=ms, res=res, head=head)


def widen_stance(res, deg):
    """turn each thigh (and shin) out from the hip by deg about the body's forward axis; the feet keep their world turn
    so they stay flat. For a knock-kneed standing pose."""
    import numpy as np
    T = res.T; M = res.M.copy(); P = mocap.target_fk(T, M, res.hips)
    fwd = np.cross(P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']], np.array([0, 0, 1.0]))
    fwd[:, 2] = 0; fwd /= np.linalg.norm(fwd, axis=-1, keepdims=True) + 1e-9
    mid = (P[:, T.map['LeftUpLeg']] + P[:, T.map['RightUpLeg']]) / 2
    def rod(ax, a):
        K = np.zeros((len(ax), 3, 3)); K[:, 0, 1], K[:, 0, 2], K[:, 1, 2] = -ax[:, 2], ax[:, 1], -ax[:, 0]
        K[:, 1, 0], K[:, 2, 0], K[:, 2, 1] = ax[:, 2], -ax[:, 1], ax[:, 0]
        return np.eye(3)[None] + np.sin(a) * K + (1 - np.cos(a)) * K @ K
    for s in ('Left', 'Right'):
        iu, il, ia = T.map[s + 'UpLeg'], T.map[s + 'Leg'], T.map[s + 'Foot']
        out = P[:, iu] - mid; out[:, 2] = 0
        for sg in (1, -1):
            R = rod(fwd, sg * np.radians(deg))
            kn = P[:, iu] + np.einsum('fij,fj->fi', R, P[:, il] - P[:, iu])
            if ((kn - P[:, il]) * out).sum(-1).mean() > 0: break
        M[:, iu] = R @ M[:, iu]; M[:, il] = R @ M[:, il]
    # knees pointing straight ahead (they bent in toward each other): the same hip and ankle, the knee in the plane
    # that faces forward and a touch out
    P = mocap.target_fk(T, M, res.hips)
    for s in ('Left', 'Right'):
        iu, il, ia = T.map[s + 'UpLeg'], T.map[s + 'Leg'], T.map[s + 'Foot']
        hp, kn, an = P[:, iu], P[:, il], P[:, ia]
        out = hp - mid; out[:, 2] = 0; out /= np.linalg.norm(out, axis=-1, keepdims=True) + 1e-9
        pole = (hp + an) / 2 + fwd * 1.0 + out * 0.12
        nk, na = mocap.two_bone_ik(hp, kn, an, an, pole)
        R1 = mocap.swing(kn - hp, nk - hp)
        kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp); an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
        R2 = mocap.swing(an1 - kn1, na - kn1)
        M[:, iu] = R1 @ M[:, iu]; M[:, il] = R2 @ R1 @ M[:, il]
    res.M = M; mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name)
    print('STANCE widened', deg, 'knees forward', flush=True)


# ------------------------------------------------------------------ 4 blonde Jake waves his six-fingered right hand
def six():
    import re_cast
    arm, ms = re_cast.load_blonde_jake('Six')
    BS._under_shirt(ms)
    finger = re_cast.six_finger(arm, ms, 'R')
    # Solo (Dec 21): he shook and stood oddly - only his right arm waves now (CMU wave on the right arm alone);
    # the rest of him is a calm standing idle with both feet planted
    import mixseq
    rest = END - (WAVE + 1.55 + 0.85 + 1.8)
    def build(wave):
        q = calm(WAVE, k0=3)
        for a, b, bl in ((0.0, 1.55, 0.45), (0.35, 1.55, 0.35), (0.35, 2.5, 0.35)):
            if wave: q.add('wave_hello', start=a, end=b, blend=bl)
            else: q.add('idle_standing', start=1.0 + a, end=1.0 + b, blend=bl)
        q.add('idle_standing', start=0.5, end=0.5 + max(rest, 1.0) + 0.5, blend=0.5)
        return q
    res = mocap.apply(arm, mixseq.MixSeq(build(False), build(True), mixseq.RIGHT_ARM), start_frame=1, at=SIX, heading=0.0)
    import om_fix
    om_fix.dejitter(res, 2.0)
    widen_stance(res, float(os.environ.get("SIX_WIDEN", "0")))              # his knees sat close together: legs a little apart, feet flat
    _ground(arm, res, rb=True)
    BS.level_head(arm, 'CC_Base_Head', (SIX[0], SIX[1] - 5.0), 'six', z=1.66)
    BS.cc_face(ms, {'Eye_Blink': BS.blinks([1.9, 5.3, 8.7, 12.9, 16.4, 20.2]),
                    'Mouth_Smile': [(WAVE - 0.1, 0.0), (WAVE + 0.4, 0.35), (AN['thousand'][1] + 0.3, 0.35), (AN['thousand'][1] + 0.8, 0.0)]})
    return dict(arm=arm, ms=ms, res=res, finger=finger)


# ------------------------------------------------------------------ 5 the young man who subscribes
def subscriber():
    """as blue_eyes_short's phone guy (teen boy crowd copy, teal top), with hazel_eyes_short's phone: Solo's channel
    page; left hand holds it, right index taps Subscribe on "subscribed"; the button turns grey"""
    import om_crowd as CR, om_phone as P
    root, arm, meshes = CR.load_teen(1.78)
    for b in arm.data.bones:
        if b.name.startswith('mixamorig:'): b.name = b.name[10:]
    for o in meshes:
        mn = o.data.materials[0].name.split('.')[0] if o.data.materials else ''
        if mn.startswith('crowd_top') or mn.startswith('crowd_pants'):
            m = bpy.data.materials.new('sub_' + mn); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
            b.inputs['Base Color'].default_value = (0.03, 0.30, 0.36, 1) if 'top' in mn else (0.05, 0.06, 0.10, 1)
            b.inputs['Roughness'].default_value = 0.8; o.data.materials[0] = m
    tu = TAP - 2.0
    A = calm(tu, k0=4); Lg = calm(tu, k0=4)
    A.add('look_at_device', start=0.0, end=8.2, blend=0.6, hold=4.0)
    Lg.add('idle_standing', start=0.0, end=8.2, blend=0.6, hold=4.0)
    res = mocap.apply(arm, mixseq.MixSeq(Lg, A, mixseq.UPPER), start_frame=1, at=SUB, heading=0.0)
    import om_fix
    om_fix.dejitter(res, 1.0); BS.fix_knees(res); mocap.fix_floor(arm, res, tol=0.008)
    P.PW, P.PH = 0.074, 0.074 - 0.007 + 0.012 + (0.074 - 0.007) * (2340 / 1080 - 1)
    P.BUTTON_UV = (0.2653, 0.5968)
    phone, scr, mat = P.make_phone('sub_phone')
    tex = REPO + 'six_million_short/textures/'
    imgs = [n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE']
    imgs[0].image = bpy.data.images.load(tex + 'sm_phone_before.png', check_existing=True)
    imgs[1].image = bpy.data.images.load(tex + 'sm_phone_after.png', check_existing=True)
    for n in imgs: n.interpolation = 'Cubic'
    fa = T(TAP - 1.0)
    bpy.context.scene.frame_set(fa)
    P.straighten(arm, 'Left')
    P.attach(arm, phone, fa)
    BS.thumb_hold(arm, P, os.environ.get('THUMB', '35,1,10,20'))
    P.grip(arm, phone, fa)
    P.key_fingers(arm, [1, LAST], 'Left')
    bpy.context.scene.frame_set(fa)
    P.point_pose(arm, 'Right', -P.CURL_SIGN); P.key_fingers(arm, [1, LAST], 'Right')
    tgt, ik = P.index_tap(arm, phone, (T(TAP - 0.5), T(TAP), T(TAP + 0.15), T(TAP + 0.8)))
    P.screen_switch(mat, T(TAP) + 1)
    return dict(root=root, arm=arm, ms=list(meshes), res=res, phone=phone, screen=scr)


# ------------------------------------------------------------------ 6 the woman who reaches for her left shoulder
def reacher():
    import re_cast
    rig, body = re_cast.load_shoulder_woman()
    seq = calm(REACH, k0=6)
    # CMU 114_10 (stretching): the left arm goes up and over, the hand reaching down behind the left shoulder, the right
    # hand pushing on the left elbow (61.0-62.0 s); it holds through "...left palm", then the arm comes down (65.2-66.0 s)
    # and she stands easy, head up to the camera, for "you are extremely rare" (idle_standing calm window)
    t2 = REACH + 0.6; down = AN['palm'][1] + 0.05
    seq.add('stretching_long', start=60.9, end=62.0, blend=0.5)
    seq.add('stretching_long', start=62.0, end=62.0 + (down - t2), blend=0.0)
    seq.add('stretching_long', start=65.2, end=66.1, blend=0.35)
    seq.add('idle_standing', start=0.6, end=0.6 + (END - down) + 0.5, blend=0.5)
    res = mocap.apply(rig, seq, start_frame=1, at=REA, heading=0.0)
    _ground(rig, res, rb=True)
    bl = body[0] if isinstance(body, list) else body
    flat_palm(rig, bl, REACH + 0.50, REACH + 1.00, down - 0.40, down + 0.20)
    h = 0.085; r0 = REACH + 0.3; r1 = AN['palm'][1]
    b = [(0.0, 0.0), (2.2 - h, 0.0), (2.2, 1.0), (2.2 + h, 0.0), (7.9 - h, 0.0), (7.9, 1.0), (7.9 + h, 0.0),
         (13.1 - h, 0.0), (13.1, 1.0), (13.1 + h, 0.0)]
    # effort while she reaches (brows down, eyes narrowed, lips pressed), then a small proud smile on "extremely rare"
    ef = [(r0, 0.0), (r0 + 0.4, 0.45), (r1, 0.45), (r1 + 0.35, 0.0)]
    sm = [(r1 + 0.3, 0.0), (r1 + 0.8, 0.35), (END, 0.35)]
    BS.rb_face(bl, {'AK_09_EyeBlinkLeft': b, 'AK_10_EyeBlinkRight': b,
                    'AK_01_BrowDownLeft': ef, 'AK_02_BrowDownRight': ef,
                    'AK_19_EyeSquintLeft': ef, 'AK_20_EyeSquintRight': ef,
                    'AK_36_MouthPressLeft': ef, 'AK_37_MouthPressRight': ef,
                    'AK_44_MouthSmileLeft': sm, 'AK_45_MouthSmileRight': sm})
    _ease([bl], 'r')
    return dict(arm=rig, ms=body if isinstance(body, list) else [body], body=bl, res=res)


# the 3D numbers: sm_scene.number (chunky yellow 3D words, dark rim, turned to the camera), timed to this voice
def number(text, at, size, z0, z1, t_in, t_out, cam, name):
    import sm_scene
    old = sm_scene.T
    try:
        sm_scene.T = T
        return sm_scene.number(text, at, size, z0, z1, t_in, t_out, cam, name)
    finally:
        sm_scene.T = old



def flat_palm(arm, body, t0, t1, t2, t3, side='Left', thick=0.013, fdir_w=(0.55, 0.85, 0.0)):
    """Solo: her left palm FLAT on top of her left shoulder. Over the reach's hold (eased in t0->t1, out t2->t3):
    the shoulder's top surface under her hand is measured on her own mesh each frame (point p, normal n); the hand is
    turned so the palm faces down onto it, fingers straight (her rest pose, a flat hand) pointing back over the
    shoulder, and the arm is bent with two-bone IK (upper arm + forearm, the elbow staying on the side the mocap has it)
    so the palm skin sits on the shirt (thick = half the hand's thickness). Like the phone tap's IK: a contact fix on
    top of the CMU reach, the body stays as captured."""
    import numpy as np
    from mathutils import Quaternion, Matrix as M_
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; W = arm.matrix_world; Wi = W.inverted(); W3 = W.to_3x3()
    pb = arm.pose.bones; ua, fa, hb = pb[side + 'Arm'], pb[side + 'ForeArm'], pb[side + 'Hand']
    fingers = [b for b in pb if b.name.startswith(side + 'Hand') and b.name != side + 'Hand' and 'Thumb' not in b.name]
    R0 = arm.data.bones[side + 'Hand'].matrix_local.to_3x3()
    n_loc = (R0.inverted() @ Vector((0, 0, -1))).normalized()               # palm normal (palms down in the T pose)
    groups = {g.index: g.name for g in body.vertex_groups}
    def dom(v):
        g = max(v.groups, key=lambda g: g.weight, default=None); return groups.get(g.group, '') if g else ''
    names = [dom(v) for v in body.data.vertices]
    keep = np.array([not (n.startswith(side) and any(k in n for k in ('Arm', 'Hand', 'Finger', 'Thumb'))) for n in names])
    handv = np.array([n.startswith(side + 'Hand') for n in names])
    armish = np.array([any(k in n for k in ('Arm', 'Hand', 'Finger', 'Thumb')) and 'Shoulder' not in n for n in names])
    bodyonly = ~armish
    larm = np.where(armish & np.array([n.startswith(side) for n in names]))[0]
    for b in [ua, fa, hb] + fingers: b.rotation_mode = 'QUATERNION'
    def key(b, f):
        b.keyframe_insert('rotation_quaternion', frame=f)
    def rot_about(b, piv, q):
        b.matrix = M_.Translation(piv) @ q.to_matrix().to_4x4() @ M_.Translation(-piv) @ b.matrix
        bpy.context.view_layer.update()
    log = []
    fd_w = Vector(fdir_w).normalized()
    # rest mesh (armature space = her object space here, all transforms applied at load): top of the left shoulder
    # halfway between the base of the neck and the shoulder's tip
    Mb = Wi @ body.matrix_world
    rco = np.array([list(Mb @ v.co) for v in body.data.vertices]); rnr = np.array([list((Mb.to_3x3() @ v.normal).normalized()) for v in body.data.vertices])
    nk = arm.data.bones['Neck'].head_local; tip = arm.data.bones[side + 'Arm'].head_local
    tgt = nk + (tip - nk) * 0.72 + Vector((0, -0.022, 0))      # Solo: more on top (a little forward of the ridge)
    cand = keep & (np.abs(rco[:, 0] - tgt.x) < 0.02) & (np.abs(rco[:, 1] - tgt.y) < 0.03) & (rco[:, 2] > tgt.z - 0.05) & (rco[:, 2] < tgt.z + 0.07)
    k_ = np.argmax(np.where(cand, rco[:, 2], -9)); P_REST = Vector(rco[k_]); N_REST = Vector(rnr[cand & (np.linalg.norm(rco - rco[k_], axis=1) < 0.03)].mean(0)).normalized()
    print('SHOULDER SPOT rest', tuple(round(x, 3) for x in P_REST), 'normal', tuple(round(x, 2) for x in N_REST), flush=True)
    def clav_wrist(f):
        sc.frame_set(f); bpy.context.view_layer.update()
        Mc = pb[side + 'Shoulder'].matrix @ arm.data.bones[side + 'Shoulder'].matrix_local.inverted()
        return Mc.inverted() @ hb.head
    S0_loc, S3_loc = clav_wrist(T(t0)), clav_wrist(T(t3))
    for f in range(T(t0), T(t3) + 1):
        t = F_(f)
        w = 1.0 if t1 <= t <= t2 else (max(0.0, (t - t0) / (t1 - t0)) if t < t1 else max(0.0, (t3 - t) / (t3 - t2)))
        w = w * w * (3 - 2 * w)
        sc.frame_set(f); bpy.context.view_layer.update()
        # 2. the spot on top of her left shoulder (picked once on her rest mesh, carried by the clavicle bone)
        mid = pb[side + 'HandMiddle1']
        Mc = pb[side + 'Shoulder'].matrix @ arm.data.bones[side + 'Shoulder'].matrix_local.inverted()
        p = Mc @ P_REST; n = (Mc.to_3x3() @ N_REST).normalized()
        # 3. the hand's target frame: palm normal = -n, fingers back over the shoulder (in the surface plane)
        fd = (Wi.to_3x3() @ fd_w); fd = (fd - n * fd.dot(n)).normalized()
        H = hb.matrix.to_3x3()
        def palm_n():                                   # left hand: palm side = fingers x (index - pinky)
            fdv = (mid.head - hb.head); ip = pb[side + 'HandIndex1'].head - pb[side + 'HandPinky1'].head
            v = fdv.cross(ip).normalized(); return v if side == 'Left' else -v
        cur_pn = palm_n(); cur_fd = (mid.head - hb.head); cur_fd = (cur_fd - cur_pn * cur_fd.dot(cur_pn)).normalized()
        q1 = cur_pn.rotation_difference(-n)
        fd1 = (q1 @ cur_fd); fd1 = (fd1 - n * fd1.dot(n)).normalized()
        q2 = fd1.rotation_difference(fd)
        wr_ = min(1.0, w / 0.55); wr_ = wr_ * wr_ * (3 - 2 * wr_)
        qh = Quaternion().slerp(q2 @ q1, wr_)      # turned flat before the last drop onto the shoulder
        c_off = (mid.head - hb.head) * 0.45                                   # wrist -> palm centre, now
        wt = p + n * thick - (qh @ c_off) if w > 0 else hb.head.copy()
        if w < 0.999:                       # in and out along an arc over her hair, from/to the wrist's clean place
            base = Mc @ (S0_loc if t < t1 else S3_loc); above = wt + n * 0.10
            wt = base.lerp(above, min(1.0, w / 0.55)) if w < 0.55 else above.lerp(wt, (w - 0.55) / 0.45)
        def solve(wt, qh):
            # 4. two-bone IK: shoulder S, elbow E, wrist Wr -> wt; the elbow stays in the plane of S, wt and its old place
            S_, E_, Wr = ua.head.copy(), fa.head.copy(), hb.head.copy()
            a, b_ = (E_ - S_).length, (Wr - E_).length
            dv = wt - S_; dl = min(max(dv.length, abs(a - b_) + 1e-4), a + b_ - 1e-4); dn = dv.normalized()
            x = (a * a - b_ * b_ + dl * dl) / (2 * dl); h = math.sqrt(max(a * a - x * x, 0.0))
            pole = (E_ - S_) - dn * (E_ - S_).dot(dn); pole = pole.normalized() if pole.length > 1e-6 else Vector((0, 0, 1))
            E2 = S_ + dn * x + pole * h
            rot_about(ua, S_, (E_ - S_).rotation_difference(E2 - S_))
            E_n, W_n = fa.head.copy(), hb.head.copy()
            rot_about(fa, E_n, (W_n - E_n).rotation_difference((S_ + dn * dl) - E_n))
            # 5. the hand: keep the target turn in the world (undo what the arm moves did to it, then apply qh)
            Hn = hb.matrix.to_3x3()
            qfix = (qh.to_matrix() @ H @ Hn.inverted()).to_quaternion()
            rot_about(hb, hb.head.copy(), qfix)
            return dv, dl
        dv, dl = solve(wt, qh)
        # 6. fingers straight and flat in the palm's plane (the curl taken out, joint by joint, proximal first)
        pn_now = palm_n()
        for b in sorted(fingers, key=lambda b: b.name[-1]):
            dcur = (b.tail - b.head).normalized()
            if b.name.endswith('1'): dt = (dcur - pn_now * dcur.dot(pn_now)).normalized()
            else: dt = (b.parent.tail - b.parent.head).normalized()
            rot_about(b, b.head.copy(), Quaternion().slerp(dcur.rotation_difference(dt), w))
        # 7. nothing of her left hand or forearm inside the rest of her (her arms left out of the body here):
        #    on the hold the heel is tilted up about the palm's centre (max 25 deg), on the way in/out the wrist is
        #    pushed out along the surface it went into
        tilt_deg = 0.0
        for it in range(8):
            dg_ = bpy.context.evaluated_depsgraph_get(); e = body.evaluated_get(dg_); me = e.to_mesh()
            Ve = [Wi @ e.matrix_world @ v.co for v in me.vertices]
            tr_ = BVHTree.FromPolygons(Ve, [tuple(pp.vertices) for pp in me.polygons if all(bodyonly[i] for i in pp.vertices)])
            e.to_mesh_clear(); sh_ = ua.head.copy()
            worst, wm = 0.0, None
            for i in larm:
                if (Ve[i] - sh_).length < 0.09: continue
                loc, nrm, _, _ = tr_.find_nearest(Ve[i], 0.08)
                if loc is None: continue
                dd = -(Ve[i] - loc).dot(nrm)
                if dd > worst: worst, wm = dd, nrm.normalized()
            if worst < 0.0015 or w < 0.99: break    # in/out: the arc path handles it (pushes flipped the elbow)
            if tilt_deg < 25:
                cd = (qh @ c_off); ax = n.cross(cd).normalized()
                ang = min(math.asin(min(1.0, (worst + 0.002) / max(cd.length, 1e-3))), math.radians(25 - tilt_deg))
                qt = Quaternion(ax, ang)
                if (qt @ cd).dot(n) > cd.dot(n): qt = Quaternion(ax, -ang)
                tilt_deg += math.degrees(ang); qh = qt @ qh
                wt = p + n * thick - (qh @ c_off)
            else:
                wt = wt + wm * (worst + 0.003)
            dv, dl = solve(wt, qh)
        if worst > 0.0015: log.append((f, 'inside mm', round(worst * 1000, 1), 'tilt', round(tilt_deg)))
        for b in [ua, fa, hb] + fingers: key(b, f)
        if w > 0.99 and (f - T(t1)) % 6 == 0:
            e = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
            hv = np.array([list(Wi @ e.matrix_world @ v.co) for v in me.vertices])[handv]; e.to_mesh_clear()
            near = hv[np.linalg.norm(hv - np.array(p), axis=1) < 0.08]
            fdir = (fa.tail - fa.head).normalized(); hdir = (mid.head - hb.head).normalized()
            wrist = math.degrees(fdir.angle(hdir))
            log.append((f, round(float(((near - np.array(p)) @ np.array(n)).min()) * 1000, 1) if len(near) else None, round(wrist), round(dv.length - dl, 3)))
    # 8. check again on the keyed result, frame by frame; where any of her hand/forearm is still inside, push the
    #    wrist out along that surface (hand keeps its turn) and key again
    def measure():
        dg_ = bpy.context.evaluated_depsgraph_get(); e = body.evaluated_get(dg_); me = e.to_mesh()
        Ve = [Wi @ e.matrix_world @ v.co for v in me.vertices]
        tr_ = BVHTree.FromPolygons(Ve, [tuple(pp.vertices) for pp in me.polygons if all(bodyonly[i] for i in pp.vertices)])
        e.to_mesh_clear(); sh_ = ua.head.copy(); worst, wm = 0.0, None
        for i in larm:
            if (Ve[i] - sh_).length < 0.09: continue
            loc, nrm, _, _ = tr_.find_nearest(Ve[i], 0.08)
            if loc is None: continue
            dd = -(Ve[i] - loc).dot(nrm)
            if dd > worst: worst, wm = dd, nrm.normalized()
        return worst, wm
    def ik2(wt):
        Hk = hb.matrix.to_3x3().copy()
        S_, E_, Wr = ua.head.copy(), fa.head.copy(), hb.head.copy()
        a, b_ = (E_ - S_).length, (Wr - E_).length
        dv = wt - S_; dl = min(max(dv.length, abs(a - b_) + 1e-4), a + b_ - 1e-4); dn = dv.normalized()
        x = (a * a - b_ * b_ + dl * dl) / (2 * dl); h = math.sqrt(max(a * a - x * x, 0.0))
        pole = (E_ - S_) - dn * (E_ - S_).dot(dn); pole = pole.normalized() if pole.length > 1e-6 else Vector((0, 0, 1))
        E2 = S_ + dn * x + pole * h
        rot_about(ua, S_, (E_ - S_).rotation_difference(E2 - S_))
        E_n, W_n = fa.head.copy(), hb.head.copy()
        rot_about(fa, E_n, (W_n - E_n).rotation_difference((S_ + dn * dl) - E_n))
        rot_about(hb, hb.head.copy(), (Hk @ hb.matrix.to_3x3().inverted()).to_quaternion())
    for sweep in range(int(os.environ.get('PALM_SWEEPS', '0'))):   # off: on hair cards the inside test is noisy
        bad = []
        for f in range(T(t0) - 2, T(t3) + 3):
            sc.frame_set(f); bpy.context.view_layer.update()
            worst, wm = measure()
            if worst < 0.002: continue
            bad.append((f, round(worst * 1000, 1)))
            for b in [ua, fa, hb]: b.rotation_mode = 'QUATERNION'
            for it in range(8):
                ik2(hb.head + wm * (worst + 0.003))
                worst, wm = measure()
                if worst < 0.0015: break
            for b in [ua, fa, hb]: key(b, f)
        print('FLAT PALM re-check sweep', sweep, 'fixed frames', bad, flush=True)
        if not bad: break
    print('FLAT PALM (frame, lowest hand skin above shoulder mm, wrist bend deg, unreached m):', log, flush=True)
