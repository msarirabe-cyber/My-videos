"""The Invisible Statue - full animated scene.

    python anim.py build <out.blend>         build + bake, save .blend
Times are seconds of the voice (Whisper, words.json); frame = t*30 + 1.
"""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import time
import bpy, numpy as np
T0 = time.time()
def log(*a):
    print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)

from mathutils import Vector, Matrix, Quaternion
import build, chars, mocap, props, sets
from timeline import Track

FPS = 30
END = 23.5
NF = int(END * FPS)


def F(t):
    return int(round(t * FPS)) + 1


def heading_vec(h):
    r = math.radians(h)
    return Vector((math.sin(r), -math.cos(r), 0))


def bone(arm, short):
    return next(b for b in arm.pose.bones if b.name.split(':')[-1].split('_')[0] == short)


def bone_mat(arm, short):
    return arm.matrix_world @ bone(arm, short).matrix


# ---------------------------------------------------------------- positions
B0 = Vector((0.62, 2.98, 0))          # buyer beside the pedestal, money table in front of him
BP = Vector((0.62, 2.98, 0))          # buyer at the pedestal
A0 = Vector((0.80, 3.78, 0))          # artist just behind-right of the pedestal
LECT_F = heading_vec(20)              # rostrum faces the crowd
AU = build.LECT - LECT_F * 0.48       # auctioneer behind the rostrum
# apartment (local -> world add sets.APT_OFF)
SQ_L = Vector((-0.35, -0.42, 0))
HALF = 0.76
POSTS_L = [Vector((-0.35 - HALF, -0.42 - HALF, 0)), Vector((-0.35 + HALF, -0.42 - HALF, 0)),
           Vector((-0.35 + HALF, -0.42 + HALF, 0)), Vector((-0.35 - HALF, -0.42 + HALF, 0))]
AB0_L = Vector((0.12, -1.68, 0))      # apartment buyer start (faces +Y)
CERT_WALL_L = Vector((-0.38, 2.075, 1.95))


def tracks():
    T = {}
    # ---- buyer in the hall
    b = Track()
    b.at(0.0, 'two_hand_work', 0.5, 3.3)                      # counting the notes onto the table in front
    b.at(3.0, 'idle_standing', 2.0, 7.5, turn=-90, blend=0.6) # turns to the pedestal
    b.at(10.45, 'wave', 2.0, 4.7)                            # waves through the empty air, then paddle up
    b.at(13.45, 'idle_standing', 6.0, 6.6, turn=-100, blend=0.6)   # turns to the artist behind him
    b.at(14.05, 'look_at_device', 1.0, 3.0)                  # takes + holds up the certificate
    b.until(END + 0.5)
    T['buyer'] = (b, B0, 0.0)
    # ---- artist
    a = Track()
    a.at(6.45, 'point', 1.5, 3.9)                            # presents the (empty) statue
    a.at(13.0, 'idle_standing', 8.0, 8.6, turn=-56, blend=0.5)    # turns to the buyer
    a.at(13.55, 'pass_object', 1.7, 3.3)                     # hands over the certificate (left hand)
    a.until(END + 0.5)
    T['artist'] = (a, A0, -10.0)
    # ---- auctioneer
    u = Track()
    u.at(12.55, 'phone_answer', 1.2, 2.3)                    # raises the gavel
    u.at(13.10, 'phone_answer', 2.9, 3.9, speed=1.6, blend=0.25)   # strikes (impact ~13.47)
    u.until(END + 0.5)
    T['auctioneer'] = (u, AU, 20.0)
    # ---- apartment buyer
    p = Track()
    p.at(14.9, 'drag_heavy', 0.5, 1.9, hold=0.4)            # crouches to measure the floor
    p.at(16.7, 'drag_heavy', 2.0, 3.2, blend=0.3)            # stands up
    p.at(17.55, 'idle_standing', 9.0, 15.0, blend=0.5)
    p.until(END + 0.5)
    T['buyer_apt'] = (p, sets.APT_OFF + AB0_L, 180.0)
    return T


def seated_track(lean_t):
    s = mocap.Sequence(FPS)
    t = 0.0; first = True
    segs = [(1.75, 2.3), (4.1, 4.8)]
    i = 0
    while t < END + 0.5:
        if lean_t is not None and lean_t - 0.4 <= t < lean_t + 1.0:
            s.add('sit_down_get_up', start=2.28, end=2.42, blend=0.4, hold=1.2)
            t += 0.14 + 1.2 - 0.4
            lean_t = None
            continue
        a, b = segs[i % 2]; i += 1
        s.add('sit_down_get_up', start=a, end=b, blend=0.0 if first else 0.4)
        t += (b - a) - (0.0 if first else 0.4); first = False
    return s


def make(out_blend):
    B = build.build(include_apartment=True)
    log('sets built')
    hd = B['hd']; scn = bpy.context.scene
    scn.frame_start, scn.frame_end = 1, NF
    hall_c = B['hall']['coll']; apt_c = B['apt']['coll']
    P = build.make_people(B['hall'])
    P['buyer_apt'] = chars.cool_man('buyer', name='buyer_apt')
    log('people built')
    R = {}
    for name, (trk, at, hdg) in tracks().items():
        R[name] = build.apply(P[name]['arm'], trk.seq, (at.x, at.y), hdg)
        log('mocap', name)
    # seated audience: fit a real chair under each, then the seated-only loop
    ch = {c.name: c for c in hd['chairs']}
    for name, chair, lean in (('crowd1', 'chair_0_-1_1', 8.95), ('lady', 'chair_0_1_2', 9.1), ('crowd2', 'chair_1_-1_0', 9.2)):
        build.seat_person(P[name], ch[chair], hd['chair_info'])
        rr = R.get(name)
        arm = P[name]['arm']
        scn.frame_set(70)
        hips = bone_mat(arm, 'Hips').translation.copy()
        R[name] = build.apply(arm, seated_track(lean), (hips.x, hips.y), 180.0)
        log('seated', name)
    # ---- props ------------------------------------------------------------
    c = hall_c
    top = hd['con_h']
    pile, pile_h = props.money_stack(c, 30, build.CONSOLE + Vector((-0.05, -0.05, top)), math.radians(85), band=False, name='pile')
    wad, wad_h = props.money_stack(c, 60, (0, 0, 0), 0, band=True, name='wad')
    notes = [props.single_note(c, f'falling{i}') for i in range(5)]
    paddle = props.paddle(c)
    cert = props.certificate(c)
    gav = hd['gavel']
    block = hd['block']
    # sound block on the rostrum top (slanted top -> put it on the flat back lip)
    block.location = build.LECT + LECT_F * 0.05 + Vector((0, 0, hd['lect_h'] + 0.005))
    # apartment props
    ac = apt_c
    O = sets.APT_OFF
    # remove the 4 ropes from dress_apartment; we build our own (3 fixed + 1 hooked)
    for r_ in B['ad']['ropes']:
        bpy.data.objects.remove(r_, do_unlink=True)
    for st, hook in B['ad']['posts']:
        bpy.data.objects.remove(st, do_unlink=True)
    hooks = []
    for i, pl in enumerate(POSTS_L):
        st, hk = props.stanchion(ac, O + pl + Vector((0, 0, 0.155)), name=f'post{i}')
        hooks.append(hk)
    for i in (2, 3, 0):   # C-D, D-A, A-B fixed; B-C is hooked by the buyer
        props.velvet_rope(ac, hooks[i], hooks[(i + 1) % 4], 0.13, name=f'rope{i}')
    rope_live = props.velvet_rope(ac, hooks[1], hooks[2], 0.13, name='rope_live')
    tape, blade_m = props.tape_measure(ac)
    blade = props.tape_blade(ac, 1.0, blade_m, name='blade')
    # framed certificate on the apartment wall (the camera's way into the home)
    wall_cert = props.certificate(ac)
    wall_cert.location = O + CERT_WALL_L
    gilt = sets.pbr('gilt_frame', (0.78, 0.58, 0.25), 0.3, 1.0)
    for nm, sz, lc in (('fr_t', (0.38, 0.03, 0.035), (0, 0, 0.217)), ('fr_b', (0.38, 0.03, 0.035), (0, 0, -0.217)),
                       ('fr_l', (0.035, 0.03, 0.47), (-0.172, 0, 0)), ('fr_r', (0.035, 0.03, 0.47), (0.172, 0, 0))):
        props.rounded_box(nm, sz, 0.006, ac, O + CERT_WALL_L + Vector(lc) + Vector((0, 0.01, 0)), gilt)
    # ---- bake everything that follows hands + the camera -------------------
    bake(B, P, R, dict(pile=pile, pile_h=pile_h, wad=wad, notes=notes, paddle=paddle, cert=cert, gavel=gav,
                       rope_live=rope_live, hooks=hooks, tape=tape, blade=blade, wall_cert=wall_cert))
    for k in ('buyer', 'artist', 'auctioneer'):
        pass
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=out_blend, compress=True)


def key_obj(o, f, mw=None, hide=None):
    if mw is not None:
        o.matrix_world = mw
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
        o.keyframe_insert('scale', frame=f)
    if hide is not None:
        o.hide_render = hide; o.keyframe_insert('hide_render', frame=f)
        for ch in o.children_recursive:
            ch.hide_render = hide; ch.keyframe_insert('hide_render', frame=f)


def look(pos, target, roll=0.0):
    q = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y')
    if roll:
        q = q @ Quaternion((0, 0, 1), math.radians(roll))
    return q


def bake(B, P, R, pr):
    scn = bpy.context.scene
    O = sets.APT_OFF
    buy, art, auc, bap = (P[k]['arm'] for k in ('buyer', 'artist', 'auctioneer', 'buyer_apt'))
    rec = {}
    hidden = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE') and not o.hide_viewport]
    for o in hidden: o.hide_viewport = True          # only armatures need evaluating
    log('bake start')
    for f in range(1, NF + 1):
        scn.frame_set(f)
        rec[f] = dict(
            bL=bone_mat(buy, 'LeftHand'), bR=bone_mat(buy, 'RightHand'), bH=bone_mat(buy, 'Head'),
            aL=bone_mat(art, 'LeftHand'), aR=bone_mat(art, 'RightHand'), aH=bone_mat(art, 'Head'),
            uR=bone_mat(auc, 'RightHand'), uH=bone_mat(auc, 'Head'),
            pL=bone_mat(bap, 'LeftHand'), pR=bone_mat(bap, 'RightHand'), pH=bone_mat(bap, 'Head'),
            bHips=bone_mat(buy, 'Hips'), pHips=bone_mat(bap, 'Hips'))
    for o in hidden: o.hide_viewport = False
    log('bones recorded')
    json.dump({f: {k: [list(r) for r in v] for k, v in d.items()} for f, d in rec.items()},
              open(os.path.join(HERE, '..', 'bake_hands.json'), 'w'))

    def grip(M, along=0.08, side=0.0, up=0.0):
        """point in the palm: along the hand bone (toward the fingers)."""
        return M @ Vector((side, along, up))

    def mid(a, b):
        return (a + b) / 2

    # --- money: wad held between both hands while counting (0 - 2.9 s), then gone into the pile
    wad = pr['wad']; pile = pr['pile']
    for f in range(1, NF + 1):
        t = (f - 1) / FPS
        r = rec[f]
        if t <= 2.9:
            p = mid(grip(r['bL']), grip(r['bR']))
            rot = r['bL'].to_3x3() @ Matrix.Rotation(math.radians(90), 3, 'X')
            mw = Matrix.Translation(p) @ rot.to_4x4()
            key_obj(wad, f, mw, hide=False)
        elif f == F(2.9) + 1:
            key_obj(wad, f, hide=True)
    # pile grows with every note (scale z), notes flutter from the right hand down to the pile
    base_scale = pile.scale.z
    drops = [1.15, 1.45, 1.75, 2.05, 2.35]
    for i, (n, t0) in enumerate(zip(pr['notes'], drops)):
        key_obj(n, 1, hide=True)
        f0, f1 = F(t0), F(t0 + 0.4)
        key_obj(n, f0 - 1, hide=True)
        tgt = pile.matrix_world.translation + Vector((0, 0, 0.004 + 0.001 * i))
        for f in range(f0, f1 + 1):
            u = (f - f0) / (f1 - f0)
            s = grip(rec[f]['bR'])
            p = s.lerp(tgt, u * u * (3 - 2 * u))
            p.z += 0.03 * math.sin(u * math.pi)
            rot = Matrix.Rotation(math.radians(85 + 25 * math.sin(u * 6)), 4, 'Z') @ Matrix.Rotation(math.radians(30 * (1 - u) * math.sin(u * 9)), 4, 'X')
            key_obj(n, f, Matrix.Translation(p) @ rot, hide=False)
        key_obj(n, f1 + 1, hide=True)
        pile.scale.z = base_scale * (1 + 0.25 * (i + 1)); pile.keyframe_insert('scale', frame=f1)
    # --- paddle in the buyer's right hand 7.5 s - 13.9 s
    pad = pr['paddle']
    key_obj(pad, 1, hide=True)
    for f in range(F(7.5), F(13.9) + 1):
        M = rec[f]['bR']
        g = grip(M, 0.06)
        # handle along the fist (bone X), face pointing up out of the thumb side
        rot = M.to_3x3() @ Matrix.Rotation(math.radians(-90), 3, 'Z')
        mw = Matrix.Translation(g) @ rot.to_4x4() @ Matrix.Translation((0, 0, 0.21))
        key_obj(pad, f, mw, hide=False)
    key_obj(pad, F(13.9) + 1, hide=True)
    # --- gavel in the auctioneer's right hand all the time
    gv = pr['gavel']
    for f in range(1, NF + 1):
        M = rec[f]['uR']
        rot = M.to_3x3() @ Matrix.Rotation(math.radians(-90), 3, 'X')
        mw = Matrix.Translation(grip(M, 0.07)) @ rot.to_4x4() @ Matrix.Translation((0, -0.17, 0))
        key_obj(gv, f, mw)
    # --- certificate: artist's left hand, then between the buyer's hands (handover 14.45 s)
    ce = pr['cert']; HO = 14.45
    key_obj(ce, 1, hide=True)
    off_b = None
    for f in range(F(12.0), NF + 1):
        t = (f - 1) / FPS; r = rec[f]
        if t < HO:
            M = r['aL']
            mw = Matrix.Translation(grip(M, 0.07)) @ (M.to_3x3() @ Matrix.Rotation(math.radians(90), 3, 'Y')).to_4x4() @ Matrix.Translation((0, 0, -0.12))
        else:
            # held up with both hands, paper facing out (the buyer's facing), top edge at the chin
            p = mid(grip(r['bL'], 0.06), grip(r['bR'], 0.06)) + Vector((0, 0, 0.12))
            fwd = (r['bH'].to_3x3() @ Vector((0, 0, 1)))
            fwd.z = 0; fwd.normalize()
            rot = (-fwd).to_track_quat('Y', 'Z').to_matrix().to_4x4()   # paper normal (-Y local) -> forward
            mw = Matrix.Translation(p + fwd * 0.05) @ rot
        key_obj(ce, f, mw, hide=(t > 15.2))
    # --- apartment: tape in the left hand, blade to post A along the floor; rope end in the right hand
    tp, bl = pr['tape'], pr['blade']
    hooks = pr['hooks']; floor = 0.156
    A_end = sets.APT_OFF + POSTS_L[0] + Vector((0.12, -0.02, floor))
    HOOK_T = 17.45
    for f in range(1, NF + 1):
        t = (f - 1) / FPS; r = rec[f]
        M = r['pL']
        cpos = grip(M, 0.05)
        key_obj(tp, f, Matrix.Translation(cpos - Vector((0, 0, 0.0375))) @ (M.to_3x3()).to_4x4())
        # blade: extends 15.8 -> 16.5, retracts 16.75 -> 17.0
        if t < 15.8: ext = 0.0
        elif t < 16.5: u = (t - 15.8) / 0.7; ext = u * u * (3 - 2 * u)
        elif t < 16.75: ext = 1.0
        elif t < 17.0: ext = 1 - (t - 16.75) / 0.25
        else: ext = 0.0
        start = cpos + Vector((0, 0, -0.02))
        end = start.lerp(A_end, ext)
        d = end - start
        L = max(0.001, d.length)
        rot = d.to_track_quat('X', 'Z').to_matrix().to_4x4()
        mw = Matrix.Translation(start) @ rot @ Matrix.Diagonal((L, 1, 1, 1))
        key_obj(bl, f, mw, hide=(ext < 0.01))
    # live rope: hook C fixed, other end in the right hand until it is clipped onto post B
    rope = pr['rope_live']; sp = rope.data.splines[0]; n = len(sp.points) - 1
    hc, hb = hooks[2], hooks[1]
    for f in range(1, NF + 1):
        t = (f - 1) / FPS; r = rec[f]
        if t < HOOK_T:
            e = grip(r['pR'], 0.06)
        elif t < HOOK_T + 0.3:
            u = (t - HOOK_T) / 0.3; e = grip(r['pR'], 0.06).lerp(hb, u * u * (3 - 2 * u))
        else:
            e = hb
        dist = (e - hc).length
        sag = max(0.04, 0.10 + 0.25 * max(0.0, 1.52 - dist))
        for i in range(n + 1):
            u = i / n; pnt = hc.lerp(e, u); pnt.z -= sag * 4 * u * (1 - u)
            pnt.z = max(pnt.z, 0.17)
            sp.points[i].co = (*(pnt - rope.matrix_world.translation), 1)
            sp.points[i].keyframe_insert('co', frame=f)
    log('props baked')
    camera_bake(rec, B, pr)
    log('camera baked')


# ---------------------------------------------------------------- camera
def camera_bake(rec, B, pr):
    from scipy.interpolate import PchipInterpolator
    scn = bpy.context.scene
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); scn.collection.objects.link(cam); scn.camera = cam
    cam.data.clip_start = 0.02; cam.data.clip_end = 300; cam.data.sensor_width = 36
    O = sets.APT_OFF
    def H(k, t, off=(0, 0, 0)):
        return rec[F(t)][k].translation + Vector(off)
    ped_top = build.PED + Vector((0, 0, 1.05))
    cert_at = lambda t: pr['cert'].matrix_world.translation.copy()
    # keys: (time, cam position, look-at, lens)
    K = []
    def k(t, pos, tgt, lens): K.append((t, Vector(pos), Vector(tgt), lens))
    bh = lambda t: H('bH', t, (0, 0, 0.06))
    # 1 face (push-in)
    k(0.00, bh(0) + Vector((0.30, -1.00, 0.04)), bh(0), 50)
    k(0.80, bh(0.8) + Vector((0.22, -0.75, 0.02)), bh(0.8), 50)
    # 2 hands counting (tilt down, macro creep)
    hands = lambda t: (H('bL', t) + H('bR', t)) / 2
    k(1.45, hands(1.45) + Vector((0.25, -0.65, 0.25)), hands(1.45) + Vector((0, 0, -0.12)), 45)
    k(2.30, hands(2.3) + Vector((0.20, -0.55, 0.22)), hands(2.3) + Vector((0, 0, -0.15)), 45)
    # 3 the empty pedestal (glide + soft push-in)
    k(3.30, ped_top + Vector((-0.7, -1.9, 0.35)), ped_top + Vector((0, 0, -0.1)), 40)
    k(4.40, ped_top + Vector((-0.5, -1.4, 0.25)), ped_top + Vector((0, 0, -0.12)), 40)
    # 4 crane up: the elegant hall, crowd seated
    k(5.40, Vector((0.6, -3.8, 4.8)), Vector((0, 2.2, 0.9)), 22)
    k(6.30, Vector((0.3, -3.4, 4.4)), Vector((-0.1, 2.4, 0.9)), 22)
    # 5 the artist presenting
    ah = lambda t: H('aH', t)
    k(7.20, ah(7.2) + Vector((1.25, -2.0, -0.05)), ah(7.2) + Vector((0.35, 0, -0.25)), 35)
    k(8.50, ah(8.5) + Vector((1.05, -1.7, -0.08)), ah(8.5) + Vector((0.45, 0, -0.3)), 35)
    # 6 push in over the crowd on the empty pedestal
    k(9.30, Vector((0.05, -0.9, 1.45)), ped_top + Vector((0, 0, 0.05)), 32)
    k(10.30, Vector((0.10, 0.6, 1.35)), ped_top + Vector((0.05, 0, 0.1)), 32)
    # 7 the hand waving through the air above it (side tracking)
    hr = lambda t: H('bR', t)
    k(11.00, (hr(11.0) + ped_top) / 2 + Vector((-0.2, -1.7, 0.1)), (hr(11.0) + ped_top) / 2, 35)
    k(12.00, (hr(12.0) + ped_top) / 2 + Vector((-0.4, -1.6, 0.1)), (hr(12.0) + ped_top) / 2, 35)
    # 8 pull back low: paddle up + gavel
    k(12.90, Vector((-0.6, -0.4, 1.0)), Vector((-1.0, 3.6, 1.55)), 22)
    k(13.80, Vector((-0.8, -0.7, 0.95)), Vector((-1.0, 3.6, 1.5)), 22)
    # 9 push in to the certificate until it fills the frame
    k(14.55, cert_point(rec, pr, 14.55, 1.1), cert_center(rec, pr, 14.55), 40)
    k(15.08, cert_point(rec, pr, 15.08, 0.43), cert_center(rec, pr, 15.08), 40)
    # -- through the certificate into the home: the framed copy on the wall
    wc = O + CERT_WALL_L
    k(15.12, wc + Vector((0, -0.43, 0)), wc, 40)
    k(15.80, wc + Vector((0.05, -1.4, -0.10)), wc + Vector((0, 0, -0.2)), 34)
    # 10 crane down to the floor: measuring
    ph = lambda t: H('pHips', t)
    k(16.15, ph(16.15) + Vector((1.3, -0.9, 0.55)), ph(16.15) + Vector((-0.45, 0.25, -0.35)), 26)
    k(16.90, ph(16.9) + Vector((1.2, -1.0, 0.5)), ph(16.9) + Vector((-0.45, 0.25, -0.3)), 26)
    # 11 along the rope as he clips it on, admiring
    k(17.40, O + Vector((1.40, -2.10, 1.15)), O + Vector((0.35, -1.0, 0.65)), 28)
    k(18.20, O + Vector((1.55, -2.20, 1.25)), O + Vector((0.0, -0.8, 0.75)), 26)
    # 12 slow pull back + rise around him and the empty space, to the last frame
    k(20.50, O + Vector((1.9, -2.15, 1.75)), O + Vector((-0.25, -0.55, 0.55)), 24)
    k(23.50, O + Vector((1.6, -2.35, 2.25)), O + Vector((-0.35, -0.45, 0.35)), 22)
    times = np.array([x[0] for x in K])
    # split interpolation at the through-the-certificate jump
    j = next(i for i, x in enumerate(K) if x[0] >= 15.1)
    def interp(sl):
        ts = times[sl]; ps = np.array([list(x[1]) for x in K[sl]]); tg = np.array([list(x[2]) for x in K[sl]])
        ln = np.array([x[3] for x in K[sl]])
        return ts, PchipInterpolator(ts, ps), PchipInterpolator(ts, tg), PchipInterpolator(ts, ln)
    A_ = interp(slice(0, j)); B_ = interp(slice(j, len(K)))
    for f in range(1, NF + 1):
        t = (f - 1) / FPS
        ts, ip, it, il = A_ if t < 15.1 else B_
        tc = min(max(t, ts[0]), ts[-1])
        pos = Vector(ip(tc)); tgt = Vector(it(tc)); lens = float(il(tc))
        cam.location = pos; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = look(pos, tgt)
        cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
        cam.data.keyframe_insert('lens', frame=f)
    for fc in cam.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'


def cert_center(rec, pr, t):
    bpy.context.scene.frame_set(F(t)); return pr['cert'].matrix_world.translation.copy()


def cert_point(rec, pr, t, d):
    bpy.context.scene.frame_set(F(t))
    m = pr['cert'].matrix_world
    n = (m.to_3x3() @ Vector((0, -1, 0))).normalized()
    return m.translation + n * d


if __name__ == '__main__':
    make(sys.argv[-1])
