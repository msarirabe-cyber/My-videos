"""iq30 scene 15 "THE NEXT MORNING" (THE END) (voice scene15_morning_voice.mp3, 27.30 s, voice ends 26.32). HARD CUTS.
usage: python scene15.py -- OUT SHOT F0 F1 [MODE] [STEP]
Phrases in the voice (silence-detect): 0-3.93 "At 6 AM ... smart again" | 4.52-5.28 "They look around," | 5.83-7.11
"cars on sidewalks," | 7.48-9.12 "a man wearing a traffic cone," | 9.65-12.02 "a bowl of toe fungus on every table." |
12.61-14.39 "And everyone has the same thought:" | 15.14-16.50 "What did I do yesterday?" | 17.22-18.45 "Everyone's back
to normal," | 18.94-19.84 "except one guy." | 20.39-22.84 "He's still brushing ... brown paste," | 23.34-26.32 "because
for him, yesterday was a normal day."
1a (0.00-1.60) FOCUS the town waking: dawn over the empty street (night -> dawn light). Slow crane up.
1b (1.60-4.20) FOCUS the man waking up: sits up in bed, stretches, opens clear eyes. Slow push-in to his face.
2  (4.20-5.80) FOCUS what he sees: he turns to the window; reveal pan from his face out of the window to the street.
3a (5.80-7.25) FOCUS the cars: a car nose-deep in a hedge, cars up on the sidewalk. Slow pull-back.
3b (7.25-9.40) FOCUS the cone man: he strolls past; a man at a shop front stares, then pats his own head. Side tracking.
4  (9.40-12.60) FOCUS the bowls: toe-fungus bowls on every cafe table, diners pull back disgusted. Diagonal push-in
   along the tables, ending on one bowl.
5  (12.60-17.00) FOCUS the realisation: close on one face as his hands go to his head, then pull back + crane up:
   people all along the street, hands on heads ("yesterday" ~15.8 all frozen).
6  (17.00-19.80) FOCUS the one guy: people walk off to work; reveal pan across them up to "You" grinning in his
   bathroom window (lands ~19.2).
7a (19.80-23.30) FOCUS the toothbrush: he dips the brush in the brown paste in the toilet, then brushes. Slow side slide.
7b (23.30-27.30) FOCUS his face: brushing, brown foam, a proud grin into the lens ~25.5. Slow push-in to the last frame."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s15lib import *
import s15lib
from build import look_at as head_look, apply_facing, chin_down, area as _area, world as _world, load_char, make_cup
args = sys.argv[sys.argv.index('--') + 1:]; print('BUILD', os.path.getmtime(__file__))
OUT, SHOT, F0, F1 = args[0], args[1], int(args[2]), int(args[3]); MODE = args[4] if len(args) > 4 else 'ps1'; STEP = int(args[5]) if len(args) > 5 else 1
S15 = {'1a': (0.00, 1.60), '1b': (1.60, 4.20), '2': (4.20, 5.80), '3a': (5.80, 7.25), '3b': (7.25, 9.40), '4': (9.40, 12.60),
       '5': (12.60, 17.00), '6': (17.00, 19.80), '7a': (19.80, 23.30), '7b': (23.30, 27.30)}
A0, A1 = shot_range(S15, SHOT, '7b'); NF = A1 - A0 + 1
sc = new_scene(A0, A1)
others, chars, setm = [], [], []
def chars_add(ac): chars.extend(ac.ms + ac.ex)
def stand(role, at, hd, items=None, dur=None, z=Z):
    d = (dur or NF / FPS) + 0.3
    items = items or [dict(clip='idle_standing', start=0.3 + (hash(role) % 7) * 0.4, end=0.3 + (hash(role) % 7) * 0.4 + d)]
    return Actor(role, items, A0, at, hd, z)

# ====================================================================== street shots
if SHOT in ('1a', '3a', '3b', '4', '5', '6'):
    st, bld = build_street11(); setm_street = st + bld
    cars, hedge = street_cars(); others += cars + hedge
    if SHOT == '1a':
        w = S.hdri('kiara_1_dawn', 0.25, 90); bg = bpy.context.scene.world.node_tree.nodes['Background']
        S.sky_fade(bg, [(A0, 0.22), (A1, 0.85)])
        sun = S.sun_light((86, 0, 180), 0.2, (1.0, 0.68, 0.45))
        sun.data.energy = 0.25; sun.data.keyframe_insert('energy', frame=A0); sun.data.energy = 1.6; sun.data.keyframe_insert('energy', frame=A1)
        S.sun_light((60, 0, 20), 0.2, (0.55, 0.65, 1.0), 'MOONRIM')
        def camfn(f, uu):
            e = ease_out(uu)
            return Vector((0.8, -30.0, 1.3)).lerp(Vector((0.8, -29.2, 4.2)), e), Vector((-0.5, 20.0, 5.5)).lerp(Vector((-0.5, 20.0, 3.4)), e), 24
        make_cam(camfn, A0, A1)
    else:
        morning()

if SHOT == '3a':
    hc = bpy.data.objects['CAR_HEDGE']
    def camfn(f, uu):                         # pull back from the car in the hedge to the cars up on the sidewalk
        e = ease_out(uu)
        pos = Vector((-1.2, 11.6, 1.7)).lerp(Vector((1.2, 3.6, 3.2)), e)
        look = Vector((-5.6, 15.6, 0.8)).lerp(Vector((-5.4, 9.5, 0.6)), e)
        return pos, look, 26 - 4 * e
    make_cam(camfn, A0, A1)

if SHOT == '3b':
    a, ms, ex, res = person_travel('cone_man', [dict(clip='walk_casual', start=0.25, end=0.25 + NF / FPS + 0.3)], A0, (5.6, -5.2), (0, 1), A0 + 2, A1 - 2, Z)
    settle(a, ms, res, Z); upright(a, range(res.frames[0], res.frames[1] + 1)); smooth_upper(a); free_fingers(a, A0)
    root, parts = cast1215.put_cone_hat(a, ms, A0 + 10); others += parts
    faces.key(ms, A0, 'smile'); faces.blinks(ms, A0, A1, FPS, base='smile', seed=5); chars += ms + ex
    hips = res.hips
    STP = (8.55, -1.2)
    T_PAT = fr(8.35)
    pre = (T_PAT - A0) / FPS - 0.45
    stp = Actor('starer', [dict(clip='idle_standing', start=0.4, end=0.4 + pre), dict(clip='comb_hair', start=0.55, end=0.55 + (A1 - T_PAT) / FPS + 0.6, blend=0.3)],
                A0, STP, -90, Z)
    stp.solve(); chars_add(stp)
    def tgt(f):
        sc.frame_set(f); return a.matrix_world @ a.pose.bones[[b.name for b in a.pose.bones if mocap.canonical(b.name) == 'Head'][0]].head
    head_look(stp.a, range(A0, T_PAT + 1), tgt, lambda f: ease((f - A0) / 8.0), max_yaw=70)
    faces.key(stp.ms, A0, 'neutral'); faces.key(stp.ms, A0 + 10, 'shocked'); faces.key(stp.ms, fr(8.0), 'sad'); faces.blinks(stp.ms, fr(8.1), A1, FPS, base='sad', seed=7)
    def camfn(f, uu):                         # side tracking from the road side, level with him
        i = min(len(hips) - 1, f - A0); y = float(hips[i][1]);
        return Vector((2.6, y - 1.2, Z + 1.45)), Vector((7.0, y + 0.6, Z + 1.25)), 26
    make_cam(camfn, A0, A1)

if SHOT == '4':
    tables, cafe = build_cafe(); others += cafe
    for o in cafe:
        if o.name.startswith('CAFE_C'): o.hide_render = True; o.hide_viewport = True
    bowls = []
    for i, (x, y) in enumerate(CAFE_TABLES):
        r_, bm_ = salad_bowl('BOWL%d' % i, (x - 0.05, y, Z + 1.05)); bowls.append(r_); others += bm_
    who = [('diner_a', 0, 'shrug', 9.9), ('diner_b', 1, None, 10.4), ('diner_c', 2, None, 10.9), ('diner_d', 3, None, 11.5)]
    for role, ti, clip, t_react in who:
        x, y = CAFE_TABLES[ti]; p = (x + 0.68, y - 0.05)
        if clip:
            pre = t_react - 9.4 - 0.2
            items = [dict(clip='idle_standing', start=0.5, end=0.5 + pre), dict(clip='shrug', start=0.4, end=1.6, blend=0.3),
                     dict(clip='idle_standing', start=1.2, end=1.2 + (12.6 - t_react) + 0.4, blend=0.35)]
            ac = Actor(role, items, A0, p, -90, Z)
        else:
            ac = stand(role, p, -90)
        ac.tilt(fr(t_react), A1 + 6, -7, 6)          # head pulls back from the bowl (chin up = negative)
        ac.solve(); chars_add(ac)
        bw = Vector((x - 0.05, y, Z + 1.1))
        head_look(ac.a, range(A0, fr(t_react) + 1), lambda f, bw=bw: bw, lambda f: 0.8, max_pitch=30)
        faces.key(ac.ms, A0, 'neutral'); faces.key(ac.ms, fr(t_react), 'angry'); faces.blinks(ac.ms, fr(t_react) + 6, A1, FPS, base='angry', seed=ti)
    def camfn(f, uu):                         # diagonal push along the tables, ending close on one bowl
        e = ease(uu)
        pos = Vector((4.6, -8.2, Z + 2.0)).lerp(Vector((6.85, 3.35, Z + 1.55)), e)
        look = Vector((8.2, -3.0, Z + 1.25)).lerp(Vector((7.85, 4.5, Z + 1.1)), ease(min(1, uu * 1.15)))
        return pos, look, 26 + 6 * e
    make_cam(camfn, A0, A1)

if SHOT == '5':
    # (role, at, heading, time the hands go up)
    who = [('think_a', (5.3, 1.0), -95, 13.15), ('think_b', (7.4, 3.6), -60, 13.6), ('think_c', (4.9, -3.2), -120, 14.0),
           ('think_d', (-5.0, 2.2), 95, 14.35), ('diner_a', (7.9, -1.4), -80, 14.7), ('walker_b', (-8.2, -2.6), 70, 15.0),
           ('walker_c', (6.2, 6.4), -100, 15.2), ('diner_b', (-8.2, 6.0), 110, 15.35), ('walker_a', (4.4, -7.0), -70, 15.5)]
    acts = []
    for role, p, hd, tu in who:
        pre = max(0.05, tu - 12.6 - 0.3)
        items = [dict(clip='idle_standing', start=0.5, end=0.5 + pre), dict(clip='comb_hair', start=0.6, end=0.6 + (17.0 - tu) + 0.6, blend=0.3)]
        ac = Actor(role, items, A0, p, hd, Z); ac.solve(); chars_add(ac); acts.append(ac)
        faces.key(ac.ms, A0, 'neutral'); faces.key(ac.ms, fr(tu) - 2, 'shocked'); faces.key(ac.ms, fr(tu) + 14, 'sad')
    A = acts[0]; HA = [b.name for b in A.a.pose.bones if mocap.canonical(b.name) == 'Head'][0]
    sc.frame_set(fr(13.6)); H = (A.a.matrix_world @ A.a.pose.bones[HA].head).copy()
    def camfn(f, uu):                         # close on his face, then pull back and crane up over the street
        e = ease(max(0.0, (uu - 0.12) / 0.88))
        pos = (H + Vector((-1.05, -0.35, 0.02))).lerp(Vector((-1.2, -13.5, 6.2)), e)
        look = (H + Vector((0, 0, -0.08))).lerp(Vector((1.8, 0.5, 1.0)), e)
        return pos, look, 34 - 10 * e
    make_cam(camfn, A0, A1)

if SHOT == '6':
    WIN_Y = -6.0
    prune_far(bld + st)
    bathm, B = bath_behind_window(bld, WIN_Y, 6.2); setm += bathm
    off = B['off']
    # "You" in his bathroom, grinning at the window, toothbrush in his fist
    you = Actor('you', [dict(clip='idle_standing', start=0.6, end=0.6 + NF / FPS + 0.3)], A0, (B['inner'] + 0.9, WIN_Y), -90, B['floor'])   # behind the wash basin under the window
    you.solve(); chars_add(you); you_fist(you.a, A0, A1)
    tb = make_toothbrush('TB6'); sm = make_blob((0, 0, 0), 0.18); sm.parent = tb; sm.location = (0.178, 0, 0.012); sm.scale = (1.6, 0.9, 0.5)
    tb.rotation_mode = 'QUATERNION'
    for f in range(A0, A1 + 1):
        sc.frame_set(f); tb.matrix_world = fist_matrix(you.a); tb.keyframe_insert('location', frame=f); tb.keyframe_insert('rotation_quaternion', frame=f)
    others += [tb, sm]
    faces.key(you.ms, A0, 'big grin'); faces.blinks(you.ms, A0 + 30, A1, FPS, base='big grin', seed=9)
    L = bpy.data.objects.new('BATHL', bpy.data.lights.new('BATHL', 'AREA')); sc.collection.objects.link(L)
    L.data.energy = 22; L.data.size = 1.2; L.data.color = (1.0, 0.95, 0.88); L.location = (B['inner'] + 0.9, WIN_Y, B['floor'] + 2.3)
    # commuters walk off to work along both sidewalks
    walk = [('walker_a', (4.6, -10.5), (0, 1)), ('walker_b', (6.4, -2.5), (0, -1)), ('walker_c', (-6.0, -12.0), (0, 1)),
            ('think_a', (5.4, -14.0), (0, 1)), ('walker_e', (-8.6, 1.0), (0, -1))]
    for i, (role, p, d) in enumerate(walk):
        clip = ('walk', 'walk_casual', 'walk_basic', 'walk_casual', 'walk')[i]
        a, ms, ex, res = person_travel(role, [dict(clip=clip, start=0.3 + 0.2 * i, end=0.3 + 0.2 * i + NF / FPS + 0.3)], A0, p, d, A0 + 2, A1 - 2, Z)
        settle(a, ms, res, Z); upright(a, range(res.frames[0], res.frames[1] + 1)); smooth_upper(a); free_fingers(a, A0)
        faces.key(ms, A0, 'neutral'); faces.blinks(ms, A0, A1, FPS, seed=20 + i); chars += ms + ex
    WIN = B['win']; LAND = fr(19.15); P1 = A0 + 28
    def camfn(f, uu):                         # 1) slide along with the commuters  2) crane up + pan to his window
        if f <= P1:
            e = (f - A0) / (P1 - A0)                                  # steady slide, no stop at the hand-over
            return Vector((0.6, -15.2, 1.6)).lerp(Vector((1.4, -12.6, 1.9)), e), Vector((6.8, -10.4, 1.25)).lerp(Vector((6.6, -8.2, 1.4)), e), 28
        e = ease_out(min(1.0, (f - P1) / max(1, LAND - P1))); tail = max(0, f - LAND) / NF
        pos = Vector((1.4, -12.6, 1.9)).lerp(Vector((6.7, -6.75, 7.5)), e) + Vector((0.35, 0.05, 0.0)) * tail
        # the eye climbs the facade (never above the roofline / into the sky): shop front -> wall -> his window
        ws = Vector((10.2, -8.0, 1.6)); wt = WIN + Vector((0.55, 0, -0.12))
        look = Vector((6.6, -8.2, 1.4)).lerp(ws, ease(min(1.0, (f - P1) / 6.0))).lerp(wt, ease(min(1.0, max(0.0, (f - P1 - 3) / max(1, LAND - P1 - 3)))))
        return pos, look, 28 + 12 * e
    make_cam(camfn, A0, A1)

# ====================================================================== bedroom (1b, 2)
if SHOT in ('1b', '2'):
    Bd = build_bedroom(); setm += Bd['set']
    for o in Bd['clock'] + [Bd['clock_root']]: o.hide_render = True; o.hide_viewport = True   # digits = text: hidden
    dg = bpy.context.evaluated_depsgraph_get()
    blo, bhi = Bd['bed_box']; bed_cy = (blo.y + bhi.y) / 2
    mattress = sc.ray_cast(dg, Vector((-1.4, bed_cy, 1.4)), Vector((0, 0, -1)))[1].z
    W0 = fr(1.60)
    a, ms, ex, res = bed_actor('waker', W0, fr(5.80) - W0 + 1, bed_cy, mattress)
    sc.frame_set(W0 + 2); lo_, hi_ = eval_bbox(ms); a.location.z += (mattress + 0.01) - lo_.z; bpy.context.view_layer.update()
    upright(a, range(W0, fr(5.80) + 1))
    free_fingers(a, W0); chars += ms + ex
    faces.key(ms, A0, 'eyes closed'); faces.key(ms, fr(3.55), 'blink'); faces.key(ms, fr(3.55) + 3, 'neutral')
    faces.blinks(ms, fr(4.6), fr(5.8), FPS, seed=3)
    # outside the window: the morning street, 9 m below (street rotated to run along X, our side's buildings removed)
    st, bld = build_street11(); cars, hedge = street_cars()
    E = bpy.data.objects.new('STREET_BELOW', None); sc.collection.objects.link(E)
    for o in st + bld + cars + hedge:
        r = o
        while r.parent is not None: r = r.parent
        if r.parent is None and r != E and r.name != 'STREET_BELOW': r.parent = E
    E.rotation_euler.z = math.radians(-90); E.location = (0, -10.6, -9.0); bpy.context.view_layer.update()
    for o in bld:
        lo_, hi_ = bbox([o])
        if hi_.y > -6.0: o.hide_render = True; o.hide_viewport = True
    others += cars + hedge; setm_street = st + [o for o in bld if not o.hide_render]
    S.sun_light((75, 0, 200), 1.6, (1.0, 0.75, 0.55), 'DAWNSUN')
    HB = [b.name for b in a.pose.bones if mocap.canonical(b.name) == 'Head'][0]
    WINP = Vector((-0.6, -2.7, 1.3))
    if SHOT == '2':
        head_look(a, range(fr(4.2), A1 + 1), lambda f: Vector((-0.4, -4.0, 1.05)), lambda f: ease((f - fr(4.35)) / 8.0), max_yaw=75, max_pitch=25)
    def headpos(f):
        sc.frame_set(f); return a.matrix_world @ a.pose.bones[HB].head
    if SHOT == '1b':
        Hs = headpos(fr(3.6)).copy()
        def camfn(f, uu):                     # slow push-in to his face as he sits up and wakes
            e = ease(uu)
            pos = (Hs + Vector((2.1, 0.6, 0.15))).lerp(Hs + Vector((1.2, 0.35, 0.04)), e)
            look = (Hs + Vector((0, 0, -0.35))).lerp(Hs + Vector((0, 0, -0.04)), ease(min(1, uu * 1.4)))
            return pos, look, 28 + 6 * e
    else:
        Hs = headpos(A0).copy()
        def camfn(f, uu):                     # reveal pan: from his face, out of the window, down to the street
            e = ease(min(1.0, max(0.0, (uu - 0.15) / 0.7)))   # his head turns first (eyes lead), then the camera follows his look
            d = (WINP - Hs); d.z = 0; d.normalize()
            out = WINP + d * 10.0 + Vector((0, 0, -1.2))        # out of the window: the street buildings opposite
            side = Vector((-d.y, d.x, 0))
            if side.dot(Vector((1.2, 0.35, 0))) < 0: side = -side
            # orbit from his face (profile) round behind his shoulder, then the eye travels with his look out of the window
            pos = (Hs + Vector((1.2, 0.35, 0.04))).lerp(Hs - d * 0.6 + side * 0.32 + Vector((0, 0, 0.12)), ease(uu))
            look = (Hs + Vector((0, 0, -0.02))).lerp(out, e)
            return pos, look, 30 - 4 * e
    make_cam(camfn, A0, A1)

# ====================================================================== bathroom (7a, 7b) - scene 2 set
if SHOT in ('7a', '7b'):
    root, bset = load_set('bath'); setm += bset
    def down(x, y, z=1.5): return sc.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x, y, z)), Vector((0, 0, -1)))[1].z
    lid = bpy.data.objects['Material2.572']; piv = Vector((2.722, 3.53, 0.579))
    lid.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-100), 4, 'Y') @ Matrix.Translation(-piv) @ lid.matrix_world
    bpy.context.view_layer.update()
    WZ = 0.40
    wm = mat('toilet_water', (0.42, 0.58, 0.66), rough=0.05, spec=0.8)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=16, radius=0.1)
    water = obj_from_bm(bm, 'WATER', wm); water.location = (2.95, 3.53, WZ); water.scale = (1.2, 0.95, 1)
    blob = make_blob((2.95, 3.53, WZ - 0.025), 1.5); others += [water, blob]
    floor_z = down(3.7, 3.1)
    you, ym, yobj = load_char('you'); chars += ym
    HAND, HEAD, fingers = you_bones(you)
    BR0 = fr(21.35)                        # brushing starts (7a)
    if SHOT == '7a':
        def _sq():
            q = mocap.Sequence(fps=FPS); q.add('place_object', start=2.2, end=3.7)
            q.add('drink_coffee', start=1.25, end=1.25 + (A1 - BR0) / FPS + 0.5, blend=0.35); return q
        res = apply_facing(you, _sq, A0, (3.78, 3.53), (-1, 0, 0), floor_z)
    else:
        def _sq():
            q = mocap.Sequence(fps=FPS); q.add('drink_coffee', start=2.9, end=4.4); q.add('drink_coffee', start=1.9, end=1.9 + (NF / FPS - 1.5) + 0.5, blend=0.4); return q   # 7b continues 7a: arm already up
        res = apply_facing(you, _sq, A0, (3.6, 3.35), (0, 1, 0), floor_z)
    upright(you, range(A0, A1 + 1)); chin_down(you, range(A0, A1 + 1), 6)
    pin_feet(you, [(A0, A1)] if SHOT == '7b' else [(A0 + 10, fr(20.95)), (fr(21.35), A1)])   # stop the standing feet drifting
    # brush to the mouth: IK on the right forearm while brushing (the sipping clip stops at the chin), small strokes
    B0 = BR0 if SHOT == '7a' else A0
    side7, fwd7, _ = body_axes(you, max(A0, B0) + 12)
    F7 = [b.name for b in you.pose.bones if mocap.canonical(b.name) == 'RightForeArm'][0]
    t7 = bpy.data.objects.new('MOUTH_T', None); sc.collection.objects.link(t7)
    p7 = bpy.data.objects.new('MOUTH_P', None); sc.collection.objects.link(p7)
    c7 = you.pose.bones[F7].constraints.new('IK'); c7.target = t7; c7.pole_target = p7; c7.chain_count = 2; c7.pole_angle = math.radians(-90)
    def mouth_at(f):
        sc.frame_set(f); hb_ = you.pose.bones[HEAD]
        return you.matrix_world @ (hb_.head + (hb_.tail - hb_.head) * 0.25) + fwd7 * 0.1 + Vector((0, 0, -0.035))
    BT = Vector((2.95, 3.53, WZ + 0.01))                        # the paste in the bowl
    D0, D1, D2, D3 = A0 + 4, A0 + 14, A0 + 24, A0 + 33           # dip: reach down, hold in the paste, come back up
    def w_dip(f):
        if SHOT != '7a': return 0.0
        if f < D0 or f > D3: return 0.0
        if f < D1: return ease((f - D0) / (D1 - D0))
        if f <= D2: return 1.0
        return ease(1 - (f - D2) / (D3 - D2))
    for f in range(A0, A1 + 1):
        wb = 0.0 if f < B0 else (1.0 if SHOT == '7b' else ease((f - (B0 + 2)) / 10.0)); wd = w_dip(f)   # 7b opens with the brush at the mouth
        c7.influence = max(wb, wd); c7.keyframe_insert('influence', frame=f)
        if f < B0:
            dz = 0.02 * math.sin(2 * math.pi * 3.0 * (f - D1) / FPS) if D1 <= f <= D2 else 0.0   # small stir in the paste
            t7.location = BT + Vector((0.2, 0.03, 0.2 + dz))
            sc.frame_set(f); hb_ = you.pose.bones[HEAD]; hh = you.matrix_world @ hb_.head
            p7.location = BT + Vector((0.55, -0.6, 0.35)); p7.keyframe_insert('location', frame=f)
            t7.keyframe_insert('location', frame=f); continue
        mo = mouth_at(f); stroke = 0.012 * math.sin(2 * math.pi * 2.6 * (f - B0) / FPS) * (1.0 if SHOT == '7b' else min(1.0, max(0.0, (f - B0 - 10) / 6.0)))
        t7.location = mo + side7 * (0.16 + stroke) + Vector((0, 0, -0.02)); t7.keyframe_insert('location', frame=f)
        p7.location = mo + side7 * 0.7 + Vector((0, 0, -0.15)) - fwd7 * 0.1; p7.keyframe_insert('location', frame=f)
    you_fist(you, A0, A1)
    # toothbrush: in his fist; while brushing it lies level with the bristles in the mouth corner (scene 2 shot 7)
    tb = make_toothbrush('TB'); tb.rotation_mode = 'QUATERNION'
    smear = make_blob((0, 0, 0), 0.18); smear.parent = tb; smear.location = (0.178, 0, 0.012); smear.scale = (1.6, 0.9, 0.5)
    DIP = None
    if SHOT == '7a':                       # lowest hand = the dip (brush into the paste)
        hz = []
        for f in range(A0, BR0):
            sc.frame_set(f); hz.append(((you.matrix_world @ you.pose.bones[HAND].head).z, f))
        DIP = D1 + 2; print('DIP frame', DIP, 't', (DIP - 1) / FPS)
    for f in range(A0, A1 + 1):
        sc.frame_set(f)
        hp = you.matrix_world @ you.pose.bones[HAND].head; ht = you.matrix_world @ you.pose.bones[HAND].tail
        grip = hp + (ht - hp) * 0.5
        x = -side7; z = -fwd7; y = z.cross(x)
        Mm = Matrix.Translation(grip + side7 * 0.04) @ Matrix((x, y, z)).transposed().to_4x4()
        M0 = fist_matrix(you); w = 0.0 if f < B0 else (1.0 if SHOT == '7b' else ease((f - (B0 + 4)) / 8.0))
        wd = w_dip(f)
        if wd > 0:                         # brush runs from his fist down into the paste
            dd = (BT - grip).normalized(); zz = dd.cross(Vector((0, 0, 1))).normalized(); yy = zz.cross(dd)
            Md = Matrix.Translation(BT - dd * 0.178) @ Matrix((dd, yy, zz)).transposed().to_4x4()
            M0 = M0.lerp(Md, wd)
        tb.matrix_world = M0.lerp(Mm, w) if w < 1 else Mm
        tb.keyframe_insert('location', frame=f); tb.keyframe_insert('rotation_quaternion', frame=f)
    others += [tb, smear]
    if SHOT == '7a':
        smear.hide_render = True; smear.keyframe_insert('hide_render', frame=A0); smear.hide_render = False; smear.keyframe_insert('hide_render', frame=DIP + 3)
        for fc in smear.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    else:
        # brown foam at the mouth corner (on the lips, in front of the face)
        fm = make_blob((0, 0, 0), 0.22); fm.name = 'FOAM'
        con = fm.constraints.new('CHILD_OF'); con.target = you; con.subtarget = HEAD
        sc.frame_set(A0 + 20); mo = mouth_at(A0 + 20)
        con.inverse_matrix = (you.matrix_world @ you.pose.bones[HEAD].matrix).inverted()
        fm.location = mo - fwd7 * 0.015 + side7 * 0.022 + Vector((0, 0, 0.004)); fm.scale = (0.9, 0.9, 0.55)
        others.append(fm)
    faces.key(ym, A0, 'smile')
    if SHOT == '7a': faces.key(ym, BR0 + 6, 'big grin'); faces.blinks(ym, BR0 + 20, A1, FPS, base='big grin', seed=12)
    else:
        faces.key(ym, A0, 'big grin'); faces.key(ym, fr(24.6), 'blink'); faces.key(ym, fr(24.6) + 4, 'big grin')
    set_qa(grips=[[you.name, 'Right', ['TB'], A0, A1]])
    _world((0.8, 0.8, 0.8), 0.12)
    _area((3.7, 3.7, 2.6), (0, 0, 0), 1.6, 90, (1.0, 0.93, 0.85))
    _area((3.6, 2.9, 1.9), (-40, 0, 0), 0.8, 20, (1.0, 0.96, 0.9))
    _area((3.7, 4.2, 1.8), (-110, 0, 0), 0.8, 35, (0.9, 0.95, 1.0))
    if SHOT == '7a':
        def camfn(f, uu):                     # slow side slide along the toilet -> up with him as he brushes
            e = ease(uu)                        # wide enough for the whole bend (head in frame), slides round to his front
            pos = Vector((4.05, 5.3, 1.65)).lerp(Vector((3.05, 4.6, 1.62)), e)
            look = Vector((3.25, 3.53, 0.85)).lerp(Vector((3.7, 3.53, 1.5)), ease(max(0.0, (f - (BR0 - 18)) / 34.0)))
            return pos, look, 22 + 4 * e
    else:
        sc.frame_set(A0 + 20); H7 = (you.matrix_world @ you.pose.bones[HEAD].head).copy()
        def camfn(f, uu):                     # slow push-in on his face, never stops
            return (H7 + Vector((-0.3, 1.05, 0.06))).lerp(H7 + Vector((-0.18, 0.8, 0.07)), uu), H7 + Vector((0.03, 0, 0.07)), 30
    make_cam(camfn, A0, A1)

if SHOT in ('1a', '3a', '3b', '4', '5', '6'): ps1_set(setm_street)
if SHOT in ('1b', '2'): ps1_set(setm_street)
finish(OUT, F0, F1, MODE, setm, others, chars, STEP)
