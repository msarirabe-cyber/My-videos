"""iq30 scenes 3-4, shots 1-3 (0.00-9.55 s): he pulls out and drives the wrong way down the one-way street.
usage: python scene34_drive.py -- OUT F0 F1 [MODE]   MODE: ps1 (default) | raw | blend
Shot 1 (f1-79)  : crane up from behind his car as it pulls out -> the busy road ahead (FOCUS his car)
Shot 2 (f80-146): through the windshield, slow push-in on his puzzled face, cars stream past both sides
Shot 3 (f147-230): high wide shot down the street, arrows point the other way, he shrugs (after the preview)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, json
import numpy as np
from mathutils import Vector, Matrix
from sets34 import *
from car34 import make_drive_car, CAR_SCALE
from drive34 import seat_driver, autogrip
from build import load_char, level_head, look_at
args = sys.argv[sys.argv.index('--') + 1:]
OUT, F0, F1 = args[0], int(args[1]), int(args[2]); MODE = args[3] if len(args) > 3 else 'ps1'; STEP = int(args[4]) if len(args) > 4 else 1
FPS = 24
def fr(t): return int(round(t * FPS)) + 1
S1, S2, S3, END = 1, fr(3.30), fr(6.10), fr(9.55)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = END

# ---------------- set ----------------
st = build_street(); setm = st['ground'] + st['buildings'] + st['apt']
props = []
for i, y in enumerate(range(-20, 120, 14)):
    if abs(y - CROSS_Y) < 8: continue
    for lx in (-1.75, 1.75): props.append(make_arrow('ARROW_%d_%g' % (i, lx), (lx, y, 0.0), math.radians(180), 3.6, 1.0))
sign, sp = make_stop_sign('STOPSIGN', (ROAD_W / 2 + 0.6, CROSS_Y + ROAD_W / 2 + 0.6, CURB_H), math.radians(180)); props += sp
props += place_bank(st)
world((0.62, 0.72, 0.9), 0.9); sun((48, 0, 150), 3.2, (1.0, 0.94, 0.84))

# ---------------- his car + driver ----------------
car = make_drive_car('coupe66', 'YOU_CAR', (0.15, 0.45, 0.4), interior=True)
arm, ms, _ = load_char('you')
res = seat_driver(arm, ms, car, 1, END, clip=('get_up_from_chair', 0.2, 2.5))
steer = [o for o in car['parts'] if o.name.endswith('_steer')]
GRIP_FR = list(range(1, END + 1, 8)) + [END]
for s in ('Left', 'Right'): autogrip(arm, s, steer, GRIP_FR)
level_head(arm, range(1, END + 1, 2), lambda f: 0.8)
faces.key(ms, 1, 'neutral')
faces.key(ms, fr(3.72), 'shocked')            # "wonder" -> puzzled
faces.key(ms, fr(8.20), 'sad'); faces.key(ms, fr(9.25), 'neutral')     # shrug face (shot 3)
faces.blinks(ms, 1, END, FPS, base='neutral', seed=4, skip=[(fr(3.6), fr(9.3))])
for f in (fr(5.0),):                           # one blink inside the puzzled stretch, layered on 'shocked'
    faces.key(ms, f, 'blink'); faces.key(ms, f + 4, 'shocked')
arm.parent = car['root']; arm.matrix_parent_inverse = Matrix()

# path: parked at the right curb in front of the apartment building, nose +Y (the wrong way), pulls out
_TT = np.arange(0, 12, 0.005)
_V = 7.5 * np.clip((_TT - 0.7) / 2.3, 0, 1) ** 2 * (3 - 2 * np.clip((_TT - 0.7) / 2.3, 0, 1))   # 0 -> 7.5 m/s, eased
_Y = -16.0 + np.concatenate([[0], np.cumsum(_V[:-1] * 0.005)])
def his_xy(t):
    y = float(np.interp(t, _TT, _Y))
    u = min(1.0, max(0.0, (y + 15.6) / 13.0)); x = 2.45 + (0.15 - 2.45) * (u * u * (3 - 2 * u))   # lane change over 13 m of travel
    return x, y
keys = []
for f in range(1, END + 1):
    t = (f - 1) / FPS; x, y = his_xy(t)
    yy = y + 0.5; uu = min(1.0, max(0.0, (yy + 15.6) / 13.0)); x2 = 2.45 + (0.15 - 2.45) * (uu * uu * (3 - 2 * uu))
    hd = 180.0 + math.degrees(math.atan2(x2 - x, 0.5))      # heading = path tangent (distance based), +Y = 180
    keys.append((f, (x, y), hd))
root = car['root']
for f, (x, y), hd in keys:
    root.location = (x, y, 0); root.rotation_euler = (0, 0, math.radians(hd))
    root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_euler', frame=f)
from car34 import spin_wheels
spin_wheels(car, 1, END)

# ---------------- traffic: oncoming cars stream past both sides, swerving out around him ----------------
TV = 8.0
traffic = []
kinds = [('wagon', (0.75, 0.7, 0.2)), ('coupe2', (0.2, 0.3, 0.7)), ('wagon', (0.6, 0.15, 0.1)), ('coupe2', (0.75, 0.75, 0.78)),
         ('coupe66', (0.8, 0.35, 0.1)), ('wagon', (0.25, 0.45, 0.25)), ('coupe2', (0.55, 0.1, 0.45)), ('coupe66', (0.85, 0.85, 0.8)),
         ('wagon', (0.3, 0.3, 0.32)), ('coupe2', (0.8, 0.6, 0.15))]
passes = [(fr(1.9), -1), (fr(2.6), -1), (fr(3.55), -1), (fr(3.95), 1), (fr(4.35), -1), (fr(4.75), 1), (fr(5.2), -1), (fr(5.6), 1), (fr(6.6), -1), (fr(7.4), 1)]
for k, ((kind, col), (pf, side)) in enumerate(zip(kinds, passes)):
    c = make_drive_car(kind, 'TRAFFIC_%d' % k, col, interior=False)
    _, yp = his_xy((pf - 1) / FPS)
    for f in range(1, END + 1):
        t = (f - 1) / FPS; tp = (pf - 1) / FPS
        y = yp - TV * (t - tp)
        _, yh = his_xy(t); d = abs(y - yh)
        sw = max(0.0, 1 - max(0.0, d - 3.0) / 9.0); sw = sw * sw * (3 - 2 * sw)
        x = side * (1.75 + 0.75 * sw)
        y2 = y - TV * 0.05; d2 = abs(y2 - his_xy(t + 0.05)[1]); sw2 = max(0.0, 1 - max(0.0, d2 - 3.0) / 9.0); sw2 = sw2 * sw2 * (3 - 2 * sw2)
        x2 = side * (1.75 + 0.75 * sw2)
        hd = math.degrees(math.atan2(x2 - x, -(y2 - y)))
        c['root'].location = (x, y, 0); c['root'].rotation_euler = (0, 0, math.radians(hd))
        c['root'].keyframe_insert('location', frame=f); c['root'].keyframe_insert('rotation_euler', frame=f)
    spin_wheels(c, 1, END); traffic.append(c)
# parked cars along the left curb further up (traffic side), still
for k, (kind, col, y) in enumerate((('coupe2', (0.4, 0.4, 0.45), 30), ('wagon', (0.55, 0.45, 0.3), 46), ('coupe66', (0.2, 0.25, 0.5), 92))):
    c = make_drive_car(kind, 'PARKED_%d' % k, col); c['root'].location = (-2.55, y, 0); traffic.append(c)

# ---------------- cameras (hard cut at S2) ----------------
cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.02; cam.data.clip_end = 900
def ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
def ease_out(u): u = min(1.0, max(0.0, u)); return 1 - (1 - u) ** 2
for f in range(S1, S2):                 # shot 1: crane up from behind the car, reveal the busy road ahead
    u = (f - S1) / (S2 - 1 - S1); x, y = his_xy((f - 1) / FPS)
    e = ease_out(u)
    pos = Vector((x + 0.6 - 0.3 * e, y - 4.2 - 2.6 * e, 1.15 + 4.6 * e))
    look = Vector((x + 0.0, y + 4.0 + 14 * e, 0.9 + 0.4 * e))
    cam.location = pos; cam.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 26
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam.data.keyframe_insert('lens', frame=f)
# shot 2: on the hood looking back through the windshield at his face; slow push-in (camera rides with the car)
head_b = arm.pose.bones['Head']
for f in range(S2, S3):
    u = (f - S2) / (S3 - 1 - S2); e = ease(u)
    sc.frame_set(f); M = root.matrix_world
    hd = arm.matrix_world @ head_b.head + Vector((0, 0, 0.08))
    loc_local = Vector((0.40 - 0.03 * e, -2.45 + 0.30 * e, 1.40 - 0.05 * e))     # car-local (nose -Y): in front of the windshield
    pos = M @ loc_local
    look = hd.lerp(M @ Vector((0.44, -0.2, 0.85)), 0.25 - 0.2 * e)              # face + hands -> face
    cam.location = pos; cam.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 42 + 14 * e
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam.data.keyframe_insert('lens', frame=f)
for f in range(S3, END + 1):           # shot 3: high wide down the street, slow pull-back / rise (after the preview)
    u = (f - S3) / (END - S3); e = ease(u); x, y = his_xy((f - 1) / FPS)
    pos = Vector((-1.5, y + 16 + 4 * e, 9.0 + 2.5 * e)); look = Vector((0.6, y - 4, 0.4))
    cam.location = pos; cam.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 24
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam.data.keyframe_insert('lens', frame=f)
for o in (cam,):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# eyes follow the passing cars in shot 2 (small head turns, allowed): look at the nearest car ahead
def nearest_car(f):
    sc.frame_set(f); hp = arm.matrix_world @ head_b.head; best = None
    for c in traffic[:10]:
        p = c['root'].matrix_world.translation
        if p.y > hp.y + 1.0 and (best is None or p.y < best.y): best = p.copy()
    return (best + Vector((0, 0, 1.0))) if best is not None else hp + Vector((0, 20, 0))
_fr = list(range(S2 - 6, S3 + 2)); _tg = np.array([list(nearest_car(f)) for f in _fr])
import mocap as _mc; _tg = _mc.smooth(_tg, 5.0)
look_at(arm, _fr, lambda f: Vector(_tg[f - _fr[0]]), lambda f: 0.55 * ease((f - S2 + 6) / 10.0), max_yaw=30, max_pitch=8)

sc['grips'] = json.dumps([[arm.name, s, [steer[0].name], 1, END] for s in ('Left', 'Right')])
sc['contacts'] = json.dumps([[arm.name, o.name] for o in car['parts'] if o.name.endswith(('_seat', '_steer', '_dash'))] + [[arm.name, car['body'].name]])
json.dump({'passes': [(p, s) for p, s in passes], 'S2': S2, 'S3': S3, 'END': END}, open(os.path.join(OUT, 'drive_info.json'), 'w'))

from shot34 import smooth_heads
smooth_heads()
# ---------------- PS1 pass + render ----------------
allcar = [o for c in [car] + traffic for o in c['parts']]
if MODE in ('ps1', 'blend'):
    ps1_apply([o for o in setm + props if o.type == 'MESH'], 128, 0.5)
    ps1.textures(allcar, 64); ps1.wobble(allcar + ms)
if MODE == 'blend':
    sc.frame_start, sc.frame_end = F0, F1; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'shot.blend')); os._exit(0)
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = 1; sc.render.use_motion_blur = False
sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'
W, H = (480, 270) if MODE == 'ps1' else (960, 540)
sc.render.resolution_x, sc.render.resolution_y = W, H
os.makedirs(os.path.join(OUT, 'lo'), exist_ok=True); os.makedirs(os.path.join(OUT, 'frames'), exist_ok=True)
for f in range(F0, F1 + 1, STEP):
    sc.frame_set(f); p = os.path.join(OUT, 'lo', '%04d.png' % f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    if MODE == 'ps1': ps1.post(p, os.path.join(OUT, 'frames', '%04d.png' % f), (960, 540))
os._exit(0)
