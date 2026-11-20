"""Shared scene builders for the shot scripts."""
import sys
sys.path.insert(0, '/home/user/chess_work'); sys.path.insert(0, '/home/user/My-videos/mocap')
import bpy, math, random
from mathutils import Vector, Matrix
import lib_c_sets as S, lib_c_people as CP, lib_c_props as PR, lib_c_anim as AN, lib_c_shot as SH
import lib_people as P, lib_char as C, mocap

SGN = {'Left': 1, 'Right': -1}


def args():
    a = [x for x in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else []
    quality = a[0] if a else 'preview'
    only = [int(x) for x in a[1].split(',')] if len(a) > 1 and a[1] != 'all' else None
    return quality, only


def new_scene(quality, f0, f1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    AN.render_setup(sc, quality); sc.frame_start = f0; sc.frame_end = f1
    return sc, sc.collection


def room(sc, coll, treasure=True, pieces=True):
    S.world(sc, 0.7, sun_dir=(0.85, 0, 2.6), sun_energy=5); R = S.throne_room(coll); S.room_lights(sc, coll)
    cs = S.chess_set(coll, (0, 6.6, 0.15), 0)
    if not pieces:
        for o in cs['pieces']: o.hide_render = True; o.hide_viewport = True
    if treasure:
        for side in (-1, 1):
            S.treasure2(coll, Vector((side * 1.45, 10.35, 0.687)), seed=3 + side, height=0.68)
        for k, (x, y) in enumerate([(2.5, 10.2), (-2.5, 10.2), (2.4, 11.3), (-2.4, 11.3), (1.6, 11.35), (-1.6, 11.35)]):
            S.gltf_prop(coll, f'Vase{k}', S.PH + ('brass_vase_02/brass_vase_02.gltf' if k % 2 else 'brass_pot_01/brass_pot_01.gltf'), (x, y, 0.687), k, 1.6)
    return R, cs


def seated_king(coll, seq, f_seat=20, rug_frames=None):
    """King on the throne running `seq` (first clip must start seated). Adds the raised rug."""
    import numpy as np, bmesh
    king = CP.make_king(coll)
    rk = AN.apply_at(king, seq, at=(0, 13.1), heading=0, floor_z=0.687)
    AN.seat_on(king['arm'], rk, f_seat, 1.13, (0, 13.12), back_y=13.37)
    karm = king['arm']; fz = []; fxy = []
    for f in (rug_frames or range(rk.frames[0], rk.frames[1], 6)):
        pts = AN.part_points(karm, {'foot'}, f); fz.append(pts[:, 2].min()); fxy.append(pts[:, :2])
    gap = min(fz) - 0.687
    allxy = np.concatenate(fxy); lo_, hi_ = allxy.min(0), allxy.max(0)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    rug = P.new_obj('KingRug', bm, CP.brocade('RugMat', (0.35, 0.02, 0.03), (1, 0.75, 0.3), 25, 0.4), coll)
    rug.scale = (hi_[0] - lo_[0] + 0.35, hi_[1] - lo_[1] + 0.35, max(0.004, gap - 0.002))
    rug.location = ((lo_[0] + hi_[0]) / 2, (lo_[1] + hi_[1]) / 2, 0.687 + rug.scale.z / 2)
    return king, rk, rug


def head(ch):
    return P.wpos(ch['arm'], C.pb(ch['arm'], 'Head'))


def align_hand(ch, frame, side, goal_xy, face=Vector((0, 1, 0)), back=0.06):
    """Turn/move the whole character so that at `frame` it faces `face` and the wrist of `side` is
    at goal_xy (minus `back` metres along the facing)."""
    arm = ch['arm']; top = AN.top_of(arm)
    bpy.context.scene.frame_set(frame)
    L, Fw = P.body_frame(arm)
    ang = math.atan2(Fw.cross(face).z, Fw.dot(face))
    wr = P.wpos(arm, C.pb(arm, f'{side}Hand'))
    top.matrix_world = Matrix.Translation(wr) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation(-wr) @ top.matrix_world
    bpy.context.view_layer.update()
    wr = P.wpos(arm, C.pb(arm, f'{side}Hand')); L, Fw = P.body_frame(arm)
    g = Vector((goal_xy[0], goal_xy[1], wr.z)) - Fw * back
    top.location += Vector((g.x - wr.x, g.y - wr.y, 0)); bpy.context.view_layer.update()


def pinch_at(arm, side, tgt_fn, f):
    """IK so the pinch point (index + thumb tips) reaches tgt_fn(f)."""
    L, Fw = P.body_frame(arm); Z = Vector((0, 0, 1))
    tgt = tgt_fn(f)
    up, lo, hd = C.pb(arm, f'{side}Arm'), C.pb(arm, f'{side}ForeArm'), C.pb(arm, f'{side}Hand')
    s = 1 if side == 'Left' else -1
    fd = (Fw * 0.85 - Z * 0.5).normalized(); pd = (-Z * 0.85 - Fw * 0.5).normalized()
    pole = P.wpos(arm, up) + L * (0.35 * s) - Fw * 0.15 - Z * 0.25
    wt = tgt - fd * 0.10 + Z * 0.02
    for _ in range(5):
        P.two_bone_ik(arm, up, lo, hd, wt, pole)
        P.orient_hand(arm, side, fd, pd, SGN[side], fixed_roll=0.0)
        AN.pinch_pose(arm, side, SGN[side])
        pp = (AN.finger_tip(arm, side, 'Index') + AN.finger_tip(arm, side, 'Thumb')) / 2
        corr = tgt - pp
        if corr.length > 0.08: corr = corr.normalized() * 0.08
        wt = wt + corr * 0.9


def pinch_point(arm, side):
    return (AN.finger_tip(arm, side, 'Index') + AN.finger_tip(arm, side, 'Thumb')) / 2


def render_shots(sc, names, quality, only, cap=None):
    for shot in names:
        a, b = SH.SHOTS[shot]
        fr = [f for f in (only or range(a, b)) if a <= f < b]
        if cap is not None: fr = [f for f in fr if f <= cap]
        if fr: SH.render_range(sc, shot, quality, frames=fr, skip_existing=not only)
