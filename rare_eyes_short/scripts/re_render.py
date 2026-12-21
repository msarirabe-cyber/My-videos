"""rare_eyes_short - the one continuous camera + render (native 1080x1920, hz_quality settings).
  render: python re_render.py -- FIRST LAST OUTDIR [W H SAMPLES]       (skips frames already there)
  stills: STILLS=1 python re_render.py -- 0 0 OUTDIR 1080 1920 64      (one still per beat, named; ONLY=a,b)
  cast:   CAST=1 ... (front / side / back of each person, plus close-ups of eyes, the six-finger hand, the phone grip)
Shots (voice time, re_words.json; whatever the voice names is in frame when it is said), one camera, no cuts:
 1 EYE    frame 1: tight on Jake's amber eye, already pulling back; his face and both eyes by "eyes"      "amber eyes"
 1b PULL  back and up to his front-left; "1 in 20" rises beside him                                     "one in twenty"
 2 GREY   slide right along the line and push in to the woman's face, both grey eyes                     "grey eyes"
 2b BACK  ease back and up; "1 in 30" rises by her                                                      "one in thirty"
 3 TWO    slide right and in to the teen boy's eyes, drifting from his blue eye across to his brown one  "two different colored eyes"
 3b UP    pull back and up; "1 in 200"                                                                  "one in two hundred"
 4 HAND   glide right to blonde Jake as he lifts his hand: close on the waving hand, six fingers         "born with six fingers"
 4b PULL  back to him waving and smiling; "1 in 1,000"                                                  "one in a thousand"
 5 PHONE  up over the young man's head and down into his own view of the phone; he taps Subscribe      "subscribed to this channel"
 5b LIFT  up off the phone, high over the town; "1 in 4,000,000" rises over the square                  "one in four million"
 6 DIVE   down to the blonde woman as she lifts her left arm up and over                                "and if you can"
 6b REACH round to her left side and a little behind: her left hand reaching down behind her left shoulder
                                                                       "touch your left shoulder with your left palm"
 6c FACE  ease round to her face (effort, then a small proud smile), slow push in to the last frame     "you are extremely rare" """
import bpy, sys, os, math, json
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'rare_eyes_short/scripts', REPO + 'hazel_eyes_short/scripts', REPO + 'six_million_short/scripts',
                REPO + 'blue_eyes_short/scripts', REPO + 'one_in_a_million_short/scripts']
import re_build as BB, re_scene as S, om_common as C
from be_cam import interp
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]
F0, F1, OUT = int(a[0]), int(a[1]), a[2]
W, H, SAMP = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (1080, 1920, 64)
X = BB.build(W, H, SAMP)
sc, cam = X['sc'], X['cam']
T = S.T; AN = S.AN
Z = V((0, 0, 1)); FWD = V((0, -1, 0))


def at(t): sc.frame_set(T(t)); bpy.context.view_layer.update()


def bone(k, name, t, tail=False):
    at(t); arm = X[k]['arm']; pb = arm.pose.bones[name]; return arm.matrix_world @ (pb.tail if tail else pb.head)


def mesh_center(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    c = sum((v.co for v in me.vertices), V()) / max(1, len(me.vertices)); p = e.matrix_world @ c; e.to_mesh_clear(); return p


def EYES(k, t):
    """(right eye, left eye) centres in the world"""
    if k in ('amb', 'six'): return bone(k, 'CC_Base_R_Eye', t), bone(k, 'CC_Base_L_Eye', t)
    if k in ('gry', 'rea'): return bone(k, 'eye.R', t), bone(k, 'eye.L', t)
    at(t); ms = X[k]['ms']
    r = next(o for o in ms if o.name.startswith('AvatarRightEyeball')); l = next(o for o in ms if o.name.startswith('AvatarLeftEyeball'))
    return mesh_center(r), mesh_center(l)


def EM(k, t): r, l = EYES(k, t); return (r + l) / 2


def HEAD(k, t):
    nm = {'amb': 'CC_Base_Head', 'six': 'CC_Base_Head', 'gry': 'Head', 'rea': 'Head', 'het': 'mixamorig:Head', 'sub': 'Head'}[k]
    return bone(k, nm, t)


def FACE(k, t):
    d = EM(k, t) - HEAD(k, t); d.z = 0; return d.normalized() if d.length > 1e-4 else FWD


def fv(E, F, dist, side=0.0, up=0.0, lens=40, aim_dz=0.0):
    Lh = Z.cross(F).normalized()                      # to the person's left... (F x Z) is to their right
    return E + F * dist + Lh * side + Z * up, E + Z * aim_dz, lens


def PH(t): at(t); return X['sub']['phone'].matrix_world.translation.copy()


def HAND6(t):
    """the middle of blonde Jake's right palm, a little toward the fingers"""
    h = bone('six', 'CC_Base_R_Hand', t); m = bone('six', 'CC_Base_R_Mid1', t) if 'CC_Base_R_Mid1' in X['six']['arm'].pose.bones else h
    return h + (m - h) * 1.4


def keys():
    g = AN; k = []
    am = g['amber']; e1 = g['eyes1']; o1 = g['one1'][0]; tw = g['twenty']
    i2 = g['if2'][0]; gr = g['grey']; e2 = g['eyes2']; o2 = g['one2'][0]; th = g['thirty']
    i3 = g['if3'][0]; tw2 = g['two'][0]; e3 = g['eyes3']; o3 = g['one3'][0]; hu = g['hundred']
    i4 = g['if4'][0]; sx = g['six']; fi = g['fingers']; o4 = g['one4'][0]; ts = g['thousand']
    i5 = g['if5'][0]; sub = g['subscribed']; ch = g['channel']; o5 = g['one5'][0]; mi = g['million']
    an = g['and_'][0]; to = g['touch'][0]; sh = g['shoulder']; pa = g['palm']; ya = g['you_are'][0]; ra = g['rare']
    # 1 EYE: tight on Jake's right eye (iris ~1.1 cm in front of the eyeball centre), moving back from frame 1
    F = FACE('amb', 0.0); iris = lambda t: EYES('amb', t)[0] + FACE('amb', t) * 0.011
    k += [(0.0, *fv(iris(0.0), F, 0.085, lens=50)),
          (0.55, *fv(iris(0.55), FACE('amb', 0.55), 0.20, side=0.012, lens=48)),
          (e1[1], *fv(EM('amb', e1[1]), FACE('amb', e1[1]), 0.62, side=-0.05, up=0.02, lens=42, aim_dz=-0.02))]
    # 1b PULL back and up to his front-left: his upper body and "1 in 20" beside him
    ax, ay = S.AMB
    k += [(tw[1] + 0.05, V((ax - 0.55, ay - 3.0, 1.85)), V((ax - 0.25, ay, 1.55)), 32)]
    # 2 GREY: slide right along the line, push in to her face on "grey eyes"
    gx, gy = S.GRY
    k += [(gr[0] - 0.05, *fv(EM('gry', gr[0]), FACE('gry', gr[0]), 1.15, side=0.20, up=0.05, lens=40, aim_dz=-0.04)),
          (e2[1] + 0.05, *fv(EM('gry', e2[1]), FACE('gry', e2[1]), 0.48, side=0.04, up=0.01, lens=45, aim_dz=-0.01))]
    # 2b BACK: ease back and up, "1 in 30" beside her
    k += [(th[1] + 0.05, V((gx - 0.6, gy - 2.9, 1.80)), V((gx - 0.3, gy, 1.50)), 32)]
    # 3 TWO: slide right and in to the teen's eyes; drift from his right (blue) eye across to his left (brown) eye
    def teen_eye(t, w):
        r, l = EYES('het', t); return r + (l - r) * w
    Fh = FACE('het', tw2)
    k += [(tw2 + 0.05, *fv(teen_eye(tw2, 0.5), Fh, 0.75, side=0.10, up=0.03, lens=42)),
          (g['different'][1], *fv(teen_eye(g['different'][1], 0.35), Fh, 0.30, side=0.03, up=0.005, lens=48)),
          (e3[1], *fv(teen_eye(e3[1], 0.62), Fh, 0.27, side=-0.02, up=0.005, lens=48))]
    # 3b UP: pull back and up, "1 in 200"
    hx, hy = S.HET
    k += [(hu[1] - 0.05, V((hx + 0.5, hy - 3.0, 1.95)), V((hx - 0.25, hy, 1.50)), 32)]
    # 4 HAND: glide right to blonde Jake, close on his waving right hand (it is up from "six")
    sx_, sy_ = S.SIX
    hp = lambda t: HAND6(t)
    k += [(sx[0] - 0.05, hp(sx[0]) + V((0.25, -1.20, 0.10)), hp(sx[0]), 40),
          (fi[1], hp(fi[1]) + V((0.06, -0.48, 0.02)), hp(fi[1]), 45)]
    # 4b PULL back to him waving, "1 in 1,000"
    # Solo Dec 21: keep him square in front of the camera (no swing to his side), his waving hand in frame
    hx_ = (hp(ts[1]).x + sx_) / 2
    k += [(ts[1], V((hx_, sy_ - 1.45, 1.50)), V((hx_, sy_, 1.40)), 32)]     # waist up: his model's knees bow in
    # 5 PHONE: up over the young man's head and down into his own view of the phone (just above and behind his eyes)
    side = -1.0
    def OS(t, k_=1.0):
        p_ = PH(t); b_ = EM('sub', t) + V((side * 0.05, 0.04, 0.32))
        return p_ + (b_ - p_) * k_
    ux, uy = S.SUB
    k += [(i5 + 0.15, V((ux + side * 0.8, uy + 1.2, 3.0)), PH(i5 + 0.15), 34),
          (sub[0] + 0.05, OS(sub[0] + 0.05, 1.10), PH(sub[0] + 0.05), 42),
          (S.TAP + 0.10, OS(S.TAP + 0.10, 0.90), PH(S.TAP + 0.10), 50),
          (ch[1] - 0.05, OS(ch[1] - 0.05, 0.86), PH(ch[1] - 0.05), 52)]
    # 5b LIFT up off the phone, high over the town; "1 in 4,000,000" rises over the square
    k += [(o5 + 0.20, HEAD('sub', o5) + V((side * 0.9, -0.9, 0.9)), PH(o5 + 0.2), 34),
          (g['four'][1] + 0.1, V((ux + 1.0, uy - 8.0, 9.5)), V((ux, uy + 24.0, 12.0)), 30),
          (mi[1] + 0.15, V((ux + 1.6, uy - 26.0, 34.0)), V((ux + 0.6, uy + 32.0, 16.0)), 30)]
    # 6 DIVE down in front of the blonde woman (her left = +X); she lifts her left arm up and over from about "and"
    # 6b REACH (Solo: from the front, push in mainly on the palm on the shoulder): straight in from the front on her
    # left hand resting on top of her left shoulder, a little above so the palm on the shoulder reads
    rx, ry = S.REA
    def LS(t): return bone('rea', 'LeftArm', t)
    def LH(t): return bone('rea', 'LeftHand', t)
    def mid(t):                                       # the palm on the shoulder (between the wrist and the knuckles)
        h = LH(t); f = bone('rea', 'LeftHandMiddle1', t); return h + (f - h) * 0.4 + V((0, 0, -0.03))
    k += [(an + 0.35, V((rx + 0.3, ry - 6.5, 3.4)), HEAD('rea', an + 0.35) + V((0, 0, -0.25)), 34),
          (to + 0.05, V((rx + 0.25, ry - 2.6, 1.55)), V((rx + 0.12, ry, 1.30)), 38),
          ] + [(t_, mid(t_) + V((0.12, -0.85, 0.62)).lerp(V((0.06, -0.32, 0.44)), u_), mid(t_), 42 + 6 * u_)
               for t_, u_ in [(sh[0] + 0.05 + (pa[1] - sh[0]) * j / 6, j / 6) for j in range(7)]]   # follows the palm
    # 6c FACE: ease round to her face for "you are extremely rare", slow push in to the end
    Fr = FACE('rea', ya + 0.45)
    k += [(ya + 0.45, *fv(EM('rea', ya + 0.45), Fr, 1.0, side=0.05, up=0.06, lens=42, aim_dz=-0.10)),
          (ra[1] + 0.2, *fv(EM('rea', ra[1]), FACE('rea', ra[1]), 0.80, side=-0.08, up=0.03, lens=44, aim_dz=-0.07)),
          (S.F_(S.LAST), *fv(EM('rea', S.F_(S.LAST)), FACE('rea', S.F_(S.LAST)), 0.68, side=-0.12, up=0.02, lens=45, aim_dz=-0.06))]
    return k, side


K, SIDE = keys()
for i in range(1, len(K)): assert K[i][0] > K[i - 1][0], ('keys out of order', i, K[i - 1][0], K[i][0])
tgt_o = C.link(bpy.data.objects.new('cam_tgt', None))
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt_o; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
for f in range(1, S.LAST + 1):
    c, gg, lens = interp(K, S.F_(f))
    cam.location = c; cam.keyframe_insert('location', frame=f)
    tgt_o.location = gg; tgt_o.keyframe_insert('location', frame=f)
    cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
    cam.data.clip_start = 0.01 if (c - gg).length < 0.8 else 0.05; cam.data.keyframe_insert('clip_start', frame=f)
for o in (cam, tgt_o, cam.data):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt_o
for f in range(1, S.LAST + 1):
    c, gg, lens = interp(K, S.F_(f)); d = (c - gg).length
    cam.data.dof.aperture_fstop = 2.8 if d < 1.5 else (5.6 if d < 4.0 else 64.0)
    cam.data.dof.keyframe_insert('aperture_fstop', frame=f)
# roll on the phone so the screen reads upright
rcam = C.link(bpy.data.objects.new('cam_roll', cam.data)); rcam.parent = cam
rcam.location = (0, 0, 0); rcam.rotation_mode = 'XYZ'; rcam.rotation_euler = (0, 0, 0)
sub = AN['subscribed']; ch = AN['channel']


def need_roll(t):
    at(t); y = cam.matrix_world.to_3x3().inverted() @ X['sub']['phone'].matrix_world.col[1].xyz
    return math.atan2(-y.x, y.y)


RK = [(sub[0] - 0.25, 0.0), (sub[0] + 0.05, need_roll(sub[0] + 0.05)), (ch[1] - 0.05, need_roll(ch[1] - 0.05)), (AN['one5'][0] + 0.2, 0.0)]
print('ROLL keys (deg)', [(round(a_, 2), round(math.degrees(b_), 1)) for a_, b_ in RK], flush=True)
for f in range(1, S.LAST + 1):
    t = S.F_(f); r = 0.0
    for (t0, r0), (t1, r1) in zip(RK, RK[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u); r = r0 + (r1 - r0) * u
    r = max(-math.radians(35), min(math.radians(35), r))
    rcam.rotation_euler = (0, 0, r); rcam.keyframe_insert('rotation_euler', index=2, frame=f)
sc.camera = rcam
print('KEYS', [(round(k_[0], 2), tuple(round(v, 2) for v in k_[1]), round(k_[3])) for k_ in K], flush=True)


def cam_check():
    bad = []; prev = None
    for f in range(1, S.LAST + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        p = rcam.matrix_world.translation.copy()
        if prev is not None and (p - prev).length > 1e-4:
            d = p - prev; hit, loc, nrm, idx, ob, _ = sc.ray_cast(dg, prev, d.normalized(), distance=d.length)
            if hit: bad.append((f, ob.name))
        prev = p
    print('CAMERA PATH HITS', bad[:40], len(bad), flush=True)


g = AN
BEATS = dict(b1_amber_eye=0.04, b1b_face=g['eyes1'][1], b1c_one_in_20=g['twenty'][1],
             b2_grey_eyes=g['eyes2'][0] + 0.1, b2b_one_in_30=g['thirty'][1],
             b3_two_colors=g['colored'][0] + 0.1, b3b_brown_side=g['eyes3'][1], b3c_one_in_200=g['hundred'][1] - 0.1,
             b4_six_fingers=g['fingers'][0] + 0.1, b4b_one_in_1000=g['thousand'][1],
             b5_phone_tap=S.TAP, b5b_subscribed=g['channel'][0] + 0.1, b5c_one_in_4_million=g['million'][1] + 0.1,
             b6_dive=g['and_'][0] + 0.45, b6a_touch=g['touch'][1], b6b_left_shoulder=g['shoulder'][1], b6b2_palm=g['palm'][0] + 0.1, b6c_extremely_rare=g['extremely'][1],
             b6d_end=S.F_(S.LAST))
STILLS = os.environ.get('STILLS')
if os.environ.get('SAVE'):
    if os.environ.get('CAMCHECK', '1') != '0': cam_check()
    sc['beats'] = json.dumps({k: T(v) for k, v in BEATS.items()})
    sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'], compress=False)
    print('SAVED', os.environ['SAVE'], flush=True)
    if not STILLS: os._exit(0)
if STILLS:
    if os.environ.get('CAMCHECK', '1') != '0': cam_check()
    os.makedirs(OUT, exist_ok=True)
    only = os.environ.get('SHOTS')
    for nm, t in BEATS.items():
        if only and nm not in only.split(','): continue
        f = T(t); sc.frame_set(f)
        sc.render.filepath = os.path.join(OUT, f'{nm}.png'); bpy.ops.render.render(write_still=True)
        print('STILL', nm, 'frame', f, 'voice', round(t, 2), flush=True)
    os._exit(0)
if os.environ.get('CAST'):
    # turnarounds: front / side / back of each person, at a calm moment; close-ups of what each line is about
    os.makedirs(OUT, exist_ok=True)
    sc.camera = cam; cam.constraints.clear(); cam.animation_data_clear(); cam.data.animation_data_clear()
    cam.data.dof.use_dof = False
    only = os.environ.get('SHOTS')
    shots = []
    calm = dict(amb=3.0, gry=6.0, het=3.0, six=4.0, sub=4.0, rea=6.0)
    for k, (x, y) in S.SPOTS.items():
        t = calm[k]
        for nm, off in (('front', V((0.0, -3.4, 1.0))), ('side', V((3.4, 0.0, 1.0))), ('back', V((0.0, 3.4, 1.0)))):
            shots.append((f'{k}_{nm}', t, V((x, y, 0)) + off, V((x, y, 0.92)), 30))
    def eye_shot(nm, k, t, dist, lens=50, w=0.5):
        at(t); r, l = EYES(k, t); E = r + (l - r) * w; F = FACE(k, t)
        shots.append((nm, t, E + F * dist, E, lens))
    eye_shot('amb_eye_closeup', 'amb', 0.3, 0.20, 48, w=0.0)
    eye_shot('gry_eyes_closeup', 'gry', AN['eyes2'][0], 0.42)
    eye_shot('het_eyes_closeup', 'het', AN['colored'][0], 0.30)
    for nm, dv in (('six_hand_front', V((0.05, -0.42, 0.02))), ('six_hand_side', V((0.40, -0.20, 0.0))), ('six_hand_back', V((0.0, 0.42, 0.05)))):
        t = AN['fingers'][0] + 0.1; hp = HAND6(t); shots.append((nm, t, hp + dv, hp, 45))
    t = S.TAP - 0.3; p = PH(t)
    for nm, dv in (('sub_phone_grip_own_view', None), ('sub_phone_grip_side', V((-0.35, -0.15, 0.05))), ('sub_phone_grip_front', V((0.0, -0.40, 0.0)))):
        if dv is None: shots.append((nm, t, p + (EM('sub', t) + V((-0.05, 0.04, 0.32)) - p) * 0.9, p, 48))
        else: shots.append((nm, t, p + dv, p, 48))
    t = AN['palm'][0]; ls = bone('rea', 'LeftArm', t); lh = bone('rea', 'LeftHand', t); m_ = (ls + lh) / 2
    for nm, dv in (('rea_reach_side', V((0.95, 0.15, 0.15))), ('rea_reach_back', V((0.45, 1.0, 0.15))), ('rea_reach_front', V((0.35, -1.1, 0.10)))):
        shots.append((nm, t, m_ + dv, m_, 40))
    t = AN['palm'][0]; eye_shot('rea_face_effort', 'rea', t, 0.75, 45)
    t = AN['rare'][1]; eye_shot('rea_face_smile', 'rea', t, 0.75, 45)
    for nm, t, loc, tg, lens in shots:
        if only and not any(nm.startswith(o) for o in only.split(',')): continue
        sc.frame_set(T(t)); C.aim(cam, loc, tg, lens)
        sc.render.filepath = os.path.join(OUT, f'cast_{nm}.png'); bpy.ops.render.render(write_still=True)
        print('CAST', nm, flush=True)
    os._exit(0)

LIST = os.environ.get('LIST')
frames = [int(x) for x in LIST.split(',')] if LIST else range(F0, F1 + 1)
os.makedirs(OUT, exist_ok=True)
for f in frames:
    p = os.path.join(OUT, f'{f:04d}.png')
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
os._exit(0)
