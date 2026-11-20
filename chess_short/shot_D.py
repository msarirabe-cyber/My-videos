"""Scene D (12.3 - 15.9 s): the king laughs (head back, hand on belly), shrugs "That's it?";
"But the inventor got the last laugh": the inventor, calm and confident, a small nod."""
from lib_c_scene import *
import lib_anim as LA

quality, only = args()
F, wn = SH.F, SH.wn
f0, f1 = SH.SHOTS['D1'][0], SH.SHOTS['D3'][1]
sc, coll = new_scene(quality, f0 - 10, f1)
R, cs = room(sc, coll, treasure=True, pieces=True)

# ------------------------------------------------------------------ king standing in front of the throne
king = CP.make_king(coll); karm = king['arm']
seq = mocap.Sequence(30)
seq.add('laugh', start=0.2, end=1.55)
seq.add('shrug', start=0.15, end=2.2, blend=0.3)
seq.add('idle_still', start=0.5, end=3.0, blend=0.4)
rk = AN.apply_at(king, seq, at=(0.0, 12.55), heading=0, floor_z=0.687, start_frame=f0 - 10)
print('KING_MARKS', rk.info['marks'])
ground_fix(king, f0 - 10, f1)
LAUGH1 = SH.SHOTS['D2'][0]


def belly(f):
    L, Fw = P.body_frame(karm)
    sp = P.wpos(karm, C.pb(karm, 'Spine'))
    c = sp + Fw * 0.16 + Vector((0, 0, 0.02))
    P.flat_hand_on(karm, 'Right', c, (L * 1.0 - Vector((0, 0, 0.3))), c - L * 0.35 - Vector((0, 0, 0.25)) + Fw * 0.05, SGN['Right'],
                   palm_dir=-Fw, lift=0.012, iters=4, fixed_roll=BR.get('roll'), out=BR)


BR = {}
AN.overlay(karm, list(range(f0 - 10, LAUGH1 + 8)), AN.ease_window(f0 - 4, LAUGH1 - 4, 6), belly,
           [b for b in AN.ARM_BONES if b.startswith('Right')] + [b for b in AN.FINGERS if b.startswith('Right')])
CP.blink_track(king, f0 - 10, f1, seed=4, wide=[])

# ------------------------------------------------------------------ inventor at the table, calm, small nod
inv = CP.make_inventor(coll)
seq = mocap.Sequence(30); seq.add('idle_still', start=0.5, end=4.5)
ri = AN.apply_at(inv, seq, at=(0.0, 5.75), heading=180, floor_z=0.15, start_frame=f0 - 10)
clear_of(inv, cs['table_meshes'], list(range(f0 - 10, f1, 4))); ground_fix(inv, f0 - 10, f1)
d3 = SH.SHOTS['D3'][0]
T_NOD = F(wn('laugh', 15.52))
def nod(f):
    a = inv['arm']; L, Fw = P.body_frame(a); nk = C.pb(a, 'Head')
    k = math.sin(math.pi * min(1.0, max(0.0, (f - T_NOD + 6) / 14.0)))
    AN.level_head(a, pitch_min=-4, pitch_max=10)          # head level, looking up at the king a little
    L, Fw = P.body_frame(a)
    P._roll(a, nk, nk.matrix.copy(), L, math.radians(9 * k))
AN.overlay(inv['arm'], list(range(f0 - 10, f1 + 1)), lambda f: 1.0, nod, ['Head'])
CP.blink_track(inv, f0 - 10, f1, seed=5)

# servants at the sides
for i, (at, hd) in enumerate([((-2.75, 7.5), -110), ((2.95, 7.4), 110)]):
    ch = CP.make_servant(coll, i); s_ = mocap.Sequence(30); s_.add('idle_still', start=3.0 + i, end=8.0 + i)
    AN.apply_at(ch, s_, at=at, heading=hd, floor_z=0.0, start_frame=f0 - 10); CP.blink_track(ch, f0 - 10, f1, seed=30 + i)
    ground_fix(ch, f0 - 10, f1)

# ------------------------------------------------------------------ camera
cam = LA.Cam(sc)
sc.frame_set(f0 + 10); kh = head(king)
a, b = SH.SHOTS['D1']
cam.key(a, kh + Vector((0.35, -2.6, -0.95)), kh + Vector((0, 0, -0.35)), 32)      # low angle, quick push in
cam.key(b - 1, kh + Vector((0.25, -1.75, -0.7)), kh + Vector((0, 0, -0.3)), 34)
cam.cut(b - 1)
a, b = SH.SHOTS['D2']
sc.frame_set(a + 10); kh = head(king)
cam.key(a, kh + Vector((-0.9, -1.35, -0.25)), kh + Vector((0, 0, -0.32)), 40)   # side-front, slow orbit
cam.key(b - 1, kh + Vector((-0.6, -1.5, -0.25)), kh + Vector((0, 0, -0.3)), 42)
cam.cut(b - 1)
a, b = SH.SHOTS['D3']
sc.frame_set(a + 10); ih = head(inv)
cam.key(a, ih + Vector((0.55, 1.2, -0.05)), ih + Vector((0, 0, -0.1)), 45)      # sideways truck move over the board
cam.key(b - 1, ih + Vector((-0.25, 1.25, -0.02)), ih + Vector((0, 0, -0.08)), 48)
cam.finish()

import os
if os.environ.get('DBG'):
    a = inv['arm']
    for f in range(SH.SHOTS['D3'][0], SH.SHOTS['D3'][1], 5):
        sc.frame_set(f); L, Fw = P.body_frame(a)
        hd = (a.matrix_world @ C.pb(a, 'Head').matrix).to_3x3().col[1].normalized()
        nk = (a.matrix_world @ C.pb(a, 'Neck').matrix).to_3x3().col[1].normalized()
        print('DBG', f, 'head side', round(math.degrees(math.asin(hd.dot(L))), 1), 'neck side', round(math.degrees(math.asin(nk.dot(L))), 1), 'fw', round(math.degrees(math.asin(hd.dot(Fw))), 1))
    raise SystemExit
render_shots(sc, ['D1', 'D2', 'D3'], quality, only)
