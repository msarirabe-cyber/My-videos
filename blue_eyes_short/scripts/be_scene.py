"""blue_eyes_short - who stands where and what they do. Times are VOICE time (be_words.json), all taken from word
anchors (AN) so the whole video re-times itself when the real voice replaces the temporary timing.
  Jake (blue eyes)         JAKE, in the row of 10 (y -5), facing -Y, the only one in the sunlight
  the green-eyed woman     GREEN, front edge of the crowd of 50 (east side of the square)
  the blonde subscriber (a woman) BLONDE, front edge of the crowd of 100 (west side of the square)
  the huge crowd           the plaza north of the square (be_set.PLAZA)"""
import os
import bpy, sys, math, os, json
from mathutils import Vector
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'blue_eyes_short/scripts', REPO + 'one_in_a_million_short/scripts', REPO + 'gorilla_short/scripts',
                REPO + 'mocap']
import om_common as C, mocap, mixseq

FPS = 24
WORDS = json.load(open(REPO + 'blue_eyes_short/be_words.json'))


def word(w, n=1):
    """(start, end) of the n-th occurrence of word w (punctuation ignored)"""
    k = 0
    for a, b, x in WORDS:
        if x.strip('.,!?').lower() == w:
            k += 1
            if k == n: return a, b
    raise KeyError((w, n))


AN = dict(
    eyes1=word('eyes', 1), one1=word('one', 1), ten=word('ten'),
    but1=word('but', 1), green=word('green'), eyes2=word('eyes', 2), one2=word('one', 2), fifty=word('fifty'),
    if3=word('if', 3), blonde=word('blonde'), blue2=word('blue', 2), eyes3=word('eyes', 3), like=word('like'),
    subscriber=word('subscriber'), one3=word('one', 3), hundred=word('hundred'),
    but2=word('but', 2), subscribed=word('subscribed'), channel=word('channel'), one4=word('one', 4), million=word('million'),
)
VOICE_END = WORDS[-1][1]
END = VOICE_END + 1.5                      # the picture keeps moving 1.5 s after the voice ends
LAST = int(round(END * FPS)) + 1


def T(t): return int(round(t * FPS)) + 1


def F_(f): return (f - 1) / FPS


JAKE = (0.0, -5.0)
GREEN = (7.2, 3.4)                          # front edge of the crowd of 50 (centre ~ (7.5, 6.3))
BLONDE = (-7.4, 3.5)                        # front edge of the crowd of 100 (centre ~ (-7.4, 7.9))
B = 'CC_Base_'

# who glows on "one in ..." (warm outline, in compose), and the comment card (Solo's screenshot) on "like this subscriber"
GLOWS = [(AN['one1'][0], AN['ten'][1] + 0.15, 'jake'), (AN['one2'][0], AN['fifty'][1] + 0.15, 'green'),
         (AN['one3'][0], AN['hundred'][1] + 0.15, 'blonde')]
COMMENT = (AN['like'][0] - 0.05, AN['subscriber'][1] + 0.25)


# ------------------------------------------------------------------ helpers
def _idle_pieces(clip, total, offset=1.0, piece=4.5, blend=0.4):
    b = mocap.load_clip(clip); L = (len(b.local) - 1) * b.frame_time
    seq = mocap.Sequence(fps=FPS); t = 0.0; i = 0
    while t < total + 0.5:
        st = (offset + 2.9 * i) % max(0.1, L - piece - 0.2)
        seq.add(clip, start=st, end=st + piece, blend=0.0 if i == 0 else blend)
        t += piece - (0 if i == 0 else blend); i += 1
    return seq


def level_head(arm, head, fwd, name, track_axis='TRACK_Z', up_axis='TRACK_Y', z=1.62, influence=0.85):
    """head looks at a point ahead (Damped Track) and its sideways tilt is taken out (Locked Track to an up point)"""
    pb = arm.pose.bones[head]
    hx, hy = fwd[0], fwd[1]
    e = C.link(bpy.data.objects.new(name + '_look', None)); e.location = (hx, hy, z)
    c = pb.constraints.new('DAMPED_TRACK'); c.target = e; c.track_axis = track_axis; c.influence = influence; c.name = 'look'
    up = C.link(bpy.data.objects.new(name + '_up', None))
    hd = arm.matrix_world @ pb.head; up.location = (hd.x, hd.y, hd.z + 4.0)
    r = pb.constraints.new('LOCKED_TRACK'); r.target = up; r.lock_axis = 'LOCK_' + track_axis[-1]; r.track_axis = up_axis
    r.influence = 0.8; r.name = 'level'
    return e


def cc_face(ms, keys):
    body = next(m for m in ms if m.name.startswith(B + 'Body'))
    kb = body.data.shape_keys.key_blocks
    for name, pts in keys.items():
        if name not in kb: print('NO KEY', name); continue
        for t, v in pts:
            kb[name].value = v; kb[name].keyframe_insert('value', frame=T(t))
        for fc in body.data.shape_keys.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'


def blinks(times, dur=0.17):
    """Eye_Blink keys: closed at the middle of each blink (about 4 frames)"""
    pts = [(0.0, 0.0)]
    for t in times: pts += [(t - dur / 2, 0.0), (t, 1.0), (t + dur / 2, 0.0)]
    return pts


def _under_shirt(ms):
    """om_kiss.hide_under_shirt (skin under the shirt hidden), with its mask moved right after the armature
    (the old operator call there fails on a second copy of Jake)"""
    import om_kiss
    real = bpy.ops.object.modifier_move_up
    class _No:
        def __call__(self, *a, **k): raise StopIteration
    body = next(m for m in ms if m.name.startswith(B + 'Body'))
    try:
        bpy.ops.object.modifier_move_up = _No()
    except Exception:
        pass
    try:
        om_kiss.hide_under_shirt(ms)
    except (StopIteration, ValueError):
        pass
    md = body.modifiers.get('OM_hide_under_shirt')
    ia = next(i for i, m in enumerate(body.modifiers) if m.type == 'ARMATURE')
    body.modifiers.move(body.modifiers.find(md.name), ia + 1)
    print('UNDER SHIRT', body.name, [m.name for m in body.modifiers], flush=True)


# ------------------------------------------------------------------ Jake (blue eyes) and the blonde subscriber
def jake():
    import be_cast, om_fix
    arm, ms = be_cast.load_jake('Jake', blonde=False)
    _under_shirt(ms)
    seq = _idle_pieces('idle_still', END, offset=1.0)
    res = mocap.apply(arm, seq, start_frame=1, at=JAKE, heading=0.0)
    om_fix.dejitter(res, 1.2)
    mocap.fix_floor(arm, res, tol=0.008)
    level_head(arm, B + 'Head', (JAKE[0], JAKE[1] - 5.0), 'jake')
    # eyes open and still through "blue eyes" (the close-up); a smile on "one in ten"
    cc_face(ms, {'Eye_Blink': blinks([2.95, 6.4, 10.2, 13.9]),
                 'Mouth_Smile': [(AN['one1'][0] - 0.1, 0.0), (AN['one1'][0] + 0.3, 0.3), (AN['ten'][1] + 0.3, 0.3), (AN['ten'][1] + 0.7, 0.0)]})
    return dict(arm=arm, ms=ms, res=res)


def rb_face(body, keys):
    """key Rocketbox (ARKit-style AK_) shape keys: keys = {name: [(t, v), ...]}"""
    kb = body.data.shape_keys.key_blocks
    for name, pts in keys.items():
        if name not in kb: print('NO KEY', name); continue
        for t, v in pts: kb[name].value = v; kb[name].keyframe_insert('value', frame=T(t))


def fix_knees(res):
    """CLAUDE.md 10.2: a standing idle can lock a knee a few degrees backwards. Mirror any backwards knee to the
    front (same hip and ankle, so the foot stays planted and keeps its world rotation)."""
    import numpy as np
    T = res.T; M = res.M.copy(); P = mocap.target_fk(T, M, res.hips); n = 0
    fwd = np.cross(P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']], np.array([0, 0, 1.0]))
    fwd[:, 2] = 0; fwd /= np.linalg.norm(fwd, axis=-1, keepdims=True) + 1e-9
    side = np.cross(fwd, np.array([0, 0, 1.0]))
    for s in ('Left', 'Right'):
        iu, il, ia = T.map[s + 'UpLeg'], T.map[s + 'Leg'], T.map[s + 'Foot']
        hp, kn, an = P[:, iu], P[:, il], P[:, ia]
        u, v = kn - hp, an - kn
        bad = (-(np.cross(u, v) * side).sum(-1)) < 0
        if not bad.any(): continue
        n += int(bad.sum())
        pole = (hp + an) / 2 + fwd * 1.0
        nk, na = mocap.two_bone_ik(hp, kn, an, an, pole)
        R1 = mocap.swing(kn - hp, nk - hp)
        kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp); an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
        R2 = mocap.swing(an1 - kn1, na - kn1)
        M[bad, iu] = (R1 @ M[:, iu])[bad]; M[bad, il] = (R2 @ R1 @ M[:, il])[bad]
    res.M = M; mocap.write_action(T, res.M, res.hips, res.frames[0], res.action.name)
    print('KNEES mirrored', n, 'leg-frames', flush=True)


def subscriber():
    """the blonde, pale, light-blue-eyed subscriber (a woman: Rocketbox Female_Adult_04 + POMIYA daisy hair, blonder)"""
    import be_cast, om_fix
    rig, body, H = be_cast.load_subscriber()
    seq = _idle_pieces('idle_standing', END, offset=2.2)
    res = mocap.apply(rig, seq, start_frame=1, at=BLONDE, heading=0.0)
    om_fix.dejitter(res, 1.0); fix_knees(res)
    om_fix.ground(rig, res, tol=0.004)
    # relaxed lids (her eyes are aimed up into the lens in the close-up, which showed white all round the iris) and
    # a soft smile from "blonde hair" on: friendly, not startled
    t0, t1 = AN['if3'][0], AN['hundred'][1] + 0.6; lid = 0.22; tb = AN['subscriber'][1] + 0.25; h = 0.085
    b = [(0.0, 0.0), (1.8 - h, 0.0), (1.8, 1.0), (1.8 + h, 0.0), (t0 - 0.3, 0.0), (t0, lid), (tb - h, lid), (tb, 1.0), (tb + h, lid),
         (t1, lid), (t1 + 0.3, 0.0), (13.0 - h, 0.0), (13.0, 1.0), (13.0 + h, 0.0)]
    sq = [(t0 - 0.3, 0.0), (t0, 0.3), (t1, 0.3), (t1 + 0.3, 0.0)]
    sm = [(t0 - 0.3, 0.0), (t0 + 0.2, 0.22), (AN['like'][0], 0.22), (AN['like'][0] + 0.35, 0.45), (AN['hundred'][1] + 0.3, 0.45), (AN['hundred'][1] + 0.8, 0.0)]
    rb_face(body[0], {'AK_09_EyeBlinkLeft': b, 'AK_10_EyeBlinkRight': b, 'AK_19_EyeSquintLeft': sq, 'AK_20_EyeSquintRight': sq,
                      'AK_44_MouthSmileLeft': sm, 'AK_45_MouthSmileRight': sm})
    return dict(arm=rig, ms=list(body) + [H['scalp']] + list(H['hair']), body=body[0], hair=[H['scalp']] + list(H['hair']), res=res)


# ------------------------------------------------------------------ the green-eyed woman
def green_woman():
    import be_cast, om_fix
    rig, body = be_cast.load_green_woman()
    seq = _idle_pieces('idle_standing', END, offset=3.0)
    res = mocap.apply(rig, seq, start_frame=1, at=GREEN, heading=0.0)
    om_fix.dejitter(res, 1.0); fix_knees(res)
    om_fix.ground(rig, res, tol=0.004)
    bl = body[0] if isinstance(body, list) else body
    # relaxed lids and a hint of a smile for her close-up (wide-open lids read startled when the eyes look into the lens)
    t0, t1 = AN['but1'][0], AN['fifty'][1] + 0.4
    lid = [(t0 - 0.3, 0.0), (t0, 0.18), (t1, 0.18), (t1 + 0.3, 0.0)]
    rb_face(bl, {'AK_09_EyeBlinkLeft': lid, 'AK_10_EyeBlinkRight': lid,
                 'AK_19_EyeSquintLeft': [(p[0], p[1] * 1.4) for p in lid], 'AK_20_EyeSquintRight': [(p[0], p[1] * 1.4) for p in lid],
                 'AK_44_MouthSmileLeft': [(p[0], p[1] * 1.3) for p in lid], 'AK_45_MouthSmileRight': [(p[0], p[1] * 1.3) for p in lid]})
    return dict(arm=rig, ms=body if isinstance(body, list) else [body], res=res)


C50 = (7.5, 6.3); C100 = (-7.4, 7.9)


# ------------------------------------------------------------------ the row of 10 (Jake + 9)
ROW = [('teen', (-4.4, -5.0)), ('girl', (-3.3, -5.05)), ('blonde', (-2.2, -4.95)), ('teen', (-1.1, -5.05)),
       ('girl', (1.1, -5.0)), ('teen', (2.2, -5.05)), ('blonde', (3.3, -4.95)), ('teen', (4.4, -5.0)), ('girl', (5.5, -5.05))]
TURN = [12.0, -10.0, 10.0, -12.0, 12.0, -10.0, 10.0, -12.0, 8.0]


def row(frames, jake_arm):
    import om_crowd as CR
    # no phone clips in the row: with no phone in their hands the girl's 'look_at_device' tipped her head to one side
    CR.MEDIUM = ['shrug_2', 'idle_standing', 'idle_still']
    fixed = [CR.cc_tracks(jake_arm, frames)]
    out, placed = CR.lively_near([(k, p, TURN[i]) for i, (k, p) in enumerate(ROW)], frames, fixed=fixed)
    return out, placed


# ------------------------------------------------------------------ the guy who subscribes (Solo, Dec 16)
# "show one guy subscribe and then zoom out to 11 million": a young man in the plaza crowd (teen boy model, CC BY) looks at
# his phone (left hand) and taps the big red subscribe button with his right index on "this channel"; the screen is
# Solo's Slimey Films channel page (their logo). He faces north, so the camera comes in over his right shoulder.
PG = [-4.0, 46.0]                           # chosen in be_build (a sunlit spot near the plaza's south edge if there is one)
PG_HEAD = 180.0
TAP = AN['channel'][0] + 0.15               # finger on the button during "channel"; the button turns grey


def thumb_hold(arm, P, spec):
    """left thumb along the phone's side edge: swing the thumb in toward the phone about the palm normal (a deg,
    sign s), then bend its two outer joints (b, c deg)"""
    import math
    from mathutils import Matrix
    a, sg, b, c = [float(x) for x in spec.split(',')]
    W = arm.matrix_world
    _, fwd, across, nrm = P._hand_frame(arm, 'Left')
    t1 = arm.pose.bones['LeftHandThumb1']; t1.rotation_mode = 'QUATERNION'
    bm = W @ t1.matrix; hw = bm.translation
    R = Matrix.Rotation(math.radians(a), 4, nrm * sg)
    t1.matrix = W.inverted() @ (Matrix.Translation(hw) @ R @ Matrix.Translation(-hw) @ bm)
    bpy.context.view_layer.update()
    P.curl(arm, 'Left', 'Thumb', (0, b, c), P.CURL_SIGN)


def phone_guy():
    import om_crowd as CR, om_phone as P, om_fix
    root, arm, meshes = CR.load_teen(1.78)
    for b in arm.data.bones:                       # om_phone uses bare Mixamo names; renaming also renames vertex groups
        if b.name.startswith('mixamorig:'): b.name = b.name[10:]
    for o in meshes:                         # his own plain colours (not the crowd's random tint): teal top, dark jeans
        mn = o.data.materials[0].name.split('.')[0] if o.data.materials else ''
        if mn.startswith('crowd_top') or mn.startswith('crowd_pants'):
            m = bpy.data.materials.new('guy_' + mn); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
            b.inputs['Base Color'].default_value = (0.03, 0.30, 0.36, 1) if 'top' in mn else (0.05, 0.06, 0.10, 1)
            b.inputs['Roughness'].default_value = 0.8; o.data.materials[0] = m
    A = mocap.Sequence(fps=FPS); Lg = mocap.Sequence(fps=FPS)
    tu = TAP - 2.0                           # phone comes up 2 s before the tap (camera arrives about 1 s before it)
    A.add('idle_standing', start=2.0, end=2.0 + tu, blend=0.0)
    A.add('look_at_device', start=0.0, end=8.2, blend=0.6, hold=4.0)
    Lg.add('idle_standing', start=2.0, end=2.0 + tu, blend=0.0)
    Lg.add('idle_still', start=1.0, end=9.2, blend=0.6, hold=4.0)
    res = mocap.apply(arm, mixseq.MixSeq(Lg, A, mixseq.UPPER), start_frame=1, at=tuple(PG), heading=PG_HEAD)
    om_fix.dejitter(res, 1.0); fix_knees(res)
    om_fix.ground(arm, res, tol=0.004)
    # the phone with Solo's channel page
    P.BUTTON_UV = (0.5, 1 - 800 / 1500)
    phone, scr, mat = P.make_phone('guy_phone')
    tex = REPO + 'blue_eyes_short/textures/'
    imgs = [n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE']
    imgs[0].image = bpy.data.images.load(tex + 'be_phone_red.png', check_existing=True)
    imgs[1].image = bpy.data.images.load(tex + 'be_phone_grey.png', check_existing=True)
    fa = T(TAP - 1.2)                        # phone pose is settled here (look_at_device is up by then)
    bpy.context.scene.frame_set(fa)
    P.straighten(arm, 'Left')
    P.attach(arm, phone, fa)
    thumb_hold(arm, P, os.environ.get('THUMB', '35,1,10,20'))
    P.grip(arm, phone, fa)
    P.key_fingers(arm, [1, LAST], 'Left')
    bpy.context.scene.frame_set(fa)
    P.point_pose(arm, 'Right', -P.CURL_SIGN); P.key_fingers(arm, [1, LAST], 'Right')
    tgt, ik = P.index_tap(arm, phone, (T(TAP - 0.55), T(TAP), T(TAP + 0.15), T(TAP + 0.9)))
    P.screen_switch(mat, T(TAP) + 1)
    return dict(arm=arm, ms=list(meshes), res=res, phone=phone, screen=scr)
