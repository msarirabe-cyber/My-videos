"""impossible_long - the one continuous camera + render (16:9). Same tool as ring_finger_short/rf_render.
  python il_render.py -- FIRST LAST OUTDIR [W H SAMPLES]      SAVE=path (save the built scene)   STILLS=1 (beat stills)
  PTS=path (screen positions of the points the red lines/arrows hang on, every frame, for il_overlay.py)"""
import bpy, sys, os, math, json
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'impossible_long/scripts', REPO + 'blue_eyes_short/scripts', REPO + 'one_in_a_million_short/scripts']
import il_build as BB, il_scene as S, om_common as C
from be_cam import interp
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]
F0, F1, OUT = int(a[0]), int(a[1]), a[2]
W, H, SAMP = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (1280, 720, 32)
X = BB.build(W, H, SAMP)
sc, cam = X['sc'], X['cam']
AN = S.AN; T = S.T
Z = V((0, 0, 1))


def at(t): sc.frame_set(T(t)); bpy.context.view_layer.update()


def bone(k, name, t, tail=False):
    at(t); arm = X[k]['arm']; pb = arm.pose.bones[name]; return arm.matrix_world @ (pb.tail if tail else pb.head)


def bn(k, *names):
    pb = X[k]['arm'].pose.bones
    return next(n for n in names if n in pb)


def HEAD(k, t):
    """middle of the head (halfway up the head bone)"""
    h = X[k]['head']; a_, b_ = bone(k, h, t), bone(k, h, t, True)
    if (b_ - a_).z < 0.06 or (b_ - a_).length > 0.3: return a_ + Z * 0.09      # rigs whose bone tails point anywhere
    return (a_ + b_) / 2


def FWD(k):
    h = S.SPOT[k][2]; return V((math.sin(math.radians(h)), -math.cos(math.radians(h)), 0))


def LEFT(k):
    f = FWD(k); return Z.cross(f).normalized()          # the person's left


def fv(P, F, dist, side=0.0, up=0.0, lens=40, aim_dz=0.0, Lk=None):
    """camera in front of P along F (dist), `side` toward the person's left, `up` above"""
    L = Z.cross(F).normalized()
    return P + F * dist + L * side + Z * up, P + Z * aim_dz, lens


def HAND(k, side, t):
    return bone(k, bn(k, side + 'Hand', 'mixamorig:' + side + 'Hand', 'CC_Base_' + side[0] + '_Hand'), t)


def keys():
    g = AN; k = []
    # 1 OPENING: frame 1 tight on the host straining his elbow toward his mouth (from his front-left, wide lens),
    #   a quick pull-back over the coffee table by ~1.4 s shows the room and the people, then a slow creep
    hf = lambda t: HEAD('host', t) + V((0, 0, -0.06))
    F = FWD('host')
    k += [(0.0, *fv(hf(0.0), F, 0.42, side=0.20, up=-0.02, lens=28)),
          (0.7, *fv(hf(0.7), F, 0.95, side=0.35, up=0.08, lens=28, aim_dz=-0.05)),
          (1.6, V((1.55, -1.25, 1.95)), V((1.05, -3.6, 1.05)), 24),
          (g['impossible'][0], V((1.35, -1.10, 2.00)), V((0.95, -3.7, 1.05)), 24),
          (g['do'][1] if 'do' in g else 4.9, V((1.15, -1.05, 1.95)), V((0.70, -3.6, 1.15)), 25)]
    # 2 PALM: glide left and in to her left shoulder; her hand comes up beside it and stops short
    Fp, Lp = FWD('palm'), LEFT('palm')
    sh = lambda t: bone('palm', bn('palm', 'LeftShoulder', 'LeftArm', 'Bip01 L UpperArm'), t, False)
    k += [(g['palm'][0] - 0.15, *fv(sh(g['palm'][0]) + Z * 0.05, Fp, 1.25, side=0.65, up=0.08, lens=34)),
          (g['shoulder'][0], *fv(sh(g['shoulder'][0]) + Z * 0.06, Fp, 0.95, side=0.55, up=0.06, lens=36)),
          (g['you1'][0], *fv(sh(g['you1'][0]) + Z * 0.06, Fp, 0.88, side=0.52, up=0.05, lens=37))]
    # 3 PINCH: pull back and swing right to the teen by the couch, then push in on his face (the clip on his nose)
    Fn = FWD('pinch')
    k += [(g['pinch'][1], *fv(HEAD('pinch', g['pinch'][1]), Fn, 1.35, side=-0.30, up=0.05, lens=34, aim_dz=-0.05)),
          (g['hum'][1], *fv(HEAD('pinch', g['hum'][1]), Fn, 0.62, side=-0.12, up=0.0, lens=40, aim_dz=-0.03)),
          (g['cant1'][1] + 0.1, *fv(HEAD('pinch', g['cant1'][1]) + Z * -0.25, Fn, 1.30, side=-0.25, up=0.15, lens=34)),
          (g['nose2'][1], *fv(HEAD('pinch', g['nose2'][1]), Fn, 0.70, side=-0.15, up=0.0, lens=40, aim_dz=-0.03))]
    # 4 SUB: across the room to the man by the side wall; on his face as his finger touches his nose, then follow the
    #   finger down onto the phone and the button
    Fs = FWD('sub')
    ph = lambda t: X['sub']['phone'].matrix_world.translation.copy() if (at(t) or True) else None
    tm = (g['nose2'][1] + g['index'][0]) / 2
    c0 = fv(HEAD('pinch', g['nose2'][1]), Fn, 0.70, side=-0.15, up=0.0)[0]
    c1 = fv(HEAD('sub', g['index'][0]) + Z * -0.12, Fs, 1.30, side=0.35, up=0.05)[0]
    k += [(tm, c0.lerp(c1, 0.45) + Z * 0.10, HEAD('sub', tm) + Z * -0.12, 36)]
    k += [(g['index'][0], *fv(HEAD('sub', g['index'][0]) + Z * -0.12, Fs, 1.30, side=0.35, up=0.05, lens=34)),
          (g['nose3'][1], *fv(HEAD('sub', g['nose3'][1]), Fs, 0.80, side=0.20, up=0.0, lens=40, aim_dz=-0.02)),
          # round to his left (phone) side and up over his left shoulder, so the screen and the button face the lens
          (g['subscribe'][0], ph(g['subscribe'][0]) + Fs * 0.45 + LEFT('sub') * 0.55 + Z * 0.25, ph(g['subscribe'][0]), 38),
          (S.TAP + 0.1, ph(S.TAP) - Fs * 0.12 + LEFT('sub') * 0.42 + Z * 0.42, ph(S.TAP), 42),
          # then back out in front of him (his face and the phone), creeping out through "extremely difficult"
          (g['many'][0] + 0.2, *fv(HEAD('sub', g['many'][0] + 0.2) + Z * -0.22, Fs, 1.05, side=0.45, up=0.05, lens=36)),
          (g['difficult'][0] - 0.2, *fv(HEAD('sub', g['difficult'][0] - 0.2) + Z * -0.25, Fs, 1.35, side=0.55, up=0.12, lens=34))]
    # 5 RING: up and over to the man at the tall table; from above and in front onto his hand, a slow creep in
    HR = lambda t: (lambda h_, m_: h_ + (m_ - h_) * 0.45)(bone('ring', 'RightHand', t), bone('ring', 'RightHandMiddle1', t))
    ps = 1.0 if (bone('ring', 'RightHandPinky1', g['fold'][0]).x - bone('ring', 'RightHandIndex1', g['fold'][0]).x) > 0 else -1.0
    AIM = lambda t: HR(t) + V((0.008, -0.065, 0.0))
    AIM2 = lambda t: AIM(t) + V((0.0, -0.03, -0.012))
    k += [(g['fold'][0] - 0.1, AIM2(g['fold'][0]) + V((0.10 * ps, -0.66, 0.40)), AIM2(g['fold'][0]), 38),
          (g['palm2'][1], AIM2(g['palm2'][1]) + V((0.10 * ps, -0.48, 0.17)), AIM2(g['palm2'][1]), 40),
          (g['ring'][1] + 0.25, AIM2(g['ring'][1] + 0.25) + V((0.13 * ps, -0.42, 0.13)), AIM2(g['ring'][1] + 0.25), 42),
          (g['tendon'][0], AIM2(g['tendon'][0]) + V((0.17 * ps, -0.39, 0.13)), AIM2(g['tendon'][0]), 43),
          (g['middle2'][1] + 0.2, AIM2(g['middle2'][1]) + V((0.21 * ps, -0.37, 0.14)), AIM2(g['middle2'][1]), 43)]
    # 6 TICK: back across to the teen at the front: his hands on his ribs, his blank face; push in to his head for
    #   the brain X-ray
    Ft = FWD('tick')
    chest = lambda t: bone('tick', 'mixamorig:Spine2', t)
    k += [(g['tickle'][0], *fv(chest(g['tickle'][0]), Ft, 1.55, side=-0.20, up=0.25, lens=32)),
          (g['nothing'][1], *fv(chest(g['nothing'][1]) + Z * 0.15, Ft, 1.25, side=-0.15, up=0.18, lens=34)),
          (g['brain1'][1], *fv(HEAD('tick', g['brain1'][1]), Ft, 0.80, side=-0.10, up=0.03, lens=38)),
          (g['ignores'][1], *fv(HEAD('tick', g['ignores'][1]), Ft, 0.68, side=-0.08, up=0.02, lens=40))]
    # 7 COAT: slide left and down to the man on the chair, from his front-right so his straight back and flat feet read;
    #   he pushes to stand and can't
    Fc = FWD('coat'); hip = lambda t: bone('coat', 'mixamorig:Hips', t)
    k += [(g['sit'][0], *fv(hip(g['sit'][0]) + Z * 0.15, Fc, 1.90, side=-0.75, up=0.55, lens=30)),
          (g['straight'][1], *fv(hip(g['straight'][1]) + Z * 0.15, Fc, 1.70, side=-0.85, up=0.40, lens=31)),
          (g['stand'][0], *fv(hip(g['stand'][0]) + Z * 0.20, Fc, 1.55, side=-0.95, up=0.35, lens=32)),
          (g['cant2'][0], *fv(hip(g['cant2'][0]) + Z * 0.25, Fc, 1.50, side=-1.05, up=0.30, lens=32)),
          (g['balance'][1], *fv(hip(g['balance'][1]) + Z * 0.25, Fc, 1.45, side=-1.10, up=0.30, lens=33))]
    # 8 SWAL: through the balcony doorway to the woman with the glass; push in on her mouth and throat as she sips
    Fw = FWD('swal')
    k += [(g['breathe'][1], *fv(HEAD('swal', g['breathe'][1]) + Z * -0.05, Fw, 1.35, side=-0.35, up=0.05, lens=34)),
          (g['swallow1'][1], *fv(HEAD('swal', g['swallow1'][1]) + Z * -0.08, Fw, 0.75, side=-0.30, up=0.0, lens=40)),
          (g['flap'][0], *fv(HEAD('swal', g['flap'][0]) + Z * -0.10, Fw, 0.66, side=-0.42, up=-0.02, lens=42)),
          (g['swallow2'][1], *fv(HEAD('swal', g['swallow2'][1]) + Z * -0.10, Fw, 0.62, side=-0.45, up=-0.02, lens=42))]
    # 9 SNZ: slide along the balcony to the blonde man: on his wide-open eyes, then the sneeze shuts them
    Fz = FWD('snz')
    k += [(g['sneeze'][0], *fv(HEAD('snz', g['sneeze'][0]), Fz, 1.00, side=0.25, up=0.03, lens=36)),
          (g['open_'][1], *fv(HEAD('snz', g['open_'][1]), Fz, 0.62, side=0.12, up=0.0, lens=42)),
          (g['shuts'][1], *fv(HEAD('snz', g['shuts'][1]), Fz, 0.70, side=0.14, up=0.0, lens=42)),
          (59.3, *fv(HEAD('snz', 59.3), Fz, 0.85, side=0.18, up=0.02, lens=40))]
    # 10 ELB: round behind the girl at the far end of the balcony: her hands behind her back, the elbows stop apart
    Fe = FWD('elb'); bk = lambda t: bone('elb', 'Spine1', t)
    k += [(g['behind'][1], *fv(bk(g['behind'][1]), -Fe, 1.45, side=0.30, up=0.15, lens=34)),     # leave the sneeze man at 59.3 s: no whip
          (g['elbows'][1], *fv(bk(g['elbows'][1]) + Z * 0.05, -Fe, 1.05, side=0.15, up=0.10, lens=36)),
          (g['far'][1], *fv(bk(g['far'][1]) + Z * 0.05, -Fe, 0.95, side=0.10, up=0.10, lens=37))]
    # 11 MIR: over the woman's shoulder into the mirror: her reflected eyes jump left and right
    # aim at her reflected head (behind the glass) with a longer lens, so her face in the mirror fills the frame
    g_ = [(o, p_) for o in X['mir']['mirror'].children for p_ in o.data.polygons
          if o.data.materials and 'mirror' in o.data.materials[p_.material_index].name.lower()]
    mc = sum(((o.matrix_world @ p_.center) * p_.area for o, p_ in g_), V()) / sum(p_.area for o, p_ in g_)
    mn = sum(((o.matrix_world.to_3x3() @ p_.normal).normalized() * p_.area for o, p_ in g_), V()).normalized()
    REF = lambda t: (lambda h_: h_ - 2 * (h_ - mc).dot(mn) * mn)(HEAD('mir', t))
    OVER = lambda t, b, sd, up: HEAD('mir', t) - FWD('mir') * b + LEFT('mir') * sd + Z * up
    k += [(g['look'][1], *fv(HEAD('mir', g['look'][1]), -FWD('mir'), 1.10, side=-0.35, up=0.10, lens=34)),
          (g['eyes2'][1], OVER(g['eyes2'][1], 0.42, 0.24, 0.07), REF(g['eyes2'][1]), 55),
          (g['never'][1] + 0.4, OVER(g['never'][1] + 0.4, 0.36, 0.22, 0.06), REF(g['never'][1] + 0.4), 62),
          # round to her side for the brain X-ray (from behind, her hair hid it)
          (g['brain2'][1], *fv(HEAD('mir', g['brain2'][1]), -FWD('mir'), 0.22, side=0.62, up=0.03, lens=40)),
          (g['jump'][1], *fv(HEAD('mir', g['jump'][1]), -FWD('mir'), 0.12, side=0.56, up=0.03, lens=42))]
    # 12 KISS: back into the room and up: everyone tries to kiss an elbow; the camera keeps drifting to the end
    tk = (g['jump'][1] + g['kiss'][0] + 0.2) / 2
    k += [(tk, V((0.45, -2.35, 2.25)), V((1.15, -3.45, 1.15)), 24),
          (g['kiss'][0] + 0.2, V((1.9, -0.55, 2.25)), V((1.25, -3.2, 1.1)), 22),
          (g['nobody'][0], V((2.1, -0.45, 2.35)), V((1.35, -3.3, 1.1)), 22),
          (S.F_(S.LAST), V((2.35, -0.35, 2.45)), V((1.50, -3.3, 1.05)), 22)]
    return k


K = keys()
for i in range(1, len(K)): assert K[i][0] > K[i - 1][0], ('keys out of order', i, K[i - 1][0], K[i][0])
tgt_o = C.link(bpy.data.objects.new('cam_tgt', None))
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt_o; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
for f in range(1, S.LAST + 1):
    c, gg, lens = interp(K, S.F_(f))
    cam.location = c; cam.keyframe_insert('location', frame=f)
    tgt_o.location = gg; tgt_o.keyframe_insert('location', frame=f)
    cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
for o in (cam, tgt_o, cam.data):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
cam.data.clip_start = 0.02
cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt_o
for f in range(1, S.LAST + 1):
    c, gg, lens = interp(K, S.F_(f)); d = (c - gg).length
    cam.data.dof.aperture_fstop = 5.6 if d < 1.2 else (8.0 if d < 3.0 else 64.0)
    cam.data.dof.keyframe_insert('aperture_fstop', frame=f)
print('KEYS', [(round(k_[0], 2), tuple(round(v, 2) for v in k_[1]), round(k_[3])) for k_ in K], flush=True)


def cam_check():
    """camera never passes through a mesh between two frames, and never sits inside one"""
    bad = []; prev = None
    for f in range(1, S.LAST + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        p = cam.matrix_world.translation.copy()
        if prev is not None and (p - prev).length > 1e-4:
            d = p - prev; hit, loc, nrm, idx, ob, _ = sc.ray_cast(dg, prev, d.normalized(), distance=d.length)
            if hit: bad.append((f, ob.name))
        prev = p
    print('CAMERA PATH HITS', bad[:60], len(bad), flush=True)
    return bad


BEATS = dict(b01_opening=0.04, b01b_room=AN['impossible'][0], b02_palm=AN['shoulder'][1], b02b_elbow=AN['you1'][0],
             b03_pinch=AN['hum'][1], b03b_cant=AN['cant1'][1] + 0.1, b04_nose=AN['nose3'][1], b04b_tap=S.TAP,
             b05_fold=AN['palm2'][1], b05b_ring=AN['ring'][1] + 0.3, b06_tickle=AN['tickle'][1], b06b_brain=AN['brain1'][1] + 0.6,
             b07_chair=AN['straight'][1], b07b_stand=AN['leaning'][1], b08_sip=AN['swallow1'][1], b08b_flap=AN['airway'][0],
             b09_eyes_open=AN['open_'][1], b09b_shut=AN['shuts'][1], b10_elbows=AN['together'][1], b11_mirror=AN['eyes2'][1],
             b11b_brain=AN['vision'][1], b12_kiss=AN['elbow2'][1], b12b_end=S.F_(S.LAST),
             b04c_travel=(AN['nose2'][1] + AN['index'][0]) / 2, b12a_try=AN['kiss'][0] - 0.9, b05c_stuck=AN['stuck'][0])
STILLS = os.environ.get('STILLS')
if os.environ.get('STILLS_ONLY'): BEATS = {k: v for k, v in BEATS.items() if k in os.environ['STILLS_ONLY'].split(',')}
if os.environ.get('SAVE'):
    if os.environ.get('CAMCHECK', '1') != '0': cam_check()
    sc['beats'] = json.dumps({k: T(v) for k, v in BEATS.items()})
    cast = {k: dict(arm=X[k]['arm'].name, head=X[k]['head']) for k in S.CAST if k in X}
    if 'sub' in X: cast['sub']['phone'] = X['sub']['phone'].name
    if 'mir' in X:
        cast['mir']['mirror'] = X['mir']['mirror'].name
        g_ = [(o, p_) for o in X['mir']['mirror'].children for p_ in o.data.polygons
              if o.data.materials and 'mirror' in o.data.materials[p_.material_index].name.lower()]
        A_ = sum(p_.area for o, p_ in g_)
        cc_ = sum(((o.matrix_world @ p_.center) * p_.area for o, p_ in g_), V()) / A_
        nn_ = sum(((o.matrix_world.to_3x3() @ p_.normal).normalized() * p_.area for o, p_ in g_), V()).normalized()
        cast['mir']['plane'] = [list(cc_), list(nn_)]
        print('MIRROR plane', cc_, nn_, flush=True)
    sc['cast'] = json.dumps(cast)
    sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'], compress=False)
    print('SAVED', os.environ['SAVE'], flush=True)
    if not STILLS: os._exit(0)
os.makedirs(OUT, exist_ok=True)
if STILLS:
    for nm, t in BEATS.items():
        sc.frame_set(T(t)); sc.render.filepath = os.path.join(OUT, nm + '.png'); bpy.ops.render.render(write_still=True)
    os._exit(0)
st = sc.render.image_settings; st.file_format = 'JPEG'; st.quality = 95
for f in range(F0, F1 + 1):
    p = os.path.join(OUT, f'{f:04d}.jpg')
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p + '.tmp.jpg'; bpy.ops.render.render(write_still=True); os.replace(p + '.tmp.jpg', p)
os._exit(0)
