"""Gorilla Short - one continuous camera + render / glow masks / camera table.
  render: python g_render.py -- FIRST LAST OUTDIR [W H SAMPLES]      (skips frames already rendered)
  test:   LIST=10,40 python g_render.py -- 1 372 OUT 270 480 8
  glow:   GLOW=dir python g_render.py -- 10 30 x                       (gorilla masks for the glow outline on "gorilla")
  camtab: CAMTAB=out.json python g_render.py -- 1 372 x                (camera + subject screen positions per frame)
Shot list (FOCUS = what the voice names; times are voice times, see gorilla_words.json):
 0.00-1.35 FRONT RETREAT  low wide lens just in front of the charging gorilla, backing away at its speed   FOCUS the gorilla charging (roar by 0.7 s)
 1.35-2.30 WRAP + OTS     swing round its right side and up behind its shoulder                           FOCUS Jake: "don't run" (he bolts a step, stops)
 2.30-2.80 PUSH           over the gorilla's shoulder toward Jake                                          FOCUS Jake stopping
 2.80-4.35 PULL + CRANE   back and down to a low side view, both in frame                                  FOCUS "crouch down low"
 4.35-5.40 PUSH           slow push in on his bowed face                                                   FOCUS "look at the ground"
 5.40-6.80 REVEAL PAN     round behind him, tilting up from him to the gorilla rearing and roaring          FOCUS "and stay still" (he stays still)
 6.80-9.10 MACRO INSERT   profile on his face, creeping in                                                 FOCUS the burp (mouth open 6.95-8.6)
 9.10-11.30 PULL + CRANE  up behind him to the gorilla sitting calm                                         FOCUS "I'm calm, I'm no threat"
11.30-12.40 SIDE SLIDE    along the side toward the gorilla's face                                          FOCUS the gorilla's burp (11.5-12.2)
12.40-end  ENDING         slow high-angle rotate over the two of them waving                                FOCUS "you're friends now"
"""
import bpy, sys, os, json
sys.path.insert(0, '/home/user/My-videos/gorilla_short/scripts')
import g_scene as GS, g_cam, sg_set as SG
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]
F0, F1, OUT = int(a[0]), int(a[1]), a[2]
W, H, SAMP = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (720, 1280, 16)
S = GS.build(W, H, SAMP)
sc, cam = S['sc'], S['cam']
P = g_cam.Pos(S); fr = g_cam.fr
JH, JE, JP, GF, GH = P.jhead, P.jeyes, P.jhip, P.gface, P.ghip
LAST = GS.LAST

keys = [   # (time s, camera, target, lens)
    (-0.25, GF(0) + V((0.25, 1.75, -0.55)), GF(0) + V((0, 0, -0.12)), 22),
    (0.00, GF(0) + V((0.25, 1.62, -0.55)), GF(0) + V((0, 0, -0.12)), 22),            # frame 1: right in front of the charge, low
    (0.70, GF(0.7) + V((0.32, 1.45, -0.5)), GF(0.7) + V((0, 0, -0.1)), 22),          # the roar lands, camera backing off at its speed
    (1.35, GF(1.35) + V((2.3, 1.0, 0.0)), GF(1.35) + V((0, 0, -0.1)), 22),         # starts swinging round its right side
    (1.60, V((3.5, -3.6, 1.65)), GF(1.6) + V((0, 0, -0.1)), 22),                       # beside it as it passes
    (2.00, V((3.75, -3.7, 1.6)), JH(2.0) + V((0, 0, -0.3)), 22),                       # turn to Jake: "don't run"                     # beside it, turning toward Jake
    (2.30, V((3.6, -3.35, 1.35)), V((0.6, -1.0, 1.15)), 22),                    # OTS: behind its right shoulder, Jake bolts and stops
    (2.80, V((3.3, -2.6, 1.2)), V((0.35, -0.75, 1.05)), 24),                    # push toward Jake
    (3.45, JH(3.45) + V((1.55, -0.95, -0.3)), JH(3.45) + V((0, -0.1, -0.35)), 28),  # owner: push in on Jake right as he crouches
    (4.20, JH(4.2) + V((1.1, -0.68, -0.3)), JH(4.2) + V((0, -0.1, -0.18)), 32),
    (4.75, JH(4.75) + V((0.95, -0.6, -0.3)), JH(4.75) + V((0, -0.1, -0.12)), 32),   # PUSH in on his bowed face
    (5.15, JH(5.15) + V((0.78, -0.5, -0.3)), JH(5.15) + V((0, -0.1, -0.12)), 32),
    (6.20, V((1.55, 0.05, 0.7)), GF(6.2), 24),                                     # REVEAL PAN: low behind him, up to the gorilla roaring
    (6.60, V((1.5, -0.05, 0.75)), GF(6.6) + V((0, 0, 0.1)), 24),
    (7.45, JH(7.45) + V((0.8, -0.1, -0.02)), JH(7.45) + V((0, -0.1, -0.07)), 35),   # MACRO: his face in profile, the burp
    (8.85, JH(8.85) + V((0.62, -0.08, -0.02)), JH(8.85) + V((0, -0.1, -0.07)), 35),
    (10.05, V((1.25, 0.85, 2.15)), GH(10.05) + V((0, 0, 0.45)), 28),                     # PULL + CRANE up behind him: the gorilla sits, calm
    (11.00, V((1.15, 1.15, 2.35)), GH(11.0) + V((0, 0, 0.45)), 28),
    (11.95, V((1.55, -1.35, 1.25)), GF(11.95), 32),                                   # SIDE SLIDE toward the gorilla's face: its burp
    (12.45, V((1.3, -1.8, 1.35)), GF(12.45) + V((0, 0, -0.1)), 32),
    (13.20, V((4.0, 0.1, 2.3)), V((1.0, -1.5, 1.1)), 24),                          # ENDING: high, both waving, slow rotate
    (LAST / 24, V((4.3, -0.6, 2.5)), V((1.0, -1.55, 1.1)), 24),
]

def key_cam(keys):
    tgt = SG.link(bpy.data.objects.new('cam_tgt', None))
    for c in list(cam.constraints): cam.constraints.remove(c)
    tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    for t, loc, tg, lens in keys:
        f = (t * 24) + 1
        cam.location = loc; cam.keyframe_insert('location', frame=f)
        tgt.location = tg; tgt.keyframe_insert('location', frame=f)
        cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
    for o in (cam, tgt, cam.data):
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
            fc.extrapolation = 'LINEAR'
    return tgt
tgt = key_cam(keys)

# plants and rocks that come between the lens and the subject (or right at the lens) on any frame are moved away
PROPS = {o: o.location.copy() for o in bpy.data.objects if o.type == 'EMPTY' and '_inst' in o.name and o.parent is None}
gone = set()
for f in range(1, LAST + 1, 2):
    sc.frame_set(f); a_, b_ = cam.matrix_world.translation.copy(), tgt.matrix_world.translation.copy(); ab = b_ - a_
    for o, p in PROPS.items():
        t = max(0.0, min(1.0, (p - a_).dot(ab) / ab.length_squared)); q = a_ + ab * t
        if (V((p.x - q.x, p.y - q.y)).length < 1.2 and t < 0.85) or (p - a_).length < 1.0: gone.add(o)
for o in gone: o.location = PROPS[o] + V((0, 0, -500))
print('CLEARED props near the camera path:', sorted(o.name for o in gone))
sc.frame_set(1)

if os.environ.get('GLOW'):
    from bpy_extras.object_utils import world_to_camera_view
    from PIL import Image, ImageDraw
    os.makedirs(os.environ['GLOW'], exist_ok=True); dg = bpy.context.evaluated_depsgraph_get()
    gm = S['gorilla_mesh']
    for f in range(F0, F1 + 1):
        sc.frame_set(f); im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
        oe = gm.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles(); mw = oe.matrix_world
        pr = [world_to_camera_view(sc, cam, mw @ v.co) for v in me.vertices]
        for tri in me.loop_triangles:
            ids = tri.vertices
            if any(pr[i].z <= 0 for i in ids): continue
            d.polygon([(pr[i].x * W, (1 - pr[i].y) * H) for i in ids], fill=255)
        oe.to_mesh_clear(); im.save(f"{os.environ['GLOW']}/m{f:04d}.png")
    os._exit(0)

if os.environ.get('CAMTAB'):   # for the camera checks: where the subjects land on screen, camera position per frame
    from bpy_extras.object_utils import world_to_camera_view
    out = {}
    for f in range(F0, F1 + 1):
        t = (f - 1) / 24
        out[f] = dict(cam=list(cam.matrix_world.translation), lens=cam.data.lens,
                      jake=list(world_to_camera_view(sc, cam, JH(t))), gorilla=list(world_to_camera_view(sc, cam, GF(t))),
                      jw=list(JH(t)), gw=list(GF(t)))
    json.dump(out, open(os.environ['CAMTAB'], 'w')); os._exit(0)

os.makedirs(OUT, exist_ok=True)
frames = [int(x) for x in os.environ['LIST'].split(',')] if os.environ.get('LIST') else range(F0, F1 + 1)
import time
for f in frames:
    p = f'{OUT}/f{f:04d}.png'
    if os.path.exists(p): continue
    t0 = time.time(); sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    print('FRAME', f, round(time.time() - t0, 1), flush=True)
os._exit(0)
