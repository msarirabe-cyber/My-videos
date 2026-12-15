"""One in a million - the whole scene for the one continuous camera (times are VOICE time, see om_words.py).
  Jake (the one in five / ten / the not-human)      at JAKE, facing -Y (toward the low sun)
  row of 5 = Jake + 4 (y = JAKE.y), group of 10 = the row + 5 behind (y = JAKE.y + 0.85)
  crowd of 600 north of them (y 2..20), the red-haired woman in its front edge at WOMAN, phone in her right hand
  Earth (procedural, small-planet scale under the square) + cloud shell + stars for the space pull-out (shot 8)
  red X over Jake on "aren't human" (shot 10): the only graphic besides subtitles (owner)
Timeline (voice s): sneeze 0.65 | row of 5, glow on Jake 2.4-3.6 | tongue out 4.35, on nose 5.05-5.9 |
  ten, glow on Jake 6.4-7.5 | woman: hair 8.2, eyes 8.9 | 600, glow on woman 9.9-11.4 | phone up 11.3, tap 12.45 |
  space 13.6-15.8 (dot glows from 14.2) | kiss rises 16.0, elbow on lips 16.6 | red X pops 18.8 | end LAST."""
import bpy, sys, math, os
from mathutils import Vector, Matrix
sys.path[:0] = ['/home/user/My-videos/one_in_a_million_short/scripts', '/home/user/My-videos/gorilla_short/scripts',
                '/home/user/My-videos/mocap']
import om_common as C, mocap, mixseq, om_kiss, om_tongue

FPS = 24
LAST = 494                       # 20.55 s of voice time (voice ends 19.55, then a 1 s ending)
JAKE = (0.0, -5.0)
WOMAN = (5.5, 4.6)                # front edge of the crowd (crowd y 3.7..22, out of the low group shots)
B = 'CC_Base_'


def T(t): return int(round(t * FPS)) + 1          # voice time -> frame


def F_(f): return (f - 1) / FPS


# ------------------------------------------------------------------ Jake
SNEEZE_AT = 0.68          # hands to face (phone clip my_sneeze at 2.38 s)
KISS = (16.0, 16.6, 99.0, 100.0)


def jake(meshes_out=None):
    import load_cc
    _, arm, ms = load_cc.load(C.REPO + 'assets/characters/cc_cast/jake/source/Jake.fbx', 1.78, (0, 0, 0), name='Jake')
    om_tongue.build(arm, ms)                         # tongue keys are built at rest at the origin
    om_kiss.hide_under_shirt(ms)
    # body: the owner's phone clips over a standing idle (head from the idle; it is aimed by head_keys below)
    A = mocap.Sequence(fps=FPS); Bq = mocap.Sequence(fps=FPS)
    s0 = 2.38 - SNEEZE_AT                            # phone clip time that lands on t=0
    k_in = KISS[0] - 0.55                             # phone clip my_elbow_kiss starts here (arm starts up ~0.5 s in)
    idle_len = k_in - (3.6 - s0) + 0.4 + 0.3          # standing between the sneeze and the kiss (blends overlap)
    # owner (Dec 15): the phone-video sneeze looked wrong; no sneeze capture exists in the repo or the packs, so he stands
    # with a real standing idle here and the sneeze is keyed on top (sneeze_keys: inhale back, snap forward, recover)
    items = [('idle_still', dict(start=4.0, end=4.0 + (3.6 - s0), blend=0.0))]
    n = int(math.ceil(idle_len / 4.5)); seg = idle_len / n + 0.4
    for i in range(n):                                  # idle_still is 11.4 s: use it in pieces so nothing clamps
        st = (1.0 + 3.1 * i) % 6.0
        items.append(('idle_still', dict(start=st, end=st + seg, blend=0.4)))
    items.append(('my_elbow_kiss', dict(start=0.0, end=2.9, blend=0.3, hold=max(0.0, F_(LAST) - k_in - 2.9 + 0.5))))
    for j, (clip, kw) in enumerate(items):
        Bq.add(clip, **kw); kb = dict(kw); a0 = kb.pop('start'); a1 = kb.pop('end')
        st = (0.5 + 2.3 * j) % 6.0
        A.add('idle_still', start=st, end=st + (a1 - a0), **kb)
    res = mocap.apply(arm, mixseq.MixSeq(A, Bq, om_kiss.KISS_BODY), start_frame=1, at=JAKE, heading=0.0)
    import om_fix
    om_fix.dejitter(res, 1.0, write=False)          # the phone clips shake a little; keep the sneeze snap readable
    mocap.write_action(res.T, res.M, res.hips, res.frames[0], res.action.name)
    mocap.fix_floor(arm, res, tol=0.008)
    head_keys(arm)
    sneeze_keys(arm)
    look_keys(arm)
    face_keys(arm, ms)
    rig = om_kiss.rig(arm, FPS, 0.0, kiss=KISS, meshes=ms)
    return dict(arm=arm, ms=ms, res=res, kiss=rig)


def _offset_bone(arm, bone, name):
    """an extra rotation on top of the mocap, keyed on a helper empty (Copy Rotation, added in the bone's local space)"""
    e = bpy.data.objects.new(name, None); C.link(e); e.rotation_mode = 'XYZ'
    c = arm.pose.bones[bone].constraints.new('COPY_ROTATION'); c.target = e; c.mix_mode = 'AFTER'
    c.owner_space = 'LOCAL'; c.target_space = 'WORLD'; c.name = name
    return e


def sneeze_keys(arm):
    """the sneeze on the body (voice "sneeze" ~0.45-0.8 s, snap at 0.68): on the in-breath the chest lifts, he leans
    back a little and his shoulders rise; on the snap his upper back curls forward and the shoulders roll in and drop;
    then he straightens up. Offsets on top of the standing idle (local X: + = bend forward, checked: head ~12 cm forward
    at the snap; clavicle Z: L +, R - = shoulders up)."""
    keys = {  # bone: [(t, x_deg, y_deg, z_deg)]
        B + 'Spine01': [(0.0, 0, 0, 0), (0.25, -2, 0, 0), (0.62, -4, 0, 0), (0.72, 6, 0, 0), (0.90, 5, 0, 0), (1.45, 0, 0, 0)],
        B + 'Spine02': [(0.0, 0, 0, 0), (0.25, -2, 0, 0), (0.62, -4, 0, 0), (0.72, 7, 0, 0), (0.90, 6, 0, 0), (1.45, 0, 0, 0)],
        B + 'NeckTwist01': [(0.0, 0, 0, 0), (0.62, -2, 0, 0), (0.72, 4, 0, 0), (0.90, 3, 0, 0), (1.45, 0, 0, 0)],
        B + 'L_Clavicle': [(0.0, 0, 0, 0), (0.30, 0, 0, 0), (0.62, 0, 0, 6), (0.72, 0, 0, -4), (0.95, 0, 0, -3), (1.45, 0, 0, 0)],
        B + 'R_Clavicle': [(0.0, 0, 0, 0), (0.30, 0, 0, 0), (0.62, 0, 0, -6), (0.72, 0, 0, 4), (0.95, 0, 0, 3), (1.45, 0, 0, 0)],
    }
    # owner (Dec 15): his arm comes up over the middle of his face for the sneeze (into the crook of his left elbow):
    # the upper arm aims at a point in front of his left cheek and the forearm at a point by his right temple, both
    # carried by his head, so the sleeve covers his nose and mouth ~2 cm clear of them and the hand passes in front
    # of his right brow (checked front / both sides / top on Jake alone, nothing through anything).
    sneeze_arm(arm)
    for bone, ks in keys.items():
        if bone not in arm.pose.bones: print('NO BONE', bone); continue
        e = _offset_bone(arm, bone, 'snz_' + bone[8:])
        for t, x, y, z in ks + [(99.0, 0, 0, 0)]:
            e.rotation_euler = (math.radians(x), math.radians(y), math.radians(z)); e.keyframe_insert('rotation_euler', frame=T(t))
        for fc in e.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'


def head_keys(arm):
    """head: looks up at the sun (pitch up, turned 20 deg to his right where the sun is), snaps down on the sneeze,
    tips a little up for the tongue, and turns a touch toward his raised elbow for the kiss. local X = pitch (+ = down),
    local Y = turn (+ = to his right)"""
    e = _offset_bone(arm, B + 'Head', 'jake_head_off')
    keys = [(0.0, -14, 10), (0.42, -13, 14), (0.60, -14, 14), (0.70, 16, 6),   # head back less on the 'ah' (arm comes up to the face)
            (0.86, 12, 4), (1.3, 2, 0), (1.8, 0, 0),
            (4.1, 0, 0), (4.5, -6, 0), (6.1, -6, 0), (6.5, 0, 0),
            (15.9, 0, 0), (16.5, 6, 8), (99, 6, 8)]
    for t, p, y in keys:
        e.rotation_euler = (math.radians(p), math.radians(y), 0); e.keyframe_insert('rotation_euler', frame=T(t))
    return e


def look_keys(arm):
    """where Jake looks (world points), so his face is where the camera expects it whatever the idle's head does:
    up at the sun, the sneeze jerk, straight ahead, a little up while his tongue reaches his nose. Hands over to the
    elbow-kiss pose from 15.9 s."""
    Hd = Vector((JAKE[0], JAKE[1], 1.6)); SUN = C.sun_dir(); Zv = Vector((0, 0, 1)); FWD = Vector((0, -4.0, 0))
    e = C.link(bpy.data.objects.new('jake_look', None))
    for t, p in ((0.0, Hd + SUN * 4), (0.42, Hd + SUN * 4 + Zv * 0.5), (0.62, Hd + SUN * 4 + Zv * 0.5),
                 (0.72, Hd + FWD - Zv * 1.6), (0.90, Hd + FWD - Zv * 0.9), (1.30, Hd + FWD - Zv * 0.1),
                 (1.60, Hd + SUN * 4), (2.10, Hd + SUN * 4), (2.50, Hd + FWD), (4.10, Hd + FWD),
                 (4.45, Hd + FWD + Zv * 0.9), (5.95, Hd + FWD + Zv * 0.9), (6.30, Hd + FWD), (15.9, Hd + FWD)):
        e.location = p; e.keyframe_insert('location', frame=T(t))
    c = arm.pose.bones[B + 'Head'].constraints.new('DAMPED_TRACK'); c.target = e; c.track_axis = 'TRACK_Z'; c.name = 'look'
    up = C.link(bpy.data.objects.new('jake_up', None)); up.location = (JAKE[0], JAKE[1] + 0.3, 4.0)
    r = arm.pose.bones[B + 'Head'].constraints.new('LOCKED_TRACK'); r.target = up; r.lock_axis = 'LOCK_Z'
    r.track_axis = 'TRACK_Y'; r.name = 'level'            # take out the idle's sideways head tilt (keep a little)
    for t, v in ((0.0, 1.0), (15.9, 1.0), (16.3, 0.0)):
        c.influence = v; c.keyframe_insert('influence', frame=T(t))
        r.influence = 0.85 * v; r.keyframe_insert('influence', frame=T(t))


def face_keys(arm, ms):
    body = next(m for m in ms if m.name.startswith(B + 'Body'))
    kb = body.data.shape_keys.key_blocks
    def key(name, pts):
        if name not in kb: print('NO KEY', name); return
        for t, v in pts: kb[name].value = v; kb[name].keyframe_insert('value', frame=T(t))
    # sneeze: eyes squeeze, nose wrinkle, mouth opens on the in-breath ("ah..."), then the snap shut
    for n in ('Eye_Squint_L', 'Eye_Squint_R'): key(n, [(0.0, 0.3), (0.45, 0.8), (0.66, 0.6), (0.9, 0.2), (1.3, 0.0)])
    key('Eye_Blink', [(0.55, 0.0), (0.66, 1.0), (0.82, 1.0), (0.98, 0.0)])
    key('Mouth_Open', [(0.1, 0.0), (0.5, 0.45), (0.64, 0.5), (0.7, 0.0)])
    key('Mouth_Snarl_Upper_L', [(0.3, 0.0), (0.6, 0.6), (0.8, 0.3), (1.1, 0.0)])
    key('Mouth_Snarl_Upper_R', [(0.3, 0.0), (0.6, 0.6), (0.8, 0.3), (1.1, 0.0)])
    key('Mouth_Smile', [(2.2, 0.0), (2.6, 0.35), (3.6, 0.35), (3.9, 0.0), (6.4, 0.0), (6.7, 0.4), (7.5, 0.4), (7.8, 0.0)])
    # tongue to nose: jaw opens, tongue out, tongue up to the nose tip, back in
    jb = arm.pose.bones[B + 'JawRoot']; jb.rotation_mode = 'XYZ'
    for t, d in ((4.2, 0), (4.45, om_tongue.JAW_DEG), (5.95, om_tongue.JAW_DEG), (6.25, 0)):
        jb.rotation_euler = (0, 0, math.radians(d)); jb.keyframe_insert('rotation_euler', frame=T(t))
    tong = next(m for m in ms if m.name.startswith(B + 'Tongue')); tk = tong.data.shape_keys.key_blocks
    for t, o, n in ((4.3, 0, 0), (4.62, 1, 0), (5.02, 0, 1), (5.92, 0, 1), (6.08, 1, 0), (6.22, 0, 0)):
        tk['OM_Out'].value = o; tk['OM_Out'].keyframe_insert('value', frame=T(t))
        tk['OM_ToNose'].value = n; tk['OM_ToNose'].keyframe_insert('value', frame=T(t))
    for n in ('Eye_Squint_L', 'Eye_Squint_R'): pass
    key('Eye_Wide_L', [(4.4, 0.0), (4.8, 0.12), (5.9, 0.12), (6.2, 0.0)])
    key('Eye_Wide_R', [(4.4, 0.0), (4.8, 0.12), (5.9, 0.12), (6.2, 0.0)])


# ------------------------------------------------------------------ the people round Jake
ROW = [('teen', (-2.2, -5.0)), ('girl', (-1.1, -5.05)), ('blonde', (1.1, -5.0)), ('teen', (2.2, -5.05))]
BACK = [('girl', (-2.75, -3.75)), ('teen', (-1.65, -3.7)), ('blonde', (-0.55, -3.8)), ('teen', (0.55, -3.7)),
        ('girl', (1.65, -3.75))]


BACK_IN = 4.0       # the 5 behind the row are out of the picture until the tongue close-up (shot 3) covers their arrival


TURN = [20.0, -15.0, 15.0, -20.0, 10.0, -10.0, 15.0, -15.0, 10.0]   # turned a little toward each other, chatting


def near(frames, jake_arm=None):
    import om_crowd as CR
    fixed = [CR.cc_tracks(jake_arm, frames)] if jake_arm is not None else []
    out, _ = CR.lively_near([(k, p, TURN[i]) for i, (k, p) in enumerate(ROW + BACK)], frames, fixed=fixed)
    for arm, ms in out[len(ROW):]:
        for o in ms + [arm]:
            for f, v in ((1, True), (T(BACK_IN), False)):
                o.hide_render = v; o.keyframe_insert('hide_render', frame=f)
                o.hide_viewport = v; o.keyframe_insert('hide_viewport', frame=f)
    return out


# ------------------------------------------------------------------ the woman with the phone
def woman():
    import om_cast
    rig, body = om_cast.load_woman(height=1.68, name='Red', red=True)
    import om_fix
    # upper body: standing, head level (shot 5: her eyes) until 11.2, then lifts the phone and looks at it.
    # legs and hips stay in a standing idle the whole time (look_at_device's own legs float and lock the knee back)
    A = mocap.Sequence(fps=FPS); Lg = mocap.Sequence(fps=FPS)
    A.add('idle_standing', start=2.0, end=2.0 + 11.2, blend=0.0)
    A.add('look_at_device', start=0.0, end=8.2, blend=0.6, hold=2.0)
    Lg.add('idle_standing', start=2.0, end=2.0 + 11.2, blend=0.0)
    Lg.add('idle_still', start=1.0, end=9.2, blend=0.6, hold=2.0)
    res = mocap.apply(rig, mixseq.MixSeq(Lg, A, mixseq.UPPER), start_frame=1, at=WOMAN, heading=0.0)
    om_fix.dejitter(res, 1.0)
    om_fix.ground(rig, res, tol=0.004)
    return dict(arm=rig, ms=[body] if not isinstance(body, list) else body, res=res)


TAP = 12.45                     # thumb on the button ("subscribed"), button turns grey


def woman_phone(W):
    import om_phone as P
    arm = W['arm']
    phone, scr, mat = P.make_phone()
    bpy.context.scene.frame_set(T(12.2))
    P.straighten(arm, 'Left')
    P.attach(arm, phone, T(12.2))
    P.curl(arm, 'Left', 'Thumb', (5, 10, 10), P.CURL_SIGN)
    P.grip(arm, phone, T(12.2))
    P.key_fingers(arm, [1, LAST], 'Left')
    sc = bpy.context.scene; sc.frame_set(T(12.2))
    P.point_pose(arm, 'Right', -P.CURL_SIGN); P.key_fingers(arm, [1, LAST], 'Right')
    tgt, ik = P.index_tap(arm, phone, (T(TAP - 0.55), T(TAP), T(TAP + 0.15), T(TAP + 0.9)))
    P.screen_switch(mat, T(TAP) + 1)
    return dict(phone=phone, screen=scr, button=tgt)


# owner (Dec 15): his arm comes up over the middle of his face for the sneeze (into the crook of his left elbow).
# Two aim points carried by his head: the upper arm aims at the elbow point, the forearm at the wrist point.
# They follow a path (arm hanging -> forearm forward at chest -> hand by his chin -> sleeve over nose and mouth)
# so the arm comes straight up the front of him and never crosses his eyes (a plain influence blend swung the
# hand over his head). Final points: sleeve ~2 cm clear of nose and mouth, hand in front of his right brow.
SNZ_PATH = [  # t, elbow aim, wrist aim (rest-pose world points; shoulder ~(0.16, 0.01, 1.44))
    (0.38, (0.19, -0.02, 1.15), (0.20, -0.08, 0.88)),
    (0.50, (0.18, -0.12, 1.18), (0.14, -0.30, 1.05)),
    (0.60, (0.17, -0.25, 1.30), (0.02, -0.30, 1.42)),
    (0.66, (0.13, -0.20, 1.47), (-0.10, -0.19, 1.51)),   # forearm level in front of his mouth (below his eyes)
    (0.71, (0.110, -0.150, 1.595), (-0.14, -0.08, 1.66)),
    (1.00, (0.110, -0.150, 1.595), (-0.14, -0.08, 1.66)),
    (1.20, (0.17, -0.25, 1.30), (0.10, -0.30, 1.15)),
    (1.40, (0.19, -0.02, 1.15), (0.20, -0.08, 0.88)),
]


def sneeze_arm(arm, path=SNZ_PATH):
    B = 'CC_Base_'
    hb = arm.data.bones[B + 'Head']
    rest_tail = arm.matrix_world @ hb.matrix_local @ Matrix.Translation((0, hb.length, 0))
    inv = rest_tail.inverted()
    aims = []
    for k, name in enumerate(('snz_elbow_aim', 'snz_wrist_aim')):
        e = bpy.data.objects.new(name, None); C.link(e)
        e.parent = arm; e.parent_type = 'BONE'; e.parent_bone = B + 'Head'
        e.matrix_parent_inverse = Matrix.Identity(4)
        for t, *pts in path:
            e.location = inv @ Vector(pts[k]); e.keyframe_insert('location', frame=T(t))
        aims.append(e)
    for bone, tgt in ((B + 'L_Upperarm', aims[0]), (B + 'L_Forearm', aims[1])):
        c = arm.pose.bones[bone].constraints.new('DAMPED_TRACK'); c.target = tgt; c.track_axis = 'TRACK_Y'; c.name = 'snz_arm'
        for t, v in ((0.0, 0.0), (0.38, 0.0), (0.46, 1.0), (1.36, 1.0), (1.46, 0.0)):   # short blend while the aims sit on the hanging arm
            c.influence = v; c.keyframe_insert('influence', frame=T(t))
