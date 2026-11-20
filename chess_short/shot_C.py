"""Scene C (7.2 - 12.3 s): a servant's fingers drop ONE grain on square 1 ("one"), two on square 2 ("two"),
four on square 3 ("four"); "keep doubling": the camera rises fast as 8, 16, 32 land on squares 4-6."""
from lib_c_scene import *
import lib_anim as LA

quality, only = args()
F, wn = SH.F, SH.wn
f0, f1 = SH.SHOTS['C1'][0], SH.SHOTS['C3'][1]
sc, coll = new_scene(quality, f0 - 12, f1)
R, cs = room(sc, coll, treasure=False, pieces=False)
sq = cs['square']; TOP = cs['top']
T_ONE, T_TWO, T_FOUR = F(wn('one', 7.42)), F(wn('two', 9.7)), F(wn('four', 10.7))
T_D = F(wn('doubling', 11.7))
LAND = {0: T_ONE, 1: T_TWO, 2: T_FOUR, 3: T_D - 6, 4: T_D - 2, 5: T_D + 3}
COUNT = {0: 1, 1: 2, 2: 4, 3: 8, 4: 16, 5: 32}

# ------------------------------------------------------------------ servant leaning over the board
sv = CP.make_servant(coll, 0); arm = sv['arm']
seq = mocap.Sequence(30)
# kneels on one knee at the low table (kneeling clip), the left hand works over squares 1-3
seq.add('kneel', start=1.3, end=2.1, hold=5.6)
r = AN.apply_at(sv, seq, at=(0, 0), heading=0, floor_z=0.15, start_frame=f0 - 12)
HOLD = f0 + 4
align_hand(sv, HOLD, 'Left', (sq(1).x, sq(1).y - 0.02), back=0.07)
BACK = clear_of(sv, cs['table_meshes'], list(range(f0 - 12, f1, 4)))
print('SV_BACK', BACK)
ground_fix(sv, f0 - 12, f1)
Z = Vector((0, 0, 1))


def hover(f):
    """pinch target: above square 0 until its drop, then glides to square 1, then 2."""
    pts = [(f0 - 12, sq(0) + Z * 0.06), (LAND[0] - 4, sq(0) + Z * 0.035), (LAND[0] + 8, sq(0) + Z * 0.05),
           (LAND[1] - 14, sq(1) + Z * 0.05), (LAND[1] - 4, sq(1) + Z * 0.035), (LAND[1] + 6, sq(1) + Z * 0.05),
           (LAND[2] - 12, sq(2) + Z * 0.05), (LAND[2] - 4, sq(2) + Z * 0.035), (LAND[2] + 10, sq(2) + Z * 0.08)]
    if f <= pts[0][0]: return pts[0][1]
    for (a, pa), (b, pb_) in zip(pts[:-1], pts[1:]):
        if a <= f <= b:
            t = (f - a) / max(1, b - a); t = t * t * (3 - 2 * t); return pa.lerp(pb_, t)
    return pts[-1][1]


AN.overlay(arm, list(range(f0 - 12, LAND[2] + 22)), AN.ease_window(f0 - 12, LAND[2] + 10, 10),
           lambda f: pinch_at(arm, 'Left', hover, f), AN.ARM_BONES[:4] + [b for b in AN.FINGERS if b.startswith('Left')])
CP.blink_track(sv, f0 - 12, f1, seed=21)

# ------------------------------------------------------------------ grains: held in the pinch, dropped to land on the word
rnd = random.Random(7)
grain_objs = []
for i in range(6):
    finals = PR.grains_on_square(sq(i), COUNT[i], rnd=random.Random(100 + i))
    for k, p in enumerate(finals):
        o = bpy.data.objects.new(f'G{i}_{k}', PR.grain_mesh()); coll.objects.link(o)
        yaw = rnd.uniform(0, 6.28); o.rotation_euler = (0, 0, yaw)
        land = LAND[i] + (rnd.randint(-1, 1) if COUNT[i] > 1 else 0)
        rest = p + Z * 0.00095
        o.hide_render = True; o.keyframe_insert('hide_render', frame=f0 - 12)
        if i <= 2:      # from the fingers
            fall = 4
            for f in range(f0 - 12, land - fall + 1):
                sc.frame_set(f); pp = pinch_point(arm, 'Left') + Vector((rnd.uniform(-1, 1) * 0.002, rnd.uniform(-1, 1) * 0.002, -0.003))
                o.location = pp; o.keyframe_insert('location', frame=f)
            start = o.location.copy(); appear = f0 - 12 if i == 0 else LAND[i - 1] + 2
        else:           # "keep doubling": they rain in from above
            fall = 7; start = rest + Vector((rnd.uniform(-0.01, 0.01), rnd.uniform(-0.01, 0.01), 0.18)); appear = land - fall
            o.location = start; o.keyframe_insert('location', frame=appear)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=appear)
        for j in range(1, fall + 1):
            t = j / fall; o.location = start.lerp(rest, t * t) + Z * 0.0; o.keyframe_insert('location', frame=land - fall + j)
        o.location = rest + Z * 0.003; o.keyframe_insert('location', frame=land + 1)       # tiny bounce
        o.location = rest; o.keyframe_insert('location', frame=land + 2)
        grain_objs.append(o)

# ------------------------------------------------------------------ camera (macro, depth of field)
cam = LA.Cam(sc); cam.cam.data.clip_start = 0.005
cam.cam.data.dof.use_dof = True; cam.cam.data.dof.aperture_fstop = 2.8
s0, s1, s2 = sq(0), sq(1), sq(2)
a, b = SH.SHOTS['C1']
cam.key(a, s0 + Vector((0.20, 0.36, 0.16)), s0 + Vector((0.0, -0.01, 0.0)), 50)       # across the board: hand + square
cam.key(b - 1, s0 + Vector((0.10, 0.25, 0.09)), s0 + Vector((0.0, -0.005, 0.0)), 60)
cam.cut(b - 1)
a, b = SH.SHOTS['C2']
mid = (s1 + s2) / 2
cam.key(a, mid + Vector((-0.24, 0.20, 0.10)), mid + Vector((0, -0.01, 0)), 45)       # low sideways slide
cam.key(b - 1, mid + Vector((-0.10, 0.24, 0.16)), mid + Vector((0.01, -0.01, 0)), 50)
cam.cut(b - 1)
a, b = SH.SHOTS['C3']
s4 = sq(4)
cam.key(a, s4 + Vector((0.03, 0.15, 0.24)), s4 + Vector((0, -0.03, 0)), 40)
cam.key(a + 10, s4 + Vector((0.02, 0.24, 0.32)), s4 + Vector((0, -0.03, 0)), 32)
cam.key(b - 1, s4 + Vector((0.08, 0.55, 1.0)), s4 + Vector((0.02, -0.08, 0)), 28)
cam.finish()
dof = bpy.data.objects.new('DofTarget', None); coll.objects.link(dof); cam.cam.data.dof.focus_object = dof
for f, p in [(SH.SHOTS['C1'][0], s0), (SH.SHOTS['C2'][0] - 1, s0), (SH.SHOTS['C2'][0], s1), (LAND[1] + 6, s1), (LAND[2] - 10, s2), (SH.SHOTS['C3'][0] - 1, s2), (SH.SHOTS['C3'][0], s4), (SH.SHOTS['C3'][1] - 1, s4)]:
    dof.location = p; dof.keyframe_insert('location', frame=f)
LA.set_interp(dof, {SH.SHOTS['C2'][0] - 1, SH.SHOTS['C3'][0] - 1}, 'CONSTANT')

import os
if os.environ.get('DBG'):
    for f in (205, 216, 223, 285, 291, 321, 345):
        sc.frame_set(f)
        print('DBG', f, 'pinch', tuple(round(x, 3) for x in pinch_point(arm, 'Left')), 'hover', tuple(round(x, 3) for x in hover(f)),
              'hips', tuple(round(x, 3) for x in P.wpos(arm, C.pb(arm, 'Hips'))), 'face', tuple(round(x, 2) for x in P.body_frame(arm)[1]))
    sys.exit(0)
render_shots(sc, ['C1', 'C2', 'C3'], quality, only)
