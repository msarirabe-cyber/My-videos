"""Scenes A + B (0 - 7.2 s): dive to the inventor setting the last piece, whip to the king clapping,
king stands and spreads his arms to the treasure, inventor raises one finger.
python shot_AB.py -- <check|preview|final> [f1,f2,...]"""
import sys; sys.path.insert(0, '/home/user/chess_work'); sys.path.insert(0, '/home/user/My-videos/mocap')
import bpy, math, random
from mathutils import Vector, Matrix
import lib_c_sets as S, lib_c_people as CP, lib_c_props as PR, lib_c_anim as AN, lib_c_shot as SH
import lib_anim as LA, lib_people as P, lib_char as C, mocap

args = [a for a in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else []
quality = args[0] if args else 'preview'
only = [int(x) for x in args[1].split(',')] if len(args) > 1 and args[1] != 'all' else None
F, tw = SH.F, SH.tw

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; coll = sc.collection
AN.render_setup(sc, quality); sc.frame_start = 0; sc.frame_end = SH.SHOTS['B3'][1]
S.world(sc, 0.7, sun_dir=(0.85, 0, 2.6), sun_energy=5); R = S.throne_room(coll); S.room_lights(sc, coll)
cs = S.chess_set(coll, (0, 6.6, 0.15), 0)
for side in (-1, 1):
    S.treasure2(coll, Vector((side * 1.45, 10.35, 0.687)), seed=3 + side, height=0.68)
for k, (x, y) in enumerate([(2.5, 10.2), (-2.5, 10.2), (2.4, 11.3), (-2.4, 11.3), (1.6, 11.35), (-1.6, 11.35)]):
    S.gltf_prop(coll, f'Vase{k}', S.PH + ('brass_vase_02/brass_vase_02.gltf' if k % 2 else 'brass_pot_01/brass_pot_01.gltf'), (x, y, 0.687), k, 1.6)

# ------------------------------------------------------------------ inventor: sets the last piece
inv = CP.make_inventor(coll)
seq = mocap.Sequence(30)
seq.add('place_object', start=2.28, end=2.62, speed=0.6, hold=0.45)      # leans in, holds the piece down
seq.add('place_object', start=3.50, end=4.30, blend=0.25)                 # straightens up
seq.add('idle_still', start=0.5, end=4.8, blend=0.4)
seq.add('wave', start=0.45, end=1.15, blend=0.35, hold=0.8)              # raises one hand (finger pose below)
ri = AN.apply_at(inv, seq, at=(0, 0), heading=0, floor_z=0.15)
marks = ri.info['marks']; print('INV_MARKS', marks)
# the hold: frames where the hand is lowest
REL = F(0.95)                                                             # release the piece
HOLD0 = F(0.45)
# target piece: the black queen's square row 0 col 3 (nearest piece)
sq = cs['square'](3)
piece = min(cs['pieces'], key=lambda o: ((o.matrix_world @ Vector(o.bound_box[0]).lerp(Vector(o.bound_box[6]), 0.5)) - sq).xy.length)
pc = [piece.matrix_world @ Vector(c) for c in piece.bound_box]
p_top = Vector((sum(v.x for v in pc) / 8, sum(v.y for v in pc) / 8, max(v.z for v in pc)))
p_base = piece.matrix_world.translation.copy()
# align the character so that the left hand is over the piece and he faces +Y (the throne)
sc.frame_set(HOLD0 + 4)
arm = inv['arm']; top = AN.top_of(arm)
L, Fw = P.body_frame(arm)
ang = math.atan2(Fw.cross(Vector((0, 1, 0))).z, Fw.dot(Vector((0, 1, 0))))
wr = P.wpos(arm, C.pb(arm, 'LeftHand'))
top.matrix_world = Matrix.Translation(wr) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation(-wr) @ top.matrix_world
bpy.context.view_layer.update()
wr = P.wpos(arm, C.pb(arm, 'LeftHand')); L, Fw = P.body_frame(arm)
goal = p_top - Fw * 0.06 - L * 0.01
top.location += Vector((goal.x - wr.x, goal.y - wr.y, 0))
bpy.context.view_layer.update()
import lib_c_scene as LS
BACK = LS.clear_of(inv, cs['table_meshes'], list(range(0, SH.SHOTS['B3'][1], 3)))      # legs never inside the table
print('INV_BACK', BACK)
LS.ground_fix(inv, 0, SH.SHOTS['B3'][1])
SGN = {'Left': 1, 'Right': -1}


def pinch_fn(f):
    L, Fw = P.body_frame(arm); Z = Vector((0, 0, 1))
    k = min(1.0, max(0.0, (f - HOLD0) / max(1, REL - HOLD0)))
    tgt = p_top + Z * (0.035 * (1 - k * k * (3 - 2 * k)) + 0.004)
    up, lo, hd = C.pb(arm, 'LeftArm'), C.pb(arm, 'LeftForeArm'), C.pb(arm, 'LeftHand')
    fd = (Fw * 0.85 - Z * 0.5).normalized(); pd = (-Z * 0.85 - Fw * 0.5).normalized()
    pole = P.wpos(arm, up) + L * 0.35 - Fw * 0.15 - Z * 0.25
    wt = tgt - fd * 0.10 + Z * 0.02
    for _ in range(5):
        P.two_bone_ik(arm, up, lo, hd, wt, pole)
        P.orient_hand(arm, 'Left', fd, pd, SGN['Left'], fixed_roll=0.0)
        AN.pinch_pose(arm, 'Left', SGN['Left'])
        pp = (AN.finger_tip(arm, 'Left', 'Index') + AN.finger_tip(arm, 'Left', 'Thumb')) / 2
        wt = wt + (tgt - pp) * 0.9


AN.overlay(arm, list(range(0, REL + 9)), AN.ease_window(0, REL, 8), pinch_fn, AN.ARM_BONES[:4] + [b for b in AN.FINGERS if b.startswith('Left')])
# the piece follows the pinch until it is released, then stands on its square
top_off = p_top - p_base
for f in range(0, REL + 1):
    sc.frame_set(f)
    pp = (AN.finger_tip(arm, 'Left', 'Index') + AN.finger_tip(arm, 'Left', 'Thumb')) / 2
    loc = pp - top_off - Vector((0, 0, 0.004)) if f < REL else p_base
    if f >= REL - 2: loc = p_base
    piece.location = piece.parent.matrix_world.inverted() @ loc if piece.parent else loc
    piece.keyframe_insert('location', frame=f)
# raise one finger (index up, elbow bent) on "So the man said"
FIN0 = SH.SHOTS['B3'][0]
AN.overlay(arm, list(range(FIN0 - 10, SH.SHOTS['B3'][1] + 1)), AN.ease_window(FIN0 + 2, SH.SHOTS['B3'][1] + 20, 8),
           lambda f: AN.point_up_pose(arm, 'Left', SGN['Left']), [b for b in AN.FINGERS if b.startswith('Left')])
CP.blink_track(inv, 0, SH.SHOTS['B3'][1], seed=1)

# ------------------------------------------------------------------ king: seated, claps, stands, spreads arms
king = CP.make_king(coll)
seq = mocap.Sequence(30)
seq.add('get_up_from_chair', start=0.0, end=0.5, hold=2.25)
seq.add('get_up_from_chair', start=2.45, end=3.85, blend=0.25, speed=1.15)
seq.add('walk', start=0.25, end=0.75, blend=0.3)
seq.add('quarrel', start=1.0, end=2.6, blend=0.3)
seq.add('idle_still', start=0.5, end=3.0, blend=0.4)
rk = AN.apply_at(king, seq, at=(0, 13.1), heading=0, floor_z=0.687)
print('KING_MARKS', rk.info['marks'])
d = AN.seat_on(king['arm'], rk, 20, 1.13, (0, 13.12), back_y=13.37)
# raised rug under the feet for the whole motion (fills the gap between the soles and the dais)
karm = king['arm']
import numpy as np
fz = []; fxy = []
for f in range(1, SH.SHOTS['B3'][1], 2):
    pts = AN.part_points(karm, {'foot'}, f); fz.append(pts[:, 2].min()); fxy.append(pts[:, :2])
gap = min(fz) - 0.687
allxy = np.concatenate(fxy); lo_, hi_ = allxy.min(0), allxy.max(0)
import bmesh
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
rug = P.new_obj('KingRug', bm, CP.brocade('RugMat', (0.35, 0.02, 0.03), (1, 0.75, 0.3), 25, 0.4), coll)
rug.scale = (hi_[0] - lo_[0] + 0.35, hi_[1] - lo_[1] + 0.35, max(0.004, gap - 0.002)); rug.location = ((lo_[0] + hi_[0]) / 2, (lo_[1] + hi_[1]) / 2, 0.687 + rug.scale.z / 2)
print('KING_GAP', round(gap, 3))
import lib_c_scene as LS
LS.ground_fix(king, 0, SH.SHOTS['B3'][1])
import os
if os.environ.get('DBGK'):
    print('KFZ', [(f, round(z - 0.687, 3)) for f, z in zip(range(1, SH.SHOTS['B3'][1], 2), fz)]); raise SystemExit

CLAP0, CLAP1 = F(tw('loved')) - 4, F(tw('game', end=True))


CLAP_ROLL = {}


def clap_fn(f):
    t = (f - CLAP0) / 30.0
    L, Fw = P.body_frame(karm); Z = Vector((0, 0, 1))
    sp = C.pb(karm, 'Spine'); P._roll(karm, sp, sp.matrix.copy(), L, math.radians(14))
    ch_ = P.wpos(karm, C.pb(karm, 'Spine2'))
    c = ch_ + Fw * 0.30 - Z * 0.04
    gap_ = 0.012 + 0.10 * (0.5 - 0.5 * math.cos(2 * math.pi * t * 3.2))
    for side, s in (('Left', 1), ('Right', -1)):
        o = {}
        P.flat_hand_on(karm, side, c, (Fw * 0.55 + Z * 0.85), c + L * (0.45 * s) - Z * 0.35 - Fw * 0.1, SGN[side],
                       palm_dir=-L * s, lift=gap_ / 2 + 0.012, iters=4, fixed_roll=CLAP_ROLL.get(side), out=o)
        CLAP_ROLL.setdefault(side, o.get('roll'))


AN.overlay(karm, list(range(CLAP0 - 8, CLAP1 + 9)), AN.ease_window(CLAP0, CLAP1, 8), clap_fn,
           ['Spine'] + AN.ARM_BONES + AN.FINGERS)
CP.blink_track(king, 0, SH.SHOTS['B3'][1], seed=3)

# ------------------------------------------------------------------ servants watching at the sides
sv = [CP.make_servant(coll, i) for i in range(2)]
for i, (ch, at, hd) in enumerate(zip(sv, [(-2.75, 7.5), (2.95, 7.4)], [-110, 110])):
    s_ = mocap.Sequence(30); s_.add('idle_still', start=1.0 + i, end=9.0 + i)
    AN.apply_at(ch, s_, at=at, heading=hd, floor_z=0.0)        # on the hall floor beside the raised runway
    LS.ground_fix(ch, 0, SH.SHOTS['B3'][1])
    CP.blink_track(ch, 0, SH.SHOTS['B3'][1], seed=10 + i)

# ------------------------------------------------------------------ camera
cam = LA.Cam(sc); cam.cam.data.clip_start = 0.02
def head(ch): return P.wpos(ch['arm'], C.pb(ch['arm'], 'Head'))
cam.key(0, (0.0, -9.0, 7.0), (0, 6.3, 1.1), 22)
cam.key(18, (0.3, 0.6, 3.6), (0, 6.3, 0.95), 24)
cam.key(30, (1.5, 5.2, 2.0), (0, 6.4, 0.95), 28)
cam.key(41, (0.85, 7.55, 1.35), (0.0, 6.25, 0.95), 32)
# A2: whip around to the king, then push in while he claps
cam.key(42, (0.85, 7.55, 1.35), (0.0, 6.25, 0.95), 32)
cam.key(51, (1.4, 8.6, 1.55), (0.0, 13.1, 1.75), 32)
cam.key(SH.SHOTS['A2'][1] - 1, (0.75, 10.4, 1.65), (0.0, 13.1, 1.6), 45)
cam.cut(SH.SHOTS['A2'][1] - 1)
b10 = SH.SHOTS['B1'][0]
cam.key(b10, (1.25, 11.75, 0.95), (0.0, 13.0, 1.35), 28)
cam.key(SH.SHOTS['B1'][1] - 1, (1.2, 11.55, 1.4), (0.0, 12.7, 1.75), 28)
cam.cut(SH.SHOTS['B1'][1] - 1)
b20 = SH.SHOTS['B2'][0]
cam.key(b20, (0.9, 14.3, 3.35), (0.0, 10.5, 0.9), 20)
cam.key(SH.SHOTS["B2"][1] - 1, (-0.7, 14.2, 2.95), (0.0, 10.7, 1.05), 20)
cam.cut(SH.SHOTS['B2'][1] - 1)
b30 = SH.SHOTS['B3'][0]
sc.frame_set(b30 + 15); hh = head(inv)
cam.key(b30, hh + Vector((0.25, 1.45, 0.05)), hh + Vector((0, 0, -0.18)), 42)
cam.key(SH.SHOTS['B3'][1] - 1, hh + Vector((0.12, 1.2, 0.04)), hh + Vector((0, 0, -0.15)), 44)
cam.finish()

import lib_c_scene as LS
LS.render_shots(sc, ['A1', 'A2', 'B1', 'B2', 'B3'], quality, only, cap=180 if quality == 'preview' else None)
