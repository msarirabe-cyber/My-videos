"""hazel_eyes_short - the one continuous camera + render (higher quality: native 1080x1920, see hz_quality.py).
  render: python hz_render.py -- FIRST LAST OUTDIR [W H SAMPLES]       (skips frames already there)
  test:   LIST=10,60 CROWD=0 python hz_render.py -- 1 368 OUT 270 480 6
  stills: STILLS=1 python hz_render.py -- 0 0 OUTDIR 1080 1920 64      (one still per beat, named; ONLY=a,b)
Shots (voice time from hz_words.json; whatever the voice names is in frame when it is said), one camera, no cuts:
 EYE     frame 1: tight on her hazel eye, already pulling back; her face and both eyes by "eyes"          "hazel eyes"
 PULL    back and up to the front-left: she leads a row of 20 receding into the square; "1 in 20" rises "one in twenty"
 HAIR    glide round to her right side, close on her copper-red hair and ponytail in the sun              "red hair"
 CRANE   straight up to a high view of the full square (1,400 people), "1 in 1,400" rises by her          "one in fourteen hundred"
 DOWN    down behind her shoulder into her phone (Solo's channel page); she taps Subscribe               "subscribed to this channel"
 LIFT    up off the phone, high over the town, "1 in 6,000,000" rises                                    "one in six million"
 DIVE    down to the teen boy next to her, his face as he hums                                           "hum"
 NOSE    push in on his nose and the nose clip                                                           "your nose pinched"
 BACK    ease back to his face; red X over him (post, compose step)                                      "you're not human"
 END     slow push in to the last frame"""
import bpy, sys, os, math, json
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'hazel_eyes_short/scripts', REPO + 'six_million_short/scripts', REPO + 'blue_eyes_short/scripts',
                REPO + 'one_in_a_million_short/scripts']
import hz_build as BB, hz_scene as S, om_common as C
from be_cam import interp
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]
F0, F1, OUT = int(a[0]), int(a[1]), a[2]
W, H, SAMP = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (1080, 1920, 64)
def from_blend(path):
    """re-key only the camera on a scene saved by an earlier run (SAVE=...): the people, crowd and set stay as built"""
    bpy.ops.wm.open_mainfile(filepath=path)
    sc_ = bpy.context.scene; ob = bpy.data.objects
    for n in ('cam_roll', 'cam_tgt'):
        if n in ob: bpy.data.objects.remove(ob[n], do_unlink=True)
    cam_ = ob['cam']; cam_.constraints.clear(); cam_.animation_data_clear(); cam_.data.animation_data_clear()
    sc_.camera = cam_
    tarm = ob['nose_clip'].parent                     # the clip rides on the teen's head bone
    return dict(sc=sc_, cam=cam_, woman=dict(arm=next(o for o in ob if o.type == 'ARMATURE' and 'LeftHandIndex3' in o.data.bones and 'CC_Base_Head' in o.data.bones)), phone=dict(phone=ob['hazel_phone']),
                teen=dict(arm=tarm, clip=ob['nose_clip']))


X = from_blend(os.environ['FROM_BLEND']) if os.environ.get('FROM_BLEND') else BB.build(W, H, SAMP)
if os.environ.get('RAW_SAVE') and not os.environ.get('FROM_BLEND'):     # the built scene before any camera keys
    bpy.ops.wm.save_as_mainfile(filepath=os.environ['RAW_SAVE'], compress=False, copy=True); print('RAW SAVED', flush=True)
sc, cam = X['sc'], X['cam']
T = S.T; AN = S.AN
Z = V((0, 0, 1))


def at(t): sc.frame_set(T(t)); bpy.context.view_layer.update()


def WE(t):
    at(t); wa = X['woman']['arm']; pb = wa.pose.bones
    return wa.matrix_world @ ((pb['CC_Base_L_Eye'].head + pb['CC_Base_R_Eye'].head) / 2)


def WEYE_R(t):
    at(t); wa = X['woman']['arm']; return wa.matrix_world @ wa.pose.bones['CC_Base_R_Eye'].head


def WHEAD(t):
    at(t); wa = X['woman']['arm']; return wa.matrix_world @ wa.pose.bones['CC_Base_Head'].head


def WFACE(t):
    d = WE(t) - WHEAD(t); d.z = 0; return d.normalized()


CHEST_REST = V((0.03, -0.045, 1.265))         # between his three nipples, rest pose (he was loaded at the origin)


def CHEST(t):
    """that chest point carried by his upper spine"""
    at(t); wa = X['woman']['arm']; pb = wa.pose.bones['CC_Base_Spine02']
    Md = wa.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted() @ wa.matrix_world.inverted()
    return Md @ CHEST_REST


def face_view(E, F, dist, side=0.0, up=0.0, lens=40, aim_dz=0.0):
    Lh = Z.cross(F).normalized()
    return E + F * dist + Lh * side + Z * up, E + Z * aim_dz, lens


hx, hy = S.HAZEL; tx, ty = S.TEEN


def PH(t):
    at(t); return X['phone']['phone'].matrix_world.translation.copy()


def PV(t, d, e, x=0.0):
    """her own view of the phone: out along the screen normal, back toward her chest, so the screen reads upright"""
    at(t); M = X['phone']['phone'].matrix_world
    return M.translation + M.col[2].xyz * d - M.col[1].xyz * e - M.col[0].xyz * x


def THEAD(t):
    at(t); arm = X['teen']['arm']; return arm.matrix_world @ arm.pose.bones['mixamorig:Head'].head


def TFACE(t):
    """a point on the teen's face between the eyes and the nose tip"""
    at(t); pads = [o for o in X['teen']['clip'].children if o.name.startswith('clip_pad')]
    return sum((o.matrix_world.translation for o in pads), V()) / len(pads)


def keys():
    g = AN; k = []
    ha = g['hazel']; ey = g['eyes']; tw = g['twenty']; i2 = g['if2'][0]; th = g['three']; ni = g['nipples']
    o2 = g['one2'][0]; t1 = g['thousand']; rd = g['red']; hr = g['hair']; o3 = g['one3'][0]; t2 = g['thousand2']
    i4 = g['if4'][0]; sub = g['subscribed']; ch = g['channel']; o4 = g['one4'][0]; mi = g['million'][1]
    an = g['and_'][0]; hum = g['hum'][0]; no = g['nose']; pi = g['pinched']; nt = g['not_'][0]; hn = g['human'][1]
    # EYE: tight on his right eye (the iris is ~1.1 cm in front of the eyeball centre), moving back from frame 1
    F = WFACE(0.0)
    iris = lambda t: WEYE_R(t) + WFACE(t) * 0.011
    k += [(0.0, *face_view(iris(0.0), F, 0.085, lens=50)),
          (0.5, *face_view(iris(0.5), WFACE(0.5), 0.19, side=0.01, lens=48)),
          (ha[1] - 0.1, *face_view(WE(ha[1]), WFACE(ha[1]), 0.48, side=0.04, up=0.03, lens=45)),
          (ey[1], *face_view(WE(ey[1]), WFACE(ey[1]), 0.80, side=-0.10, up=0.08, lens=42, aim_dz=-0.03))]
    # PULL back and up to his front-left: the row of 20 recedes back and to the right
    r5, r6 = S.ROW[5], S.ROW[6]
    r_end = min(tw[1] + 0.30, th[0] - 0.75)          # v2 voice: only ~0.8 s from "twenty" to "three"
    k += [(tw[0] + 0.05, V((hx - 2.0, hy - 4.6, 2.15)), V((r5[0] - 0.9, r5[1] + 0.1, 1.0)), 26),
          (r_end, V((hx - 2.4, hy - 5.3, 2.45)), V((r6[0] - 0.9, r6[1] + 0.2, 1.0)), 26)]
    # NIPPLES: glide down and in to his bare chest; all three nipples in frame on "three nipples"
    c0 = CHEST(th[0])
    k += [(min(i2 + 0.45, (r_end + th[0]) / 2), c0 + V((-0.9, -2.4, 0.55)), c0 + V((0.0, 0.0, 0.05)), 36),
          (th[0], c0 + V((0.10, -0.95, 0.06)), CHEST(th[0]), 45),
          (ni[1] + 0.05, CHEST(ni[1]) + V((0.06, -0.56, 0.03)), CHEST(ni[1]), 48)]
    # CRANE up and back over the square: 1,000 people, "1 in 1,000" rises by him
    k += [(o2 + 0.30, V((hx - 1.6, hy - 6.0, 9.0)), V((hx + 0.8, hy + 5.0, 0.5)), 30),
          (t1[1] + 0.20, V((hx - 2.4, hy - 11.0, 18.0)), V((hx + 0.8, hy + 8.0, 0.5)), 30)]
    # HAIR: down to his right side (west), close on his copper-red hair and beard in the low sun
    hd = WHEAD(rd[0])
    k += [(rd[0], hd + V((-1.25, -0.95, 0.45)), hd + V((0.0, 0.0, 0.08)), 38),
          (hr[1], hd + V((-0.80, -0.25, 0.28)), hd + V((0.0, 0.0, 0.06)), 40)]
    # CRANE way up over the town: "1 in 70,000" rises above the square
    peak = min(t2[1] + 0.15, t2[0] + 0.25)          # v2 voice: only ~0.7 s from "thousand" to "subscribed"
    k += [(o3 + 0.25, V((hx - 3.0, hy - 10.0, 15.0)), V((hx + 1.0, hy + 10.0, 3.0)), 30),
          (peak, V((hx - 3.5, hy - 20.0, 26.0)), V((hx + 0.5, hy + 18.0, 6.0)), 30)]
    # DOWN to his own view of the phone, from just above his head: the screen faces up toward his face
    side = -1.0
    def OS(t, k_=1.0):
        p_ = PH(t); b_ = WE(t) + V((side * 0.05, -0.05, 0.34))
        return p_ + (b_ - p_) * k_
    td = max(peak + 0.45, min(i4 + 0.35, sub[0] - 0.30))
    k += [(td, V((hx + side * 1.2, hy + 0.8, 4.5)), PH(td), 34),
          (sub[0] - 0.10, OS(sub[0] - 0.10, 1.15), PH(sub[0] - 0.10), 40),
          (sub[0] + 0.30, OS(sub[0] + 0.30, 0.92), PH(sub[0] + 0.30), 50),
          (ch[0] + 0.1, OS(ch[0] + 0.1, 0.88), PH(ch[0] + 0.1), 52)]
    # LIFT up off the phone, out in front of him, high over the town
    k += [(ch[1] + 0.12, WHEAD(ch[1]) + V((side * 0.9, -0.75, 0.75)), PH(ch[1] + 0.12), 34),
          (o4 + 0.15, V((hx + side * 3.0, hy - 7.0, 9.0)), V((hx, hy + 22.0, 11.0)), 30),
          (mi + 0.2, V((hx + side * 2.0, hy - 28.0, 38.0)), V((hx, hy + 44.0, 16.0)), 30),
          (an - 0.02, V((hx + side * 1.6, hy - 30.0, 41.0)), V((hx, hy + 46.0, 17.0)), 30)]
    # DIVE down to the teen boy next to him: in front of him, a little to his left (east), his face as he hums
    th_ = THEAD(hum)
    k += [(an + 0.45, V((tx + 2.2, ty - 9.0, 4.2)), THEAD(an + 0.45) + V((0, 0, -0.1)), 34),
          (hum + 0.05, th_ + V((0.55, -1.35, 0.05)), th_ + V((0.0, -0.02, -0.04)), 45)]
    # NOSE: push in on his nose and the clip on "your nose pinched"
    nc = TFACE(pi[0])
    k += [(no[0], nc + V((0.16, -0.48, 0.06)), TFACE(no[0]) + V((0, 0, 0.01)), 50),
          (pi[1] + 0.1, nc + V((0.07, -0.21, 0.025)), TFACE(pi[1]) + V((0, 0, 0.004)), 55)]
    # BACK: ease back to his whole face for "you're not human" (red X in post), then a slow push in to the end
    th2 = THEAD(nt)
    k += [(nt - 0.05, th2 + V((0.30, -1.05, 0.02)), th2 + V((0.0, -0.03, -0.06)), 45),
          (hn + 0.2, th2 + V((0.27, -0.98, 0.02)), THEAD(hn) + V((0.0, -0.03, -0.06)), 45),
          (S.F_(S.LAST), THEAD(S.F_(S.LAST)) + V((0.20, -0.80, 0.02)), THEAD(S.F_(S.LAST)) + V((0.0, -0.03, -0.05)), 46)]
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
# depth of field on the close shots only (eye, hair, phone, the teen's face): focus on the camera's target
cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt_o
for f in range(1, S.LAST + 1):
    c, gg, lens = interp(K, S.F_(f)); d = (c - gg).length
    cam.data.dof.aperture_fstop = 2.8 if d < 1.5 else (5.6 if d < 4.0 else 64.0)
    cam.data.dof.keyframe_insert('aperture_fstop', frame=f)
# camera roll on the phone so the screen reads upright (the tracked rig alone keeps world-up)
rcam = C.link(bpy.data.objects.new('cam_roll', cam.data)); rcam.parent = cam
rcam.location = (0, 0, 0); rcam.rotation_mode = 'XYZ'; rcam.rotation_euler = (0, 0, 0)
sub = AN['subscribed']; ch = AN['channel']


def need_roll(t):
    at(t); y = cam.matrix_world.to_3x3().inverted() @ X['phone']['phone'].matrix_world.col[1].xyz
    return math.atan2(-y.x, y.y)


RK = [(sub[0] - 0.10, 0.0), (sub[0] + 0.30, need_roll(sub[0] + 0.30)), (ch[0] + 0.1, need_roll(ch[0] + 0.1)), (ch[1] + 0.12, 0.0)]
print('ROLL keys (deg)', [(round(a_, 2), round(math.degrees(b_), 1)) for a_, b_ in RK], flush=True)
for f in range(1, S.LAST + 1):
    t = S.F_(f); r = 0.0
    for (t0, r0), (t1, r1) in zip(RK, RK[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u); r = r0 + (r1 - r0) * u
    r = max(-math.radians(35), min(math.radians(35), r))     # a gentle tilt toward upright, never a big spin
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


def xpos(f):
    """the teen's head on screen (normalised, y up): crown and chin, for the red X in post"""
    from bpy_extras.object_utils import world_to_camera_view
    sc.frame_set(f); arm = X['teen']['arm']; hb = arm.pose.bones['mixamorig:Head']
    top = arm.matrix_world @ hb.tail; hd = arm.matrix_world @ hb.head
    up = (top - hd).normalized(); chin = hd + up * -0.02; crown = hd + up * 0.22
    a_ = world_to_camera_view(sc, rcam, crown); b_ = world_to_camera_view(sc, rcam, chin)
    return [[a_.x, a_.y], [b_.x, b_.y]]


if os.environ.get('XPOS'):
    xp = {f: xpos(f) for f in range(T(AN['not_'][0]) - 1, S.LAST + 1)}
    json.dump(xp, open(os.environ['XPOS'], 'w')); print('XPOS saved', flush=True)
if os.environ.get('SAVE'):
    if os.environ.get('CAMCHECK', '1') != '0': cam_check()
    sc.frame_set(1)
    if os.environ.get('PACK'):
        try: bpy.ops.file.pack_all()
        except Exception as e: print('PACK failed', e, flush=True)
    g = AN
    beats = dict(b1_hazel_eye=0.10, b1b_face_eyes=g['eyes'][1] - 0.05, b1c_one_in_20=g['twenty'][1],
                 b2_three_nipples=g['nipples'][1], b2b_one_in_1000=g['thousand'][1] + 0.1,
                 b3_red_hair=g['hair'][0] + 0.15, b3b_one_in_70000=g['thousand2'][1] + 0.1, b4_phone_subscribe=S.TAP - 0.05,
                 b4b_subscribed=g['channel'][0] + 0.15, b4c_one_in_6_million=g['million'][1],
                 b5_teen_hums=g['hum'][1] + 0.05, b5b_nose_clip_pinched=g['pinched'][1], b5c_not_human=g['human'][0] + 0.1,
                 b5d_end=S.F_(S.LAST))
    sc['beats'] = json.dumps({k: T(v) for k, v in beats.items()})
    sc['xpos'] = json.dumps({f: xpos(f) for f in range(T(AN['not_'][0]) - 1, S.LAST + 1)})
    sc.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'], compress=False)
    print('SAVED', os.environ['SAVE'], flush=True); os._exit(0)
STILLS = os.environ.get('STILLS')
if os.environ.get('CAMCHECK', '1') != '0' and STILLS:
    cam_check()

if STILLS:
    os.makedirs(OUT, exist_ok=True)
    g = AN
    beats = list(dict(b1_hazel_eye=0.10, b1b_face_eyes=g['eyes'][1] - 0.05, b1c_one_in_20=g['twenty'][1],
                 b2_three_nipples=g['nipples'][1], b2b_one_in_1000=g['thousand'][1] + 0.1,
                 b3_red_hair=g['hair'][0] + 0.15, b3b_one_in_70000=g['thousand2'][1] + 0.1, b4_phone_subscribe=S.TAP - 0.05,
                 b4b_subscribed=g['channel'][0] + 0.15, b4c_one_in_6_million=g['million'][1],
                 b5_teen_hums=g['hum'][1] + 0.05, b5b_nose_clip_pinched=g['pinched'][1], b5c_not_human=g['human'][0] + 0.1,
                 b5d_end=S.F_(S.LAST)).items())
    only = os.environ.get('ONLY')
    xp = {}
    for nm, t in beats:
        if only and nm not in only.split(','): continue
        f = T(t); sc.frame_set(f)
        if nm.startswith('b5c'): xp[nm] = xpos(f)
        sc.render.filepath = os.path.join(OUT, f'{nm}.png'); bpy.ops.render.render(write_still=True)
        print('STILL', nm, 'frame', f, 'voice', round(t, 2), flush=True)
    json.dump(xp, open(os.path.join(OUT, 'xpos_stills.json'), 'w'))
    os._exit(0)

LIST = os.environ.get('LIST')
frames = [int(x) for x in LIST.split(',')] if LIST else range(F0, F1 + 1)
os.makedirs(OUT, exist_ok=True)
for f in frames:
    p = os.path.join(OUT, f'{f:04d}.png')
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
os._exit(0)
