"""ring_finger_short - who stands where and what they do (VOICE time, rf_words.json). Seven NEW people in a line on the
front lawn of a suburban street, about 2.6 m apart, all facing the camera (-Y, the low sun behind it); the crowd fills
the road and the lawn behind them. Each line of the voice is a new person, left to right (see rf_cast.py):
  TNG  blonde Jake: his tongue up on the tip of his nose from frame 1        "touch your nose with your tongue, one in ten"
  GRY  the dark-haired woman's grey eyes                                     "grey eyes, one in thirty"
  GRN  the black-haired woman's green eyes                                   "green eyes, one in fifty"
  HET  the teen: right eye blue, left eye brown                              "two different colored eyes, one in two hundred"
  NIP  shirtless Jake: two nipples and a small third one under his left    "three nipples, one in a thousand"
  SUB  the girl with her phone taps Subscribe on Solo's channel page          "subscribed ... one in three million"
  RNG  the young man at a tall garden table: right hand flat on it, middle finger folded under the palm, his ring
       finger strains to lift (it can't)                 "lift your ring finger while your middle finger ... aren't human" """
import bpy, os, sys, math, json
from mathutils import Vector, Matrix, Quaternion
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'ring_finger_short/scripts', REPO + 'rare_eyes_short/scripts', REPO + 'hazel_eyes_short/scripts',
                REPO + 'six_million_short/scripts', REPO + 'blue_eyes_short/scripts', REPO + 'one_in_a_million_short/scripts',
                REPO + 'mocap', REPO + 'assets/characters/cc_cast', REPO + 'walmart_short/scripts']
import om_common as C, mocap, mixseq
import be_scene as BS

FPS = 24
WORDS = json.load(open(REPO + 'ring_finger_short/rf_words.json'))


def word(w, n=1):
    k = 0
    for a, b, x in WORDS:
        if x.strip('.,!?').lower() == w:
            k += 1
            if k == n: return a, b
    raise KeyError((w, n))


AN = dict(touch=word('touch'), nose=word('nose'), tongue=word('tongue'), one1=word('one', 1), ten=word('ten'),
          if2=word('if', 2), grey=word('grey'), eyes2=word('eyes', 1), one2=word('one', 2), thirty=word('thirty'),
          if3=word('if', 3), green=word('green'), eyes3=word('eyes', 2), one3=word('one', 3), fifty=word('fifty'),
          if4=word('if', 4), two=word('two', 1), different=word('different'), colored=word('colored'), eyes4=word('eyes', 3),
          one4=word('one', 4), hundred=word('hundred'),
          if5=word('if', 5), three=word('three', 1), nipples=word('nipples'), one5=word('one', 5), thousand=word('thousand'),
          if6=word('if', 6), subscribed=word('subscribed'), channel=word('channel'), one6=word('one', 6),
          three2=word('three', 2), million=word('million'),
          and_=word('and'), lift=word('lift'), ring=word('ring'), finger1=word('finger', 1), middle=word('middle'),
          finger2=word('finger', 2), folded=word('folded'), under=word('under'), palm=word('palm'),
          probably=word('probably'), arent=word("aren't"), human=word('human'))
VOICE_END = WORDS[-1][1]
END = VOICE_END + 1.6
LAST = int(round(END * FPS)) + 1


def T(t): return int(round(t * FPS)) + 1


def F_(f): return (f - 1) / FPS


BS.T = T
Y0 = -5.0
XS = [-7.8, -5.2, -2.6, 0.0, 2.6, 5.2, 7.8]
TNG, GRY, GRN, HET, NIP, SUB, RNG = [(x, Y0 + (0.45 if i % 2 else 0.0)) for i, x in enumerate(XS)]
SPOTS = dict(tng=TNG, gry=GRY, grn=GRN, het=HET, nip=NIP, sub=SUB, rng=RNG)
TAP = AN['subscribed'][0] + 0.30
TABLE = (RNG[0] - 0.12, RNG[1] - 0.45)       # tall garden table in front of him, toward the camera
TABLE_Z = 1.04


def calm(total, k0=0):
    import hz_scene
    s, _ = hz_scene.calm_idle(total, k0=k0); return s


def _ground(arm, res, rb=False):
    import om_fix
    om_fix.dejitter(res, 1.0); BS.fix_knees(res)
    (om_fix.ground if rb else mocap.fix_floor)(arm, res, tol=0.006 if rb else 0.008)


def _ease(objs):
    for o in objs:
        sk = o.data.shape_keys if o.type == 'MESH' else None
        if sk and sk.animation_data and sk.animation_data.action:
            for fc in sk.animation_data.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'


def _keys_on(objs, name, pts):
    for o in objs:
        kb = o.data.shape_keys.key_blocks if o.type == 'MESH' and o.data.shape_keys else {}
        if name in kb:
            for t, v in pts: kb[name].value = v; kb[name].keyframe_insert('value', frame=T(t))


def _blinks(times, dur=0.17):
    p = [(0.0, 0.0)]
    for t in times: p += [(t - dur / 2, 0.0), (t, 1.0), (t + dur / 2, 0.0)]
    return p


# ------------------------------------------------------------------ TNG blonde Jake, tongue on his nose from frame 1
def tongue():
    import rf_cast, om_tongue
    arm, ms = rf_cast.load_tongue_jake('Tongue')
    BS._under_shirt(ms)
    res = mocap.apply(arm, calm(END, k0=0), start_frame=1, at=TNG, heading=0.0)
    _ground(arm, res)
    BS.level_head(arm, 'CC_Base_Head', (TNG[0], TNG[1] - 5.0), 'tng', z=1.72)     # chin a touch up for the tongue
    # tongue up on the nose tip from frame 1 (the most striking moment first), held through "tongue", then back in
    off = AN['one1'][0] + 0.15
    jb = arm.pose.bones['CC_Base_JawRoot']; jb.rotation_mode = 'XYZ'
    for t, d in ((0.0, om_tongue.JAW_DEG), (off + 0.30, om_tongue.JAW_DEG), (off + 0.62, 0)):
        jb.rotation_euler = (0, 0, math.radians(d)); jb.keyframe_insert('rotation_euler', frame=T(t))
    tong = next(m for m in ms if m.name.startswith('CC_Base_Tongue')); tk = tong.data.shape_keys.key_blocks
    for t, o, n in ((0.0, 0, 1), (off, 0, 1), (off + 0.16, 1, 0), (off + 0.32, 0, 0)):
        tk['OM_Out'].value = o; tk['OM_Out'].keyframe_insert('value', frame=T(t))
        tk['OM_ToNose'].value = n; tk['OM_ToNose'].keyframe_insert('value', frame=T(t))
    BS.cc_face(ms, {'Eye_Blink': BS.blinks([4.0, 8.6, 12.4, 16.8, 20.6]),
                    'Eye_Wide_L': [(0.0, 0.15), (off, 0.15), (off + 0.4, 0.0)], 'Eye_Wide_R': [(0.0, 0.15), (off, 0.15), (off + 0.4, 0.0)],
                    'Mouth_Smile': [(off + 0.5, 0.0), (off + 0.9, 0.3), (AN['ten'][1] + 0.6, 0.3), (AN['ten'][1] + 1.0, 0.0)]})
    return dict(arm=arm, ms=ms, res=res)


# ------------------------------------------------------------------ GRY dark-haired woman (Rocketbox 04 + daisy bob)
def grey():
    import rf_cast
    rig, body, H = rf_cast.load_grey_woman()
    res = mocap.apply(rig, calm(END, k0=2), start_frame=1, at=GRY, heading=0.0)
    _ground(rig, res, rb=True)
    h = 0.085; t0 = AN['if2'][0] - 0.3; t1 = AN['thirty'][1] + 0.4
    b = [(0.0, 0.0), (1.4 - h, 0.0), (1.4, 1.0), (1.4 + h, 0.0), (t0, 0.0), (t0 + 0.3, 0.15), (t1, 0.15), (t1 + 0.3, 0.0),
         (9.0 - h, 0.0), (9.0, 1.0), (9.0 + h, 0.0), (15.0 - h, 0.0), (15.0, 1.0), (15.0 + h, 0.0)]
    sm = [(AN['one2'][0] - 0.3, 0.0), (AN['one2'][0] + 0.1, 0.25), (t1, 0.25), (t1 + 0.4, 0.0)]
    BS.rb_face(body[0], {'AK_09_EyeBlinkLeft': b, 'AK_10_EyeBlinkRight': b, 'AK_44_MouthSmileLeft': sm, 'AK_45_MouthSmileRight': sm})
    _ease(body)
    return dict(arm=rig, ms=list(body) + [H['scalp']] + list(H['hair']), body=body[0], res=res)


# ------------------------------------------------------------------ GRN black-haired woman, green eyes
def green():
    import rf_cast
    rig, body = rf_cast.load_green_woman()
    res = mocap.apply(rig, calm(END, k0=5), start_frame=1, at=GRN, heading=0.0)
    _ground(rig, res, rb=True)
    h = 0.085; t0 = AN['if3'][0] - 0.3; t1 = AN['fifty'][1] + 0.4
    b = [(0.0, 0.0), (2.6 - h, 0.0), (2.6, 1.0), (2.6 + h, 0.0), (t0, 0.0), (t0 + 0.3, 0.12), (t1, 0.12), (t1 + 0.3, 0.0),
         (11.2 - h, 0.0), (11.2, 1.0), (11.2 + h, 0.0), (16.4 - h, 0.0), (16.4, 1.0), (16.4 + h, 0.0)]
    sm = [(AN['one3'][0] - 0.3, 0.0), (AN['one3'][0] + 0.1, 0.3), (t1, 0.3), (t1 + 0.4, 0.0)]
    bl = body[0] if isinstance(body, list) else body
    BS.rb_face(bl, {'AK_09_EyeBlinkLeft': b, 'AK_10_EyeBlinkRight': b, 'AK_44_MouthSmileLeft': sm, 'AK_45_MouthSmileRight': sm})
    _ease([bl])
    return dict(arm=rig, ms=body if isinstance(body, list) else [body], body=bl, res=res)


# ------------------------------------------------------------------ HET the teen, blue + brown eye
def hetero():
    import rf_cast
    root, arm, ms = rf_cast.load_hetero_teen()
    res = mocap.apply(arm, calm(END, k0=1), start_frame=1, at=HET, heading=0.0)
    _ground(arm, res)
    BS.level_head(arm, 'mixamorig:Head', (HET[0], HET[1] - 5.0), 'het', z=1.60)
    head = [o for o in ms if o.name.startswith('AvatarHead')][0]
    lash = [o for o in ms if o.name.startswith('AvatarEyelashes')]
    bl = [(0.0, 0.0)]
    for tb in (1.6, 5.2, 7.8, 12.6, 16.2, 19.8):          # none while the camera is on his eyes
        bl += [(tb - 0.085, 0.0), (tb, 1.0), (tb + 0.085, 0.0)]
    for nm in ('eyeBlinkLeft', 'eyeBlinkRight'): _keys_on([head] + lash, nm, bl)
    _ease([head] + lash)
    return dict(root=root, arm=arm, ms=ms, res=res, head=head)


# ------------------------------------------------------------------ NIP shirtless Jake with three nipples
def nipples():
    import rf_cast
    M = rf_cast.load_nipple_man()
    arm = M['arm']
    res = mocap.apply(arm, calm(END, k0=3), start_frame=1, at=NIP, heading=0.0)
    _ground(arm, res)
    BS.level_head(arm, 'CC_Base_Head', (NIP[0], NIP[1] - 5.0), 'nip', z=1.70)
    BS.cc_face(M['ms'], {'Eye_Blink': BS.blinks([2.2, 6.4, 10.0, 14.6, 18.2]),
                         'Mouth_Smile': [(AN['one5'][0] - 0.2, 0.0), (AN['one5'][0] + 0.25, 0.3), (AN['thousand'][1] + 0.4, 0.3), (AN['thousand'][1] + 0.8, 0.0)]})
    return dict(arm=arm, ms=M['ms'], res=res, body=M['body'], nipples=M['nipples'])


# ------------------------------------------------------------------ SUB the girl who subscribes
def subscriber():
    import rf_cast, om_phone as P
    root, arm, meshes = rf_cast.load_sub_girl()
    tu = TAP - 2.0
    A = calm(tu, k0=4); Lg = calm(tu, k0=4)
    A.add('look_at_device', start=0.0, end=8.2, blend=0.6, hold=4.0)
    Lg.add('idle_standing', start=0.0, end=8.2, blend=0.6, hold=4.0)
    res = mocap.apply(arm, mixseq.MixSeq(Lg, A, mixseq.UPPER), start_frame=1, at=SUB, heading=0.0)
    import om_fix
    om_fix.dejitter(res, 1.0); BS.fix_knees(res); mocap.fix_floor(arm, res, tol=0.008)
    # Solo's rule: no words on screen but the subtitles -> the blue_eyes_short screen: Slimey Films logo and a plain red
    # button with no words, grey with a tick after the tap
    P.BUTTON_UV = (0.5, 1 - 800 / 1500)
    phone, scr, mat = P.make_phone('sub_phone')
    tex = REPO + 'blue_eyes_short/textures/'
    imgs = [n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE']
    imgs[0].image = bpy.data.images.load(tex + 'be_phone_red.png', check_existing=True)
    imgs[1].image = bpy.data.images.load(tex + 'be_phone_grey.png', check_existing=True)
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


# ------------------------------------------------------------------ RNG the young man at the table, the hand trick
def _rot_about(b, piv, q):
    b.matrix = Matrix.Translation(piv) @ q.to_matrix().to_4x4() @ Matrix.Translation(-piv) @ b.matrix
    bpy.context.view_layer.update()


RING_CC = os.environ.get('RING2', '1') != '0'      # Solo, Dec 24: the hand redo on the Character Creator man


def ring_cc():
    """v4 hand (Solo: the old hand looked wrecked): the Character Creator man, whose fingers are real-length. His right
    hand rests on the table. On "lift your ring finger" the hand lies flat, pads on the wood, and the ring finger lifts once.
    On "middle finger is folded under" the middle finger curls under the palm (the palm rises onto its knuckle, the
    other fingers stay on the wood). On "palm" the ring finger lifts high and stays up."""
    import rf_cast, rf_set
    import numpy as np
    root, arm, ms = rf_cast.load_ring_man()
    table = rf_set.tall_table((TABLE[0], TABLE[1], 0.0), top_z=TABLE_Z)
    res = mocap.apply(arm, calm(END, k0=6), start_frame=1, at=RNG, heading=0.0)
    _ground(arm, res)
    sc = bpy.context.scene; pb = arm.pose.bones
    fa, hb = pb['CC_Base_R_Forearm'], pb['RightHand']
    fing = {k: [pb[f'RightHand{k}{j}'] for j in (1, 2, 3) if f'RightHand{k}{j}' in pb] for k in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')}
    W = lambda b, tail=False: arm.matrix_world @ (b.tail if tail else b.head)
    sc.frame_set(T(2.0)); bpy.context.view_layer.update()
    Rh = (arm.matrix_world @ hb.matrix).to_3x3().normalized()
    mid0 = W(fing['Middle'][0]); h0 = W(hb)
    fdv = mid0 - h0; ip = W(fing['Index'][0]) - W(fing['Pinky'][0])
    pn = -fdv.cross(ip).normalized()
    if pn.z > 0 and False: pn = -pn
    cur_fd = (fdv - pn * fdv.dot(pn)).normalized()
    down = Vector((0, 0, -1)); fwd = Vector((0.12, -1.0, 0.0)).normalized()
    q1 = pn.rotation_difference(down); fd1 = q1 @ cur_fd; fd1 = (fd1 - down * fd1.dot(down)).normalized()
    q = fd1.rotation_difference(fwd) @ q1
    Rd0 = q.to_matrix() @ Rh
    ax_ = fwd.cross(Vector((0, 0, 1))).normalized()
    pc = Vector((RNG[0] - 0.16, RNG[1] - 0.25, TABLE_Z + 0.03))
    c_off = Rh.inverted() @ (fdv * 0.45)
    tgt = C.link(bpy.data.objects.new('rng_wrist', None)); tgt.rotation_mode = 'QUATERNION'
    sh = W(pb['CC_Base_R_Upperarm'])
    pole = C.link(bpy.data.objects.new('rng_pole', None)); pole.location = sh + Vector((-0.45, 0.35, -0.45))
    ik = fa.constraints.new('IK'); ik.target = tgt; ik.pole_target = pole; ik.chain_count = 2; ik.use_tail = True
    ik.pole_angle = math.radians(float(os.environ.get('POLE_ANG', '-90')))
    cr = hb.constraints.new('COPY_ROTATION'); cr.target = tgt; cr.mix_mode = 'REPLACE'
    act = arm.animation_data.action
    names = {b.name for bs in fing.values() for b in bs}
    for fc in [fc for fc in act.fcurves if any(f'"{n}"' in fc.data_path for n in names)]: act.fcurves.remove(fc)
    for bs in fing.values():
        for b in bs: b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = Quaternion(); b.location = (0, 0, 0)

    def set_pitch(deg, z=None):
        qp_ = Quaternion(ax_, math.radians(deg))
        if (qp_ @ fwd).z < 0: qp_ = Quaternion(ax_, -math.radians(deg))
        R_ = qp_.to_matrix() @ Rd0
        tgt.rotation_quaternion = R_.to_quaternion(); tgt.location = pc - R_ @ c_off
        if z is not None: tgt.location.z = z
        bpy.context.view_layer.update()
    set_pitch(0.0)
    def palm_side():
        f_ = W(fing['Middle'][0]) - W(hb); i_ = W(fing['Index'][0]) - W(fing['Pinky'][0]); return -f_.cross(i_).normalized()
    PN = palm_side(); FD = fwd
    print('RING2 palm normal', tuple(round(v, 2) for v in PN), flush=True)
    def pose_finger(bs, degs):
        out = []
        for j, b in enumerate(bs):
            b.rotation_quaternion = Quaternion(); bpy.context.view_layer.update()
            Mb = (arm.matrix_world @ b.matrix).to_3x3().normalized(); Mi = Mb.inverted()
            tgt_d = FD if j == 0 else (W(bs[j - 1], True) - W(bs[j - 1])).normalized()
            tgt_d = (tgt_d - PN * tgt_d.dot(PN)).normalized() if j == 0 else tgt_d
            qs = Vector((0, 1, 0)).rotation_difference((Mi @ tgt_d).normalized())
            pn_l = (qs.inverted() @ (Mi @ PN)).normalized()
            ax = Vector((0, 1, 0)).cross(pn_l); ax = ax.normalized() if ax.length > 1e-6 else Vector((1, 0, 0))
            b.rotation_quaternion = qs @ Quaternion(ax, math.radians(degs[j] if j < len(degs) else 0.0)); bpy.context.view_layer.update()
            out.append(b.rotation_quaternion.copy())
        return out
    body = [o for o in ms if o.name.startswith('CC_Base_Body')][0]
    gn_ = {g.index: g.name for g in body.vertex_groups}
    dom = [gn_.get(max(v.groups, key=lambda g: g.weight).group, '') if v.groups else '' for v in body.data.vertices]
    idx = {k: np.array([i for i, n in enumerate(dom) if n.startswith(f'RightHand{k}')]) for k in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb')}
    idx['Hand'] = np.array([i for i, n in enumerate(dom) if n == 'RightHand'])
    print('RING2 verts', {k: len(v) for k, v in idx.items()}, flush=True)
    def zmins():
        dg = bpy.context.evaluated_depsgraph_get(); e = body.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); mw = np.array(e.matrix_world)
        co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]; e.to_mesh_clear()
        return {k: float(co[v, 2].min()) for k, v in idx.items()}
    zmin = lambda k: zmins()[k]
    K2, K3 = 0.45, 0.25

    def fit(fold):
        """fit the hand to the wood: flat (fold False) or with the middle folded under (fold True); returns the
        wrist target (location, rotation) and the finger poses"""
        POSE = {'Index': [4, -3, 0], 'Middle': ([85, 100, 0] if fold else [4, -3, 0]), 'Ring': [4, -3, 0], 'Pinky': [5, -3, 0]}
        rest = {k: pose_finger(fing[k], d) for k, d in POSE.items()}
        pitches = [6.0 + 4 * i for i in range(10)] if fold else [2.0]
        for pitch in pitches:
            set_pitch(pitch)
            keys_ = ('Middle', 'Hand') if fold else ('Index', 'Middle', 'Ring', 'Pinky', 'Hand')
            for it in range(5):
                z_ = zmins(); dz = TABLE_Z + 0.0015 - min(z_[k] for k in keys_)
                tgt.location.z += dz; bpy.context.view_layer.update()
                if abs(dz) < 0.0008: break
            th = fing['Thumb']; TH = [0.0, 0.0, 0.0]
            for it in range(16):
                g_ = zmin('Thumb') - TABLE_Z
                if 0.002 <= g_ <= 0.008: break
                TH[0] += (3.0 if g_ > 0.008 else -3.0); TH[1] = TH[0] * 0.4; pose_finger(th, TH)
            rest['Thumb'] = [b.rotation_quaternion.copy() for b in th]
            for k in (('Index', 'Ring', 'Pinky') if fold else ('Index', 'Middle', 'Ring', 'Pinky')):
                lo_, hi_ = -10.0, 80.0
                for it in range(12):
                    m_ = (lo_ + hi_) / 2; POSE[k] = [m_, m_ * K2, 0]
                    rest[k] = pose_finger(fing[k], POSE[k])
                    g_ = zmin(k) - TABLE_Z
                    if g_ > 0.003: lo_ = m_
                    elif g_ < 0.0005: hi_ = m_
                    else: break
            z_ = zmins(); hg = z_['Hand'] - TABLE_Z
            print('RING2 fit fold' if fold else 'RING2 fit flat', 'pitch', pitch, 'heel gap mm', round(hg * 1000, 1),
                  {k: round((v - TABLE_Z) * 1000, 1) for k, v in z_.items()}, {k: round(v[0], 1) for k, v in POSE.items()}, flush=True)
            if not fold or hg < 0.004: break
        return (tgt.location.copy(), tgt.rotation_quaternion.copy(), {k: list(v) for k, v in rest.items()}, dict(POSE))

    A = fit(False)
    B = fit(True)
    RL = float(os.environ.get('RLIFT2', '75'))
    def lifted_from(S_):
        rest_, POSE_ = S_[2], S_[3]
        for k in fing:
            if k in rest_:
                for b, q_ in zip(fing[k], rest_[k]): b.rotation_quaternion = q_
        bpy.context.view_layer.update()
        return pose_finger(fing['Ring'], (POSE_['Ring'][0] - RL, 4, 0))
    tgt.location, tgt.rotation_quaternion = A[0], A[1]; bpy.context.view_layer.update(); LA = lifted_from(A)
    tgt.location, tgt.rotation_quaternion = B[0], B[1]; bpy.context.view_layer.update(); LB = lifted_from(B)
    ss = lambda u: (lambda c: c * c * (3 - 2 * c))(min(1.0, max(0.0, u)))
    def wave(t, pts):
        for (a_, va), (b_, vb) in zip(pts, pts[1:]):
            if a_ <= t <= b_: return va + (vb - va) * ss((t - a_) / (b_ - a_))
        return pts[0][1] if t < pts[0][0] else pts[-1][1]
    F0, F1 = AN['middle'][1] + 0.05, AN['folded'][1] + 0.10                 # the fold
    up1 = [(AN['lift'][0] - 0.05, 0.0), (AN['ring'][1] + 0.10, 1.0), (AN['finger1'][1] + 0.05, 1.0), (AN['middle'][0] + 0.05, 0.0)]
    up2 = [(AN['under'][0] - 0.05, 0.0), (AN['palm'][1] + 0.10, 1.0), (AN['probably'][0] + 0.30, 1.0), (AN['probably'][0] + 0.70, 0.0)]
    log = []
    for f in range(1, LAST + 1):
        t = F_(f); u = (t - F0) / (F1 - F0)
        wpalm = ss(u / 0.6); wmid = ss((u - 0.25) / 0.75)
        tgt.location = A[0].lerp(B[0], wpalm); tgt.rotation_quaternion = A[1].slerp(B[1], wpalm)
        for k in fing:
            for j, b in enumerate(fing[k]):
                qa = A[2][k][j] if k in A[2] else Quaternion(); qb = B[2][k][j] if k in B[2] else Quaternion()
                w_ = wmid if k == 'Middle' else wpalm
                q_ = qa.slerp(qb, w_)
                if k == 'Ring':
                    l1 = wave(t, up1); l2 = wave(t, up2)
                    if l1 > 0: q_ = q_.slerp(LA[j], l1)
                    if l2 > 0: q_ = q_.slerp(LB[j], l2)
                b.rotation_quaternion = q_
        bpy.context.view_layer.update()
        if 0 < u < 1.2 or f in (1, LAST):
            for it in range(3):                                              # nothing into the wood during the fold
                z_ = zmins(); lo = min(z_.values())
                if lo >= TABLE_Z + 0.0008: break
                tgt.location.z += TABLE_Z + 0.0012 - lo; bpy.context.view_layer.update()
            if 0 < u < 1.2: log.append((f, round((min(zmins().values()) - TABLE_Z) * 1000, 1)))
        tgt.keyframe_insert('location', frame=f); tgt.keyframe_insert('rotation_quaternion', frame=f)
        for bs in fing.values():
            for b in bs: b.keyframe_insert('rotation_quaternion', frame=f)
    print('RING2 fold min gap mm', log, flush=True)
    for o in (tgt,):
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    # face: Character Creator keys, a small strain while he tries, a puzzled brow at the end; blinks
    head = [body]
    def keys_on(nm, pts):
        kb = body.data.shape_keys.key_blocks.get(nm) if body.data.shape_keys else None
        if not kb: return
        for t_, v_ in pts: kb.value = v_; kb.keyframe_insert('value', frame=T(t_))
    s0, s1 = AN['lift'][0], AN['palm'][1]
    for nm in ('Brow_Drop_L', 'Brow_Drop_R', 'Eye_Squint_L', 'Eye_Squint_R'):
        keys_on(nm, [(s0, 0.0), (s0 + 0.35, 0.35), (s1, 0.35), (s1 + 0.4, 0.0)])
    for nm in ('Brow_Raise_Inner_L', 'Brow_Raise_Inner_R'):
        keys_on(nm, [(AN['probably'][0], 0.0), (AN['probably'][0] + 0.4, 0.35), (END, 0.35)])
    bl = [(0.0, 0.0)]
    for tb in (3.0, 7.4, 11.8, 15.6, 21.6): bl += [(tb - 0.085, 0.0), (tb, 1.0), (tb + 0.085, 0.0)]
    keys_on('Eye_Blink', bl)
    look = BS.level_head(arm, 'CC_Base_Head', (RNG[0] - 0.2, RNG[1] - 1.2), 'rng', z=0.9)
    for t, (yy, zz) in ((0.0, (RNG[1] - 5.0, 1.6)), (AN['and_'][0] - 0.2, (RNG[1] - 5.0, 1.6)), (AN['lift'][0] + 0.1, (RNG[1] - 1.0, 0.7)),
                        (AN['probably'][0] - 0.1, (RNG[1] - 1.0, 0.7)), (AN['probably'][0] + 0.4, (RNG[1] - 5.0, 1.6))):
        look.location = (RNG[0], yy, zz); look.keyframe_insert('location', frame=T(t))
    return dict(root=root, arm=arm, ms=ms, res=res, table=table)


def ring():
    if RING_CC: return ring_cc()
    """standing idle (CMU calm windows); his right hand rests flat on the table top the whole time: two-bone IK of the
    right arm onto a fixed spot on the table (a contact fix on top of the mocap, like the phone tap), the palm turned
    face down with the fingers pointing away from him. Fingers (allowed by hand): index, ring and little finger straight
    and flat, their pads on the wood; the middle finger folded under the palm (its middle knuckle on the wood, which
    lifts the palm about 2.5 cm); the thumb along the side. On "lift your ring finger" the ring finger strains up a few
    degrees and gives up (a real hand can't lift it)."""
    import rf_cast, rf_set
    root, arm, ms = rf_cast.load_ring_teen()
    table = rf_set.tall_table((TABLE[0], TABLE[1], 0.0), top_z=TABLE_Z)
    res = mocap.apply(arm, calm(END, k0=6), start_frame=1, at=RNG, heading=0.0)
    _ground(arm, res)
    sc = bpy.context.scene
    P_ = 'mixamorig:'; pb = arm.pose.bones
    fa, hb = pb[P_ + 'RightForeArm'], pb[P_ + 'RightHand']
    fing = {k: [pb[f'{P_}RightHand{k}{j}'] for j in (1, 2, 3) if f'{P_}RightHand{k}{j}' in pb] for k in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')}
    W = lambda b, tail=False: arm.matrix_world @ (b.tail if tail else b.head)
    sc.frame_set(T(2.0)); bpy.context.view_layer.update()
    # the hand's world turn now -> the turn with the palm face down and the fingers pointing away from him (-Y)
    Rh = (arm.matrix_world @ hb.matrix).to_3x3().normalized()
    mid0 = W(fing['Middle'][0]); h0 = W(hb)
    fdv = mid0 - h0; ip = W(fing['Index'][0]) - W(fing['Pinky'][0])
    pn = -fdv.cross(ip).normalized()                            # palm side (right hand)
    cur_fd = (fdv - pn * fdv.dot(pn)).normalized()
    down = Vector((0, 0, -1)); fwd = Vector((0.12, -1.0, 0.0)).normalized()
    q1 = pn.rotation_difference(down); fd1 = q1 @ cur_fd; fd1 = (fd1 - down * fd1.dot(down)).normalized()
    q = fd1.rotation_difference(fwd) @ q1
    Rd = q.to_matrix() @ Rh; Rd0 = Rd.copy()
    # the heel of the hand rests on the wood and the hand rises toward the knuckles (the folded middle finger holds
    # them up), as a real hand does in this trick: pitch the hand up by PITCH degrees about its side axis
    ax_ = fwd.cross(Vector((0, 0, 1))).normalized(); th_ = math.radians(float(os.environ.get('PITCH', '30')))
    qp = Quaternion(ax_, th_)
    if (qp @ fwd).z < 0: qp = Quaternion(ax_, -th_)
    Rd = qp.to_matrix() @ Rd
    lift = 0.024                                                # the folded middle finger under the palm
    pc = Vector((RNG[0] - 0.16, RNG[1] - 0.25, TABLE_Z + lift + 0.012))
    c_off = Rh.inverted() @ (fdv * 0.45)                         # wrist -> palm centre, in the hand's own frame
    wt = pc - Rd @ c_off
    tgt = C.link(bpy.data.objects.new('rng_wrist', None)); tgt.location = wt
    tgt.rotation_mode = 'QUATERNION'; tgt.rotation_quaternion = Rd.to_quaternion()
    sh = W(pb[P_ + 'RightArm'])
    pole = C.link(bpy.data.objects.new('rng_pole', None)); pole.location = sh + Vector((-0.45, 0.35, -0.45))
    ik = fa.constraints.new('IK'); ik.target = tgt; ik.pole_target = pole; ik.chain_count = 2; ik.use_tail = True
    ik.pole_angle = math.radians(float(os.environ.get('POLE_ANG', '-90')))
    cr = hb.constraints.new('COPY_ROTATION'); cr.target = tgt; cr.mix_mode = 'REPLACE'
    bpy.context.view_layer.update()
    # fingers (local turns, keyed; the hand's world turn is fixed by the constraint, so these are fixed too):
    # each joint straightened onto its parent's line in the palm plane, then curled toward the palm by POSE degrees
    act = arm.animation_data.action
    names = {b.name for bs in fing.values() for b in bs}
    for fc in [fc for fc in act.fcurves if any(f'"{n}"' in fc.data_path for n in names)]: act.fcurves.remove(fc)
    for bs in fing.values():
        for b in bs: b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = Quaternion(); b.location = (0, 0, 0)
    bpy.context.view_layer.update()
    Mh = (arm.matrix_world @ hb.matrix).to_3x3()
    def palm_side():
        f_ = W(fing['Middle'][0]) - W(hb); i_ = W(fing['Index'][0]) - W(fing['Pinky'][0]); return -f_.cross(i_).normalized()
    PN = palm_side(); FD = fwd
    print('RING palm normal', tuple(round(v, 2) for v in PN), flush=True)
    def pose_finger(bs, degs):
        out = []
        for j, b in enumerate(bs):
            b.rotation_quaternion = Quaternion(); bpy.context.view_layer.update()
            Mb = (arm.matrix_world @ b.matrix).to_3x3().normalized(); Mi = Mb.inverted()
            tgt_d = FD if j == 0 else (W(bs[j - 1], True) - W(bs[j - 1])).normalized()
            tgt_d = (tgt_d - PN * tgt_d.dot(PN)).normalized() if j == 0 else tgt_d
            qs = Vector((0, 1, 0)).rotation_difference((Mi @ tgt_d).normalized())
            # curl axis in the straightened local frame: turns local Y toward the palm side
            pn_l = (qs.inverted() @ (Mi @ PN)).normalized()
            ax = Vector((0, 1, 0)).cross(pn_l); ax = ax.normalized() if ax.length > 1e-6 else Vector((1, 0, 0))
            b.rotation_quaternion = qs @ Quaternion(ax, math.radians(degs[j])); bpy.context.view_layer.update()
            out.append(b.rotation_quaternion.copy())
        return out
    POSE = {'Index': [9, -8, -6], 'Middle': [float(x) for x in os.environ.get('MIDPOSE', '85,100,60').split(',')], 'Ring': [10, -8, -6], 'Pinky': [12, -6, -4]}
    rest = {k: pose_finger(fing[k], d) for k, d in POSE.items()}
    # fit onto the wood, measured on his skin: the folded middle finger's knuckle just touches the table (lifts the
    # palm), then index / ring / little finger tilt down at the base knuckle until their pads touch (0-3 mm)
    body = [o for o in ms if o.name.startswith('AvatarBody')][0]
    gn_ = {g.index: g.name for g in body.vertex_groups}
    dom = [gn_.get(max(v.groups, key=lambda g: g.weight).group, '') if v.groups else '' for v in body.data.vertices]
    import numpy as np
    idx = {k: np.array([i for i, n in enumerate(dom) if f'RightHand{k}' in n]) for k in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb')}
    idx['Hand'] = np.array([i for i, n in enumerate(dom) if n.endswith('RightHand')])
    def zmin(k):
        dg = bpy.context.evaluated_depsgraph_get(); e = body.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); mw = np.array(e.matrix_world)
        co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]; e.to_mesh_clear()
        return float(co[idx[k], 2].min())
    def set_pitch(deg):
        qp_ = Quaternion(ax_, math.radians(deg))
        if (qp_ @ fwd).z < 0: qp_ = Quaternion(ax_, -math.radians(deg))
        R_ = qp_.to_matrix() @ Rd0
        tgt.rotation_quaternion = R_.to_quaternion(); tgt.location = pc - R_ @ c_off; bpy.context.view_layer.update()
    # the heel of the hand and the wrist ON the wood (coordinator): raise the pitch until the heel touches as well as the
    # folded middle finger's knuckle
    for pitch in [float(os.environ.get('PITCH', '30')) + 4 * i for i in range(8)]:
        set_pitch(pitch)
        for it in range(4):
            dz = TABLE_Z + 0.0015 - min(zmin('Middle'), zmin('Hand'))
            tgt.location.z += dz; bpy.context.view_layer.update()
            if abs(dz) < 0.0008: break
        th = fing['Thumb']; TH = [0.0, 0.0, 0.0]
        for it in range(16):                                 # the thumb lies along the side, just above the wood
            g_ = zmin('Thumb') - TABLE_Z
            if 0.002 <= g_ <= 0.008: break
            TH[0] += (3.0 if g_ > 0.008 else -3.0); TH[1] = TH[0] * 0.4; pose_finger(th, TH)
        for k in ('Index', 'Ring', 'Pinky'):
            lo_, hi_ = -10.0, 75.0
            for it in range(12):
                m_ = (lo_ + hi_) / 2; POSE[k] = [m_, m_ * float(os.environ.get('K2', '0.45')), m_ * float(os.environ.get('K3', '0.25'))]
                rest[k] = pose_finger(fing[k], POSE[k])
                g_ = zmin(k) - TABLE_Z
                if g_ > 0.003: lo_ = POSE[k][0]
                elif g_ < 0.0005: hi_ = POSE[k][0]
                else: break

        hg = zmin('Hand') - TABLE_Z
        print('RING pitch', pitch, 'heel gap mm', round(hg * 1000, 1), flush=True)
        if hg < 0.004: break
    print('RING fit: wrist up', round(tgt.location.z, 4), 'base knuckles', {k: round(v[0], 1) for k, v in POSE.items()},
          'gaps mm', {k: round((zmin(k) - TABLE_Z) * 1000, 1) for k in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb', 'Hand')}, flush=True)
    RL = float(os.environ.get('RLIFT', '100'))
    lifted = pose_finger(fing['Ring'], (POSE['Ring'][0] - RL, 6, 3))   # Solo: he lifts it clearly, straight up off the wood
    rest['Ring'] = pose_finger(fing['Ring'], POSE['Ring'])
    ring_up = [(AN['lift'][0] - 0.05, 0.0), (AN['ring'][1] + 0.10, 1.0), (AN['palm'][1] + 0.25, 1.0), (AN['probably'][0] + 0.30, 0.0)]   # up and held through 'palm'
    for f in sorted(set([1, LAST] + [T(t) for t, _ in ring_up])):
        t = F_(f); w = 0.0
        for (a_, va), (b_, vb) in zip(ring_up, ring_up[1:]):
            if a_ <= t <= b_: u = (t - a_) / (b_ - a_); w = va + (vb - va) * (u * u * (3 - 2 * u))
        for k in POSE:
            for j, b in enumerate(fing[k]):
                q_ = rest[k][j] if k != 'Ring' else rest[k][j].slerp(lifted[j], w)
                b.rotation_quaternion = q_; b.keyframe_insert('rotation_quaternion', frame=f)
    for b in fing['Thumb']: b.keyframe_insert('rotation_quaternion', frame=1); b.keyframe_insert('rotation_quaternion', frame=LAST)
    bpy.context.view_layer.update()
    log = []
    for f in range(1, LAST + 1, 60):
        sc.frame_set(f); bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        log.append((f, round((W(hb) - tgt.matrix_world.translation).length * 1000, 1)))
    print('RING hand IK (frame, wrist miss mm):', log, flush=True)
    # face: strain on the ring finger (brows down, lips pressed), then he gives up with a small puzzled look
    head = [o for o in ms if o.name.startswith('AvatarHead')]
    s0, s1 = AN['lift'][0], AN['palm'][1]
    ef = [(s0, 0.0), (s0 + 0.35, 0.45), (s1, 0.45), (s1 + 0.4, 0.0)]
    for nm in ('browDownLeft', 'browDownRight', 'mouthPressLeft', 'mouthPressRight', 'eyeSquintLeft', 'eyeSquintRight'):
        _keys_on(head, nm, ef)
    pz = [(AN['probably'][0], 0.0), (AN['probably'][0] + 0.4, 0.35), (END, 0.35)]
    for nm in ('browInnerUp',): _keys_on(head, nm, pz)
    bl = [(0.0, 0.0)]
    for tb in (3.0, 7.4, 11.8, 15.6, 21.6):
        bl += [(tb - 0.085, 0.0), (tb, 1.0), (tb + 0.085, 0.0)]
    lash = [o for o in ms if o.name.startswith('AvatarEyelashes')]
    for nm in ('eyeBlinkLeft', 'eyeBlinkRight'): _keys_on(head + lash, nm, bl)
    _ease(head + lash)
    # he looks down at his hand while he tries, then up at the camera for "aren't human"
    look = BS.level_head(arm, 'mixamorig:Head', (RNG[0] - 0.2, RNG[1] - 1.2), 'rng', z=0.9)
    for t, (yy, zz) in ((0.0, (RNG[1] - 5.0, 1.6)), (AN['and_'][0] - 0.2, (RNG[1] - 5.0, 1.6)), (AN['lift'][0] + 0.1, (RNG[1] - 1.0, 0.7)),
                        (AN['probably'][0] - 0.1, (RNG[1] - 1.0, 0.7)), (AN['probably'][0] + 0.4, (RNG[1] - 5.0, 1.6))):
        look.location = (RNG[0], yy, zz); look.keyframe_insert('location', frame=T(t))
    return dict(root=root, arm=arm, ms=ms, res=res, table=table)


def number(text, at, size, z0, z1, t_in, t_out, cam, name):
    import sm_scene
    old = sm_scene.T
    try:
        sm_scene.T = T
        return sm_scene.number(text, at, size, z0, z1, t_in, t_out, cam, name)
    finally:
        sm_scene.T = old
