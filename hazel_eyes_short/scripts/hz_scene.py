"""hazel_eyes_short - who stands where and what they do. Times are VOICE time (hz_words.json), from word anchors.
  the hazel-eyed red-haired woman  HAZEL, at the front of a row of 20 standing in the square, facing -Y (the low sun)
  the row of 20                    from her, receding back and to the right (ROW_DIR), 0.8 m apart; the teen boy is next
                                   to her (k = 1), the other 18 are crowd models with calm lively idles
  the crowd (1,380 more = 1,400)   fills the square behind the row (y 3..21)
  her phone                        comes up in her left hand before "subscribed"; her right index taps Subscribe
  the teen boy                     wears a swimmer's nose clip; he hums (lips pressed, eyes half closed) from "hum"
Everyone faces south (-Y): the low sun is behind the camera for the front shots."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'hazel_eyes_short/scripts', REPO + 'six_million_short/scripts', REPO + 'blue_eyes_short/scripts',
                REPO + 'one_in_a_million_short/scripts', REPO + 'mocap', REPO + 'assets/characters/cc_cast']
import om_common as C, mocap, mixseq
import be_scene as BS                       # helpers only (idle pieces, knees, faces)

FPS = 24
WORDS = json.load(open(REPO + 'hazel_eyes_short/hz_words.json'))


def word(w, n=1):
    k = 0
    for a, b, x in WORDS:
        if x.strip('.,!?').lower() == w:
            k += 1
            if k == n: return a, b
    raise KeyError((w, n))


AN = dict(hazel=word('hazel'), eyes=word('eyes'), one1=word('one', 1), twenty=word('twenty'),
          red=word('red'), hair=word('hair'), one2=word('one', 2), fourteen=word('fourteen'), hundred=word('hundred'),
          if3=word('if', 3), subscribed=word('subscribed'), channel=word('channel'), one3=word('one', 3), six=word('six'),
          million=word('million'), and_=word('and'), hum=word('hum'), nose=word('nose'), pinched=word('pinched'),
          not_=word('not'), human=word('human'))
VOICE_END = WORDS[-1][1]
END = VOICE_END + 1.6                      # the picture keeps moving after the voice ends
LAST = int(round(END * FPS)) + 1


def T(t): return int(round(t * FPS)) + 1


def F_(f): return (f - 1) / FPS


HAZEL = (0.0, -6.0)
ROW_DIR = Vector((0.94, 0.34)).normalized()
ROW_GAP = 0.80
ROW = [(HAZEL[0] + ROW_DIR.x * ROW_GAP * k, HAZEL[1] + ROW_DIR.y * ROW_GAP * k) for k in range(20)]
TEEN = ROW[1]
TAP = AN['subscribed'][0] + 0.40            # right index on the button inside "subscribed"; the button turns grey
HUM = AN['hum'][0]
# the calm windows of idle_standing (CMU 111_28), measured on her rig: head upright and steady, hands by her sides.
# (idle_still droops the head sideways 5-8 s in; idle_standing lifts the arms 3.5-6 s and 9-13 s in)
CALM = [(0.2, 3.3), (6.4, 8.2), (0.6, 3.1), (6.5, 8.1), (0.3, 3.3), (6.4, 8.2), (0.5, 3.2), (6.6, 8.1)]


def calm_idle(total, seq=None, k0=0):
    """a standing idle made only of the calm windows, chained with 0.5 s blends, EXACTLY `total` seconds long (the last
    window is cut short), so whatever follows it starts on time"""
    seq = seq or mocap.Sequence(fps=FPS); t = 0.0; i = 0
    while t < total - 1e-3:
        a, b = CALM[(i + k0) % len(CALM)]
        bl = 0.0 if i == 0 else 0.5
        left = total - t + bl                       # clip seconds still needed (a blend overlaps the previous piece)
        if b - a > left: b = a + max(left, 0.9)
        seq.add('idle_standing', start=a, end=b, blend=bl)
        t += (b - a) - bl; i += 1
    return seq, t


# ------------------------------------------------------------------ the woman (hazel eyes, red hair) with her phone
def woman():
    import hz_cast, om_fix
    rig, body = hz_cast.load_woman(height=1.68, name='Hazel')
    tu = TAP - 1.55                                  # the phone comes up 1.55 s before the tap
    A, ta = calm_idle(tu); Lg, tl = calm_idle(tu)
    A.add('look_at_device', start=0.0, end=8.2, blend=0.6, hold=4.0)
    Lg.add('idle_standing', start=0.0, end=8.2, blend=0.6, hold=4.0)   # only its legs are used (calm standing)
    res = mocap.apply(rig, mixseq.MixSeq(Lg, A, mixseq.UPPER), start_frame=1, at=HAZEL, heading=0.0)
    om_fix.dejitter(res, 1.0); BS.fix_knees(res)
    om_fix.ground(rig, res, tol=0.004)
    bl = body[0]
    # relaxed lids and no blink while the camera is on her eye; smooth blinks after
    h = 0.085
    lid = [(0.0, 0.12), (1.9, 0.12), (2.2, 0.0)]
    pts = list(lid)
    for tb in (2.9, 6.5, 9.0, 12.4, 14.6):
        pts += [(tb - h, 0.0), (tb, 1.0), (tb + h, 0.0)]
    pts.sort()
    BS.rb_face(bl, {'AK_09_EyeBlinkLeft': pts, 'AK_10_EyeBlinkRight': pts,
                    'AK_19_EyeSquintLeft': [(t, v * 1.3) for t, v in lid], 'AK_20_EyeSquintRight': [(t, v * 1.3) for t, v in lid]})
    return dict(arm=rig, ms=body, res=res)


def woman_phone(W):
    """her phone: portrait, Solo's own channel page on the screen (six_million_short textures: Solo's exception to the
    no-text rule); left hand holds it (fingers curl until they touch), right index taps Subscribe; it turns grey"""
    import om_phone as P
    arm = W['arm']
    P.PW, P.PH = 0.074, 0.074 - 0.007 + 0.012 + (0.074 - 0.007) * (2340 / 1080 - 1)
    P.BUTTON_UV = (0.2653, 0.5968)
    phone, scr, mat = P.make_phone('hazel_phone')
    tex = REPO + 'six_million_short/textures/'
    imgs = [n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE']
    imgs[0].image = bpy.data.images.load(tex + 'sm_phone_before.png', check_existing=True)
    imgs[1].image = bpy.data.images.load(tex + 'sm_phone_after.png', check_existing=True)
    for n in imgs: n.interpolation = 'Cubic'
    fa = T(TAP - 0.8)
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
    return dict(phone=phone, screen=scr, button=tgt)


# ------------------------------------------------------------------ the teen boy with the nose clip, humming
def teen():
    import hz_cast, om_fix
    root, arm, ms = hz_cast.load_teen(1.75, 'Teen')
    clip = hz_cast.nose_clip(arm, ms)                 # built in his rest pose, carried by the head bone
    seq, _ = calm_idle(END, k0=1)
    res = mocap.apply(arm, seq, start_frame=1, at=TEEN, heading=0.0)
    om_fix.dejitter(res, 1.2); BS.fix_knees(res)
    mocap.fix_floor(arm, res, tol=0.008)
    BS.level_head(arm, 'mixamorig:Head', (TEEN[0], TEEN[1] - 5.0), 'teen', z=1.60)
    head = [o for o in ms if o.name.startswith('AvatarHead')][0]
    lash = [o for o in ms if o.name.startswith('AvatarEyelashes')]
    def key(objs, name, pts_):
        for o in objs:
            kb = o.data.shape_keys.key_blocks if o.data.shape_keys else {}
            if name not in kb: continue
            for t, v in pts_: kb[name].value = v; kb[name].keyframe_insert('value', frame=T(t))
    hm0, hm1 = HUM - 0.25, HUM + 0.05
    # humming with his nose clipped: lips pressed together, cheeks a touch full, eyes half closed, brows up a little
    key([head], 'mouthClose', [(0.0, 0.0), (hm0, 0.0), (hm1, 0.25)])
    key([head], 'mouthPressLeft', [(0.0, 0.0), (hm0, 0.0), (hm1, 0.35)])
    key([head], 'mouthPressRight', [(0.0, 0.0), (hm0, 0.0), (hm1, 0.35)])
    key([head], 'cheekPuff', [(0.0, 0.0), (hm0, 0.0), (hm1 + 0.15, 0.12)])
    half = [(0.0, 0.0), (hm0, 0.0), (hm1 + 0.2, 0.35)]
    key([head] + lash, 'eyeBlinkLeft', half); key([head] + lash, 'eyeBlinkRight', half)
    key([head] + lash, 'browInnerUp', [(0.0, 0.0), (hm0, 0.0), (hm1 + 0.2, 0.25)])
    # blinks before the hum (smooth, ~4 frames)
    bl = [(0.0, 0.0)]
    for tb in (1.4, 4.9, 8.3):
        bl += [(tb - 0.085, 0.0), (tb, 1.0), (tb + 0.085, 0.0)]
    key([head] + lash, 'eyeBlinkLeft', bl); key([head] + lash, 'eyeBlinkRight', bl)
    for o in [head] + lash:
        if o.data.shape_keys and o.data.shape_keys.animation_data:
            for fc in o.data.shape_keys.animation_data.action.fcurves:
                fc.keyframe_points.sort() if hasattr(fc.keyframe_points, 'sort') else None
                for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'
    return dict(root=root, arm=arm, ms=ms + [clip] + list(clip.children), res=res, clip=clip, head=head)


# ------------------------------------------------------------------ the other 18 in the row
def row_people(fixed):
    import om_crowd as CR
    CR.MEDIUM = ['idle_standing', 'look_at_device', 'shrug_2']
    kinds = ['girl', 'teen', 'blonde']
    spots = [(kinds[i % 3], ROW[k], [8.0, -6.0, 5.0, -9.0][i % 4]) for i, k in enumerate(range(2, 20))]
    out, placed = CR.lively_near(spots, LAST, fixed=fixed, seed=41)
    return out, placed


# the 3D numbers: sm_scene.number (chunky yellow 3D words, dark rim, turned to the camera), re-timed to this voice
def number(text, at, size, z0, z1, t_in, t_out, cam, name):
    import sm_scene
    old = sm_scene.T
    try:
        sm_scene.T = T
        return sm_scene.number(text, at, size, z0, z1, t_in, t_out, cam, name)
    finally:
        sm_scene.T = old
