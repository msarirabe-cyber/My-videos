"""one_in_six_million_short - the one continuous camera + render.
  render: python sm_render.py -- FIRST LAST OUTDIR [W H SAMPLES]       (skips frames already there)
  test:   LIST=10,60 CROWD=0 python sm_render.py -- 1 404 OUT 270 480 6
  stills: STILLS=1 python sm_render.py -- 0 0 OUTDIR 540 960 16        (one still per beat + extra views, named)
Shots (voice time from sm_words.json; whatever the voice names is in frame when it is said), one camera, no cuts:
 EYE     frame 1: tight on her green eye, already pulling back fast; her face and brown hair by "brown hair"     < 1 s on the eye
 RISE    up and back over the square: she stands at the front of ~450 people, "1 in 450" rises beside her   "one in four hundred fifty"
 GLIDE   north over the roofs and down to the big man, low angle on "tall" (a head over everyone)          "six feet tall"
 CRANE   up and back: the plaza crowd (stadium size), "1 in 9,000" rises behind him                       "one in nine thousand"
 DOWN    down behind his shoulder into his phone (Solo's channel page), he taps Subscribe on "subscribed"  "subscribed to my channel"
 LIFT    up off the phone, high over the plaza and the city, "1 in 6,000,000" rises                       "one in six million"
 DIVE    down to Jake's hand on the cafe table (middle finger folded under), the ring finger lifts         "lift your ring finger like this"
 RISE    up to Jake's face while everyone round him turns to stare, slow push in to the end               "you're not human"
"""
import bpy, sys, os, math
sys.path[:0] = ['/home/user/My-videos/six_million_short/scripts', '/home/user/My-videos/blue_eyes_short/scripts',
                '/home/user/My-videos/one_in_a_million_short/scripts']
import sm_build as BB, sm_scene as S, om_common as C
from be_cam import interp
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]
F0, F1, OUT = int(a[0]), int(a[1]), a[2]
W, H, SAMP = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (540, 960, 16)
X = BB.build(W, H, SAMP)
sc, cam = X['sc'], X['cam']
T = S.T; AN = S.AN
Z = V((0, 0, 1))


def at(t): sc.frame_set(T(t)); bpy.context.view_layer.update()


def bone_w(who, name, t):
    at(t); arm = X[who]['arm']; return arm.matrix_world @ arm.pose.bones[name].head


def WE(t):
    at(t); wa = X['green']['arm']; pb = wa.pose.bones
    return wa.matrix_world @ ((pb['Bip01 LEyeBlinkTop'].head + pb['Bip01 REyeBlinkTop'].head) / 2)


def WEYE_R(t):
    """her right eye (the one nearer the camera on frame 1)"""
    at(t); wa = X['green']['arm']; return wa.matrix_world @ wa.pose.bones['Bip01 REyeBlinkTop'].head


def WFACE(t):
    at(t); wa = X['green']['arm']
    d = WE(t) - wa.matrix_world @ wa.pose.bones['Head'].head; d.z = 0; return d.normalized()


def face_view(E, F, dist, side=0.0, up=0.0, lens=40, aim_dz=0.0):
    Lh = Z.cross(F).normalized()
    return E + F * dist + Lh * side + Z * up, E + Z * aim_dz, lens


gx, gy = S.GREEN; mx, my = S.MAN; jx, jy = S.JAKE; tx, ty = S.TABLE
MAN_H = lambda t: bone_w('man', 'Head', t)
JAKE_H = lambda t: bone_w('jake', 'CC_Base_Head', t)


def PH(t):
    at(t); return X['man']['phone'].matrix_world.translation.copy()


def PV(t, d, e, x=0.0):
    """his own view of the phone: out along the screen normal, back toward his chest, so the screen reads upright"""
    at(t); M = X['man']['phone'].matrix_world
    return M.translation + M.col[2].xyz * d - M.col[1].xyz * e - M.col[0].xyz * x


def HAND(t):
    """Jake's right hand: the knuckles of the middle finger (the hand's middle), a little above the back of the hand"""
    at(t); arm = X['jake']['arm']; pb = arm.pose.bones
    return arm.matrix_world @ ((pb['CC_Base_R_Mid1'].head + pb['CC_Base_R_Ring1'].head) / 2)


def keys():
    g = AN; k = []
    hair = g['hair']; o1 = g['one1'][0]; fi = g['fifty'][1]; six = g['six1'][0]; tall = g['tall']
    o2 = g['one2'][0]; th = g['thousand'][1]; bu = g['but'][0]; sub = g['subscribed']; ch = g['channel']
    o3 = g['one3'][0]; mi = g['million'][1]; lift = g['lift'][0]; ring = g['ring'][0]; lk = g['like'][0]
    no = g['not_'][0]; hu = g['human'][1]
    # EYE: tight on her right eye and already moving back on frame 1; by "eyes" her face, by "brown hair" face and hair
    F = WFACE(0.0)
    k += [(0.0, *face_view(WEYE_R(0.0), F, 0.085, side=0.0, up=0.0, lens=50)),
          (0.45, *face_view(WEYE_R(0.45), WFACE(0.45), 0.20, side=0.02, up=0.02, lens=48)),
          (0.95, *face_view(WE(0.95), WFACE(0.95), 0.62, side=0.10, up=0.12, lens=42, aim_dz=0.02)),
          (hair[1] - 0.05, *face_view(WE(hair[1] - 0.05), WFACE(hair[1]), 1.05, side=0.25, up=0.45, lens=38, aim_dz=0.04))]
    # RISE up and back over the square: she is at the front of the crowd, the number rises beside her
    k += [(o1 + 0.15, V((gx + 1.4, gy - 6.5, 4.2)), V((gx + 1.3, gy + 2.0, 1.0)), 30),
          (fi + 0.05, V((gx + 2.0, gy - 10.5, 8.0)), V((gx + 1.6, gy + 3.5, 0.8)), 28)]
    # GLIDE north over the roofs and down to the big man; low and close on "tall", looking up at him
    k += [(six - 0.25, V((mx + 1.5, my - 30.0, 16.0)), V((mx, my, 1.5)), 32),
          (tall[0] - 0.05, V((mx + 1.1, my - 4.6, 1.2)), V((mx, my, 1.55)), 30),
          (tall[1] + 0.12, V((mx + 0.9, my - 3.4, 0.75)), V((mx, my, 1.6)), 26)]
    # CRANE up and back: the stadium crowd and "1 in 9,000" rising behind him
    k += [(o2 + 0.25, V((mx + 2.6, my - 9.0, 7.5)), V((mx, my + 4.0, 3.2)), 30),
          (th + 0.15, V((mx + 3.6, my - 16.0, 14.0)), V((mx, my + 5.0, 3.8)), 30)]
    # DOWN behind his shoulder into the phone; on the screen by "subscribed", the tap inside it
    hd = MAN_H(sub[0])
    pv = PV(sub[0] - 0.05, 0.30, 0.10)
    side = 1.0 if (pv - hd).x > 0 else -1.0
    k += [(bu + 0.2, V((mx + side * 2.0, my + 4.5, 5.5)), PH(bu + 0.2), 32),
          (sub[0] - 0.25, hd + V((side * 0.75, 0.80, 0.55)), PH(sub[0] - 0.25), 34),
          (sub[0] + 0.1, PV(sub[0] + 0.1, 0.30, 0.10), PH(sub[0] + 0.1), 32),
          (ch[0], PV(ch[0], 0.26, 0.08), PH(ch[0]), 32)]
    # LIFT up off the phone (out past his shoulder first), high over the plaza and the city: "1 in 6,000,000"
    # (up and out in FRONT of his face and to the side, never back through his head)
    k += [(ch[1] + 0.12, MAN_H(ch[1]) + V((side * 0.9, -0.75, 0.75)), PH(ch[1] + 0.12), 34),
          (o3 + 0.2, V((mx + side * 3.0, my - 6.0, 8.0)), V((mx, my + 22.0, 10.0)), 30),
          (mi + 0.15, V((mx + side * 2.0, my - 24.0, 25.0)), V((mx, my + 34.0, 18.0)), 30),
          (lift - 0.55, V((mx + side * 1.0, my - 27.0, 30.0)), V((mx, my + 36.0, 20.0)), 30)]
    # DIVE to Jake's hand: in front of it, a little to the right and above, so the folded middle finger and the ring
    # finger both read; the ring finger lifts on "like this"
    hn = HAND(ring)
    k += [(lift + 0.15, V((jx + 2.5, jy - 9.0, 4.5)), hn + V((0, 0, 0.1)), 32),
          (ring - 0.05, hn + V((0.30, -0.62, 0.30)), HAND(ring), 40),
          (lk, hn + V((0.16, -0.36, 0.17)), HAND(lk), 42),
          (g['this'][1] + 0.1, hn + V((0.13, -0.31, 0.15)), HAND(g['this'][1]), 42)]
    # RISE to his face while the people round him turn and stare; then a slow push in to the end
    k += [(no + 0.2, V((jx + 0.9, jy - 4.2, 1.85)), V((jx + 0.1, jy + 0.6, 1.35)), 30),
          (hu, V((jx + 0.15, jy - 3.0, 1.75)), JAKE_H(hu) + V((0, 0, -0.12)), 30),
          (S.F_(S.LAST), V((jx - 0.12, jy - 2.05, 1.72)), JAKE_H(S.F_(S.LAST)) + V((0, 0, -0.10)), 32)]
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
    cam.data.clip_start = 0.01 if (c - gg).length < 0.8 else 0.05; cam.data.keyframe_insert('clip_start', frame=f)
for o in (cam, tgt_o, cam.data):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
# camera roll on the phone so the screen reads upright (the tracked rig alone keeps world-up)
rcam = C.link(bpy.data.objects.new('cam_roll', cam.data)); rcam.parent = cam
rcam.location = (0, 0, 0); rcam.rotation_mode = 'XYZ'; rcam.rotation_euler = (0, 0, 0)
sub = AN['subscribed']; ch = AN['channel']


def need_roll(t):
    at(t); y = cam.matrix_world.to_3x3().inverted() @ X['man']['phone'].matrix_world.col[1].xyz
    return math.atan2(-y.x, y.y)


RK = [(sub[0] - 0.25, 0.0), (sub[0] + 0.1, need_roll(sub[0] + 0.1)), (ch[0], need_roll(ch[0])), (ch[1] + 0.12, 0.0)]
print('ROLL keys (deg)', [(round(a_, 2), round(math.degrees(b_), 1)) for a_, b_ in RK], flush=True)
for f in range(1, S.LAST + 1):
    t = S.F_(f); r = 0.0
    for (t0, r0), (t1, r1) in zip(RK, RK[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u); r = r0 + (r1 - r0) * u
    rcam.rotation_euler = (0, 0, r); rcam.keyframe_insert('rotation_euler', index=2, frame=f)
sc.camera = rcam
print('KEYS', [(round(k_[0], 2), tuple(round(v, 2) for v in k_[1]), k_[3]) for k_ in K], flush=True)


def eyes_to_camera(arm, t_in, t_out, fwd, bones=(('eye.L', 1.0), ('eye.R', 1.0)), ramp=0.25):
    """her eyes look into the lens through the eye close-up (Damped Track, eased in and out)"""
    at(t_in)
    def axis_of(nm):
        M = (arm.matrix_world @ arm.pose.bones[nm].matrix).to_3x3()
        best = max(((ax, sg) for ax in range(3) for sg in (1, -1)), key=lambda q: (M.col[q[0]].normalized() * q[1]).dot(fwd))
        return ('TRACK_' if best[1] > 0 else 'TRACK_NEGATIVE_') + 'XYZ'[best[0]]
    for nm, inf in bones:
        pb = arm.pose.bones.get(nm)
        if pb is None: print('NO BONE', nm); continue
        c = pb.constraints.new('DAMPED_TRACK'); c.target = cam; c.track_axis = axis_of(nm); c.name = 'look_at_camera'
        for t, v in ((max(0.0, t_in - ramp), inf if t_in <= 0.01 else 0.0), (t_in, inf), (t_out, inf), (t_out + ramp, 0.0)):
            c.influence = v; c.keyframe_insert('influence', frame=T(t))


# (no eye tracking: at 8 cm both eyes turned to the lens look crossed; she looks straight ahead, into the lens)

# ---------------------------------------------------------------- camera checks: never inside or through a mesh
def cam_check():
    dg = bpy.context.evaluated_depsgraph_get(); bad = []; prev = None
    for f in range(1, S.LAST + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        p = rcam.matrix_world.translation.copy()
        if prev is not None and (p - prev).length > 1e-4:
            d = p - prev; hit, loc, nrm, idx, ob, _ = sc.ray_cast(dg, prev, d.normalized(), distance=d.length)
            if hit: bad.append((f, ob.name))
        prev = p
    print('CAMERA PATH HITS', bad[:40], len(bad), flush=True)


if os.environ.get('SAVE'):
    sc.frame_set(1)
    # images whose saved path is stale (FBX .fbm folders): find the same file name under the repo, so everything packs
    idx = {}
    for dp, dn, fn in os.walk('/home/user/My-videos/assets'):
        for n in fn: idx.setdefault(n, os.path.join(dp, n))
    miss = []
    for im in bpy.data.images:
        if im.packed_file or im.source not in ('FILE', 'SEQUENCE') or not im.filepath: continue
        fp = bpy.path.abspath(im.filepath)
        if not os.path.exists(fp):
            alt = idx.get(os.path.basename(fp))
            if alt: im.filepath = alt
            else: miss.append(im.name)
    print('IMAGES missing', miss, flush=True)
    try: bpy.ops.file.pack_all()
    except Exception as e: print('PACK failed', e, flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'], compress=False)
    print('SAVED', os.environ['SAVE'], flush=True); os._exit(0)
if os.environ.get('SCAN'):
    cam_check() if 'cam_check' in globals() else None
    import sm_scan; sm_scan.run(X, cam, int(os.environ.get('SCANF0', 1)), int(os.environ.get('SCANF1', S.LAST)), os.environ['SCAN']); os._exit(0)
STILLS = os.environ.get('STILLS')
if os.environ.get('CAMCHECK', '1') != '0' and STILLS:
    cam_check()

if STILLS:
    os.makedirs(OUT, exist_ok=True)
    gw = AN
    beats = [('01_green_eye', 0.12), ('01b_face_brown_hair', gw['hair'][0] + 0.1), ('02_one_in_450', gw['fifty'][0]),
             ('03_six_feet_tall', gw['tall'][1]), ('03b_one_in_9000', gw['thousand'][0]),
             ('04_phone_subscribe', S.TAP - 0.05), ('04b_subscribed_tapped', gw['channel'][0] + 0.1),
             ('04c_one_in_6_million', gw['million'][0]), ('05_hand_flat', gw['finger'][0]),
             ('05b_ring_finger_up', gw['this'][1] + 0.05), ('06_not_human_stare', gw['not_'][1] + 0.3),
             ('06b_end_push_in', S.F_(S.LAST))]
    only = os.environ.get('ONLY')
    for nm, t in beats:
        if only and nm not in only.split(','): continue
        f = T(t); sc.frame_set(f)
        sc.render.filepath = os.path.join(OUT, f'{nm}.png'); bpy.ops.render.render(write_still=True)
        print('STILL', nm, 'frame', f, 'voice', round(t, 2), flush=True)
    os._exit(0)

LIST = os.environ.get('LIST')
frames = [int(x) for x in LIST.split(',')] if LIST else range(F0, F1 + 1)
os.makedirs(OUT, exist_ok=True)
for f in frames:
    p = os.path.join(OUT, f'{f:04d}.png')
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
os._exit(0)
