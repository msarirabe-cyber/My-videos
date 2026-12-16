"""blue_eyes_short - the one continuous camera + render / glow masks / comment card frames.
  render: python be_render.py -- FIRST LAST OUTDIR [W H SAMPLES]       (skips frames already there)
  test:   LIST=10,60 CROWD=0 python be_render.py -- 1 400 OUT 360 640 8
  glow:   GLOW=dir python be_render.py -- 1 400 x       (masks of who glows on "one in ...")
  still:  STILL=name CAMSET=x,y,z,tx,ty,tz,lens TIME=s python be_render.py -- 0 0 OUT   (any extra view for the stills)
Shots (voice time from be_words.json; FOCUS = what the voice names), one camera, no cuts:
 EYE     close on Jake's blue eye, creeping back                                          "If you have blue eyes"
 PULL    eased pull back and up to the front-left: the row of 10, only Jake in the sun; glow  "you're one in ten"
 DRIFT   up and across to the crowd of 50, push in to the woman, close on her green eyes    "But if you have green eyes"
 PULL    back to the crowd of 50, she glows                                               "you're one in fifty"
 RISE    up over the crowd of 100, glide down to the blonde subscriber's face (hair), push to her eyes  "blonde hair and blue eyes"
 HOLD    ease back to head and shoulders, face high in frame: the comment card (in compose) "like this subscriber"
 CRANE   up and back over the crowd of 100, he glows                                      "you're one in a hundred"
 RISE    climb north over the town into the plaza: the huge crowd fills the frame, still rising  "subscribed ... eleven million"
"""
import bpy, sys, os, math, json
sys.path[:0] = ['/home/user/My-videos/blue_eyes_short/scripts', '/home/user/My-videos/one_in_a_million_short/scripts']
import be_build as BB, be_scene as S, om_common as C
from be_cam import interp
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]
F0, F1, OUT = int(a[0]), int(a[1]), a[2]
W, H, SAMP = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (720, 1280, 16)
X = BB.build(W, H, SAMP)
sc, cam = X['sc'], X['cam']
if os.environ.get('RT_WIDE'):                       # rare_traits_long: wide re-render with the numbers
    sys.path.insert(0, '/home/user/My-videos/rare_traits_long/scripts'); import rt_wide; rt_wide.apply('be', X, cam)
T = S.T; AN = S.AN
dg = bpy.context.evaluated_depsgraph_get()
Z = V((0, 0, 1))


def at(t): sc.frame_set(T(t))


def _verts(ob):
    oe = ob.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world
    p = [mw @ v.co for v in me.vertices]; oe.to_mesh_clear(); return p


_je = {}


def cc_eyes(who, t):
    """(right eye, left eye, centre) of a CC character (Jake)"""
    at(t); ms = X[who]['ms']
    eye = next(m for m in ms if m.name.startswith('CC_Base_Eye') and 'Occlusion' not in m.name)
    p = _verts(eye); c = sum(p, V()) / len(p)
    F = cc_face(who, t); R = F.cross(Z).normalized()          # facing -Y: his right is -X... R points to his right? check
    a_ = [q for q in p if (q - c).dot(R) > 0]; b_ = [q for q in p if (q - c).dot(R) <= 0]
    return sum(a_, V()) / len(a_), sum(b_, V()) / len(b_), c


def cc_face(who, t):
    at(t); arm = X[who]['arm']
    M = arm.matrix_world @ arm.pose.bones['CC_Base_Head'].matrix; d = V(M.col[2][:3]); d.z = 0; return d.normalized()


def WE(t, who='green'):
    at(t); wa = X[who]['arm']; pb = wa.pose.bones
    return wa.matrix_world @ ((pb['Bip01 LEyeBlinkTop'].head + pb['Bip01 REyeBlinkTop'].head) / 2)


def WFACE(t, who='green'):
    at(t); wa = X[who]['arm']
    d = WE(t, who) - wa.matrix_world @ wa.pose.bones['Head'].head; d.z = 0; return d.normalized()


def face_view(E, F, dist, side=0.0, up=0.0, lens=40, aim_dz=0.0):
    """camera `dist` in front of point E along facing F (plus side/up offsets), aimed at E (+ aim_dz)"""
    Lh = Z.cross(F).normalized()                  # to the subject's left? (F x Z is right) -> Z x F is left
    return E + F * dist + Lh * side + Z * up, E + Z * aim_dz, lens


# ---------------------------------------------------------------- the camera keys (all from word anchors)
JE_R = lambda t: cc_eyes('jake', t)[0]
JF = lambda t: cc_face('jake', t)
BE = lambda t: WE(t, 'blonde')
BF = lambda t: WFACE(t, 'blonde')
ROWC = V((0.55, -5.0, 0.95))
C50 = V((S.C50[0], S.C50[1], 0.9)); C100 = V((S.C100[0], S.C100[1], 0.9))
CAMSET = os.environ.get('CAMSET')


def keys():
    e1 = AN['eyes1'][1]; o1 = AN['one1'][0]; ten = AN['ten'][1]
    b1 = AN['but1'][0]; gr = AN['green'][0]; e2 = AN['eyes2'][1]; o2 = AN['one2'][0]; fi = AN['fifty'][1]
    i3 = AN['if3'][0]; bl = AN['blonde'][0]; bu = AN['blue2'][0]; e3 = AN['eyes3'][1]; lk = AN['like'][0]
    su = AN['subscriber'][1]; o3 = AN['one3'][0]; hu = AN['hundred'][1]; b2 = AN['but2'][0]; mi = AN['million'][1]
    k = []
    # EYE: tight on his right eye, creeping back
    E = JE_R(0.0); F = JF(0.0)
    k += [(0.0, *face_view(E, F, 0.10, lens=50)), (e1 - 0.18, *face_view(JE_R(e1 - 0.18), JF(e1 - 0.18), 0.15, lens=50))]
    # PULL out evenly (about 1.25x farther every frame, not one big jump off the eye): his face, then his body, then the row
    k += [(e1 + 0.07, *face_view(JE_R(e1 + 0.07), JF(e1 + 0.07), 0.5, side=-0.2, up=0.04, lens=42)),
          (o1 + 0.05, *face_view(JE_R(o1 + 0.05), JF(o1 + 0.05), 2.0, side=-1.3, up=0.25, lens=32))]
    # PULL to the row of 10 (front-left, high): lands on "one", creeps on through "ten"
    # (lower, Jake nearer the centre, then a push in on him through "one in ten" so he fills about a quarter of the frame)
    k += [(o1 + 0.3, V((-5.7, -9.9, 2.1)), V((0.4, -5.0, 1.0)), 24),
          (ten + 0.25, V((-3.9, -8.7, 1.95)), V((0.15, -5.0, 1.05)), 28)]
    # DRIFT up and across (above the row's heads), push in to the green-eyed woman, close on her eyes
    k += [(b1 + 0.25, V((2.6, -7.0, 4.6)), C50 + V((0, -1.5, 0.6)), 30)]
    # (an approach key half way so the camera comes down to her face without a swing, a little above her eyes so it
    #  never looks up her nose, and a pull key just after the close-up so the pull back grows evenly)
    k += [(gr - 0.01, *face_view(WE(gr - 0.01), WFACE(gr - 0.01), 2.6, side=0.5, up=1.0, lens=34, aim_dz=-0.2)),
          (gr + 0.2, *face_view(WE(gr + 0.2), WFACE(gr + 0.2), 0.9, side=0.25, up=0.12, lens=40)),
          (e2 - 0.05, *face_view(WE(e2 - 0.05), WFACE(e2 - 0.05), 0.30, side=0.03, up=0.04, lens=50)),
          (e2 + 0.25, *face_view(WE(e2 + 0.25), WFACE(e2 + 0.25), 1.3, side=0.25, up=0.3, lens=40))]
    # PULL back to the crowd of 50 (lands on "fifty")
    k += [(AN['fifty'][0] - 0.05, V((5.0, -6.0, 6.0)), C50 + V((0, 0.5, 0)), 30), (fi + 0.2, V((5.2, -6.6, 6.4)), C50 + V((0, 0.5, 0)), 30)]
    # RISE over the crowd of 100, glide down to the blonde subscriber: her hair on "hair", her eyes on "eyes"
    k += [(i3 + 0.35, V((-4.4, -2.6, 7.6)), C100 + V((0, 0.5, 0)), 30)]
    hr = AN['blonde'][1] + 0.18
    k += [(hr, *face_view(BE(hr), BF(hr), 0.85, up=0.22, lens=40, aim_dz=0.04)),
          (bu + 0.1, *face_view(BE(bu + 0.1), BF(bu + 0.1), 0.55, up=0.02, lens=45)),
          (e3 - 0.1, *face_view(BE(e3 - 0.1), BF(e3 - 0.1), 0.42, up=0.0, lens=45))]
    # HOLD: head and shoulders with her face high in the frame (the comment card sits in the middle)
    k += [(lk + 0.45, *face_view(BE(lk + 0.45), BF(lk + 0.45), 1.25, up=0.0, lens=40, aim_dz=-0.33)),
          (su + 0.12, *face_view(BE(su), BF(su), 1.15, up=0.0, lens=40, aim_dz=-0.31))]
    # CRANE up and back over the crowd of 100 (lands on "one", creeps through "hundred")
    k += [(o3 + 0.3, V((-5.0, -4.6, 7.0)), C100 + V((0, 0.4, 0)), 30), (hu + 0.25, V((-5.2, -5.2, 7.6)), C100 + V((0, 0.4, 0)), 30)]
    # FLY over the roofs to the guy in the plaza crowd, in over his right shoulder to his phone (Solo's channel page),
    # he taps subscribe on "this channel"; then PULL back and up off his phone to the whole crowd ("eleven million"),
    # growing evenly (about 1.15x farther each frame), still rising at the end over the plaza's sunlit north half
    gx, gy = S.PG; ch = AN['channel']
    def PH(t):
        at(t); bpy.context.view_layer.update(); return X['guy']['phone'].matrix_world.translation.copy()
    def GH(t):
        at(t); a_ = X['guy']['arm']; return a_.matrix_world @ a_.pose.bones['Head'].head
    def PV(t, d, e):                 # his own view of the phone: out along the screen normal, back toward his chest,
        at(t); bpy.context.view_layer.update(); M = X['guy']['phone'].matrix_world   # so the screen reads upright
        return M.translation + M.col[2].xyz * d - M.col[1].xyz * e - M.col[0].xyz * float(os.environ.get('PVX', 0.0))
    k += [(b2 + 0.45, V((gx * 0.5 - 2.0, 18.0, 34.0)), V((gx, gy + 2.0, 1.2)), 30),
          (AN['subscribed'][1], V((gx + 2.2, gy - 7.0, 6.0)), PH(AN['subscribed'][1]), 32),
          (ch[0] - 0.35, PH(ch[0] - 0.35) + V((0.50, -0.55, 0.55)), PH(ch[0] - 0.35), 35),
          (ch[0] + 0.02, PV(ch[0] + 0.02, float(os.environ.get('PVD', 0.22)), float(os.environ.get('PVE', 0.01))), PH(ch[0] + 0.02), 28),
          (ch[1] + 0.02, PV(ch[1] + 0.02, float(os.environ.get('PVD', 0.22)) - 0.01, float(os.environ.get('PVE', 0.01)) - 0.01), PH(ch[1] + 0.02), 28),
          (ch[1] + 0.15, PV(ch[1] + 0.15, 0.24, 0.08) + V((0.38, 0.0, 0.08)), PH(ch[1] + 0.15), 35),   # out to his right first,
          (ch[1] + 0.30, PH(ch[1] + 0.30) + V((0.60, -0.95, 0.80)), GH(ch[1] + 0.30) + V((0, 0.25, -0.25)), 36),  # clear of his head
          (ch[1] + 0.62, V((gx + 1.4, gy - 3.4, 3.4)), V((gx, gy + 0.6, 1.1)), 34),
          (ch[1] + 1.02, V((gx + 2.0, gy - 8.5, 10.0)), V((gx, gy + 5.0, 0.6)), 34),
          (mi + 0.1, V((gx * 0.5, gy - 8.0, 24.0)), V((gx * 0.25, gy + 18.0, 0.0)), 36),
          (S.F_(S.LAST), V((0.0, gy + 4.0, 48.0)), V((0.0, gy + 38.0, 0.0)), 36)]
    return k


K = keys()
for i in range(1, len(K)): assert K[i][0] > K[i - 1][0], ('keys out of order', i, K[i - 1][0], K[i][0])

tgt_o = C.link(bpy.data.objects.new('cam_tgt', None))
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt_o; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
for f in range(1, S.LAST + 1):
    c, g, lens = interp(K, S.F_(f))
    cam.location = c; cam.keyframe_insert('location', frame=f)
    tgt_o.location = g; tgt_o.keyframe_insert('location', frame=f)
    cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
    cam.data.clip_start = 0.01 if (c - g).length < 0.6 else 0.05; cam.data.keyframe_insert('clip_start', frame=f)
for o in (cam, tgt_o, cam.data):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
# camera roll for the phone shot: the render camera is a child of the tracked rig, turned about its own axis so the
# phone's screen reads upright (the rig alone keeps world-up, which shows the portrait screen on its side)
rcam = C.link(bpy.data.objects.new('cam_roll', cam.data)); rcam.parent = cam
rcam.location = (0, 0, 0); rcam.rotation_mode = 'XYZ'; rcam.rotation_euler = (0, 0, 0)
if X.get('guy'):
    import math as _m
    ch_ = AN['channel']
    def need_roll(t):
        sc.frame_set(S.T(t)); bpy.context.view_layer.update()
        y = cam.matrix_world.to_3x3().inverted() @ X['guy']['phone'].matrix_world.col[1].xyz
        return _m.atan2(-y.x, y.y)
    RK = [(ch_[0] - 0.35, 0.0), (ch_[0] + 0.02, need_roll(ch_[0] + 0.02)), (ch_[1] + 0.02, need_roll(ch_[1] + 0.02)),
          (ch_[1] + 0.30, 0.0)]
    print('ROLL keys (deg)', [(round(a, 2), round(_m.degrees(b), 1)) for a, b in RK], flush=True)
    for f in range(1, S.LAST + 1):
        t = S.F_(f); r = 0.0
        for (t0, r0), (t1, r1) in zip(RK, RK[1:]):
            if t0 <= t <= t1:
                u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u); r = r0 + (r1 - r0) * u
        rcam.rotation_euler = (0, 0, r); rcam.keyframe_insert('rotation_euler', index=2, frame=f)
sc.camera = rcam
sc.frame_set(1)
print('KEYS', [(round(k_[0], 2), tuple(round(v, 2) for v in k_[1]), k_[3]) for k_ in K], flush=True)


def eyes_to_camera(arm, cam, t_in, t_out, fwd, bones=(('Head', 0.8), ('eye.L', 1.0), ('eye.R', 1.0)), ramp=0.25):
    """the face comes up to the camera and the eyes are aimed at it for the eye close-up (Damped Track)"""
    at(t_in)
    def axis_of(nm):
        M = (arm.matrix_world @ arm.pose.bones[nm].matrix).to_3x3()
        best = max(((ax, sg) for ax in range(3) for sg in (1, -1)), key=lambda q: (M.col[q[0]].normalized() * q[1]).dot(fwd))
        return ('TRACK_' if best[1] > 0 else 'TRACK_NEGATIVE_') + 'XYZ'[best[0]]
    for nm, inf in bones:
        pb = arm.pose.bones.get(nm)
        if pb is None: print('NO BONE', nm); continue
        c = pb.constraints.new('DAMPED_TRACK'); c.target = cam; c.track_axis = axis_of(nm); c.name = 'look_at_camera'
        for t, v in ((t_in - ramp, 0.0), (t_in, inf), (t_out, inf), (t_out + ramp, 0.0)):
            c.influence = v; c.keyframe_insert('influence', frame=T(t))
        print('LOOK', arm.name, nm, c.track_axis)


eyes_to_camera(X['green']['arm'], cam, AN['green'][0] - 0.1, AN['eyes2'][1] + 0.35, WFACE(AN['green'][0]))
eyes_to_camera(X['blonde']['arm'], cam, AN['blonde'][0] - 0.1, AN['subscriber'][1] + 0.3, WFACE(AN['blonde'][0], 'blonde'),
               bones=(('Head', 1.0), ('eye.L', 0.6), ('eye.R', 0.6)))
sc.frame_set(1)

if os.environ.get('SCAN'):
    import be_scan; be_scan.run(X, cam, int(os.environ.get('SCANF0', 1)), int(os.environ.get('SCANF1', S.LAST)), os.environ['SCAN']); os._exit(0)

if os.environ.get('GLOW'):
    from bpy_extras.object_utils import world_to_camera_view
    from PIL import Image, ImageDraw
    os.makedirs(os.environ['GLOW'], exist_ok=True)
    for g0, g1, who in S.GLOWS:
        ms = X[who if who != 'jake' else 'jake']['ms']
        for f in range(T(g0), T(g1) + 1):
            sc.frame_set(f); im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
            for o in ms:
                if o.hide_render: continue
                if o.type == 'CURVES':                              # her hair strands: a small disc at every 3rd point
                    oe = o.evaluated_get(dg); mw = oe.matrix_world; P = oe.data.points
                    for i in range(0, len(P), 3):
                        q = world_to_camera_view(sc, cam, mw @ P[i].position)
                        if q.z > 0: d.ellipse([q.x * W - 1.5, (1 - q.y) * H - 1.5, q.x * W + 1.5, (1 - q.y) * H + 1.5], fill=255)
                    continue
                if o.type != 'MESH': continue
                oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles(); mw = oe.matrix_world
                pr = [world_to_camera_view(sc, cam, mw @ v.co) for v in me.vertices]
                for tri in me.loop_triangles:
                    ids = tri.vertices
                    if any(pr[i].z <= 0 for i in ids): continue
                    d.polygon([(pr[i].x * W, (1 - pr[i].y) * H) for i in ids], fill=255)
                oe.to_mesh_clear()
            im.save(f"{os.environ['GLOW']}/m{f:04d}.png")
    os._exit(0)

if os.environ.get('POVTEST'):      # thumb / phone check: a view from his eyes and one from the side, at the tap
    os.makedirs(OUT, exist_ok=True)
    for i, t in enumerate([float(x) for x in os.environ['POVTEST'].split(',')]):
        sc.frame_set(T(t)); bpy.context.view_layer.update()
        M = X['guy']['phone'].matrix_world; c0 = M.translation; Yp = M.col[1].xyz; Zp = M.col[2].xyz
        cam.animation_data_clear(); tgt_o.animation_data_clear(); cam.data.animation_data_clear(); cam.data.clip_start = 0.01
        for nm, loc, lens in (('pov', c0 + Zp * 0.30 - Yp * 0.14, 35), ('side', c0 + Zp * 0.18 - M.col[0].xyz * 0.30, 35)):
            cam.location = loc; tgt_o.location = c0; cam.data.lens = lens
            sc.render.filepath = f'{OUT}/{nm}_{i}.png'; bpy.ops.render.render(write_still=True)
    os._exit(0)

if os.environ.get('STILL'):        # extra views for the stills (characters front/side/back, close-ups, crowds)
    os.makedirs(OUT, exist_ok=True)
    for spec in os.environ['STILL'].split(';'):
        name, t, cx, cy, cz, tx, ty, tz, lens = spec.split(',')
        sc.frame_set(T(float(t)))
        cam.animation_data_clear(); tgt_o.animation_data_clear(); cam.data.animation_data_clear()
        cam.location = (float(cx), float(cy), float(cz)); tgt_o.location = (float(tx), float(ty), float(tz))
        cam.data.lens = float(lens); cam.data.clip_start = 0.01
        sc.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True)
    os._exit(0)

os.makedirs(OUT, exist_ok=True)
if os.environ.get('RT_WIDE'): rt_wide.place()
frames = [int(x) for x in os.environ['LIST'].split(',')] if os.environ.get('LIST') else range(F0, F1 + 1)
for f in frames:
    p = f'{OUT}/f{f:04d}.png'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
os._exit(0)
