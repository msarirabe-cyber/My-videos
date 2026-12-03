"""iq30 scene 11 "3 PM - LANGUAGE" (voice scene11_language_voice.mp3, 17.40 s). HARD CUTS between shots.
usage: python scene11.py -- OUT SHOT F0 F1 [MODE] [STEP]
Right sidewalk (x 3.5..9.5, top z = CURB_H), cafe tables at x 7.9. No text anywhere; mouths follow the voice.
1  (0.00-3.90) FOCUS people failing to talk. Red circles his hands hunting for a word (talk_explain_b), gives up,
   shrugs (shrug); green scratches his head (comb_hair). Slow lateral slide from the road side.
2a (3.90-6.60) FOCUS the speaker's mouth. Red says the nonsense phrase proudly (lip-sync to 4.98-7.18), chin up,
   smiling. Slow push-in on his face.
2b (6.60-7.60) FOCUS the listener: green nods gravely (2 nods). Slow arc over red's shoulder.
3  (7.60-10.00) FOCUS everyone agreeing: a circle of five nodding hard, two thumbs-up (buy_handover reach + thumb
   pose), a high-five (high_five arm) on "agrees" ~9.0. Camera cranes up and back to overhead.
4  (10.00-13.70) FOCUS the conversations: two pairs at high cafe tables babbling (talk_explain / talk_explain_b,
   mouths on the babble); the waiter walks up with a tray at his side and joins in. Lateral dolly along the tables.
5  (13.70-17.40) FOCUS the warm moment: two strangers meet mid-babble; grey's phone slips from his hand and lands
   face-down (forgotten); a warm two-hand handshake (shake_hands_2); navy hands grey his cap. Slow push-in to the
   last frame (voice ends 16.20). (Hug replaced by the handshake + cap: no CMU hug clip - approved.)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s10lib import *
import s10lib
args = sys.argv[sys.argv.index('--') + 1:]; print('BUILD', os.path.getmtime(__file__))
OUT, SHOT, F0, F1 = args[0], args[1], int(args[2]), int(args[3]); MODE = args[4] if len(args) > 4 else 'ps1'; STEP = int(args[5]) if len(args) > 5 else 1
S11 = {'1': (0.00, 3.90), '2a': (3.90, 6.60), '2b': (6.60, 7.60), '3': (7.60, 10.00), '4': (10.00, 13.70), '5': (13.70, 17.40)}
A0, A1 = shot_range(S11, SHOT, '5'); NF = A1 - A0 + 1
VOICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scene11_language_voice.mp3')
PH0 = 4.98                                       # the nonsense phrase in the voice: 4.98-7.18 (babble source)
sc = new_scene(A0, A1)
st, bld = build_street11(); tables, cafe = build_cafe(); setm = st + bld + cafe
from build import sun as _sun, world as _world
_world((0.62, 0.72, 0.9), 0.9); _sun((48, 0, 140), 3.2, (1.0, 0.94, 0.84))
others, chars = [], []
Z = CURB_H
def babble(ms, f_a, f_b, off=0.0, base='neutral', half='talk half', full='talk'):
    """mouth on the nonsense phrase, looped (the phrase is 2.2 s), starting `off` s into it."""
    f = f_a; t = off
    while f <= f_b:
        n = min(f_b - f + 1, int((2.15 - t) * FPS))
        if n <= 2: t = 0.0; continue
        lipsync(ms, VOICE, f, f + n - 1, PH0 + t, base, half, full); f += n; t = 0.0
def heading_to(p, q):
    d = Vector(q) - Vector(p); return math.degrees(math.atan2(d.x, -d.y))

if SHOT in ('1', '2a', '2b'):
    RP, GP = (6.2, -14.53), (6.2, -13.42)
    if SHOT == '1':
        red = Actor('talker_red', [dict(clip='talk_explain_b', start=0.7, end=3.0), dict(clip='shrug', start=0.45, end=1.6, blend=0.3),
                                   dict(clip='idle_standing', start=1.0, end=2.6, blend=0.3)], A0, RP, 180, Z)
        grn = Actor('talker_green', [dict(clip='comb_hair', start=0.5, end=3.3), dict(clip='idle_standing', start=0.5, end=2.7, blend=0.4)], A0, GP, 0, Z)
        red.solve(); grn.solve()
        for f in (A0, A1): finger_pose(red.a, 'Right', f, {'Index': 15, 'Middle': 20, 'Ring': 25, 'Pinky': 30, 'Thumb': 8}); finger_pose(red.a, 'Left', f, {'Index': 15, 'Middle': 20, 'Ring': 25, 'Pinky': 30, 'Thumb': 8})
        for f in (A0, A1): finger_pose(grn.a, 'Right', f, {'Index': 35, 'Middle': 40, 'Ring': 45, 'Pinky': 50, 'Thumb': 15})
        # red tries to talk: weak half-open mouth on the babble, then gives up (shrug, neutral)
        babble(red.ms, A0 + 4, fr(2.3), 0.3, 'neutral', 'talk half', 'talk half')
        faces.key(red.ms, fr(2.5), 'sad'); faces.key(red.ms, fr(3.3), 'neutral')
        faces.key(grn.ms, A0, 'scared'); faces.blinks(grn.ms, A0, A1, FPS, base='scared', seed=2)
        def camfn(f, uu):
            e = ease(uu); y = -14.25 + 0.45 * e
            return Vector((3.9, y, 1.62)), Vector((6.2, y + 0.22, 1.5)), 27
    elif SHOT == '2a':
        red = Actor('talker_red', [dict(clip='idle_standing', start=0.3, end=0.3 + NF / FPS + 0.2)], A0, RP, 180, Z)
        red.tilt(fr(4.5), A1 + 4, -12, 10); red.solve()
        grn = Actor('talker_green', [dict(clip='idle_standing', start=0.2, end=0.2 + NF / FPS + 0.2)], A0, GP, 0, Z); grn.solve()
        faces.key(red.ms, A0, 'smile')
        lipsync(red.ms, VOICE, fr(4.98) - 1, A1, 4.98 - 1 / FPS, 'smile', 'talk half', 'smile talk')
        faces.key(grn.ms, A0, 'neutral'); faces.blinks(grn.ms, A0, A1, FPS, seed=3)
        hd_ = red.P()[:, red.res.T.map['Head']]; H = Vector(hd_.mean(0))   # his real head (steady), not the root spot
        def camfn(f, uu):
            e = ease(uu); h = H.lerp(Vector(hd_[min(f, A1) - A0]), 0.5)
            return Vector((H.x - 0.62, H.y + 1.05, H.z - 0.08)).lerp(Vector((H.x - 0.46, H.y + 0.8, H.z - 0.06)), e), h + Vector((0, 0, -0.05)), 38 + 8 * e
    else:
        red = Actor('talker_red', [dict(clip='idle_standing', start=1.0, end=1.0 + NF / FPS + 0.2)], A0, RP, 180, Z)
        red.tilt(A0 - 10, A1 + 4, -12, 1); red.solve()
        grn = Actor('talker_green', [dict(clip='idle_standing', start=0.4, end=0.4 + NF / FPS + 0.2)], A0, GP, 0, Z)
        grn.nod(A0 + 2, 2, 11, 0.45); grn.solve()
        lipsync(red.ms, VOICE, A0, A1, 6.6, 'smile', 'talk half', 'smile talk')
        faces.key(grn.ms, A0, 'neutral')
        H = Vector((GP[0], GP[1], Z + 1.6))
        def camfn(f, uu):
            e = ease(uu)                                         # over red's right shoulder, slow slide in
            p = Vector((6.68 - 0.14 * e, -15.35 + 0.12 * e, Z + 1.66))
            return p, H + Vector((0.05, 0, -0.1)), 40
    chars += red.ms + red.ex + grn.ms + grn.ex
    make_cam(camfn, A0, A1)

if SHOT == '3':
    C = Vector((6.3, -22.0, Z)); R = 0.78
    # camera on the shop side (+X) looks between the two near people (36, 324 deg); red + blue stand on the far side
    # facing us, so the high-five reads; green's thumbs-up at 252 is side-on
    who = [('talker_red', 180), ('circle_blue', 108), ('talker_green', 252), ('circle_dark', 36), ('circle_yellow', 324)]
    PART = {'talker_red': 108, 'circle_blue': 180}
    T_HI = fr(9.0); acts = {}
    for role, ang in who:
        a = math.radians(ang); p = (C.x + R * math.cos(a), C.y + R * math.sin(a))
        hd = heading_to(p, C.xy)
        if role in PART:                            # red and blue turn partly toward each other for the high-five
            b_ = math.radians(PART[role]); q_ = Vector((C.x + R * math.cos(b_), C.y + R * math.sin(b_)))
            hd = heading_to(p, C.xy.lerp(q_, 0.55))
        items = [dict(clip='idle_standing', start=0.2 + ang / 450.0, end=0.2 + ang / 450.0 + NF / FPS + 0.3)]
        if role in ('talker_red', 'circle_blue'):  # arm up for the high five, peak on "agrees"
            lead = (T_HI - A0) / FPS - 0.85
            items = [dict(clip='idle_standing', start=0.5, end=0.5 + lead + 0.3), dict(clip='high_five', start=0.5, end=1.25, blend=0.3),
                     dict(clip='idle_standing', start=10.6, end=12.6, blend=0.35)]
        if role in ('talker_green', 'circle_dark'):  # thumbs-up toward the circle
            items = [dict(clip='idle_standing', start=0.5, end=1.0), dict(clip='buy_handover', start=2.3, end=3.6, blend=0.35),
                     dict(clip='idle_standing', start=11.0, end=12.5, blend=0.35)]
        acts[role] = Actor(role, items, A0, p, hd, Z)
    rd, bl = acts['talker_red'], acts['circle_blue']
    # the two right palms meet on "agrees"
    pk = min(range(T_HI - 8, T_HI + 8), key=lambda f: -(rd.wrist('Right', f)[2] + bl.wrist('Right', f)[2]))
    M_ = (Vector(rd.shoulder('Right', pk)) + Vector(bl.shoulder('Right', pk))) / 2 + Vector((0, 0, 0.42))
    for ac, other in ((rd, bl), (bl, rd)):
        d = Vector(other.shoulder('Right', pk)) - Vector(ac.shoulder('Right', pk)); d.z = 0; d.normalize()
        ac.reach('Right', pk - 2, pk + 2, np.array(M_ - d * 0.085), tuple(d + Vector((0, 0, 1.6))), tuple(d), 6)
    for role, ac in acts.items():
        if role not in ('talker_red', 'circle_blue'): ac.nod(A0 + 4 + (hash(role) % 5) * 2, 3, 12, 0.42)
        else: ac.nod(A0 + 3, 2, 10, 0.42)
    for role in ('talker_green', 'circle_dark'):
        ac = acts[role]; T_ = ac.res.T
        f_up = max(range(A0, A0 + 40), key=lambda f: ac.wrist('Right', f)[2])
        hdv = ac.P()[0, T_.map['LeftUpLeg']] - ac.P()[0, T_.map['RightUpLeg']]; fwd = np.cross([0, 0, 1], hdv); fwd /= np.linalg.norm(fwd)
        ac.orient('Right', f_up - 4, f_up + 14, tuple(fwd + np.array([0, 0, 0.2])), tuple(np.cross(fwd, [0, 0, -1])), 5)
        ac.tup = f_up
    for ac in acts.values(): ac.solve()
    for role in ('talker_green', 'circle_dark'):
        ac = acts[role]; finger_pose(ac.a, 'Right', A0, {'Index': 20, 'Middle': 25, 'Ring': 30, 'Pinky': 35, 'Thumb': 8})
        for f in (ac.tup - 5, ac.tup + 14): finger_pose(ac.a, 'Right', f, {'Index': 95, 'Middle': 100, 'Ring': 100, 'Pinky': 100, 'Thumb': 0})
        finger_pose(ac.a, 'Right', ac.tup + 22, {'Index': 20, 'Middle': 25, 'Ring': 30, 'Pinky': 35, 'Thumb': 8})
    for ac in (rd, bl):
        for f in (A0, pk - 5, pk + 5, A1): finger_pose(ac.a, 'Right', f, {'Index': 8, 'Middle': 8, 'Ring': 10, 'Pinky': 12, 'Thumb': 5})
    set_qa(contacts=[[x.a.name, m.name] for x, y in ((rd, bl), (bl, rd)) for m in y.ms + y.ex])   # palms meet (high-five)
    set_near([[rd.a.name, bl.a.name, pk - 10, pk + 10]])
    for i, (role, ac) in enumerate(acts.items()):
        faces.key(ac.ms, A0, 'smile'); faces.blinks(ac.ms, A0, A1, FPS, base='smile', seed=40 + i)
        chars += ac.ms + ac.ex
    faces.key(rd.ms, pk - 2, 'big grin'); faces.key(bl.ms, pk - 2, 'big grin')
    def camfn(f, uu):
        e1 = ease(min(1.0, uu / 0.6)); e2 = ease(max(0.0, (uu - 0.55) / 0.45))   # slow push, then crane up after the high-five
        # from the shop side, square to the red-blue pair so the high-five reads; then crane up to overhead
        pos = (C + Vector((2.3, -0.2, 1.95))).lerp(C + Vector((1.95, -0.12, 2.25)), e1).lerp(C + Vector((1.15, -0.05, 3.7)), e2)
        return pos, C + Vector((0.05, 0.05, 1.2 - 0.6 * e2)), 26 - 2 * e2
    make_cam(camfn, A0, A1)

if SHOT == '4':
    T1, T2 = CAFE_TABLES[1], CAFE_TABLES[2]
    pairs = [('cafe_brown', (T1[0], T1[1] - 0.74), 180, 'talk_explain', 2.0), ('cafe_teal', (T1[0], T1[1] + 0.74), 0, 'talk_explain_b', 4.5),
             ('cafe_maroon', (T2[0], T2[1] - 0.83), 180, 'talk_explain_b', 9.6), ('cafe_purple', (T2[0], T2[1] + 0.74), 0, 'talk_explain', 6.0)]
    acts = []
    for i, (role, p, hd, clip, s0) in enumerate(pairs):
        ac = Actor(role, [dict(clip=clip, start=s0, end=s0 + NF / FPS + 0.2)], A0, p, hd, Z)
        ac.nod(A0 + 12 + i * 9, 2, 6, 0.5); ac.solve(); acts.append(ac); chars += ac.ms + ac.ex
        # babble: the pair takes turns (A talks while B listens, then swap); listeners smile and blink
        talk_first = i % 2 == 0
        for k, (fa, fb) in enumerate(((A0, A0 + 40), (A0 + 41, A0 + 80), (A0 + 81, A1))):
            if (k % 2 == 0) == talk_first: babble(ac.ms, fa, fb, 0.4 * i, 'smile', 'talk half', 'smile talk')
            else: faces.key(ac.ms, fa, 'smile'); faces.key(ac.ms, fa + 14, 'blink'); faces.key(ac.ms, fa + 18, 'smile')
    # waiter: walks in from the curb carrying a tray at his side (left hand on the rim), stops at table 2, joins in
    wa_at = (5.98, -0.42)              # strolls along the sidewalk up to table 2's road-side edge (~7.2, 1.45)
    a, ms, ex, res = person_travel('waiter', [dict(clip='walk', start=1.2, end=2.5), dict(clip='talk_explain', start=11.0, end=13.6, blend=0.45)],
                                   A0, wa_at, (1.05, 2.0), A0 + 2, A0 + 30, Z)
    settle(a, ms, res, Z); upright(a, range(res.frames[0], res.frames[1] + 1)); smooth_upper(a); free_fingers(a, A0)
    sc.frame_set(A1); print('WAITER', [tuple(round(v, 2) for v in res.hips[k]) for k in (0, 30, len(res.hips) - 1)])
    # empty tray tucked flat against his thigh under his open left hand (palm on its face, fingers straight)
    tray = P.make_tray('TRAY'); tp = [tray]; attach(tray, a, 'Left', A0, in_hand(a, 'Left', A0, (0.0, 0.09, -0.028), 0, 180)); others += tp   # flat underside to the palm, lip toward the leg
    for f in range(A0, A1 + 1, 6): finger_pose(a, 'Left', f, {'Index': 4, 'Middle': 4, 'Ring': 5, 'Pinky': 6, 'Thumb': 3})
    finger_pose(a, 'Left', A1, {'Index': 4, 'Middle': 4, 'Ring': 5, 'Pinky': 6, 'Thumb': 3})
    seat(tray, tp, a, 'Left', A0, A1, sigma=0.5, passes=6)
    set_qa(grips=[[a.name, 'Left', [o.name for o in tp], A0, A1]])
    faces.key(ms, A0, 'smile'); babble(ms, fr(12.4), A1, 1.0, 'smile', 'talk half', 'smile talk'); chars += ms + ex
    def camfn(f, uu):
        e = ease(uu); y = -3.2 + 4.4 * e                     # dolly from pair 1, following the waiter to pair 2
        return Vector((4.3, y, Z + 1.52)), Vector((7.6, y + 0.5, Z + 1.18)), 28
    make_cam(camfn, A0, A1)

if SHOT == '5':
    GPOS, NPOS = (6.3, -10.05), (6.3, -8.95)     # in front of the plain shop (no posters)
    # shake (clip 0.7-2.5), then the clip's own lowering of the hands (6.2-7.2), then calm standing
    gr = Actor('stranger_grey', [dict(clip='idle_standing', start=0.5, end=0.9), dict(clip='shake_hands_2', start=0.7, end=2.5, blend=0.3),
                                 dict(clip='shake_hands_2', start=6.2, end=7.2, blend=0.4), dict(clip='idle_standing', start=11.0, end=12.0, blend=0.4)], A0, GPOS, 180, Z)
    nv = Actor('stranger_navy', [dict(clip='idle_standing', start=1.0, end=1.45), dict(clip='shake_hands_2', start=0.75, end=2.55, blend=0.3),
                                 dict(clip='shake_hands_2', start=6.2, end=7.2, blend=0.4), dict(clip='idle_standing', start=12.0, end=13.0, blend=0.4)], A0, NPOS, 0, Z)
    # handshake: right palms together, thumbs up, fingers round the other's hand
    def nearest(lo, hi):
        return min(range(lo, hi), key=lambda f: ((gr.wrist('Right', f) - nv.wrist('Right', f)) ** 2).sum())
    SH = nearest(A0 + 8, A0 + 30); print('SHAKE', SH)
    SH0, SH1 = SH, min(A1 - 8, fr(15.55))
    MS = (Vector(gr.wrist('Right', SH)) + Vector(nv.wrist('Right', SH))) / 2
    MS.x = (GPOS[0] + NPOS[0]) / 2 + 0.02; MS.y = (GPOS[1] + NPOS[1]) / 2
    gr.reach('Right', SH0, SH1, np.array(MS + Vector((0.025, -0.075, 0))), (0, 1.0, 0.05), (-1.0, 0, 0), 6)
    nv.reach('Right', SH0, SH1, np.array(MS + Vector((-0.025, 0.075, 0))), (0, -1.0, 0.05), (1.0, 0, 0), 6)
    # cap: navy's left hand -> grey's right hand right after the shake
    CAPF = SH1 + 6
    MC = MS + Vector((0.0, 0.0, 0.03))
    NT = np.tile(np.array(MC + Vector((0.0, 0.10, 0.02))), (len(nv.res.M), 1))   # brings the cap in from ABOVE grey's palm and sets it down
    for k, f in enumerate(range(nv.f0, nv.f0 + len(NT))): NT[k, 2] += 0.09 * (1 - ease(min(1.0, max(0.0, f - (CAPF - 6)) / 6.0)))
    nv.reach('Left', CAPF - 9, CAPF + 1, NT, (0, -1.0, 0.0), (0, 0, -1.0), 6)
    nv.reach('Left', CAPF + 2, CAPF + 8, np.array(MC + Vector((0.0, 0.13, 0.14))), (0, -1.0, 0.0), (0, 0, -1.0), 3)   # open hand eases up off the crown as it slides out
    nv.reach('Left', CAPF + 8, CAPF + 11, np.array(MC + Vector((0.0, 0.11, 0.18))), (0, -1.0, 0.3), (0, 0, -1.0), 5)   # lets go: hand lifts off the cap
    nv.solve()
    cap = [P.make_cap('CAP_%d' % i, (0.32, 0.26, 0.2)) for i in range(2)]
    COFF = (0.0, 0.085, -0.035)
    attach(cap[0][0], nv.a, 'Left', A0, in_hand(nv.a, 'Left', A0, COFF, 0, 180))
    grip34.autogrip(nv.a, 'Left', cap[0][1], list(range(A0, CAPF, 3)) + [CAPF - 1])
    seat(cap[0][0], cap[0][1], nv.a, 'Left', A0, CAPF, sigma=0.5, passes=6)      # seated up to the hand-off, THEN copied
    sc.frame_set(CAPF); bpy.context.view_layer.update(); Wc = cap[0][0].matrix_world.copy()
    cv = [cap[0][0].matrix_world @ v.co for v in cap[0][0].data.vertices]
    cc = sum(cv, Vector()) / len(cv); cbot = min(v.z for v in cv)
    # grey's right hand comes in palm-UP under the (hollow) cap and navy sets it down into it
    GT = np.tile(np.array((cc.x, cc.y - 0.12, cbot + 0.0085)), (len(gr.res.M), 1))   # cap sits out on his fingers, rim clear of the wrist
    for k, f in enumerate(range(gr.f0, gr.f0 + len(GT))):
        if f < CAPF: GT[k, 2] -= 0.05 * (1 - ease(max(0.0, f - (CAPF - 2)) / 2.0))          # comes up from below the rim, meets it at the hand-off frame
        else: GT[k] += np.array((0, -0.09 * ease(max(0.0, f - CAPF - 2) / 5.0), -0.06 * ease((f - CAPF) / 3.0)))   # straight down out of navy's fingers first, then away          # then draws the cap out from under navy's open hand
    gr.reach('Right', CAPF - 7, CAPF + 7, GT, (0, 1.0, 0.0), (0, 0, 1.0), 5)
    WLg = np.array([gr.wrist('Left', f) for f in range(gr.f0, gr.f0 + len(gr.res.M))]); WLg[:, 0] -= 0.10   # his other hand stays out to his side, clear of the cap
    gr.reach('Left', CAPF + 2, A1 + 10, WLg, None, None, 8)
    gr.orient('Right', CAPF + 5, A1 + 10, (0, 1.0, 0.0), (0, 0, 1.0), 10)   # keeps the cap on his upturned palm as the arm lowers
    gr.solve(); sc.frame_set(CAPF); bpy.context.view_layer.update()
    show(cap[0][1], A0, CAPF); show(cap[1][1], CAPF); others += cap[0][1] + cap[1][1]
    # phone: slips out of grey's right hand as it rises for the shake, lands face-down by his feet
    ph = [P.make_phone('PHONE_%d' % i) for i in range(2)]
    attach(ph[0][0], gr.a, 'Right', A0, in_hand(gr.a, 'Right', A0, (0.0, 0.08, -0.025), 0))
    SR = max(A0 + 2, SH0 - 9)
    grip34.autogrip(gr.a, 'Right', ph[0][1], list(range(A0, SR + 1)))
    seat(ph[0][0], ph[0][1], gr.a, 'Right', A0, SR, sigma=0.25, passes=8)        # fitted up to the slip frame, THEN the falling copy starts there
    sc.frame_set(SR); bpy.context.view_layer.update(); W0 = ph[0][0].matrix_world.copy(); p0 = W0.translation.copy()
    land = Vector((p0.x + 0.05, p0.y + 0.12, Z + 0.004)); nf = 8
    e0 = W0.to_euler()
    for i in range(nf + 1):
        t_ = i / nf; pos = p0.lerp(land, t_); pos.z = p0.z + (land.z - p0.z) * t_ * t_
        key_obj(ph[1][0], SR + i, pos, (e0.x + (math.pi - e0.x) * t_, e0.y * (1 - t_), e0.z))   # turns over: screen down
    key_obj(ph[1][0], SR + nf + 2, land + Vector((0, 0, 0.012)), (math.pi, 0, e0.z)); key_obj(ph[1][0], SR + nf + 4, land, (math.pi, 0, e0.z))
    show(ph[0][1], A0, SR); show(ph[1][1], SR); others += ph[0][1] + ph[1][1]
    for f in (CAPF - 3, CAPF, A1): finger_pose(gr.a, 'Right', f, {'Index': 6, 'Middle': 7, 'Ring': 8, 'Pinky': 10, 'Thumb': 5})   # flat open palm under the cap
    grip34.autogrip(gr.a, 'Right', nv.ms, list(range(SH0, SH1 + 1, 3)) + [SH1])
    grip34.autogrip(nv.a, 'Right', gr.ms, list(range(SH0, SH1 + 1, 3)) + [SH1])
    for f in (SR + 1, SH0 - 4): finger_pose(gr.a, 'Right', f, {'Index': 15, 'Middle': 18, 'Ring': 22, 'Pinky': 26, 'Thumb': 8})
    for f in (SH1 + 2, CAPF - 3): finger_pose(nv.a, 'Right', f, {'Index': 20, 'Middle': 25, 'Ring': 30, 'Pinky': 35, 'Thumb': 8})
    finger_pose(nv.a, 'Left', CAPF + 1, {'Index': 0, 'Middle': 0, 'Ring': 0, 'Pinky': 0, 'Thumb': 0})   # lets go: fingers open wide
    for f in (CAPF + 9, A1): finger_pose(nv.a, 'Left', f, {'Index': 20, 'Middle': 25, 'Ring': 30, 'Pinky': 35, 'Thumb': 8})
    seat(cap[0][0], cap[0][1], nv.a, 'Left', CAPF - 8, CAPF - 1, sigma=0.5, passes=3, avoid=[gr.a])   # grey's incoming hand stays outside navy's cap
    sc.frame_set(CAPF); cap[0][0].hide_viewport = False; bpy.context.view_layer.update()   # navy's copy is hidden from CAPF: unhide to get its real pose
    Wc = cap[0][0].matrix_world.copy(); sc.frame_set(CAPF)   # read once everything else is final
    take(cap[1][0], gr.a, 'Right', CAPF, Wc, s10lib._mn(gr.a, 'Right', CAPF).inverted() @ Wc)   # stays as navy set it; seat() settles it onto the palm
    seat(cap[1][0], cap[1][1], gr.a, 'Right', CAPF, A1, sigma=0.5, passes=6, avoid=[nv.a])
    set_near([[gr.a.name, nv.a.name, SH0 - 6, CAPF + 12]])   # handshake + cap: arms reach across
    set_qa(grips=[[gr.a.name, 'Right', [o.name for o in ph[0][1]], A0, SR - 1], [nv.a.name, 'Left', [o.name for o in cap[0][1]], A0, CAPF - 1],
                  [gr.a.name, 'Right', [o.name for o in cap[1][1]], CAPF, A1]], contacts=[[x.a.name, m.name] for x, y in ((gr, nv), (nv, gr)) for m in y.ms + y.ex])   # handshake
    # mid-babble when we join them, then warm smiles; grins at the cap
    babble(gr.ms, A0, A0 + 14, 0.2, 'smile', 'talk half', 'smile talk'); babble(nv.ms, A0 + 15, SH0 + 8, 1.1, 'smile', 'talk half', 'smile talk')
    faces.key(gr.ms, A0 + 16, 'smile'); faces.key(gr.ms, CAPF + 3, 'big grin'); faces.key(nv.ms, CAPF + 5, 'big grin')
    chars += gr.ms + gr.ex + nv.ms + nv.ex
    def camfn(f, uu):
        e = ease(uu)
        pos = Vector((8.1, -9.42, Z + 1.3)).lerp(Vector((7.75, -9.42, Z + 1.42)), e)     # shop side: grey's phone hand + navy's cap hand face us
        look = Vector((6.3, -9.7, Z + 0.98)).lerp(MS + Vector((0, 0, 0.12)), ease(min(1, uu * 1.7)))   # low first: the phone drop
        return pos, look, 21 + 11 * e
    make_cam(camfn, A0, A1)

ps1_set(st + bld)
finish(OUT, F0, F1, MODE, [], others + cafe, chars, STEP)
