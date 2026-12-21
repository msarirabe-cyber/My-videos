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
import bpy, sys, os, math, json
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


# ------------------------------------------------------------------ 4 blonde Jake waves his six-fingered right hand
def six():
    import re_cast
    arm, ms = re_cast.load_blonde_jake('Six')
    BS._under_shirt(ms)
    finger = re_cast.six_finger(arm, ms, 'R')
    seq = calm(WAVE, k0=3)
    seq.add('wave_hello', start=0.0, end=1.55, blend=0.45)
    seq.add('wave_hello', start=0.35, end=1.55, blend=0.35)
    seq.add('wave_hello', start=0.35, end=2.5, blend=0.35)
    rest = END - (WAVE + 1.55 + 0.85 + 1.8)
    seq.add('idle_standing', start=0.5, end=0.5 + max(rest, 1.0) + 0.5, blend=0.5)
    res = mocap.apply(arm, seq, start_frame=1, at=SIX, heading=0.0)
    _ground(arm, res)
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
    # hand pushing on the left elbow; the reach at real speed, then its hold played a little slower (5 s)
    seq.add('stretching_long', start=60.9, end=62.0, blend=0.5)
    seq.add('stretching_long', start=62.0, end=65.0, blend=0.0, speed=0.6, hold=0.6)
    # her head and neck: the same clip while she reaches (she looks down), then from a standing idle (head up, to the
    # camera) for "you are extremely rare" - same timing, only Neck/Head taken from it
    t2 = REACH + 0.6; up = AN['palm'][1] + 0.25; total = t2 + 5.0 + 0.6
    hd = calm(REACH, k0=6)
    hd.add('stretching_long', start=60.9, end=62.0, blend=0.5)
    hd.add('stretching_long', start=62.0, end=62.0 + (up - t2) * 0.6, blend=0.0, speed=0.6)
    hd.add('idle_standing', start=0.6, end=0.6 + (total - up) + 0.5, blend=0.5)
    res = mocap.apply(rig, mixseq.MixSeq(seq, hd, lambda nm: 'Neck' in nm or nm == 'Head'), start_frame=1, at=REA, heading=0.0)
    _ground(rig, res, rb=True)
    bl = body[0] if isinstance(body, list) else body
    h = 0.085; r0 = REACH + 0.3; r1 = AN['palm'][1]
    b = [(0.0, 0.0), (2.2 - h, 0.0), (2.2, 1.0), (2.2 + h, 0.0), (7.9 - h, 0.0), (7.9, 1.0), (7.9 + h, 0.0),
         (13.1 - h, 0.0), (13.1, 1.0), (13.1 + h, 0.0)]
    # effort while she reaches (brows down, eyes narrowed, lips pressed), then a small proud smile on "extremely rare"
    ef = [(r0, 0.0), (r0 + 0.4, 0.45), (r1, 0.45), (r1 + 0.35, 0.0)]
    sm = [(r1, 0.0), (r1 + 0.4, 0.35), (END, 0.35)]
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
