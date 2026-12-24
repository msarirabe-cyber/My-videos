"""ring_finger_short - the one continuous camera + render (native 1080x1920). Same tool as rare_eyes_short/re_render.
  render: python rf_render.py -- FIRST LAST OUTDIR [W H SAMPLES]   stills: STILLS=1   cast: CAST=1   save: SAVE=path   red X: XPOS=path"""
import bpy, sys, os, math, json
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'ring_finger_short/scripts', REPO + 'rare_eyes_short/scripts', REPO + 'hazel_eyes_short/scripts', REPO + 'six_million_short/scripts',
                REPO + 'blue_eyes_short/scripts', REPO + 'one_in_a_million_short/scripts']
import rf_build as BB, rf_scene as S, om_common as C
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
    if k in ('tng', 'nip') or (k == 'rng' and S.RING_CC): return bone(k, 'CC_Base_R_Eye', t), bone(k, 'CC_Base_L_Eye', t)
    if k in ('gry', 'grn'): return bone(k, 'eye.R', t), bone(k, 'eye.L', t)
    if k == 'sub':
        h = HEAD('sub', t); return h + V((-0.03, -0.09, 0.07)), h + V((0.03, -0.09, 0.07))
    at(t); ms = X[k]['ms']
    r = next(o for o in ms if o.name.startswith('AvatarRightEyeball')); l = next(o for o in ms if o.name.startswith('AvatarLeftEyeball'))
    return mesh_center(r), mesh_center(l)


def EM(k, t): r, l = EYES(k, t); return (r + l) / 2


def HEAD(k, t):
    nm = {'tng': 'CC_Base_Head', 'nip': 'CC_Base_Head', 'gry': 'Head', 'grn': 'Head', 'het': 'mixamorig:Head', 'rng': ('CC_Base_Head' if S.RING_CC else 'mixamorig:Head'), 'sub': 'Head'}[k]
    return bone(k, nm, t)


def FACE(k, t):
    d = EM(k, t) - HEAD(k, t); d.z = 0; return d.normalized() if d.length > 1e-4 else FWD


def fv(E, F, dist, side=0.0, up=0.0, lens=40, aim_dz=0.0):
    Lh = Z.cross(F).normalized()                      # to the person's left... (F x Z) is to their right
    return E + F * dist + Lh * side + Z * up, E + Z * aim_dz, lens


def PH(t): at(t); return X['sub']['phone'].matrix_world.translation.copy()


def HANDR(t):
    """the middle of the young man's right hand on the table"""
    P_ = '' if S.RING_CC else 'mixamorig:'
    h = bone('rng', P_ + 'RightHand', t); m = bone('rng', P_ + 'RightHandMiddle1', t); return h + (m - h) * 0.45


def CHEST(t):
    """between his three nipples, on the skin of his chest"""
    s = bone('nip', 'CC_Base_Spine02', t); F = FACE('nip', t)
    return V((s.x + 0.02, s.y, 0.0)) + F * 0.12 + Z * (1.275 * 1.80 / 1.78)


def keys():
    g = AN; k = []
    tg = g['tongue']; o1 = g['one1'][0]; te = g['ten']
    gr = g['grey']; e2 = g['eyes2']; th = g['thirty']
    gn = g['green']; e3 = g['eyes3']; fi = g['fifty']
    tw2 = g['two'][0]; e4 = g['eyes4']; hu = g['hundred']
    i5 = g['if5'][0]; ni = g['nipples']; ts = g['thousand']
    i6 = g['if6'][0]; sub = g['subscribed']; ch = g['channel']; o6 = g['one6'][0]; mi = g['million']
    an = g['and_'][0]; li = g['lift'][0]; ri = g['ring']; mid = g['middle'][0]; fo = g['folded']; pa = g['palm']
    pr = g['probably'][0]; hm = g['human']
    # 1 TONGUE: frame 1 close on Jake's face from his left-front (3/4 profile, so the tongue on the nose tip reads),
    #   already easing back; his face whole by "tongue"
    nose = lambda t: EM('tng', t) + FACE('tng', t) * 0.075 + Z * -0.035
    Ft = FACE('tng', 0.0)
    # Solo: fast movement in the first second: frame 1 right on the tongue tip, a quick pull-back and arc out to his
    #   head and shoulders by 0.7 s, then easing
    k += [(0.0, *fv(nose(0.0), Ft, 0.08, side=0.16, up=0.0, lens=48)),
          (0.70, *fv(nose(0.7), FACE('tng', 0.7), 0.52, side=0.30, up=0.05, lens=44, aim_dz=-0.02)),
          (tg[1], *fv(nose(tg[1]), FACE('tng', tg[1]), 0.66, side=0.28, up=0.05, lens=44, aim_dz=-0.03))]
    # 1b PULL back and up to his front-left: him + "1 in 10"
    ax, ay = S.TNG
    k += [(te[1] + 0.05, V((ax - 0.55, ay - 3.0, 1.85)), V((ax - 0.25, ay, 1.55)), 32)]
    # 2 GREY: slide right along the line, push in to her face on "grey eyes"; 2b ease back, "1 in 30"
    gx, gy = S.GRY
    k += [(gr[0] - 0.05, *fv(EM('gry', gr[0]), FACE('gry', gr[0]), 1.15, side=0.20, up=0.05, lens=40, aim_dz=-0.04)),
          (e2[1] + 0.05, *fv(EM('gry', e2[1]), FACE('gry', e2[1]), 0.46, side=0.04, up=0.01, lens=45, aim_dz=-0.01)),
          (th[1] + 0.05, V((gx - 0.6, gy - 2.9, 1.80)), V((gx - 0.3, gy, 1.50)), 32)]
    # 3 GREEN: glide right and in low to her eyes (from a little below this time); 3b rise back, "1 in 50"
    nx, ny = S.GRN
    k += [(gn[0] - 0.05, *fv(EM('grn', gn[0]), FACE('grn', gn[0]), 1.05, side=-0.25, up=-0.10, lens=40, aim_dz=-0.03)),
          (e3[1] + 0.05, *fv(EM('grn', e3[1]), FACE('grn', e3[1]), 0.45, side=-0.05, up=-0.01, lens=45, aim_dz=0.0)),
          (fi[1] + 0.05, V((nx - 0.55, ny - 2.9, 1.85)), V((nx - 0.3, ny, 1.50)), 32)]
    # 4 TWO: slide right and in to the teen's eyes; drift from his right (blue) eye to his left (brown) eye; 4b up, "1 in 200"
    def teen_eye(t, w):
        r, l = EYES('het', t); return r + (l - r) * w
    Fh = FACE('het', tw2)
    k += [(tw2 + 0.05, *fv(teen_eye(tw2, 0.5), Fh, 0.75, side=0.10, up=0.03, lens=42)),
          (g['different'][1], *fv(teen_eye(g['different'][1], 0.35), Fh, 0.30, side=0.03, up=0.005, lens=48)),
          (e4[1], *fv(teen_eye(e4[1], 0.62), Fh, 0.27, side=-0.02, up=0.005, lens=48))]
    hx, hy = S.HET
    k += [(hu[1] - 0.05, V((hx + 0.5, hy - 3.0, 1.95)), V((hx - 0.25, hy, 1.50)), 32)]
    # 5 NIPPLES: glide right and down to his bare chest, all three nipples, drifting down to the small third one;
    #   5b pull back to him, "1 in 1,000"
    px, py = S.NIP; Fn = FACE('nip', i5)
    k += [(i5 + 0.25, CHEST(i5 + 0.25) + Fn * 1.25 + V((0.15, 0, 0.10)), CHEST(i5 + 0.25), 40),
          (ni[1], CHEST(ni[1]) + Fn * 0.78 + V((0.03, 0, 0.02)), CHEST(ni[1]) + V((0.01, 0, -0.015)), 45),
          (ts[0] + 0.12, V((px - 0.1, py - 1.6, 1.45)), V((px - 0.1, py, 1.35)), 34)]
    # 6 PHONE: up over the girl's head and down into her own view of the phone; she taps Subscribe
    side = -1.0
    def OS(t, k_=1.0):
        p_ = PH(t); b_ = EM('sub', t) + V((side * 0.05, 0.04, 0.30))
        return p_ + (b_ - p_) * k_
    ux, uy = S.SUB
    k += [(sub[0] + 0.05, OS(sub[0] + 0.05, 1.10), PH(sub[0] + 0.05), 42),
          (S.TAP + 0.10, OS(S.TAP + 0.10, 0.90), PH(S.TAP + 0.10), 50),
          (ch[1] - 0.05, OS(ch[1] - 0.05, 0.86), PH(ch[1] - 0.05), 52)]
    # 6b LIFT up off the phone, high over the street; "1 in 3,000,000" rises over the crowd
    k += [(o6 + 0.15, HEAD('sub', o6) + V((side * 0.9, -0.9, 0.9)), PH(o6 + 0.15), 34),
          (g['three2'][1] + 0.05, V((ux + 1.0, uy - 7.0, 8.0)), V((ux, uy + 24.0, 12.0)), 30),
          (mi[1] + 0.0, V((ux + 1.3, uy - 10.5, 12.0)), V((ux + 0.6, uy + 28.0, 14.0)), 30)]
    # 7 DIVE down to the young man at the table; 7b close and low in front of his hand: the ring finger strains up;
    # 7c slide round to his right side, low: the middle finger folded under the palm; 7d up and back to his face
    rx, ry = S.RNG
    k += [(li - 0.02, V((rx - 0.2, ry - 3.4, 2.2)), HANDR(li) + V((0, 0, 0.30)), 34),
          (li + 0.30, HANDR(li + 0.3) + V((0.10, -0.75, 0.24)), HANDR(li + 0.3), 40),
          (ri[1] + 0.10, HANDR(ri[1]) + V((-0.34, -0.22, 0.05)), HANDR(ri[1]) + V((0, 0, 0.03)), 46),   # low from his side: the lifted ring finger shows against the street
          (mid + 0.10, HANDR(mid) + V((-0.24, -0.30, 0.16)), HANDR(mid) + V((0, 0, -0.01)), 48),
          (fo[1], HANDR(fo[1]) + V((-0.40, -0.06, 0.09)), HANDR(fo[1]) + V((0, 0, -0.01)), 48),
          (pa[1], HANDR(pa[1]) + V((-0.38, -0.14, 0.15)), HANDR(pa[1]), 48)] if not S.RING_CC else [(li - 0.02, V((rx - 0.2, ry - 3.4, 2.2)), HANDR(li) + V((0, 0, 0.30)), 34)]
    if S.RING_CC:
        # v4 (Solo): from above and in front, a little to the little-finger side, so all five fingers on the wood read,
        # the middle finger folding under and the ring finger lifting; a slow creep round and in, never still
        ps = 1.0 if (bone('rng', 'RightHandPinky1', li).x - bone('rng', 'RightHandIndex1', li).x) > 0 else -1.0
        AIM = lambda t: HANDR(t) + V((0.008, -0.065, 0.0))      # the middle of the whole hand, fingertips included
        k += [(li + 0.30, AIM(li + 0.3) + V((0.10 * ps, -0.44, 0.38)), AIM(li + 0.3), 40),
              (ri[1] + 0.10, AIM(ri[1]) + V((0.17 * ps, -0.38, 0.32)), AIM(ri[1]), 42),
              (mid + 0.10, AIM(mid) + V((0.22 * ps, -0.33, 0.29)), AIM(mid), 43),
              (fo[1], AIM(fo[1]) + V((0.26 * ps, -0.29, 0.26)), AIM(fo[1]), 44),
              (pa[1], AIM(pa[1]) + V((0.29 * ps, -0.25, 0.24)), AIM(pa[1]), 44)]
    Fr = FACE('rng', pr + 0.4)
    k += [(pr + 0.45, *fv(EM('rng', pr + 0.45), Fr, 1.25, side=0.15, up=0.02, lens=40, aim_dz=-0.18)),
          (hm[1] + 0.2, *fv(EM('rng', hm[1]), FACE('rng', hm[1]), 1.00, side=0.05, up=0.0, lens=42, aim_dz=-0.12)),
          (S.F_(S.LAST), *fv(EM('rng', S.F_(S.LAST)), FACE('rng', S.F_(S.LAST)), 0.85, side=-0.05, up=0.0, lens=44, aim_dz=-0.10))]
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


RK = [(sub[0] - 0.25, 0.0), (sub[0] + 0.05, need_roll(sub[0] + 0.05)), (ch[1] - 0.05, need_roll(ch[1] - 0.05)), (AN['one6'][0] + 0.2, 0.0)]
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
BEATS = dict(b1_tongue_on_nose=0.04, b1b_tongue=g['tongue'][1], b1c_one_in_10=g['ten'][1],
             b2_grey_eyes=g['eyes2'][0] + 0.1, b2b_one_in_30=g['thirty'][1],
             b3_green_eyes=g['eyes3'][0] + 0.1, b3b_one_in_50=g['fifty'][1],
             b4_two_colors=g['colored'][0] + 0.1, b4b_brown_side=g['eyes4'][1], b4c_one_in_200=g['hundred'][1] - 0.1,
             b5_three_nipples=g['nipples'][1], b5b_one_in_1000=g['thousand'][0] + 0.12,
             b6_phone_tap=S.TAP, b6b_subscribed=g['channel'][0] + 0.1, b6c_one_in_3_million=g['million'][1],
             b7_dive=g['and_'][0] + 0.3, b7a_ring_finger=g['ring'][1] + 0.1, b7b_middle_folded=g['folded'][1],
             b7c_under_palm=g['palm'][0], b7d_arent_human=g['human'][1], b7e_end=S.F_(S.LAST))


def xpos(f):
    """the young man's head on screen (normalised, y up): crown and chin, for the red X in post"""
    from bpy_extras.object_utils import world_to_camera_view
    sc.frame_set(f); arm = X['rng']['arm']; hb = arm.pose.bones['CC_Base_Head' if S.RING_CC else 'mixamorig:Head']
    top = arm.matrix_world @ hb.tail; hd = arm.matrix_world @ hb.head
    up = (top - hd).normalized(); chin = hd + up * -0.02; crown = hd + up * 0.22
    a_ = world_to_camera_view(sc, rcam, crown); b_ = world_to_camera_view(sc, rcam, chin)
    return [[a_.x, a_.y], [b_.x, b_.y]]


if os.environ.get('XPOS'):
    json.dump({f: xpos(f) for f in range(T(AN['arent'][0]) - 1, S.LAST + 1)}, open(os.environ['XPOS'], 'w')); print('XPOS saved', flush=True)
STILLS = os.environ.get('STILLS')
if os.environ.get('SAVE'):
    if os.environ.get('CAMCHECK', '1') != '0': cam_check()
    sc['beats'] = json.dumps({k: T(v) for k, v in BEATS.items()})
    sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'], compress=False)
    print('SAVED', os.environ['SAVE'], flush=True)
    if not STILLS: os._exit(0)
if STILLS:
    os.makedirs(OUT, exist_ok=True)
    only = os.environ.get('SHOTS')
    for nm, t in BEATS.items():
        if only and nm not in only.split(','): continue
        f = T(t); sc.frame_set(f)
        sc.render.filepath = os.path.join(OUT, f'{nm}.png'); bpy.ops.render.render(write_still=True)
        print('STILL', nm, 'frame', f, 'voice', round(t, 2), flush=True)
    os._exit(0)
if os.environ.get('CAST'):
    os.makedirs(OUT, exist_ok=True)
    sc.camera = cam; cam.constraints.clear(); cam.animation_data_clear(); cam.data.animation_data_clear()
    cam.data.dof.use_dof = False
    only = os.environ.get('SHOTS'); shots = []
    calm = dict(tng=4.0, gry=6.0, grn=3.0, het=3.0, nip=4.0, sub=4.0, rng=6.0)
    for k, (x, y) in S.SPOTS.items():
        t = calm[k]
        for nm, off in (('front', V((0.0, -3.4, 1.0))), ('side', V((3.4, 0.0, 1.0))), ('back', V((0.0, 3.4, 1.0)))):
            shots.append((f'{k}_{nm}', t, V((x, y, 0)) + off, V((x, y, 0.92)), 30))
    def eye_shot(nm, k, t, dist, lens=50, w=0.5):
        at(t); r, l = EYES(k, t); E = r + (l - r) * w; F = FACE(k, t); shots.append((nm, t, E + F * dist, E, lens))
    at(0.5); n_ = EM('tng', 0.5) + FACE('tng', 0.5) * 0.075 + Z * -0.035; Lh = Z.cross(FACE('tng', 0.5)).normalized()
    shots.append(('tng_tongue_side', 0.5, n_ + Lh * 0.30 + FACE('tng', 0.5) * 0.05, n_, 50))
    shots.append(('tng_tongue_front', 0.5, n_ + FACE('tng', 0.5) * 0.35 + Lh * 0.06, n_, 50))
    eye_shot('gry_eyes_closeup', 'gry', AN['eyes2'][0], 0.42)
    eye_shot('grn_eyes_closeup', 'grn', AN['eyes3'][0], 0.42)
    eye_shot('het_eyes_closeup', 'het', AN['colored'][0], 0.30)
    t = AN['nipples'][0]; c_ = CHEST(t); shots.append(('nip_chest', t, c_ + FACE('nip', t) * 0.6, c_, 45))
    t = S.TAP - 0.3; p = PH(t)
    for nm, dv in (('sub_phone_own_view', None), ('sub_phone_side', V((-0.35, -0.15, 0.05))), ('sub_phone_front', V((0.0, -0.40, 0.0)))):
        shots.append((nm, t, (p + (EM('sub', t) + V((-0.05, 0.04, 0.30)) - p) * 0.9) if dv is None else p + dv, p, 48))
    for nm, t, dv in (('rng_hand_front', AN['ring'][1] + 0.1, V((0.03, -0.36, 0.08))), ('rng_hand_side', AN['folded'][1], V((-0.34, -0.10, 0.025))),
                      ('rng_hand_top', AN['folded'][1], V((0.0, -0.12, 0.40))), ('rng_hand_back', AN['folded'][1], V((0.15, 0.30, 0.25)))):
        hp = HANDR(t); shots.append((nm, t, hp + dv, hp, 45))
    eye_shot('rng_face_strain', 'rng', AN['finger1'][1], 0.75, 45)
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
