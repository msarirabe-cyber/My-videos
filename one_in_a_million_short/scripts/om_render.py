"""One in a million - the one continuous camera + render / glow masks / X positions.
  render: python om_render.py -- FIRST LAST OUTDIR [W H SAMPLES]       (skips frames already there)
  test:   LIST=10,60 python om_render.py -- 1 494 OUT 360 640 8
  glow:   GLOW=dir python om_render.py -- 1 494 x                       (masks of who glows on "one in ...")
  x:      XPOS=file.json python om_render.py -- 1 494 x                  (where the red X goes over Jake)
Shots (voice time; FOCUS = what the voice names):
 0.0-1.95  FACE   close on Jake's face: the sneeze, then round his shoulder to the sun          "sneeze ... the sun"
 1.95-3.6  CRANE  over his head and out to the front: the row of 5, Jake glows                  "one in five"
 3.6-6.0  PROFILE close side view: tongue out and up onto his nose                               "touch your nose with your tongue"
 6.0-7.5  CRANE  up and back: the group of 10, Jake glows                                       "one in ten"
 7.5-9.4  GLIDE  across the square to the red-haired woman: her hair, then her blue eyes         "red hair and blue eyes"
 9.4-11.4 RISE   up to top-down over the crowd of 600, she glows                                "one in six hundred"
11.4-13.5 DIVE   down to her phone: her finger taps the red button                               "subscribed to this channel"
13.5-15.8 SPACE  straight up off the Earth: the square is one glowing dot                         "one in twenty four million"
15.8-16.6 DIVE   back down to Jake                                                               "kiss your elbow"
16.6-19.6 HOLD   front-left of Jake kissing his twisted elbow, easing back; red X (in post)      "you probably aren't human"
19.6-20.55 PUSH  slow push in to the end
"""
import bpy, sys, os, math, json
sys.path[:0] = ['/home/user/My-videos/one_in_a_million_short/scripts']
import om_build as B, om_scene as S, om_common as C
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]
F0, F1, OUT = int(a[0]), int(a[1]), a[2]
W, H, SAMP = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (720, 1280, 16)
X = B.build(W, H, SAMP, light=bool(os.environ.get('GLOW')))
sc, cam = X['sc'], X['cam']
if os.environ.get('RT_WIDE'):                       # rare_traits_long: wide re-render with the numbers
    sys.path.insert(0, '/home/user/My-videos/rare_traits_long/scripts'); import rt_wide; rt_wide.apply('om', X, cam)
T = S.T
ja = X['jake']['arm']; wa = X['woman']['arm']; lips_e = X['jake']['kiss']['lips']; phone = X['phone']['phone']


def at(t):
    sc.frame_set(T(t))


_jm = {o.name.split('_')[2] if o.name.startswith('CC_Base_') else o.name: o for o in X['jake']['ms']}
dg = bpy.context.evaluated_depsgraph_get()


def _center(ob):
    oe = ob.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world; c = V((0, 0, 0))
    for v in me.vertices: c += mw @ v.co
    c /= max(1, len(me.vertices)); oe.to_mesh_clear(); return c


def JE(t):        # Jake's eyes (centre of both eyeballs)
    at(t); return _center(_jm['Eye'])


def MOUTH(t):
    at(t); return _center(_jm['Teeth'])


def FACE(t):      # where Jake's face points (level): the head bone's Z axis
    at(t); M = ja.matrix_world @ ja.pose.bones['CC_Base_Head'].matrix; d = V(M.col[2][:3]); d.z = 0; return d.normalized()


def LEFT(t): return -FACE(t).cross(V((0, 0, 1)))


def LIPS(t):
    at(t); return lips_e.matrix_world.translation.copy()


def WE(t):        # the woman's eyes
    at(t); pb = wa.pose.bones
    return wa.matrix_world @ ((pb['Bip01 LEyeBlinkTop'].head + pb['Bip01 REyeBlinkTop'].head) / 2)


def WFACE(t):
    at(t); d = WE(t) - wa.matrix_world @ wa.pose.bones['Head'].head; d.z = 0; return d.normalized()


def WH(t): return WE(t)


def PH(t):
    at(t); return phone.matrix_world.translation.copy()


SUN = C.sun_dir(); Z = V((0, 0, 1)); SUNH = V((SUN.x, SUN.y, 0)).normalized(); SUNL = -SUNH.cross(Z)
GROUND5 = V((0.0, -4.95, 0.95)); GROUND10 = V((0.0, -4.6, 0.95))
def smooth(u): return u * u * (3 - 2 * u)


def ORBIT(t):
    """the slow orbit round his left side to over his shoulder (owner: sun more visible): the aim leans from his eyes
    toward the sun as far as keeps his head in frame (eyes within 55% of the half-width, 62% of the half-height), then
    holds on the sun over his shoulder with a slow push in"""
    a = smooth(min(1.0, max(0.0, (t - 0.55) / (1.85 - 0.55)))); w = smooth(min(1.0, max(0.0, (t - 0.95) / (1.95 - 0.95))))
    th = math.radians(20 + 145 * a); s2 = math.sin(th) ** 2   # side-on: closer in and higher, clear over the blonde next to him
    r = 1.0 - 0.4 * s2 - 0.15 * smooth(min(1.0, max(0.0, (t - 1.8) / 0.45)))
    F = FACE(t) * (1 - a) + SUNH * a; L = LEFT(t) * (1 - a) + SUNL * a
    cam = JE(t) + F * (r * math.cos(th)) + L * (r * math.sin(th)) + Z * (0.03 - 0.06 * a + 0.25 * s2)
    lens = 40 - 12 * a
    pe = JE(t) - cam; de = pe.normalized(); ds = (SUNH + Z * 0.45).normalized()

    def scr(d):
        rr = d.cross(Z).normalized(); uu = rr.cross(d); z = pe.dot(d); tv = 18.0 / lens
        return pe.dot(rr) / z / (tv * 0.5625), pe.dot(uu) / z / tv
    lo, hi = 0.0, w
    for _ in range(30):
        mid = (lo + hi) / 2; x, y = scr((de * (1 - mid) + ds * mid).normalized())
        if abs(x) <= 0.55 and abs(y) <= 0.62: lo = mid
        else: hi = mid
    d = (de * (1 - lo) + ds * lo).normalized()
    return (t, cam, cam + d * 2.0, lens)


# (time, camera, target, lens) — monotone cubic through the keys (no overshoot), every frame keyed
K = [
    (0.00, JE(0.0) + FACE(0.0) * 0.95 + LEFT(0.0) * 0.28, JE(0.0), 40),
    # owner (Dec 15): the turn to the sun was a 2-frame swing, then a smoother arc still lost him from the frame.
    # Now ORBIT: one slow orbit round his left side to over his shoulder (0.55-1.85 s, at most ~8 deg a frame), the
    # aim leaning from his eyes toward the sun but never more than 12 deg off his eyes, so his face stays in frame
    # the whole way and the sun comes in over his shoulder and stays ~0.6 s; then up over his head onto the row.
    # (laid out offline from his measured eye path: CAMDBG2 mode)
    *[ORBIT(0.55 + 0.1 * i) for i in range(17)],
    (2.38, JE(2.0) - SUNH * 0.95 + SUNL * 0.14 + Z * 0.48, JE(2.0) + SUNH * 2.0 + Z * 0.10, 27),
    (2.56, V((0.15, -4.70, 2.45)), V((-0.3, -6.2, 1.0)), 25),
    (2.76, V((0.20, -4.95, 3.35)), V((0.0, -5.35, 0.9)), 23),
    (3.08, V((0.0, -8.8, 6.4)), GROUND5, 18),
    (3.50, V((0.0, -8.5, 6.0)), GROUND5, 18),
    (3.95, MOUTH(3.95) + FACE(3.95) * 0.9 + LEFT(3.95) * 0.7 + Z * 0.4, MOUTH(3.95), 40),
    (4.30, MOUTH(4.3) + LEFT(4.3) * 0.24 + FACE(4.3) * 0.46 + Z * 0.04, MOUTH(4.3) + Z * 0.04, 45),
    (5.10, MOUTH(5.1) + LEFT(5.1) * 0.22 + FACE(5.1) * 0.45 + Z * 0.045, MOUTH(5.1) + Z * 0.045, 45),   # keeps the mouth centred while his head tips up
    (5.90, MOUTH(5.9) + LEFT(5.9) * 0.20 + FACE(5.9) * 0.44 + Z * 0.05, MOUTH(5.9) + Z * 0.05, 45),
    (6.40, V((0.4, -7.7, 5.7)), GROUND10, 24),
    (7.40, V((0.6, -7.3, 5.3)), GROUND10, 24),
    (7.85, V((4.4, -0.8, 2.7)), WE(7.85), 35),
    (8.25, WE(8.25) + WFACE(8.25) * 0.36 - WFACE(8.25).cross(Z) * 0.5 + Z * 0.2, WE(8.25) + Z * 0.06 - WFACE(8.25) * 0.05, 45),
    (8.65, WE(8.65) + WFACE(8.65) * 0.48 - WFACE(8.65).cross(Z) * 0.3 + Z * 0.06, WE(8.65) + Z * 0.02, 45),
    (8.95, WE(8.95) + WFACE(8.95) * 0.50 + Z * 0.01, WE(8.95), 50),
    (9.30, WE(9.3) + WFACE(9.3) * 0.44 + Z * 0.01, WE(9.3), 50),
    (9.65, V((5.5, 3.6, 5.5)), V((3.5, 9.0, 0.0)), 30),
    (10.10, V((1.6, 10.6, 25.0)), V((0.6, 12.0, 0.0)), 30),
    (11.10, V((2.0, 10.2, 23.5)), V((0.8, 11.6, 0.0)), 30),
    (11.90, PH(11.9) + V((0.10, -0.02, 0.70)), PH(11.9), 40),
    (12.30, PH(12.3) + V((0.03, 0.12, 0.27)), PH(12.3), 40),
    (13.35, PH(13.35) + V((0.03, 0.11, 0.25)), PH(13.35), 40),
]
SPACE_UP = (13.35, 14.45); SPACE_TOP = (14.45, 15.6); SPACE_DOWN = (15.6, 16.6)
H_TOP0, H_TOP1 = 9000.0, 10500.0
END = [
    (16.60, LIPS(16.6) + V((0.75, -0.82, 0.04)), LIPS(16.6), 35),
    (17.80, LIPS(17.8) + V((0.82, -0.98, 0.04)), LIPS(17.8), 35),
    (18.70, LIPS(18.7) + V((0.70, -1.45, 0.00)), LIPS(18.7) + V((0, 0, -0.08)), 35),
    (19.60, LIPS(19.6) + V((0.66, -1.58, 0.00)), LIPS(19.6) + V((0, 0, -0.10)), 35),
    (S.F_(S.LAST), LIPS(19.6) + V((0.55, -1.08, 0.03)), LIPS(19.6) + V((0, 0, -0.02)), 35),
]



def _slopes(ts, ys):
    """monotone (no overshoot) slopes for a cubic through (ts, ys): 0 at the ends and at turning points"""
    n = len(ts); m = [0.0] * n
    for i in range(1, n - 1):
        d0 = (ys[i] - ys[i - 1]) / (ts[i] - ts[i - 1]); d1 = (ys[i + 1] - ys[i]) / (ts[i + 1] - ts[i])
        m[i] = 0.0 if d0 * d1 <= 0 else 2 * d0 * d1 / (d0 + d1)
    return m


def interp(keys, t):
    ts = [k[0] for k in keys]
    t = min(max(t, ts[0]), ts[-1])
    i = max(j for j in range(len(ts) - 1) if ts[j] <= t)
    h = ts[i + 1] - ts[i]; u = (t - ts[i]) / h
    h00, h10, h01, h11 = 2*u**3 - 3*u**2 + 1, u**3 - 2*u**2 + u, -2*u**3 + 3*u**2, u**3 - u**2
    out = []
    for idx in (1, 2):
        v = V((0, 0, 0))
        for c in range(3):
            ys = [k[idx][c] for k in keys]; m = _slopes(ts, ys)
            v[c] = h00 * ys[i] + h10 * h * m[i] + h01 * ys[i + 1] + h11 * h * m[i + 1]
        out.append(v)
    ls = [k[3] for k in keys]; m = _slopes(ts, ls)
    lens = h00 * ls[i] + h10 * h * m[i] + h01 * ls[i + 1] + h11 * h * m[i + 1]
    return out[0], out[1], lens


def lerp(a_, b_, u): return a_ + (b_ - a_) * u


def _toward_square(p, tgt, h, z_end):
    """camera and target slide onto the square's view axis as the camera climbs (fully there by 400 m)"""
    s_ = smooth(min(1.0, max(0.0, math.log(max(h, z_end) / z_end) / math.log(400.0 / z_end))))
    xy = V((p.x, p.y, 0)).lerp(V((0, 0, 0)), s_) + V((0, -0.32 * h * s_, 0))
    return V((xy.x, xy.y, h)), tgt.lerp(V((0, 0, 0)), s_)


def space(t):
    """log-height climb from the phone to space, a slow drift, and a log-height dive back down to Jake"""
    p0, t0_, l0 = K[-1][1], K[-1][2], K[-1][3]
    e0, et, el = END[0][1], END[0][2], END[0][3]
    if t <= SPACE_UP[1]:
        u = smooth((t - SPACE_UP[0]) / (SPACE_UP[1] - SPACE_UP[0])); h = p0.z * (H_TOP0 / p0.z) ** u
        c, g = _toward_square(p0, t0_, h, p0.z); return c, g, lerp(l0, 35, u)
    if t <= SPACE_TOP[1]:
        u = (t - SPACE_TOP[0]) / (SPACE_TOP[1] - SPACE_TOP[0]); h = lerp(H_TOP0, H_TOP1, smooth(u))
        return V((0.0, -0.32 * h, h)), V((0, 0, 0)), 35
    u = smooth((t - SPACE_DOWN[0]) / (SPACE_DOWN[1] - SPACE_DOWN[0])); h = H_TOP1 * (e0.z / H_TOP1) ** u
    c, g = _toward_square(e0, et, h, e0.z); return c, g, lerp(35, el, u)


def cam_at(t):
    if t <= SPACE_UP[0]: return interp(K, t)
    if t < SPACE_DOWN[1]: return space(t)
    return interp(END, t)


tgt_o = C.link(bpy.data.objects.new('cam_tgt', None))
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt_o; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
space_mix = X.get('space')
for f in range(1, S.LAST + 1):
    t = S.F_(f); c, g, lens = cam_at(t)
    cam.location = c; cam.keyframe_insert('location', frame=f)
    tgt_o.location = g; tgt_o.keyframe_insert('location', frame=f)
    cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
    cam.data.clip_start = max(0.02, c.z * 0.0015); cam.data.keyframe_insert('clip_start', frame=f)
    if space_mix:
        v = min(1.0, max(0.0, (math.log10(max(c.z, 1.0)) - 2.3) / (3.6 - 2.3)))
        space_mix.inputs[0].default_value = v; space_mix.inputs[0].keyframe_insert('default_value', frame=f)
    if X.get('dot'):
        s_ = max(1.0, c.z * 0.011) if T(14.2) <= f else 0.0
        X['dot'].scale = (s_,) * 3; X['dot'].keyframe_insert('scale', frame=f)
for o in (cam, tgt_o, cam.data):
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
if space_mix:
    for fc in sc.world.node_tree.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
sc.frame_set(1)


def eyes_to_camera(arm, cam, t_in, t_out, ramp=0.25):
    """owner: her blue eyes look straight into the camera in the eyes shot. Her head comes up to face the camera (the
    clip has it tipped down, so eyes alone would roll up under the lids), then each eye is aimed at the camera.
    Damped Track constraints; the bone axis used is the one closest to her face's forward direction."""
    at(t_in); fwd = WFACE(t_in)
    def axis_of(nm):
        M = (arm.matrix_world @ arm.pose.bones[nm].matrix).to_3x3()
        best = max(((ax, sg) for ax in range(3) for sg in (1, -1)), key=lambda q: (M.col[q[0]].normalized() * q[1]).dot(fwd))
        return ('TRACK_' if best[1] > 0 else 'TRACK_NEGATIVE_') + 'XYZ'[best[0]]
    for nm, inf in (('Head', 0.8), ('eye.L', 1.0), ('eye.R', 1.0)):
        pb = arm.pose.bones.get(nm)
        if pb is None: print('NO BONE', nm); continue
        c = pb.constraints.new('DAMPED_TRACK'); c.target = cam; c.track_axis = axis_of(nm); c.name = 'look_at_camera'
        for t, v in ((t_in - ramp, 0.0), (t_in, inf), (t_out, inf), (t_out + ramp, 0.0)):
            c.influence = v; c.keyframe_insert('influence', frame=T(t))
        print('LOOK', nm, c.track_axis)


eyes_to_camera(wa, cam, 8.55, 9.55)
sc.frame_set(1)

if os.environ.get('SCAN'):
    import om_scan; om_scan.run(X, cam, 1, S.LAST, os.environ['SCAN']); os._exit(0)

if os.environ.get('CAMDBG2'):     # Jake's eyes/facing and the camera, for laying out the turn to the sun offline
    import json; out = {}
    for i in range(0, 31):
        t = 0.5 + i * 0.05; c, g, l = cam_at(t)
        out[round(t, 2)] = dict(JE=list(JE(t)), FACE=list(FACE(t)), LEFT=list(LEFT(t)), CAM=list(c), TGT=list(g), LENS=l)
    out['SUN'] = list(SUN); json.dump(out, open(os.environ['CAMDBG2'], 'w')); os._exit(0)

if os.environ.get('CAMDBG'):
    for t in (0.3, 1.3, 1.75, 4.3, 5.0, 5.9):
        at(t); M = ja.matrix_world @ ja.pose.bones['CC_Base_Head'].matrix
        zc = V(M.col[2][:3]).normalized(); xc = V(M.col[0][:3]).normalized(); yc = V(M.col[1][:3]).normalized()
        c, g, l = cam_at(t)
        print('DBG', t, 'JE', tuple(round(v, 3) for v in JE(t)), 'MOUTH', tuple(round(v, 3) for v in MOUTH(t)),
              'HEAD', tuple(round(v, 3) for v in ja.matrix_world @ ja.pose.bones['CC_Base_Head'].head),
              'FACE', tuple(round(v, 2) for v in FACE(t)), 'boneZ', tuple(round(v, 2) for v in zc), 'boneY', tuple(round(v, 2) for v in yc),
              'CAM', tuple(round(v, 3) for v in c), 'TGT', tuple(round(v, 3) for v in g))
    os._exit(0)

GLOWS = [(2.4, 3.6, 'jake'), (6.4, 7.5, 'jake'), (9.9, 11.4, 'woman')]

if os.environ.get('GLOW'):
    from bpy_extras.object_utils import world_to_camera_view
    from PIL import Image, ImageDraw
    os.makedirs(os.environ['GLOW'], exist_ok=True); dg = bpy.context.evaluated_depsgraph_get()
    for g0, g1, who in GLOWS:
        ms = X['jake']['ms'] if who == 'jake' else X['woman']['ms']
        for f in range(T(g0), T(g1) + 1):
            sc.frame_set(f); im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
            for o in ms:
                if o.hide_render: continue
                oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles(); mw = oe.matrix_world
                pr = [world_to_camera_view(sc, cam, mw @ v.co) for v in me.vertices]
                for tri in me.loop_triangles:
                    ids = tri.vertices
                    if any(pr[i].z <= 0 for i in ids): continue
                    d.polygon([(pr[i].x * W, (1 - pr[i].y) * H) for i in ids], fill=255)
                oe.to_mesh_clear()
            im.save(f"{os.environ['GLOW']}/m{f:04d}.png")
    os._exit(0)

if os.environ.get('XPOS'):        # red X over Jake: screen centre + size (from his chest to the top of his head)
    from bpy_extras.object_utils import world_to_camera_view
    out = {}
    for f in range(T(18.7), S.LAST + 1):
        sc.frame_set(f)
        top = ja.matrix_world @ ja.pose.bones['CC_Base_Head'].tail + V((0, 0, 0.05))
        mid = ja.matrix_world @ ja.pose.bones['CC_Base_Spine02'].head
        a_, b_ = world_to_camera_view(sc, cam, top), world_to_camera_view(sc, cam, mid)
        out[f] = [list(a_)[:2], list(b_)[:2]]
    json.dump(out, open(os.environ['XPOS'], 'w'))
    if not os.environ.get('RT_WIDE'): os._exit(0)

if os.environ.get('HPOS'):        # hearts at the kiss: screen point of his lips (on the elbow) + head size, per frame
    from bpy_extras.object_utils import world_to_camera_view
    out = {}
    for f in range(T(15.9), S.LAST + 1):
        sc.frame_set(f)
        lp = lips_e.matrix_world.translation
        top = ja.matrix_world @ ja.pose.bones['CC_Base_Head'].tail
        nk = ja.matrix_world @ ja.pose.bones['CC_Base_Head'].head
        a_, b_, c_ = (world_to_camera_view(sc, cam, q) for q in (lp, top, nk))
        out[f] = [list(a_)[:3], list(b_)[:2], list(c_)[:2]]
    json.dump(out, open(os.environ['HPOS'], 'w'))
    if not os.environ.get('RT_WIDE'): os._exit(0)

if os.environ.get('RT_WIDE'): rt_wide.place()
os.makedirs(OUT, exist_ok=True)
frames = [int(x) for x in os.environ['LIST'].split(',')] if os.environ.get('LIST') else range(F0, F1 + 1)
for f in frames:
    p = f'{OUT}/f{f:04d}.png'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
os._exit(0)
