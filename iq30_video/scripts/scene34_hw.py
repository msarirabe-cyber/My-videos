"""iq30 scenes 3-4, shot 6 (18.60-22.55): FOCUS the two walkers - they stroll down the middle of the highway and
at 21.0 ("waving") stop and wave happily at the traffic, cars swerve around them. Slow push from behind, slightly low.
usage: python scene34_hw.py -- OUT 6 F0 F1 [MODE] [STEP]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shot34 import *
from car34 import make_drive_car, spin_wheels
args = sys.argv[sys.argv.index('--') + 1:]
OUT, SHOT, F0, F1 = args[0], args[1], int(args[2]), int(args[3]); MODE = args[4] if len(args) > 4 else 'ps1'; STEP = int(args[5]) if len(args) > 5 else 1
A0, A1 = shot_frames('6'); NF = A1 - A0 + 1
sc = new_scene(A0, A1)
hw = build_highway(); setm = hw['deck'] + hw['ground'] + hw['buildings']
light_day()
others, chars = [], []
lx = hw['lane_x'][0]; W = hw['width']
deck_z = ground_z(lx, 40.0); print('DECK', deck_z)
t_wave = fr(21.0); y0 = 34.0
walkers = []
for r, dx, seed in (('walker_yellow', -0.5, 1), ('walker_green', 0.5, 2)):
    walk_s = (t_wave - A0) / FPS
    items = [dict(clip='walk_happy', start=1.0, end=1.0 + walk_s * 0.9, speed=0.9),
             dict(clip='wave_hello', start=0.6, end=0.6 + (A1 - t_wave) / FPS + 0.3, blend=0.4)]
    a, ms, ex, res = person(r, items, A0, (lx + dx, y0), 180, deck_z)
    faces.key(ms, A0, 'neutral'); faces.key(ms, t_wave - 2, 'smile'); faces.blinks(ms, A0, t_wave - 4, FPS, seed=seed)
    chars += ms + ex; walkers.append((a, res))
# traffic in their carriageway comes toward them (-Y) and swerves out around them; the other carriageway goes +Y
bpy.context.scene.frame_set(t_wave); wy = (walkers[0][0].matrix_world @ walkers[0][0].pose.bones[0].head).y
TV = 13.0
cars = [('coupe2', (0.75, 0.75, 0.78), lx + 3.3, fr(19.4)), ('wagon', (0.6, 0.15, 0.1), lx - 3.3, fr(20.3)), ('coupe66', (0.2, 0.3, 0.6), lx + 3.3, fr(21.4)),
        ('wagon', (0.75, 0.7, 0.2), lx - 3.3, fr(22.2))]
for k, (kind, col, x0, tp) in enumerate(cars):
    c = make_drive_car(kind, 'HW_%d' % k, col); others += c['parts']
    side = 1 if x0 > lx else -1
    for f in range(A0, A1 + 1):
        bpy.context.scene.frame_set(f); wpos = walkers[0][0].matrix_world @ walkers[0][0].pose.bones[0].head
        y = wy + TV * (tp - f) / FPS; d = abs(y - wpos.y); sw = max(0.0, 1 - max(0.0, d - 3) / 10); sw = sw * sw * (3 - 2 * sw)
        x = x0 + side * 0.9 * sw
        key_obj(c['root'], f, (x, y, deck_z), (0, 0, math.radians(0 - side * 6 * sw * (1 if y > wpos.y else -1))))
    spin_wheels(c, A0, A1)
for k, (kind, col, y_start) in enumerate((('coupe2', (0.3, 0.5, 0.3), -10.0), ('wagon', (0.4, 0.4, 0.45), 10.0))):
    c = make_drive_car(kind, 'HW_B%d' % k, col); others += c['parts']
    for f in range(A0, A1 + 1): key_obj(c['root'], f, (-lx, y_start + 24.0 + 12.0 * (f - A0) / FPS, deck_z), (0, 0, math.radians(180)))
    spin_wheels(c, A0, A1)
def camfn(f, u):
    bpy.context.scene.frame_set(f); a = walkers[0][0]; p = (a.matrix_world @ a.pose.bones[0].head + walkers[1][0].matrix_world @ walkers[1][0].pose.bones[0].head) / 2
    e = ease(u)
    return Vector((p.x + 0.3, p.y - 5.2 + 2.0 * e, deck_z + 1.0)), Vector((p.x, p.y + 4.0, deck_z + 1.3)), 24 + 6 * e
make_cam(camfn, A0, A1)
finish(OUT, F0, F1, MODE, setm, others, chars, STEP)
