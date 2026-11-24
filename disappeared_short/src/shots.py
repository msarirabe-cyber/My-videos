"""Camera plan for every scene (see ../SHOTLIST.md). Scene-local frames at 30 fps.
'abs' shots: explicit positions. 'rel' shots: around a body part of the hero (az 0 = in front of him,
90 = his left, 180 = behind), smoothed so the camera never jitters, eased fast-out/soft-in, never stopping."""
import math, re, numpy as np
from mathutils import Vector

def ease(u):
    u = max(0.0, min(1.0, u))
    return 0.82 * (1 - (1 - u) ** 3) + 0.18 * u

def lerp(a, b, u):
    return a + (b - a) * u

# ------------------------------------------------------------------ plans (scene start time g0 -> frame = (t-g0)*30+1)
def F(t, g0): return int(round((t - g0) * 30)) + 1

def R(t0, t1, g0, tgt, az, el, d, lens=(28, 28), roll=(0, 0), tgt1=None, ofs=(0, 0, 0)):
    return dict(kind='rel', f0=F(t0, g0), f1=F(t1, g0), tgt=tgt, tgt1=tgt1 or tgt, az=az, el=el, d=d, lens=lens, roll=roll, ofs=ofs)

def A(t0, t1, g0, p0, p1, tg0, tg1, lens=(28, 28), roll=(0, 0)):
    return dict(kind='abs', f0=F(t0, g0), f1=F(t1, g0), p0=p0, p1=p1, tg0=tg0, tg1=tg1, lens=lens, roll=roll)

G = 4.0
CLUB = [
    A(4.0, 5.6, G, (-2.3, 5.0, 7.3), (-1.7, 3.0, 2.5), (-2.0, 14.0, 6.6), (-1.6, 12.0, 2.45), (20, 22)),          # 2 crane down: sign+moon -> facade
    A(5.6, 7.6, G, (-1.7, 3.0, 2.5), (-1.68, 10.9, 2.25), (-1.6, 12.0, 2.45), (-1.3, 14.0, 1.7), (22, 28)),       # 3 fast push to the window
    A(7.6, 9.4, G, (-1.68, 10.9, 2.25), (-1.55, 12.75, 1.75), (-1.3, 14.0, 1.7), 'head', (28, 30)),               # 4 through the glass (upper-left pane)
    R(9.4, 11.1, G, 'head', (35, 20), (6, 4), (2.4, 1.9), (26, 28), tgt1='head', ofs=(0, 0, 0)),                   # 5 reveal: dancers -> him
    R(11.1, 13.1, G, 'head', (18, 6), (4, 2), (1.8, 1.05), (30, 38)),                                              # 6 push in to his face
    R(13.1, 14.7, G, 'head', (20, 160), (8, 10), (1.9, 2.0), (28, 28)),                                            # 7 wrap round to behind him
    R(14.7, 16.6, G, 'lhand', (160, 125), (25, 10), (1.2, 2.0), (32, 28), tgt1='chest'),                           # 8 his empty hands -> pull back
    R(16.6, 18.6, G, 'head', (125, 95), (6, 4), (2.4, 1.1), (28, 34)),                                             # 9 over a dancer's shoulder, push
    R(18.6, 20.5, G, 'chest', (60, 40), (12, -12), (0.9, 2.4), (32, 24)),                                          # 10 pull back, low angle
    R(20.5, 22.1, G, 'head', (75, 98), (2, 2), (1.2, 1.1), (45, 45)),                                             # 11 side slide on his eyes
    R(22.1, 24.2, G, 'head', (14, 4), (3, 2), (1.1, 0.8), (45, 50), roll=(0, 10)),                               # 12 creep in, 'Depressed.'
]
G = 24.2
ROAD = [
    R(24.2, 26.3, G, 'chest', (5, 0), (-6, -4), (2.6, 3.4), (24, 24)),                                             # 13 front retreat in the rain
    R(26.3, 28.6, G, 'hips', (30, 60), (10, 55), (3.2, 9.0), (24, 22)),                                            # 14 crane up to the lone figure
]
G = 28.5
BED_PHONE = [
    R(28.5, 30.0, G, 'chest', (5, 10), (45, 30), (1.9, 1.5), (24, 26)),                                            # 15 down onto him in bed
    R(30.0, 32.0, G, 'head', (0, 15), (10, 12), (0.9, 0.8), (40, 40)),                                           # 16 his face in the screen light
    R(32.0, 34.0, G, 'head', (15, 25), (12, 25), (0.8, 1.5), (40, 32)),                                           # 17 pull back: face + phone + pillow
    R(34.0, 36.0, G, 'chest', (25, 140), (28, 32), (1.3, 1.3), (30, 30)),                                          # 18 orbit over his shoulder
    R(36.0, 38.0, G, 'head', (60, 30), (20, 12), (1.6, 1.0), (30, 38)),                                            # 19 push to his eyes
    R(38.0, 40.1, G, 'chest', (30, 60), (20, 40), (0.9, 1.6), (34, 26)),                                           # 20 crane up, room goes dark
]
G = 40.0
WAKE = [R(40.0, 42.6, G, 'chest', (30, 20), (25, 5), (2.2, 1.4), (26, 30), tgt1='head')]                           # 21 he sits up
G = 42.5
MB = dict(x=(2.62, 4.92), y=(2.20, 4.90), z=(0.3, 2.75))
def _hx(): return 3.82
MIRROR_COLD = [
    A(42.5, 44.3, G, (3.82, 2.22, 1.62), (3.82, 2.24, 1.60), 'head', 'head', (22, 30)),                            # 22 from the mirror, push (lens)
    A(44.3, 46.2, G, (3.30, 2.30, 1.60), (4.40, 2.30, 1.62), 'head', 'head', (30, 30)),                            # 23 slide across
    A(46.2, 49.4, G, (3.95, 2.30, 1.66), (4.80, 2.26, 2.55), 'head', 'chest', (32, 18)),                           # 24 pull back high: alone
    A(49.4, 51.4, G, (4.15, 4.05, 1.78), (4.06, 3.62, 1.72), (3.75, 2.11, 1.62), (3.80, 2.11, 1.62), (28, 34)),     # 25 over shoulder -> reflection
    R(51.4, 53.4, G, 'head', (160, 90), (6, 4), (0.95, 0.9), (32, 34)),                                            # 26 wrap to profile
    R(53.4, 55.7, G, 'head', (90, 40), (4, 2), (1.0, 0.8), (34, 42), roll=(0, 10)),                                # 27 push, tilt
    R(55.7, 57.7, G, 'chest', (30, 15), (5, 8), (0.9, 1.1), (34, 30)),                                            # 28 pull back, hands rising
    R(57.7, 61.4, G, 'chest', (15, 0), (-4, 6), (1.3, 1.5), (30, 28)),                                            # 29 crane up: the hood goes up
]
MIRROR_VISIBLE = {'mirror_cold': [(F(49.4, 42.5), F(51.4, 42.5))], 'mirror_gold': [(F(89.0, 89.0), F(91.0, 89.0))]}
G = 64.0
ALARM = [
    A(64.0, 65.3, G, 'clock+(0.06,-0.55,0.14)', 'clock+(0.03,-0.36,0.08)', 'clock', 'clock', (40, 45)),            # 31 6:00 on the clock
    R(65.3, 66.1, G, 'chest', (30, 70), (20, 12), (1.6, 1.7), (28, 26)),                                           # 32 whip with him out of bed
]
G = 66.0
LEAVE = [
    R(66.0, 67.5, G, 'chest', (180, 170), (15, 6), (2.0, 1.3), (26, 28)),                                          # 33 follow him out
    R(67.5, 68.3, G, 'hips', (150, 140), (20, 15), (1.6, 1.5), (26, 26)),                                          #    his feet stepping out
]
G = 68.2
CITY = [
    R(68.2, 70.5, G, 'chest', (-90, -90), (5, 8), (3.4, 3.0), (24, 26)),                                             # 34 side tracking, skyline behind
    R(70.5, 73.1, G, 'chest', (-60, -25), (-8, -6), (3.0, 3.2), (24, 24)),                                             # 35 front retreat
]
G = 73.0
FENCE = [
    R(73.0, 75.0, G, 'chest', (35, 20), (8, 6), (3.2, 1.8), (24, 28)),                                             # 36 wipe past the lamp post, push
    R(75.0, 77.0, G, 'chest', (30, 10), (50, 10), (4.0, 2.2), (22, 26)),                                           # 37 crane down
    R(77.0, 79.0, G, 'chest', (10, 140), (10, 10), (2.0, 2.0), (26, 26)),                                          # 38 orbit in the rain
    R(79.0, 81.1, G, 'head', (40, 20), (6, 4), (2.0, 1.0), (28, 36)),                                              # 39 push on the hood
]
G = 81.0
BED_NIGHT = [
    R(81.0, 83.0, G, 'chest', (80, 110), (20, 20), (2.0, 2.0), (26, 26)),                                          # 41 lateral slide
    A(83.0, 85.0, G, 'phone+(0.12,-0.30,0.38)', 'phone+(0.07,-0.18,0.24)', 'phone', 'phone', (36, 40)),            # 42 phone left on the nightstand
    R(85.0, 87.0, G, 'chest', (60, 60), (25, 70), (1.5, 2.6), (28, 24)),                                           # 43 crane up
    R(87.0, 89.1, G, 'head', (60, 40), (70, 45), (2.6, 0.9), (24, 34)),                                            # 44 down to his sleeping face
]
G = 89.0
MIRROR_GOLD = [
    A(89.0, 91.0, G, (4.15, 4.05, 1.78), (4.06, 3.62, 1.72), (3.75, 2.11, 1.62), (3.80, 2.11, 1.62), (28, 34)),     # 45 over shoulder -> reflection
    A(91.0, 92.8, G, (3.40, 2.26, 1.70), (3.70, 2.26, 1.64), (3.50, 3.0, 1.55), 'head', (28, 30)),                  # 46 reveal pan onto him
    R(92.8, 95.0, G, 'head', (10, 8), (-14, -16), (0.9, 1.1), (30, 26)),                                           # 47 pull back, low angle
    R(95.0, 97.0, G, 'head', (30, 100), (0, 2), (1.0, 1.0), (30, 30)),                                             # 48 orbit
    R(97.0, 98.8, G, 'head', (100, 70), (2, 2), (1.1, 0.85), (30, 36)),                                             # 49 push on the hood
    R(98.8, 100.6, G, 'head', (60, 22), (2, 0), (0.8, 0.8), (34, 34)),                                             # 50 slide
    R(100.6, 104.0, G, 'chest', (15, 6), (-10, -14), (0.75, 0.85), (28, 24)),                                      # 51 pull, low: standing tall
    R(104.0, 108.1, G, 'head', (6, 0), (-4, 0), (1.1, 0.75), (30, 38)),                                           # 52 ending push-in to the last frame
]
BEDB = dict(x=(-9, 9), y=(-9, 9), z=(0.35, 2.45))   # stay under the bedroom ceiling
BOUNDS = {'mirror_cold': MB, 'mirror_gold': MB, 'bed_phone': BEDB, 'wake': BEDB, 'alarm_getup': BEDB, 'leave': BEDB, 'bed_night': BEDB}
PLANS = {'club': CLUB, 'road': ROAD, 'bed_phone': BED_PHONE, 'wake': WAKE, 'mirror_cold': MIRROR_COLD, 'alarm_getup': ALARM,
         'leave': LEAVE, 'city': CITY, 'fence': FENCE, 'bed_night': BED_NIGHT, 'mirror_gold': MIRROR_GOLD}

# ------------------------------------------------------------------ evaluation
def _bone(arm, n):
    return [b for b in arm.pose.bones if re.fullmatch(rf'(mixamorig:)?{n}(_\d+)?', b.name)][0]

def sample_targets(arm, frames, extra):
    """per-frame world positions of body parts (+ props), gaussian-smoothed"""
    import bpy
    from mocap import smooth
    scn = bpy.context.scene; keys = ['head', 'chest', 'hips', 'lhand', 'rhand', 'feet']; out = {k: [] for k in keys}
    for f in frames:
        scn.frame_set(f); M = arm.matrix_world
        hd = M @ _bone(arm, 'Head').head; sp = M @ _bone(arm, 'Spine2').head; hp = M @ _bone(arm, 'Hips').head
        out['head'].append(hd + Vector((0, 0, 0.07))); out['chest'].append(sp); out['hips'].append(hp)
        out['lhand'].append(M @ _bone(arm, 'LeftHand').head); out['rhand'].append(M @ _bone(arm, 'RightHand').head)
        out['feet'].append((M @ _bone(arm, 'LeftFoot').head + M @ _bone(arm, 'RightFoot').head) / 2)
    for k in keys:
        a = np.array([tuple(v) for v in out[k]]); out[k] = smooth(a, 3.0)
    for k, v in extra.items():
        out[k] = np.tile(np.array(tuple(v)), (len(frames), 1))
    return out

def _pt(spec, T, i):
    if isinstance(spec, str):
        m = re.fullmatch(r'(\w+)\+\(([-\d.]+),([-\d.]+),([-\d.]+)\)', spec)
        if m:
            return Vector(T[m.group(1)][i]) + Vector((float(m.group(2)), float(m.group(3)), float(m.group(4))))
        return Vector(T[spec][i])
    return Vector(spec)

def key_camera(cam, scene_name, arm, nframes, facing_deg, extra=None):
    """bake the plan into camera keys for frames 1..nframes"""
    import bpy
    from common import look
    plan = PLANS[scene_name]; frames = list(range(1, nframes + 1))
    T = sample_targets(arm, frames, extra or {})
    B = BOUNDS.get(scene_name)
    fz = math.radians(facing_deg)
    fwd = Vector((math.sin(fz), -math.cos(fz), 0))      # heading 0 faces -Y
    left = Vector((-fwd.y, fwd.x, 0))
    for i, f in enumerate(frames):
        sh = next((s for s in plan if s['f0'] <= f <= s['f1']), plan[-1] if f > plan[-1]['f1'] else plan[0])
        u = ease((f - sh['f0']) / max(1, sh['f1'] - sh['f0']))
        lens = lerp(*sh['lens'], u); roll = lerp(*sh['roll'], u)
        if sh['kind'] == 'abs':
            p = _pt(sh['p0'], T, i).lerp(_pt(sh['p1'], T, i), u)
            t = _pt(sh['tg0'], T, i).lerp(_pt(sh['tg1'], T, i), u)
        else:
            t = Vector(T[sh['tgt']][i]).lerp(Vector(T[sh['tgt1']][i]), u) + Vector(sh['ofs'])
            az = math.radians(lerp(*sh['az'], u)); el = math.radians(lerp(*sh['el'], u)); d = lerp(*sh['d'], u)
            hor = (fwd * math.cos(az) + left * math.sin(az)) * math.cos(el)
            p = t + (hor + Vector((0, 0, math.sin(el)))) * d
        if B:
            p = Vector((min(max(p.x, B['x'][0]), B['x'][1]), min(max(p.y, B['y'][0]), B['y'][1]), min(max(p.z, B['z'][0]), B['z'][1])))
        look(cam, p, t, roll); cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam.data.keyframe_insert('lens', frame=f)
    # smooth the baked camera a little (no shake / no snaps) except at shot boundaries
    return T
