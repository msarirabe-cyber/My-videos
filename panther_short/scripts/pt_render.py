"""Panther short - camera + render / scan / glow masks.
  render: python pt_render.py -- FIRST LAST OUTDIR [W H SAMPLES]      (skips existing frames)
  scan:   SCAN=out.json python pt_render.py -- 1 488 x
  glow:   GLOW=dir python pt_render.py -- 23 48 x                        (panther masks for the "panthers" outline)
  test:   LIST=30,60 python pt_render.py -- 1 488 OUT 270 480 8
Shot list (FOCUS = what the voice names):
 0.0-0.9  OPEN    tight low wide-lens on his scared face, pulling back           FOCUS his face
 0.9-1.9  CRANE   up to top-down: the ring of panthers, glowing eyes + outline   FOCUS panthers
 1.9-2.8  DIVE    down to low side view as he bolts at the front panther         FOCUS "don't run"
 2.8-4.9  RISE    low hero angle, slow pedestal up as he stands tall             FOCUS "look huge"
 4.9-5.9  PULL    back to full body, arms going up                               FOCUS "raise your arms"
 5.9-7.0  SLIDE   lateral, arms spread wide                                      FOCUS "open your jacket"
 7.0-8.3  PUSH    in on the yelling face (wide lens, low)                        FOCUS "yell"
 8.3-9.0  OTS     glide over his shoulder: the panthers flinch                   FOCUS panthers react
 9.0-10.5 TRACK   side tracking as he backs away slowly                          FOCUS "back away slowly"
10.5-12.2 PUSH    slow push into his eyes (longer lens)                          FOCUS "eyes off them"
12.2-13.4 ORBIT   rise and swing to one panther                                  FOCUS "twist"
13.4-15.9 TRACK   low tracking on the lone panther stalking                      FOCUS "hunt alone"
15.9-17.4 CRANE   up to a high angle on the whole ring                           FOCUS "surrounded by them"
17.4-20.3 PULL    back over the fence: visitors watching = the zoo, slow creep   FOCUS "at the zoo"
"""
import bpy, sys, os, math, json
sys.path.insert(0, '/home/user/My-videos/panther_short/scripts')
import pt_scene as PS, sg_set as SG
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
F0, F1, OUT = int(a[0]), int(a[1]), a[2]
W, H, SAMP = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (720, 1280, 16)
S = PS.build(W, H, SAMP, light=bool(os.environ.get('GLOW')))
sc, cam, arm, ms, pans = S['sc'], S['cam'], S['arm'], S['ms'], S['pans']
fr = PS.fr

def head(t):
    sc.frame_set(fr(t)); return arm.matrix_world @ arm.pose.bones['CC_Base_Head'].head
def hips(t):
    sc.frame_set(fr(t)); return arm.matrix_world @ arm.pose.bones['CC_Base_Hip'].head
def phead(i, t):
    sc.frame_set(fr(t)); p = pans[i]['arm']; return p.matrix_world @ p.pose.bones['Bip001 Head'].head
def ppel(i, t):
    sc.frame_set(fr(t)); p = pans[i]['arm']; return p.matrix_world @ p.pose.bones['Bip001 Pelvis'].head
V = Vector

def key_cam(keys):
    tgt = SG.link(bpy.data.objects.new('cam_tgt', None))
    tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    for f, loc, t, lens in keys:
        cam.location = loc; cam.keyframe_insert('location', frame=f)
        tgt.location = t; tgt.keyframe_insert('location', frame=f)
        cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
    for o in (cam, tgt, cam.data):
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'BEZIER'; k.easing = 'AUTO'
            fc.extrapolation = 'LINEAR'
    return tgt

H0, H1 = head(0.0), head(0.85)
J = lambda t: hips(t)
P1a, P1b, P1c = ppel(1, 13.4), ppel(1, 14.6), ppel(1, 15.9)
P1h = phead(1, 14.6)
ring = V((0, -1.2, 0.3))
P0h = lambda t: phead(0, t)
def JE(t):   # Jake's eyes (mid point)
    sc.frame_set(fr(t)); pb = arm.pose.bones
    return (arm.matrix_world @ pb['CC_Base_L_Eye'].head + arm.matrix_world @ pb['CC_Base_R_Eye'].head) / 2
EYEM = min(pans[0]['ms'], key=lambda o: len(o.data.vertices))      # the front panther's eye mesh
def PE(t):   # the front panther's eyes (centre of the eye mesh)
    sc.frame_set(fr(t)); dg = bpy.context.evaluated_depsgraph_get(); oe = EYEM.evaluated_get(dg); me = oe.to_mesh()
    c = sum((oe.matrix_world @ v.co for v in me.vertices), V()) / len(me.vertices); oe.to_mesh_clear(); return c
def LU(t): return (PE(t) - JE(t)).normalized()                     # eyeline direction
def LP(t, u): return JE(t).lerp(PE(t), u)                          # point on the eyeline
def SIDE(t): d = LU(t); s_ = d.cross(V((0, 0, 1))).normalized(); return s_ if s_.x > 0 else -s_
keys = [
    (-6, H0 + V((-0.36, -0.42, -0.16)), H0 + V((0, 0, -0.02)), 24),                   # (already moving at frame 1)
    (1, H0 + V((-0.42, -0.45, -0.15)), H0 + V((0, 0, -0.02)), 24),                    # OPEN: tight, low, on the scared face
    (fr(0.6), V((-1.35, -0.45, 0.85)), H1 + V((0, 0, -0.3)), 22),                    # round his left side, dropping
    (fr(0.95), V((-1.05, 1.3, 0.42)), phead(2, 0.95), 20),                           # GROUND LEVEL (owner): low behind him, pan across the ring
    (fr(1.45), V((-0.6, 1.45, 0.4)), phead(0, 1.45), 20),                            #   ... the front panther
    (fr(2.0), V((-0.2, 1.4, 0.42)), phead(1, 2.0), 20),                              #   ... to the other side
    (fr(2.5), J(2.5) + V((1.1, 2.5, 0.4)), J(2.5) * 0.6 + ppel(0, 2.5) * 0.4 + V((0, 0, 0.3)), 26),   # DIVE: behind him as he bolts at the crouching panther
    (fr(2.75), J(2.75) + V((-1.9, 0.5, 0.1)), (J(2.75) + ppel(0, 2.75)) / 2 + V((0, 0, 0.3)), 26),   # round his left side
    (fr(3.05), J(3.05) + V((-1.0, -1.6, -0.2)), head(3.05) + V((0, 0, -0.35)), 26),    # RISE: low hero angle
    (fr(4.7), J(4.7) + V((-0.9, -1.75, 0.05)), head(4.7) + V((0, 0, -0.35)), 26),
    (fr(5.75), V((-1.1, -4.9, 1.0)), J(5.75) + V((0, 0, 0.7)), 28),                    # PULL: past the panther, full body, arms up
    (fr(6.85), J(6.85) + V((1.0, -3.6, 0.75)), J(6.85) + V((0, -0.4, 0.55)), 26),      # SLIDE: arms wide, panther whole in frame
    (fr(7.35), head(7.35) + V((0.2, -0.7, -0.12)), head(7.35) + V((0, 0, -0.04)), 24), # PUSH: the yell
    (fr(8.15), head(8.15) + V((0.16, -0.58, -0.1)), head(8.15) + V((0, 0, -0.04)), 24),
    (fr(8.5), head(8.5) + V((1.55, -0.5, 0.3)), head(8.5) * 0.5 + P0h(8.5) * 0.5, 28),   # round his right side (clear of his arms)
    (fr(9.0), head(9.0) + V((1.0, 1.0, 0.2)), P0h(9.0), 30),                          # OTS: the panthers flinch
    (fr(9.6), V((0.75, -4.6, 0.8)), J(9.6) + V((0, 0, 0.75)), 30),                    # BACK AWAY: low over the panther, he backs off facing it
    (fr(10.5), V((0.7, -4.3, 0.85)), J(10.5) + V((0, 0, 0.8)), 32),
    (fr(10.9), JE(10.9) + SIDE(10.9) * 0.34 - LU(10.9) * 0.06 + V((0, 0, 0.02)), JE(10.9) + LU(10.9) * 0.16, 30),   # EYES: his eye in profile (owner)
    (fr(11.4), LP(11.4, 0.22) + SIDE(11.4) * 0.38 + V((0, 0, 0.12)), LP(11.4, 0.55), 26),     # ride the dotted eyeline ...
    (fr(11.95), LP(11.95, 0.55) + SIDE(11.95) * 0.3 + V((0, 0, 0.12)), PE(11.95), 26),
    (fr(12.35), LP(12.35, 0.78) + SIDE(12.35) * 0.22 + V((0, 0, 0.06)), PE(12.35), 30),       # ... to the panther's eyes
    (fr(13.1), V((0.9, -3.3, 0.6)), phead(1, 13.1), 32),                              # PAN: to the lone panther (twist)
    (fr(13.9), P1a + V((-1.6, 1.0, 0.35)), phead(1, 13.9) + V((0.2, -0.1, -0.05)), 32),   # TRACK: low on the lone hunter
    (fr(15.75), P1c + V((-1.75, 1.15, 0.3)), phead(1, 15.75) + V((0.2, -0.1, -0.05)), 34),
    (fr(16.9), V((0.4, -5.0, 7.6)), ring, 24),                                         # CRANE: high angle, the whole ring
    (fr(17.4), V((0.6, -12.8, 4.7)), V((0.4, 0.0, 0.8)), 28),                         #   back over the plants
    (fr(17.95), V((0.65, -17.3, 1.62)), J(17.95) + V((0, 0, 0.1)), 24),               # BEHIND THE GATE at eye level: visitors = the zoo (owner)
    (PS.LAST, V((0.62, -16.5, 1.6)), J(PS.LAST) + V((0, 0, 0.15)), 52),               # ending: slow push through the gate
]
key_cam(keys)
sc.frame_set(1)

if os.environ.get('GLOW'):
    from bpy_extras.object_utils import world_to_camera_view
    from PIL import Image, ImageDraw
    os.makedirs(os.environ['GLOW'], exist_ok=True); dg = bpy.context.evaluated_depsgraph_get()
    for f in range(F0, F1 + 1):
        sc.frame_set(f); im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
        for p in pans:
            for o in p['ms']:
                oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles(); mw = oe.matrix_world
                pc = p['arm'].matrix_world @ p['arm'].pose.bones['Bip001 Pelvis'].head
                vs = [mw @ v.co for v in me.vertices]
                pr = [world_to_camera_view(sc, cam, v) for v in vs]
                for tri in me.loop_triangles:
                    ids = tri.vertices
                    if any((vs[i] - pc).length > 3.0 or pr[i].z <= 0 for i in ids): continue   # stray far vertices of the model
                    d.polygon([(pr[i].x * W, (1 - pr[i].y) * H) for i in ids], fill=255)
                oe.to_mesh_clear()
        im.save(f"{os.environ['GLOW']}/m{f:04d}.png")
    os._exit(0)

if os.environ.get('EYES'):     # per-frame screen positions of Jake's eyes and the panther's eyes (dotted eyeline in post)
    from bpy_extras.object_utils import world_to_camera_view
    out = {}
    for f in range(F0, F1 + 1):
        t = (f - 1) / 24.0
        a_, b_ = JE(t), PE(t)       # 3D points along the eyeline, each projected (dots stay right even when one end is off screen)
        out[f] = [list(world_to_camera_view(sc, cam, a_.lerp(b_, k / 60.0)))[:3] for k in range(61)]
    json.dump(out, open(os.environ['EYES'], 'w')); os._exit(0)

if os.environ.get('SCAN'):
    import pt_scan; pt_scan.run(S, cam, F0, F1, os.environ['SCAN']); os._exit(0)

os.makedirs(OUT, exist_ok=True)
frames = [int(x) for x in os.environ['LIST'].split(',')] if os.environ.get('LIST') else range(F0, F1 + 1)
for f in frames:
    p = f'{OUT}/f{f:04d}.png'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
os._exit(0)
