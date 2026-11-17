"""Shots of the Adar Short (global frame numbers, 24 fps). build(shot) returns the scene; sound events go to
build/adar/events_<shot>.json, screen positions for the post overlays to build/adar/track_<shot>.json.
Every shot has a continuously moving camera (keys every 12-30 frames: tracking, glides, cranes, arcs)."""
import os, sys, math, random, json
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy, bmesh
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
import kit, lib
from kit import fwd, left, smooth
from lib import mat, box, cyl, sphere
import adar_sets as st, adar_chars as ac, poses
from adar_timing import *
EVENTS = {}
TRACK = {}
def ev(kind, frame): EVENTS.setdefault(kind, []).append(int(frame))
V = Vector

def base_scene(f0, f1, shutter=0.4):
    s = kit.setup_render(True, shutter=shutter)
    s.frame_start, s.frame_end = f0, f1
    return s

def shot_camera(lens=28):
    c = lib.camera('Cam', lens); c.data.clip_end = 3000; c.data.clip_start = 0.03
    bpy.context.scene.camera = c
    return c

def cam(c, f0, f1, keys):
    kit.cam_keys(c, f0, f1, [(k[0], V(k[1]), V(k[2]), 0, k[3] if len(k) > 3 else 28) for k in keys], seed=f0)

def track(name, f0, f1, fn):
    """Record the normalised screen position (x, y from the top) of fn(f) for frames f0..f1."""
    s = bpy.context.scene; c = s.camera
    d = TRACK.setdefault(name, {})
    for f in range(f0, f1 + 1):
        s.frame_set(f)
        p = world_to_camera_view(s, c, fn(f))
        d[str(f)] = [round(p.x, 4), round(1 - p.y, 4), round(p.z, 3)]

def head_of(a, up=0.0):
    def fn(f):
        a.sync(f); return a.root.matrix_world @ a.P('head') + V((0, 0, up))
    return fn

def expr(a, f, **vals): a.shape(f, **vals)

def hold_pose(a, pos, yaw, f0, f1, fn=None, step=1, **stand_kw):
    for f in range(f0, f1 + 1, step):
        kit.stand(a, pos, yaw, **stand_kw); kit.arms_hang(a, yaw, swingL=0.04, swingR=-0.03, curl=0.35)
        if fn: fn(a, f)
        a.commit(f)
    a.finalize()

def pop_scale(o, f, f_len=6, over=1.12, axes='xyz', base=None):
    base = base or tuple(o.scale)
    def sc(k):
        return tuple(base[i] * (k if 'xyz'[i] in axes else 1.0) for i in range(3))
    o.scale = sc(0.001); o.keyframe_insert('scale', frame=f - 1)
    o.scale = sc(over); o.keyframe_insert('scale', frame=f + int(f_len * 0.6))
    o.scale = sc(1.0); o.keyframe_insert('scale', frame=f + f_len)

def key_loc(o, f, loc):
    o.location = loc; o.keyframe_insert('location', frame=f)

# ---------------------------------------------------------------- the race (A) and right after (B1)
LANE1, LANE2 = -0.65, 0.65
SPEED = 4.5
T_CROSS2 = 68                                  # Boy 2 crosses the finish line
V_F = SPEED / 24

def racers(f0, f1):
    b1 = ac.make_boy(1); b2 = ac.make_boy(2)
    steps = []
    y2 = -V_F * (T_CROSS2 - 0); y1 = y2 - 1.15
    p2 = poses.run(b2, V((LANE2, y2, 0)), math.pi, 0, f1, SPEED, step=8, stance=4, phase=0, sound=steps,
                   look=lambda f: fwd(math.pi) + V((0, 0, -0.03)), decel_from=78, decel_len=26)
    p1 = poses.run(b1, V((LANE1, y1, 0)), math.pi, 0, f1, SPEED, step=8, stance=4, phase=4, sound=steps,
                   look=lambda f: fwd(math.pi) + V((0, 0, -0.03)), decel_from=80, decel_len=24)
    for f in range(0, f1 + 1, 2):
        expr(b1, f, mouthSmile=0.15, jawOpen=0.12); expr(b2, f, mouthSmile=0.35 if f < 60 else 0.7, jawOpen=0.15)
    b1.finalize(); b2.finalize()
    s = bpy.context.scene; s.frame_set(f0); bpy.context.view_layer.update()
    ac.add_kippah(b1); ac.add_kippah(b2)
    return b1, b2, p1, p2, steps

def build_A():
    f0, f1 = SHOTS['A']
    s = base_scene(f0, f1)
    st.calendar_land(); st.track(); st.finish_banner()
    b1, b2, p1, p2, steps = racers(f0, f1)
    for f in steps: ev('run_step', f)
    ev('cheer', T_CROSS2 + 1)
    c = shot_camera(26)
    def M(f): return (p1(f) + p2(f)) / 2 + V((0, 0, 1.0))
    cam(c, f0, f1, [
        (f0, M(f0) + V((1.5, 3.8, -0.4)), M(f0) + V((0, 0, 0.05)), 24),          # low, ahead of them, already pulling back
        (f0 + 18, M(f0 + 18) + V((2.3, 3.2, 0.0)), M(f0 + 18), 25),
        (f0 + 36, M(f0 + 36) + V((2.8, 2.7, 0.5)), M(f0 + 36) + V((0, 0.2, 0.1)), 26),
        (f0 + 52, M(f0 + 52) + V((3.7, 3.0, 1.0)), M(f0 + 52) + V((0, 0.4, 0.2)), 26),  # rising: the banner over them (wide of the posts)
        (T_CROSS2 - 2, V((2.9, 4.0, 1.9)), V((0.1, 0.4, 1.3)), 25),                     # past the line, looking back
        (f1, V((1.6, 5.4, 1.6)), M(f1) + V((0, 0, 0.15)), 27)])
    track('b1', f0, f1, head_of(b1, 0.32)); track('b2', f0, f1, head_of(b2, 0.32))
    return s

def build_B1():
    f0, f1 = SHOTS['B1']
    s = base_scene(f0, f1)
    st.calendar_land(); st.track(); st.finish_banner()
    b1 = ac.make_boy(1); b2 = ac.make_boy(2)
    yaw2 = math.radians(10); yaw1 = math.radians(100)
    pos2 = V((0.6, 3.6, 0)); pos1 = V((-0.55, 2.3, 0))
    def p2(a, f):
        poses.celebrate(a, yaw2, f, f0 - 3)
        a.look(fwd(yaw2) + V((0, 0, 0.25)))
    for f in range(f0, f1 + 1):
        bob = 0.035 * (0.5 - 0.5 * math.cos(2 * math.pi * (f - f0) / 9))
        kit.stand(b2, pos2, yaw2, hip_drop=0.02 + bob); kit.arms_hang(b2, yaw2); p2(b2, f); b2.commit(f)
        expr(b2, f, mouthSmile=1.0, jawOpen=0.35, eyeSquintLeft=0.3, eyeSquintRight=0.3)
    b2.finalize()
    def p1(a, f):
        u = smooth((f - f0 - 2) / 8.0) * 0.75
        poses.shrug(a, yaw1, u)
        to2 = (pos2 + V((0, 0, 1.45))) - (pos1 + V((0, 0, 1.5))); to2.z *= 0.3
        a.look(fwd(yaw1).lerp(to2.normalized(), 0.7).normalized())
    for f in range(f0, f1 + 1):
        kit.stand(b1, pos1, yaw1); kit.arms_hang(b1, yaw1, curl=0.35); p1(b1, f); b1.commit(f)
        expr(b1, f, browInnerUp=0.8, mouthFrownLeft=0.45, mouthFrownRight=0.45, jawOpen=0.12, mouthPucker=0.2)
    b1.finalize()
    s.frame_set(f0); bpy.context.view_layer.update()
    ac.add_kippah(b1); ac.add_kippah(b2)
    c = shot_camera(32)
    h1 = head_of(b1)(f0); h2 = head_of(b2)(f0)
    cam(c, f0, f1, [
        (f0, h1 + V((0.75, -1.15, -0.05)), h1 + V((0.0, 0, -0.1)), 34),       # Boy 1's confused face
        (f0 + 13, h1 + V((0.6, -1.9, 0.0)), (h1 + h2) / 2 + V((0, 0, -0.2)), 30),
        (f1, h2 + V((0.55, -1.95, 0.05)), h2 + V((0, 0, -0.35)), 30)])          # glide to Boy 2 celebrating
    track('b1', f0, f1, head_of(b1, 0.32)); track('b2', f0, f1, head_of(b2, 0.32))
    ev('cheer', f0 + 2)
    return s

# ---------------------------------------------------------------- month blocks (B2, C)
BLK_Y = 12.0
FINAL_X = {'SHEVAT': -2.25, 'ADAR1': -0.75, 'ADAR': 0.75, 'NISAN': 2.25}

def blocks_scene(animate, f0):
    B = st.month_blocks()
    if animate:
        for k in ('SHEVAT', 'ADAR', 'NISAN'):
            r = B[k].root; x0 = r.location.x
            key_loc(r, 122, V((x0, BLK_Y, 0))); key_loc(r, 138, V((FINAL_X[k], BLK_Y, 0)))
        r = B['ADAR1'].root
        key_loc(r, 133, V((FINAL_X['ADAR1'], BLK_Y, 6.0)))
        for o in B['ADAR1'].objs: kit.keyed_visibility(o, [(133, 5000)])
        for f in range(134, T_DROP + 1):                      # falls (accelerating) onto the floor
            u = (f - 133) / (T_DROP - 133); key_loc(r, f, V((FINAL_X['ADAR1'], BLK_Y, 6.0 * (1 - u * u))))
        r.scale = (1, 1, 1); r.keyframe_insert('scale', frame=T_DROP)
        r.scale = (1.08, 1.08, 0.86); r.keyframe_insert('scale', frame=T_DROP + 2)
        r.scale = (0.97, 0.97, 1.05); r.keyframe_insert('scale', frame=T_DROP + 5)
        r.scale = (1, 1, 1); r.keyframe_insert('scale', frame=T_DROP + 8)
        kit.keyed_visibility(B['ADAR'].labels['ADAR'], [(0, T_ADAR2 - 1)])
        kit.keyed_visibility(B['ADAR'].labels['ADAR2'], [(T_ADAR2, 5000)])
        pop_scale(B['ADAR'].labels['ADAR2'], T_ADAR2, 6, 1.25)
        ev('whoosh_fast', 122); ev('clunk', T_DROP); ev('pop', T_ADAR2)
    else:
        for k in B: B[k].root.location = V((FINAL_X[k], BLK_Y, 0))
        kit.keyed_visibility(B['ADAR'].labels['ADAR'], [(0, 0)]); kit.keyed_visibility(B['ADAR'].labels['ADAR2'], [(1, 5000)])
    return B

def build_B2():
    f0, f1 = SHOTS['B2']
    s = base_scene(f0, f1)
    st.calendar_land()
    blocks_scene(True, f0)
    c = shot_camera(26)
    cam(c, f0, f1, [
        (f0, (-4.4, 5.6, 0.55), (-1.2, BLK_Y, 1.0), 24),        # glide in low from the left
        (f0 + 14, (-2.6, 6.4, 1.3), (-0.6, BLK_Y, 1.0), 25),
        (f0 + 28, (-0.6, 6.3, 2.1), (0.0, BLK_Y, 1.4), 25),       # rising: the gap opens, the block above
        (T_DROP, (0.4, 7.4, 1.5), (-0.4, BLK_Y, 0.9), 26),
        (T_ADAR2 + 2, (1.6, 8.1, 1.15), (0.3, BLK_Y, 0.9), 28),   # across to ADAR II
        (f1, (0.2, 9.0, 1.05), (-0.75, BLK_Y, 0.85), 30)])        # swing back toward ADAR I
    return s

def build_C():
    f0, f1 = SHOTS['C']
    s = base_scene(f0, f1)
    st.calendar_land()
    blocks_scene(False, f0)
    root, objs = st.sign('rishon', 'RISHON = FIRST', V((-0.75, BLK_Y - 0.95, 0)), w=1.25, h=0.3)
    pop_scale(root, T_RISHON, 7, 1.15); ev('pop', T_RISHON)
    c = shot_camera(28)
    cam(c, f0, f1, [
        (f0, (0.2, 9.0, 1.05), (-0.75, BLK_Y, 0.85), 30),
        (f0 + 16, (-1.6, 9.3, 0.75), (-0.75, BLK_Y - 0.4, 0.7), 30),     # arc left, low
        (T_RISHON + 4, (-1.4, 9.7, 0.75), (-0.75, BLK_Y - 0.9, 0.55), 32),   # the sign
        (f0 + 52, (-0.3, 9.4, 1.05), (-0.75, BLK_Y, 0.8), 30),             # arc right, rising
        (f1, (-0.75, 9.85, 0.95), (-0.75, BLK_Y, 0.8), 30)])              # pushing in toward the gold face
    return s

# ---------------------------------------------------------------- calendar pages (D..I)
P1X, P2X, PY_ = -0.75, 2.85, 12.0
MERGE_X = 1.05

def page1(): return st.Page('pg1', 'ADAR I', 30, 3, V((P1X, PY_, 0)), st.GOLD, (0.25, 0.12, 0.0))
def page2(): return st.Page('pg2', 'ADAR II', 29, 5, V((P2X, PY_, 0)), (0.98, 0.98, 0.98), (0.08, 0.1, 0.25))
def pagem(): return st.Page('pgm', 'ADAR', 29, 3, V((MERGE_X, PY_, 0)), (0.14, 0.38, 0.5), (1, 1, 1))

def bassinet_with(which, loc, yaw=0.0, pop=None):
    bs = st.Bassinet(f'bas{which}', loc, yaw=yaw, trim=ac.BLUE if which == 1 else ac.ORANGE)
    by = ac.make_baby(which); bs.lay(by)
    if pop: pop_scale(bs.root, pop, 7, 1.1)
    return bs, by

def build_D():
    f0, f1 = SHOTS['D']
    s = base_scene(f0, f1)
    st.calendar_land()
    p = page1()
    # the gold block grows into the page (same spot), then the page takes over
    blk = st.Block('blk_adar1', 'ADAR I', st.GOLD, (0.25, 0.12, 0.0), V((P1X, PY_, 0)), metal=0.6)
    r = blk.root
    r.scale = (1, 1, 1); r.keyframe_insert('scale', frame=f0)
    r.scale = (p.W / 1.3, 0.1, (p.z0 + p.H) / 1.5); r.keyframe_insert('scale', frame=f0 + 12)
    kit.keyed_visibility(blk.box, [(0, f0 + 12)])
    for t in blk.labels.values(): kit.keyed_visibility(t, [(0, f0 + 3)])
    T_PAGE = f0 + 13
    for o in p.objs: kit.keyed_visibility(o, [(T_PAGE, 5000)])
    for d, (sq, cm, nt, cpos) in p.cells.items():
        k = (d - 1 + 3) // 7
        pop_scale(sq, T_PAGE + 1 + k * 2, 5, 1.12)
        pop_scale(nt, T_PAGE + 1 + k * 2, 5, 1.12)
    p.mark(21, st.BLUE_MARK, T_DAY21, 'BOY 1'); ev('ding', T_DAY21)
    c21 = p.cell_world(21)
    bs, by = bassinet_with(1, V((c21.x, PY_ - 0.95, 0)), 0.0, pop=T_BABY1)
    ev('pop', T_BABY1); ev('coo', T_BABY1 + 3); ev('whoosh_slow', f0)
    c = shot_camera(30)
    hb = V((c21.x, PY_ - 0.95, 0.75))
    cam(c, f0, f1, [
        (f0, (-0.75, 9.85, 0.95), (-0.75, PY_, 0.8), 30),
        (f0 + 13, (-0.3, 7.9, 2.0), (P1X, PY_, 1.9), 26),         # pulls back as it opens
        (f0 + 26, (-1.9, 8.4, 1.75), (-0.9, PY_, 1.5), 27),       # arc left
        (T_DAY21 + 3, (-1.6, 9.0, 1.35), (c21.x, PY_, 1.05), 30),  # onto day 21
        (T_BABY1 + 12, (-0.6, 9.2, 1.3), hb + V((0, 0.4, 0.15)), 30),   # the baby
        (f1, (-0.35, 9.75, 1.12), hb + V((0, 0.35, 0.1)), 32)])
    return s

def pages_with_babies(f_b2=None, both=True):
    p1 = page1(); p2 = page2()
    p1.mark(21, st.BLUE_MARK, 100, 'BOY 1')
    c21 = p1.cell_world(21); c2 = p2.cell_world(2)
    bs1, by1 = bassinet_with(1, V((c21.x, PY_ - 0.95, 0)), 0.0)
    out = dict(p1=p1, p2=p2, c21=c21, c2=c2, bs1=bs1, by1=by1)
    if both:
        if f_b2 is None: p2.mark(2, st.ORANGE_MARK, 100, 'BOY 2')
        else: p2.mark(2, st.ORANGE_MARK, T_DAY2, 'BOY 2')
        bs2, by2 = bassinet_with(2, V((c2.x - 0.3, PY_ - 0.95, 0)), 0.0, pop=f_b2)
        out.update(bs2=bs2, by2=by2)
    return out

def build_E():
    f0, f1 = SHOTS['E']
    s = base_scene(f0, f1)
    st.calendar_land()
    P = pages_with_babies(f_b2=T_BABY2)
    c21, c2 = P['c21'], P['c2']
    ev('ding', T_DAY2); ev('pop', T_BABY2); ev('coo', T_BABY2 + 3)
    for k in range(11): ev('tick', T_ELEVEN + 2 * k)
    c = shot_camera(28)
    hb2 = V((c2.x - 0.3, PY_ - 0.95, 0.75))
    cam(c, f0, f1, [
        (f0, (-0.35, 9.75, 1.12), (c21.x, PY_ - 0.6, 0.85), 32),
        (f0 + 16, (0.9, 6.2, 2.0), (1.1, PY_, 1.5), 26),          # pulls back: both pages, the +11 DAYS line
        (f0 + 36, (1.7, 5.7, 2.2), (1.4, PY_, 1.7), 25),
        (T_DAY2 - 6, (3.6, 8.4, 2.3), (c2.x, PY_, 2.0), 28),       # glides right and up to day 2
        (T_BABY2 + 14, (3.4, 9.3, 1.55), hb2 + V((0.1, 0.4, 0.35)), 30),
        (f1, (2.9, 9.75, 1.3), hb2 + V((0.05, 0.35, 0.1)), 32)])
    track('c21', f0, f1, lambda f: c21); track('c2', f0, f1, lambda f: c2)
    return s

BAS_F = (0.55, 1.55)

def build_F():
    f0, f1 = SHOTS['F']
    s = base_scene(f0, f1)
    st.calendar_land()
    p1 = page1(); p2 = page2()
    p1.mark(21, st.BLUE_MARK, 100, 'BOY 1'); p2.mark(2, st.ORANGE_MARK, 100, 'BOY 2')
    bs1, by1 = bassinet_with(1, V((BAS_F[0], PY_ - 1.2, 0)), 0.0)
    bs2, by2 = bassinet_with(2, V((BAS_F[1], PY_ - 1.2, 0)), 0.0)
    c = shot_camera(28)
    mid = V((1.05, PY_ - 1.2, 0.72))
    cam(c, f0, f1, [
        (f0, mid + V((-0.55, -1.1, 0.75)), mid + V((0, 0.05, -0.05)), 30),   # looking down into both bassinets
        (f0 + 22, mid + V((0.15, -1.3, 0.95)), mid + V((0, 0.1, 0.0)), 30),
        (f0 + 44, mid + V((0.6, -1.7, 1.35)), mid + V((0, 0.35, 0.25)), 28),   # rising
        (f1, mid + V((0.2, -2.3, 1.9)), mid + V((0, 0.8, 0.75)), 26)])         # up: the pages behind
    track('bb1', f0, f1, lambda f: by1.head_world()); track('bb2', f0, f1, lambda f: by2.head_world())
    return s

def wobble(pg, f, amp=0.11, n=14):
    r = pg.root
    for k in range(n + 1):
        a = amp * math.exp(-k / 5.0) * (1 if k % 2 == 0 else -1) * (0 if k == 0 else 1)
        r.scale = (1 - a * 0.5, 1, 1 + a); r.keyframe_insert('scale', frame=f + k)

def build_G():
    f0, f1 = SHOTS['G']
    s = base_scene(f0, f1)
    st.calendar_land()
    p1 = page1(); p2 = page2()
    p1.mark(21, st.BLUE_MARK, 100, 'BOY 1'); p2.mark(2, st.ORANGE_MARK, 100, 'BOY 2')
    bassinet_with(1, V((BAS_F[0], PY_ - 1.2, 0)), 0.0); bassinet_with(2, V((BAS_F[1], PY_ - 1.2, 0)), 0.0)
    wobble(p1, T_NO); wobble(p2, T_NO + 1)
    ev('scratch', T_NO)
    c = shot_camera(24)
    cam(c, f0, f1, [
        (f0, (1.05, 5.4, 2.6), (1.05, PY_, 1.6), 24),
        (T_NO, (1.2, 6.0, 2.2), (1.05, PY_, 1.6), 25),
        (f1, (0.9, 6.5, 2.05), (1.05, PY_, 1.65), 25)])
    return s

def build_H():
    f0, f1 = SHOTS['H']
    s = base_scene(f0, f1)
    st.calendar_land()
    p1 = page1(); p2 = page2(); pm = pagem()
    p1.mark(21, st.BLUE_MARK, 100, 'BOY 1'); p2.mark(2, st.ORANGE_MARK, 100, 'BOY 2')
    # slide together: ADAR II goes behind ADAR I (1 m back, clear of its feet), then one merged page pops in
    T_SWAP = 562
    key_loc(p1.root, T_MERGE0, V((P1X, PY_, 0))); key_loc(p1.root, T_SWAP, V((MERGE_X, PY_, 0)))
    key_loc(p2.root, T_MERGE0, V((P2X, PY_, 0))); key_loc(p2.root, T_MERGE0 + 8, V((P2X - 0.4, PY_ + 1.05, 0)))
    key_loc(p2.root, T_SWAP, V((MERGE_X, PY_ + 1.05, 0)))
    for o in p1.objs + p2.objs: kit.keyed_visibility(o, [(0, T_SWAP)])
    for o in pm.objs: kit.keyed_visibility(o, [(T_SWAP + 1, 5000)])
    pm.root.scale = (0.94, 1, 0.94); pm.root.keyframe_insert('scale', frame=T_SWAP + 1)
    pm.root.scale = (1.05, 1, 1.05); pm.root.keyframe_insert('scale', frame=T_SWAP + 4)
    pm.root.scale = (1, 1, 1); pm.root.keyframe_insert('scale', frame=T_SWAP + 8)
    pm.mark(2, st.ORANGE_MARK, T_MARKS, 'BOY 2'); pm.mark(21, st.BLUE_MARK, T_MARKS + 3, 'BOY 1')
    ev('whoosh_slow', T_MERGE0); ev('pop', T_SWAP + 1); ev('ding', T_MARKS); ev('ding', T_MARKS + 3)
    c = shot_camera(24)
    cam(c, f0, f1, [
        (f0, (0.9, 6.5, 2.05), (1.05, PY_, 1.65), 25),
        (T_MERGE0, (1.9, 5.6, 2.6), (1.1, PY_, 1.6), 24),          # crane up-right as they slide
        (T_SWAP, (0.2, 6.2, 2.3), (1.05, PY_, 1.7), 25),            # arc left
        (T_SWAP + 22, (1.5, 8.3, 2.0), (1.05, PY_, 1.75), 28),       # push in on the one ADAR page
        (T_MARKS + 6, (0.9, 8.7, 1.75), (1.0, PY_, 1.6), 28),
        (T_MARKS + 34, (0.4, 7.6, 1.55), (1.05, PY_, 1.7), 26),
        (f1, (1.6, 6.6, 1.85), (1.05, PY_, 1.75), 25)])              # pulls back: the whole page
    return s

def build_I():
    f0, f1 = SHOTS['I']
    s = base_scene(f0, f1)
    st.calendar_land()
    pm = pagem()
    pm.mark(2, st.ORANGE_MARK, 100, 'BOY 2'); pm.mark(21, st.BLUE_MARK, 100, 'BOY 1')
    c2 = pm.cell_world(2); c21 = pm.cell_world(21)
    ev('whoosh_fast', 700)
    c = shot_camera(28)
    cam(c, f0, f1, [
        (f0, (1.6, 6.6, 1.85), (1.05, PY_, 1.75), 25),
        (f0 + 20, (1.9, 9.9, 2.45), c2 + V((0, 0, 0.0)), 30),        # push in on day 2
        (T_2ND + 10, (1.45, 10.75, 2.3), c2, 32),
        (T_21ST - 4, (0.95, 10.55, 1.25), c21 + V((0.0, 0, 0.05)), 32),  # glide down the page to 21
        (T_21ST + 20, (0.6, 10.8, 1.08), c21, 34),
        (f1, (0.35, 10.3, 1.3), c21 + V((0.1, 0, 0.1)), 32)])
    return s

# ---------------------------------------------------------------- J1: the age tubes
def build_J1():
    f0, f1 = SHOTS['J1']
    s = base_scene(f0, f1)
    st.calendar_land()
    t1 = st.Tube('tube1', st.BLUE_MARK, V((-0.65, 20.0, 0)), 'BOY 1')
    t2 = st.Tube('tube2', st.ORANGE_MARK, V((0.65, 20.0, 0)), 'BOY 2')
    T13 = 806
    t1.key_level([(f, 10.6 / 13 + (12.75 / 13 - 10.6 / 13) * smooth((f - f0) / (f1 - f0))) for f in range(f0, f1 + 1, 3)])
    t2.key_level([(f, 10.3 / 13 + (1.0 - 10.3 / 13) * smooth((f - f0) / (T13 - f0))) for f in range(f0, T13 + 1, 3)] + [(f1, 1.0)])
    th = [o for o in t2.objs if o.name.endswith('_13')][0]
    pop_scale(th, T13, 8, 1.35)
    ev('ding', T13); ev('cheer', T13 + 2)
    c = shot_camera(24)
    cam(c, f0, f1, [
        (f0, (1.6, 16.2, 0.7), (0, 20.0, 1.6), 22),           # low, wide, both tubes
        (f0 + 18, (0.9, 16.6, 1.6), (0.1, 20.0, 2.2), 24),
        (T13 - 6, (1.4, 17.4, 2.9), (0.5, 20.0, 3.1), 26),     # crane up with the orange fill
        (T13 + 12, (0.4, 17.6, 3.4), (0.4, 20.0, 3.2), 26),
        (f1, (-1.1, 17.3, 2.9), (-0.3, 20.0, 3.0), 26)])       # across to Boy 1's, just short
    return s

# ---------------------------------------------------------------- J2: the shul
def build_J2():
    f0, f1 = SHOTS['J2']
    s = base_scene(f0, f1)
    lib.world_color((0.9, 0.85, 0.75), 0.4)
    st.grade(-0.15)
    sh = st.shul()
    bim = sh['bimah']
    b1 = ac.make_boy(1); b2 = ac.make_boy(2)
    y2 = math.radians(-12)
    pos2 = V((bim.x - 0.1, bim.y - 0.35, bim.z))
    # reference pose (arms down) at f0-5 for the tallit; then the siddur pose
    kit.stand(b2, pos2, y2); kit.arms_hang(b2, y2); b2.commit(f0 - 5)
    F2 = fwd(y2)
    root, objs, (W, H, T) = st.siddur('siddur')
    book_rot = (Matrix.Rotation(y2, 3, 'Z') @ Matrix.Rotation(math.radians(-55), 3, 'X'))
    kit.stand(b2, pos2, y2)
    bc = b2.root.matrix_world @ (b2.P('chest') + F2 * 0.39 + V((0, 0, -0.07)))
    root.location = bc; root.rotation_euler = book_rot.to_euler()
    for f in range(f0, f1 + 1, 2):
        kit.stand(b2, pos2, y2)
        Ri = b2.root.matrix_world.inverted()
        poses.hold_book(b2, y2, Ri @ bc, Ri.to_3x3() @ book_rot, W)
        b2.look((F2 + V((0.15 * math.sin(f / 9.0), 0, -0.3 + 0.25 * smooth((f - f0 - 20) / 10)))).normalized())
        b2.commit(f); expr(b2, f, mouthSmile=0.55)
    b2.finalize()
    # Boy 1 on the front bench (left), facing the bimah, waiting
    seat = [p for sd, r, p in sh['seats'] if sd == -1 and r == 0][0] + V((1.2, 0, 0))
    y1 = math.radians(160)
    for f in range(f0, f1 + 1, 4):
        poses.sit(b1, seat, y1)
        b1.look((pos2 + V((0, 0, 1.4)) - (seat + V((0, 0, 0.75)))).normalized()); b1.commit(f)
        expr(b1, f, mouthSmile=0.3, browInnerUp=0.2)
    b1.finalize()
    s.frame_set(f0 - 5); bpy.context.view_layer.update()
    st.tallit(b2, 'tallit')
    s.frame_set(f0); bpy.context.view_layer.update()
    ac.add_kippah(b1); ac.add_kippah(b2)
    # family / congregation around the front of the bimah, smiling, throwing soft candies
    fam = []
    spots = [(V((-1.8, -0.3, 0)), 'dave'), (V((1.55, -0.45, 0)), 'man'), (V((-0.45, -0.55, 0)), 'man'), (V((0.6, -0.62, 0)), 'dave')]
    rnd = random.Random(4)
    cols = [(0.95, 0.2, 0.25), (0.2, 0.6, 0.95), (0.98, 0.8, 0.15), (0.3, 0.8, 0.35), (0.9, 0.4, 0.9)]
    land_pts = []
    for i, (p, kind) in enumerate(spots):
        a = lib.make_dave(f'fam{i}', 'shul', 1.78 + 0.03 * (i % 2)) if kind == 'dave' else lib.make_man(f'fam{i}', 'shul', 1.76)
        to = (pos2 - p); yaw = math.atan2(to.x, -to.y)
        throws = [f0 + 6 + i * 9, f0 + 6 + i * 9 + 30]
        def upper(a_, f, yaw_=yaw, throws=throws):
            Fw, Lt = fwd(yaw_), left(yaw_)
            kit.arms_hang(a_, yaw_, curl=0.4)
            for tf in throws:
                u = (f - (tf - 8)) / 12.0
                if 0 <= u <= 1:
                    sh_ = a_.P('Rarm')
                    low = a_.P('hips') - Lt * 0.24 + Fw * 0.05 + V((0, 0, -0.05))
                    high = sh_ + V((0, 0, 0.42)) + Fw * 0.25 - Lt * 0.05
                    w = low.lerp(high, math.sin(math.pi * min(1, u * 1.5) / 2))
                    a_.arm_ik('R', w, -Lt * 0.6 - Fw * 0.5 + V((0, 0, -0.3)))
                    a_.hand('R', (Fw + V((0, 0, 0.8))).normalized(), Fw)
                    a_.curl('R', 0.6 if u < 0.65 else 0.15, thumb=0.5)
        for f in range(f0, f1 + 1, 2):
            kit.stand(a, p, yaw); upper(a, f)
            a.look((pos2 + V((0, 0, 1.4)) - (p + V((0, 0, 1.6)))).normalized()); a.commit(f)
            expr(a, f, mouthSmile=0.8)
        a.finalize()
        # candies: released at the top of each throw, arc onto the bimah floor in front of Boy 2, then rest
        for k, tf in enumerate(throws):
            rel = tf
            a.sync(rel); fw_ = fwd(yaw); hand = a.root.matrix_world @ a.P('Rhand') + V((fw_.x, fw_.y, 0)) * 0.2 + V((0, 0, 0.12))
            for j in range(2):
                tgt = V((pos2.x + rnd.uniform(-0.8, 0.7), bim.y - 0.75 + rnd.uniform(0, 0.25), bim.z + 0.018))
                land_pts.append(tgt)
                cd = st.candy(f'candy_{i}_{k}_{j}', cols[(i + k + j) % len(cols)])
                T = 14 + j * 2
                for ff in range(rel, rel + T + 1):
                    u = (ff - rel) / T
                    pos = hand.lerp(tgt, u); pos.z += 1.0 * math.sin(math.pi * u) * (1 - 0.25 * u)
                    if u >= 1: pos = tgt
                    key_loc(cd, ff, pos)
                    cd.rotation_euler = (ff * 0.4, ff * 0.3 + j, 0); cd.keyframe_insert('rotation_euler', frame=ff)
                kit.keyed_visibility(cd, [(rel, 5000)])
                ev('candy', rel + T)
        fam.append(a)
    # candies already thrown earlier, resting on the bimah floor
    for k in range(9):
        cd = st.candy(f'candy_old_{k}', cols[k % len(cols)])
        cd.location = V((pos2.x + rnd.uniform(-1.0, 0.9), bim.y - 0.72 + rnd.uniform(-0.25, 0.2), bim.z + 0.018))
        cd.rotation_euler = (0, 0, rnd.uniform(0, 3.1))
    for f in range(f0, f1, 6): ev('clap', f)
    c = shot_camera(24)
    hb1 = seat + V((0, 0, 0.75))
    cam(c, f0, f1, [
        (f0, (3.3, -2.8, 2.7), (0.0, 0.7, 1.3), 22),             # high, wide: the shul, the bimah, the family
        (f0 + 22, (2.4, 0.0, 1.95), (-0.1, 0.85, 1.35), 27),      # crane down beside the bimah: Boy 2, tallit and siddur
        (f0 + 44, (1.7, -1.9, 2.65), (-0.6, 0.1, 1.1), 25),       # swing back up over the family's heads
        (f1, (0.1, -3.4, 1.85), (-1.1, -0.6, 1.0), 26)])          # Boy 1 waiting on the bench, Boy 2 behind
    track('b1', f0, f1, lambda f: hb1 + V((0, 0, 0.55)))
    return s

# ---------------------------------------------------------------- K: both boys, subscribe
def build_K():
    f0, f1 = SHOTS['K']
    s = base_scene(f0, f1)
    st.calendar_land()
    pm = pagem(); pm.mark(2, st.ORANGE_MARK, 100, 'BOY 2'); pm.mark(21, st.BLUE_MARK, 100, 'BOY 1')
    b1 = ac.make_boy(1); b2 = ac.make_boy(2)
    pos1 = V((0.7, 10.3, 0)); pos2 = V((1.42, 10.3, 0))
    y1 = math.radians(12); y2 = math.radians(-10)
    camp = V((1.2, 7.6, 1.55))
    for f in range(f0, f1 + 1, 2):
        u = smooth((f - (f0 + 8)) / 8.0) * (1 - smooth((f - (f0 + 40)) / 10.0))
        kit.stand(b1, pos1, y1); kit.arms_hang(b1, y1, curl=0.35); poses.shrug(b1, y1, u)
        b1.look((camp - (pos1 + V((0, 0, 1.55)))).normalized()); b1.commit(f)
        expr(b1, f, mouthSmile=0.45 if u < 0.3 else 0.2, browInnerUp=0.6 * u, mouthShrugUpper=0.3 * u)
        kit.stand(b2, pos2, y2); kit.arms_hang(b2, y2, swingL=0.05, swingR=-0.03, curl=0.35)
        b2.look((camp - (pos2 + V((0, 0, 1.5)))).normalized()); b2.commit(f)
        expr(b2, f, mouthSmile=0.85)
    b1.finalize(); b2.finalize()
    s.frame_set(f0); bpy.context.view_layer.update()
    ac.add_kippah(b1); ac.add_kippah(b2)
    ev('pop', T_SUB)
    c = shot_camera(30)
    tg = V((1.06, 10.3, 1.3))
    cam(c, f0, f1, [
        (f0, (2.5, 6.8, 1.75), tg + V((0, 0, 0.05)), 28),
        (f0 + 30, (1.9, 7.3, 1.6), tg, 30),
        (f0 + 65, (1.2, 7.8, 1.5), tg + V((0, 0, 0.05)), 32),
        (f0 + 95, (0.6, 8.15, 1.55), tg + V((0, 0, 0.08)), 33),
        (f1, (0.35, 8.45, 1.6), tg + V((0, 0, 0.1)), 34)])     # still moving after the voice ends
    return s

BUILDERS = {'A': build_A, 'B1': build_B1, 'B2': build_B2, 'C': build_C, 'D': build_D, 'E': build_E, 'F': build_F,
            'G': build_G, 'H': build_H, 'I': build_I, 'J1': build_J1, 'J2': build_J2, 'K': build_K}

def build(shot):
    EVENTS.clear(); TRACK.clear()
    s = BUILDERS[shot]()
    d = os.path.join(REPO, 'build', 'adar'); os.makedirs(d, exist_ok=True)
    json.dump(EVENTS, open(os.path.join(d, f'events_{shot}.json'), 'w'))
    json.dump(TRACK, open(os.path.join(d, f'track_{shot}.json'), 'w'))
    s.frame_set(SHOTS[shot][0])
    return s
