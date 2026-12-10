"""SCENE 7 "11 AM - the trend" (22.3 s, 669 frames, 30 fps). Restaurant set (bar counter top 0.80 m at y 5.0-5.65)
holds shots 1-5; the gym room (x=+60) holds shots 6-7.
SH1 f1-69     0.00-2.30 man at the counter scrolling his phone, eyes widen ~1.5; over-the-shoulder push. FOCUS man+phone
SH2 f70-219   2.30-7.30 macro: his bare foot on the counter, toe fungus clear (~3.6), slide along the foot to the lettuce. FOCUS toe fungus
SH3 f220-360  7.30-12.0 toe-fungus salad bowl appears (8.7) while the light sweeps (an hour passes); hearts/thumbs rise from phones (10.4); crane up. FOCUS salad
SH4 f361-417 12.0-13.9 waiter hands the salad over the counter to a customer; side dolly. FOCUS plate arriving
SH5 f418-477 13.9-15.9 three diners film themselves eating it; slow pull-back from behind the counter. FOCUS diners
SH6 f478-573 15.9-19.1 gym influencer, phone on a tripod, flexes and eats a chunk (17.6); low angle push. FOCUS influencer
SH7 f574-669 19.1-22.3 hearts/thumbs float round the tripod phone, fans cheer; pull-back with a rise. FOCUS reactions"""
import sys, os, math, random
sys.path.insert(0, '/home/user/My-videos/iq30_video/scripts68')
sys.path.insert(0, '/home/user/My-videos/mocap')
import bpy, numpy as np
from mathutils import Vector
from common import *
import mocap, sets as S, props68 as P, cast as C, toeprops as T
import scene6 as S6, scene6b as B
from scene6 import sec, FPS, cam_path
from scene8 import key_hidden, children_all, marker, steady_head

SH = [(1, 69), (70, 219), (220, 360), (361, 417), (418, 477), (478, 573), (574, 669)]
END = 669
CZ = 0.80                     # counter top
GX = 60.0                     # gym offset

DESK = ('desk7', 'hs', dict(jacket=(0.30, 0.34, 0.40), sleeves=(0.85, 0.85, 0.8), trousers=(0.62, 0.54, 0.38)), None, 'man at the counter (7)')
CUST = ('cust7', 'm02', dict(jacket=(0.25, 0.45, 0.55), trousers=(0.22, 0.20, 0.18), tee=(0.9, 0.9, 0.85)), None, 'customer (7)')
DIN = [('din7a', 'hs', dict(jacket=(0.70, 0.30, 0.45), sleeves=(0.9, 0.85, 0.7), trousers=(0.15, 0.15, 0.2)), None, 'diner'),
       ('din7b', 'm02', dict(jacket=(0.55, 0.50, 0.20), trousers=(0.25, 0.25, 0.3), tee=(0.95, 0.95, 0.95)), None, 'diner'),
       ('din7c', 'hs', dict(jacket=(0.20, 0.55, 0.40), sleeves=(0.2, 0.2, 0.22), trousers=(0.35, 0.28, 0.2)), None, 'diner')]


def salad(name, loc, n=9, seed=0, r=0.085):
    """Bowl heaped with toe-fungus chunks (yellow-brown nail bits with green frills), resting in the bowl."""
    bw = T.bowl(name, r=r, h=0.055)
    bw.location = loc
    bpy.context.view_layer.update()
    bits = [bw]
    rnd = random.Random(seed)
    for k in range(n):
        c, parts = T.fungus_chunk('%s_c%d' % (name, k), seed=seed * 50 + k, size=0.034)
        ang = k * 2.4 + rnd.uniform(-0.3, 0.3)
        rr = r * 0.50 * math.sqrt((k % 4 + 1) / 4) * (1 - 0.25 * (k // 4))
        c.location = Vector(loc) + Vector((math.cos(ang) * rr, math.sin(ang) * rr, 0.034 + 0.016 * (k // 4)))
        c.rotation_euler = (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 6.28))
        c.parent = bw
        c.matrix_parent_inverse = bw.matrix_world.inverted()
        bits.append(c)
    return bw, bits


def rise_icons(prefix, origins, t0, t1, height=0.9, size=0.07, seed=1):
    """Hearts and thumbs-up icons pop out of each origin and float up (no text)."""
    out = []
    rnd = random.Random(seed)
    for k, o in enumerate(origins):
        for j in range(3):
            ic = P.heart('%sH%d_%d' % (prefix, k, j), size=size) if (k + j) % 2 == 0 else P.thumbs_up('%sT%d_%d' % (prefix, k, j), size=size)
            ic.rotation_euler = (0, 0, rnd.uniform(-0.4, 0.4))
            fa = sec(t0 + rnd.uniform(0, 0.6) + j * 0.45)
            fb = min(sec(t1), fa + int(1.6 * FPS))
            p0 = Vector(o)
            drift = Vector((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.05, 0.05), 0))
            for f, z, s in ((1, 0, 0.0), (fa - 1, 0, 0.0), (fa, 0.02, 0.4), (fa + 5, 0.08, 1.0), (fb - 4, height * 0.9, 1.0), (fb, height, 0.0)):
                ic.location = p0 + drift * (z / height) + Vector((0, 0, z))
                ic.scale = (max(s, 1e-4),) * 3
                ic.keyframe_insert('location', frame=f)
                ic.keyframe_insert('scale', frame=f)
            out.append(ic)
    return out


def tilt_floor(arm):
    S6.hand_grip(arm, curl=55)


def build():
    sc = reset()
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, END
    sun = daylight(1.2, sun_rot=(math.radians(55), 0, math.radians(-20)), sky_str=0.8)
    root, robjs = S.restaurant()
    mn, mx = S.bounds(robjs)
    area('in1', (0.5, 4.0, 2.8), (0.5, 4.0, 0), energy=500, size=4)
    area('in2', (-2.0, 0.0, 2.8), (-2.0, 0.0, 0), energy=400, size=4)
    area('bar', (1.0, 6.4, 2.6), (1.0, 5.2, 0.8), energy=150, size=1.5)

    # ================= SHOT 1: the man at the counter with his phone =================
    dx, dy = 1.55, 4.52
    a1, m1 = C.make(DESK, loc=(dx, dy, 0))
    n12 = SH[1][1]
    r1, T1 = B.compose(a1, 1, n12, (dx, dy), 180, [('idle_still', 1.5, 1.5 + n12 / FPS + 0.4, 0.3, 1.0)],
                       overrides=[('Right', [('look_at_device', 1.6, 7.0, 0.3, 1.0)])], name='desk')
    B.write(r1, T1, 1, 'desk')
    steady_head(r1, 0.75)
    tilt_floor(a1)
    sc.frame_set(1)
    pnt, rb = B.hand_point(a1, 'Right', 1, along=0.8)
    ph1 = P.phone('DeskPhone', loc=tuple(pnt + Vector((0, 0.0, 0.07))))
    ph1.rotation_euler = (math.radians(-35), 0, math.radians(180))
    bpy.context.view_layer.update()
    B.attach(ph1, a1, rb, 1)
    B.face_track(m1, 'hs', [(1, 'neutral'), (sec(1.5), 'sheepish')], blinks=[sec(0.7)])
    key_hidden(children_all(a1) + [m1, ph1] + list(ph1.children), (1, SH[0][1]))
    sc.frame_set(35)
    pp = ph1.matrix_world.translation.copy()
    c1 = camera((0, 0, 0), (0, 0, 0), lens=32, name='Cam1')
    cam_path(c1, [(1, (dx + 0.62, dy - 0.50, 1.80), (pp.x, pp.y, pp.z), 30),
                  (SH[0][1], (dx + 0.45, dy - 0.30, 1.74), (pp.x, pp.y + 0.02, pp.z), 38)])
    marker(sc, 1, c1)

    # ================= SHOT 2: the foot on the counter, toe fungus, lettuce =================
    fx, fy = 1.20, 5.10
    foot = T.make_foot('BareFoot')
    nails = [T.make_nail(foot, 0, kind='fungus')] + [T.make_nail(foot, i) for i in range(1, 5)]
    fr = T.fungus_on_nail(nails[0], foot, 0, n=9)
    fparts = [foot] + nails + fr
    fr_root = bpy.data.objects.new('FootRoot', None)
    sc.collection.objects.link(fr_root)
    for o in fparts:
        o.parent = fr_root
    fr_root.rotation_euler.z = math.radians(-90)        # toes point to +X along the counter
    fr_root.location = (fx, fy + 0.25, CZ + 0.001)
    # trouser leg over the shin, out of the top of frame
    leg = P._cyl('TrouserLeg', 0.052, 0.55, (0, 0, 0), mat('Trouser', (0.62, 0.54, 0.38), rough=0.85), verts=20)
    bpy.context.view_layer.update()
    ankle = fr_root.matrix_world @ Vector((0.0, 0.045, 0.0))
    leg.location = (ankle.x, ankle.y, CZ + 0.20 + 0.275)
    let = T.lettuce('Lettuce', r=0.075)
    let = let[0] if isinstance(let, tuple) else let
    let.location = (fx + 0.36, fy + 0.30, CZ + 0.040)
    key_hidden(fparts + [leg], (SH[1][0], SH[1][1]))
    key_hidden(children_all(let), (SH[1][0], SH[1][1]))
    bpy.context.view_layer.update()
    tip = fr_root.matrix_world @ T.toe_tip(0)
    c2 = camera((0, 0, 0), (0, 0, 0), lens=40, name='Cam2')
    cam_path(c2, [(SH[1][0], (tip.x - 0.16, tip.y - 0.26, CZ + 0.14), (tip.x - 0.05, tip.y, CZ + 0.03), 45),
                  (sec(3.6), (tip.x + 0.02, tip.y - 0.16, CZ + 0.09), (tip.x, tip.y, CZ + 0.02), 50),
                  (sec(4.9), (tip.x + 0.04, tip.y - 0.15, CZ + 0.085), (tip.x + 0.01, tip.y, CZ + 0.02), 50),
                  (sec(6.0), (tip.x + 0.10, tip.y - 0.32, CZ + 0.12), (tip.x + 0.15, tip.y, CZ + 0.04), 40),
                  (SH[1][1], (tip.x + 0.16, tip.y - 0.40, CZ + 0.14), (tip.x + 0.18, tip.y + 0.02, CZ + 0.045), 38)])
    marker(sc, SH[1][0], c2)

    # ================= SHOT 3: the salad, an hour passes, likes rise =================
    bx, by = 0.95, 5.32
    bw3, bits3 = salad('Salad3', (bx, by, CZ + 0.001), n=13, seed=3, r=0.095)
    for f, s in ((1, 0.0), (sec(8.55), 0.0), (sec(8.75), 1.0)):
        bw3.scale = (max(s, 1e-4),) * 3
        bw3.keyframe_insert('scale', frame=f)
    phones3 = []
    rnd = random.Random(5)
    for k in range(6):
        a_ = k / 6 * 2 * math.pi + 0.3
        p = Vector((bx + math.cos(a_) * 0.30, by + math.sin(a_) * 0.22, CZ + 0.0045))
        ph = P.phone('LikePhone%d' % k, loc=tuple(p))
        ph.rotation_euler = (math.radians(90), 0, a_ + rnd.uniform(-0.4, 0.4))   # lying flat, screen up
        ph.location = p
        phones3.append(ph)
    icons3 = rise_icons('S3', [ph.location + Vector((0, 0, 0.02)) for ph in phones3], 10.4, 12.0, height=0.55, size=0.05)
    key_hidden(children_all(bw3) + [o for ph in phones3 for o in children_all(ph)] + icons3, (SH[2][0], SH[2][1]))
    # the hour passing: the sun swings across 7.5-9.0 so the window light sweeps the room
    sun.keyframe_insert('rotation_euler', frame=sec(7.5))
    sun.rotation_euler.z += math.radians(70)
    sun.keyframe_insert('rotation_euler', frame=sec(9.0))
    c3 = camera((0, 0, 0), (0, 0, 0), lens=35, name='Cam3')
    cam_path(c3, [(SH[2][0], (bx - 0.22, by - 0.38, CZ + 0.24), (bx, by, CZ + 0.05), 38),
                  (sec(9.5), (bx - 0.30, by - 0.55, CZ + 0.40), (bx, by, CZ + 0.08), 35),
                  (SH[2][1], (bx - 0.45, by - 1.10, CZ + 1.05), (bx, by + 0.05, CZ + 0.25), 30)])
    marker(sc, SH[2][0], c3)

    # ================= SHOT 4: waiter hands the salad over the counter =================
    wx, wy = -0.95, 6.15
    cx_, cy_ = -0.95, 4.55
    wa, wm = C.make(C.CAST[7], loc=(wx, wy, 0))
    n4 = SH[3][1] - SH[3][0] + 1
    rw, Tw = B.compose(wa, SH[3][0], n4, (wx, wy), 0, [('idle_still', 1.0, 1.0 + n4 / FPS + 0.3, 0.3, 1.0)],
                       overrides=[('Right', [('look_at_device', 1.2, 1.2 + n4 / FPS + 0.2, 0.3, 1.0)])], name='waiter')
    try:
        B.palm_up(Tw, rw, 'Right', 0, n4)
    except StopIteration:
        pass
    # reach: the hand travels over the counter toward the customer and back, eased
    Pp = mocap.target_fk(Tw, rw.M, rw.hips)
    H0 = Pp[:, Tw.map['RightHand']].copy()
    tgt = H0.copy()
    k_out, k_hold = int(0.75 * FPS), int(1.25 * FPS)
    for k in range(n4):
        u = min(1.0, k / k_out)
        u = u * u * (3 - 2 * u)
        if k > k_hold:
            v = min(1.0, (k - k_hold) / (0.5 * FPS))
            u = 1 - v * v * (3 - 2 * v)
        dst = np.array([wx + 0.10, 5.55, CZ + 0.09])
        tgt[k] = H0[k] + (dst - H0[k]) * u
    rw.M = mocap.arm_ik(Tw, rw.M, rw.hips, 'Right', tgt, Pp)
    B.write(rw, Tw, SH[3][0], 'waiter')
    steady_head(rw, 0.75)
    tilt_floor(wa)
    fset = SH[3][0] + k_out
    sc.frame_set(SH[3][0])
    pnt, rbn = B.hand_point(wa, 'Right', SH[3][0], along=0.7)
    bw4, bits4 = salad('Salad4', tuple(pnt + Vector((0, 0, 0.012))), n=9, seed=4)
    bpy.context.view_layer.update()
    con = B.attach(bw4, wa, rbn, SH[3][0])
    # at fset the bowl is set down: it leaves the hand and rests on the counter
    sc.frame_set(fset)
    rest = bw4.matrix_world.translation.copy()
    con.influence = 1.0
    con.keyframe_insert('influence', frame=fset)
    con.influence = 0.0
    con.keyframe_insert('influence', frame=fset + 1)
    bw4.location = (rest.x, min(rest.y, 5.55), CZ + 0.001)
    bw4.rotation_euler = (0, 0, 0)
    bw4.keyframe_insert('location', frame=fset + 1)
    bw4.keyframe_insert('rotation_euler', frame=fset + 1)
    ca, cm = C.make(CUST, loc=(cx_, cy_, 0))
    rc, Tc = B.compose(ca, SH[3][0], n4, (cx_, cy_), 180, [('idle_still', 3.0, 3.0 + n4 / FPS + 0.3, 0.3, 1.0)], name='cust')
    B.write(rc, Tc, SH[3][0], 'cust')
    steady_head(rc, 0.75)
    B.face_track(wm, 'm02', [(SH[3][0], 'neutral'), (fset, 'sheepish')], blinks=[SH[3][0] + 10])
    B.face_track(cm, 'm02', [(SH[3][0], 'neutral')], blinks=[fset + 6])
    key_hidden(children_all(wa) + [wm] + children_all(ca) + [cm] + children_all(bw4), (SH[3][0], SH[3][1]))
    c4 = camera((0, 0, 0), (0, 0, 0), lens=30, name='Cam4')
    cam_path(c4, [(SH[3][0], (0.75, 3.55, 1.55), (-0.95, 5.35, 1.10), 30),
                  (SH[3][1], (0.35, 3.25, 1.50), (-0.95, 5.35, 1.05), 32)])
    marker(sc, SH[3][0], c4)

    # ================= SHOT 5: diners film themselves eating it =================
    n5 = SH[4][1] - SH[4][0] + 1
    dins = []
    for k, ent in enumerate(DIN):
        at = (0.98 + 0.56 * k, 4.55)
        a, m = C.make(ent, loc=(at[0], at[1], 0))
        rd, Td = B.compose(a, SH[4][0], n5, at, 180, [('idle_still', 2.0 + k, 2.0 + k + n5 / FPS + 0.3, 0.3, 1.0)],
                           overrides=[('Left', [('look_at_device', 1.7, 1.7 + n5 / FPS, 0.3, 1.0)]),
                                      ('Right', [('drink_coffee', 1.0 + 0.25 * k, 1.0 + 0.25 * k + n5 / FPS, 0.3, 1.0)])],
                           name='din%d' % k)
        B.write(rd, Td, SH[4][0], 'din%d' % k)
        steady_head(rd, 0.75)
        tilt_floor(a)
        sc.frame_set(SH[4][0])
        lp, lb = B.hand_point(a, 'Left', SH[4][0], along=0.8)
        ph = P.phone('DinPhone%d' % k, loc=tuple(lp + Vector((0, -0.01, 0.07))))
        ph.rotation_euler = (math.radians(-15), 0, 0)       # screen toward the diner, camera at him
        bpy.context.view_layer.update()
        B.attach(ph, a, lb, SH[4][0])
        rp, rbn_ = B.hand_point(a, 'Right', SH[4][0], along=0.95)
        ch, _ = T.fungus_chunk('DinBite%d' % k, seed=200 + k, size=0.03)
        ch.location = rp
        bpy.context.view_layer.update()
        B.attach(ch, a, rbn_, SH[4][0])
        bwk, bk = salad('DinSalad%d' % k, (at[0], 5.30, CZ + 0.001), n=7, seed=10 + k, r=0.07)
        if ent[1] in B.FACE:
            B.face_track(m, ent[1], [(SH[4][0], 'neutral'), (SH[4][0] + 25 + 8 * k, 'chew'), (SH[4][0] + 40 + 8 * k, 'neutral')],
                         blinks=[SH[4][0] + 12 + 5 * k])
        key_hidden(children_all(a) + [m] + children_all(ph) + children_all(ch) + children_all(bwk), (SH[4][0], SH[4][1]))
    c5 = camera((0, 0, 0), (0, 0, 0), lens=30, name='Cam5')
    cam_path(c5, [(SH[4][0], (1.50, 6.20, 1.55), (1.52, 4.55, 1.45), 32),
                  (SH[4][1], (1.52, 6.70, 1.70), (1.52, 4.55, 1.40), 30)])
    marker(sc, SH[4][0], c5)

    # ================= SHOTS 6-7: the gym influencer =================
    gym_parts = P.gym_room()
    groot = bpy.data.objects.new('GymRoot', None)
    sc.collection.objects.link(groot)
    for o in gym_parts:
        o.parent = groot
    gset, gobjs = S.gym()
    gset.parent = groot
    groot.location = (GX, 0, 0)
    for k, (x, y) in enumerate([(-3, -3), (3, 3), (-3, 3)]):
        area('g%d' % k, (GX + x, y, 3.4), (GX + x, y, 0), energy=500, size=3)
    bpy.context.view_layer.update()
    # free floor spot for the influencer, close to the room's front wall (-Y), with clear space round him
    dg = bpy.context.evaluated_depsgraph_get()

    def clear(x, y, r=0.9):
        for a_ in range(12):
            for rr in (0.0, r * 0.5, r):
                o_ = Vector((x + math.cos(a_ * 0.52) * rr, y + math.sin(a_ * 0.52) * rr, 3.3))
                hit = sc.ray_cast(dg, o_, Vector((0, 0, -1)))
                if hit[0] and hit[1].z > 0.03:
                    return False
        return True
    spot = None
    for y in (-4.6, -4.0, -3.4, -2.8):
        for x in (0.0, -1.0, 1.0, -2.0, 2.0, -3.0, 3.0):
            if clear(GX + x, y, 1.6):
                spot = (GX + x, y)
                break
        if spot:
            break
    if spot is None:
        spot = (GX, -4.6)
    ix, iy = spot
    print('GYM SPOT', spot)
    n67 = END - SH[5][0] + 1
    ia, im = C.make(C.CAST[8], loc=(ix, iy, 0))
    ri, Ti = B.compose(ia, SH[5][0], n67, (ix, iy), 0, [('idle_still', 1.0, 1.0 + n67 / FPS + 0.3, 0.3, 1.0)],
                       overrides=[('Left', [('cheer', 2.7, 2.7 + n67 / FPS, 0.3, 1.0)]),
                                  ('Right', [('drink_coffee', 0.4, 0.4 + n67 / FPS, 0.3, 1.0)])], name='infl')
    B.write(ri, Ti, SH[5][0], 'infl')
    steady_head(ri, 0.75)
    tilt_floor(ia)
    sc.frame_set(SH[5][0])
    rp, rbn_ = B.hand_point(ia, 'Right', SH[5][0], along=0.95)
    chi, _ = T.fungus_chunk('ProteinBite', seed=300, size=0.034)
    chi.location = rp
    bpy.context.view_layer.update()
    B.attach(chi, ia, rbn_, SH[5][0])
    B.face_track(im, 'hs', [(SH[5][0], 'neutral'), (sec(17.0), 'chew'), (sec(17.6), 'neutral'), (sec(18.3), 'sheepish')],
                 blinks=[sec(16.4), sec(20.0)])
    trp = P.tripod('Tripod', loc=(ix, iy - 1.5, 0), height=1.5)
    trp.rotation_euler.z = math.radians(180)
    tph = next(o for o in trp.children if o.name.startswith('Tripod_phone'))
    # fans watching (react a beat after the flex)
    fans = []
    for k, (ent, off) in enumerate([(C.CAST[1], (-1.6, -1.2)), (C.CAST[3], (1.5, -1.0)), (C.CAST[5], (-2.3, -0.3)),
                                    (C.CAST[4], (2.3, -0.2))]):
        at = (ix + off[0], iy + off[1])
        if not clear(at[0], at[1], 0.35):
            continue
        a, m = C.make(ent, loc=(at[0], at[1], 0))
        hd = math.degrees(math.atan2(-(ix - at[0]), (iy - at[1]))) + 180
        rf, Tf = B.compose(a, SH[5][0], n67, at, hd,
                           [('idle_still', 2.0 + k, 2.0 + k + 3.5, 0.3, 1.0), ('cheer', 1.6 + 0.1 * k, 1.6 + 0.1 * k + 4.0, 0.4, 1.0)],
                           name='fan%d' % k)
        B.write(rf, Tf, SH[5][0], 'fan%d' % k)
        steady_head(rf, 0.75)
        fans.append((a, m))
        key_hidden(children_all(a) + [m], (SH[6][0], END))
    sc.frame_set(SH[6][0])
    icons7 = rise_icons('S7', [tph.matrix_world.translation + Vector((0, 0, 0.1))] * 3 +
                        [Vector((ix + 0.6, iy - 1.2, 1.6)), Vector((ix - 0.6, iy - 1.1, 1.7))], 19.2, 22.3, height=1.0, size=0.09, seed=7)
    key_hidden(children_all(ia) + [im] + children_all(chi), (SH[5][0], END))
    c6 = camera((0, 0, 0), (0, 0, 0), lens=28, name='Cam6')
    cam_path(c6, [(SH[5][0], (ix + 0.9, iy - 2.4, 0.75), (ix, iy, 1.30), 28),
                  (SH[5][1], (ix + 0.5, iy - 1.65, 0.85), (ix, iy, 1.45), 32)])
    marker(sc, SH[5][0], c6)
    c7 = camera((0, 0, 0), (0, 0, 0), lens=28, name='Cam7')
    cam_path(c7, [(SH[6][0], (ix - 0.8, iy - 2.6, 1.55), (ix, iy - 1.0, 1.35), 30),
                  (END, (ix - 1.5, iy - 4.6, 2.6), (ix, iy - 0.8, 1.2), 26)])
    marker(sc, SH[6][0], c7)
    sc.camera = c1
    return sc


if __name__ == '__main__':
    build()
    bpy.ops.wm.save_as_mainfile(filepath=REPO + '/iq30_video/scripts68/_src/scene7.blend')
    print('SAVED')
