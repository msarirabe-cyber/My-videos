"""iq30 scene 14 "NIGHT" (voice scene14_night_voice.mp3, 17.00 s). HARD CUTS between shots.
usage: python scene14.py -- OUT SHOT F0 F1 [MODE] [STEP]
Night street = scenes 10-11 street + a grass verge on the right sidewalk (x 3.6-6.2). Blue moonlight + rim, warm/green
glow sticks on the ground. No text anywhere; the nonsense phrase (voice 5.50-7.46) is only lip-synced, never written.
1a (0.00-2.30) FOCUS the dark planet: PS1 Earth with no city lights in space, push-in until the clouds fill the frame.
1b (2.30-3.40) FOCUS the dark street: continuing the dive, the camera drops from high above the dark street onto the
   people sitting in the dark (crane down).
2  (3.40-7.60) FOCUS the diners: people sitting on the grass / road with salad bowls; two eat with their fingers
   (sit_ground hand-to-mouth), two pairs say the phrase to each other (lip-sync 5.50-7.46) and nod. Lateral dolly.
3  (7.60-11.00) FOCUS the peace: people lying on the grass looking up (lie_back_get_up start, slowed); a shooting star
   at ~9.6. Slow crane up.
4a (11.00-13.90) FOCUS the two men: they argue (argue), then shake hands (shake_hands_2) and grin; beside them a friend
   rests his hand on his friend's shoulder. Slow slide around them.
4b (13.90-17.00) FOCUS the faces: three sitting friends, soft smiles, slow nods/sway, slow blinks. Slow push-in on the
   middle face to the last frame (voice ends 15.94)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s14lib import *
import s10lib, s14lib
args = sys.argv[sys.argv.index('--') + 1:]
OUT, SHOT, F0, F1 = args[0], args[1], int(args[2]), int(args[3]); MODE = args[4] if len(args) > 4 else 'ps1'; STEP = int(args[5]) if len(args) > 5 else 1
S14 = {'1a': (0.00, 2.30), '1b': (2.30, 3.40), '2': (3.40, 7.60), '3': (7.60, 11.00), '4a': (11.00, 13.90), '4b': (13.90, 17.00)}
A0, A1 = shot_range(S14, SHOT, '4b'); NF = A1 - A0 + 1
VOICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scene14_night_voice.mp3')
sc = new_scene(A0, A1)
others, chars, setm = [], [], []
GZ = GRASS_Z

def fwd_of(h): a = math.radians(h); return Vector((math.sin(a), -math.cos(a), 0))
def heading_to(p, q):
    d = Vector(q) - Vector(p); return math.degrees(math.atan2(d.x, -d.y))

def sitter(role, p, h, z, start, extra=None, seed=0):
    items = [dict(clip='sit_ground', start=start, end=start + NF / FPS + 0.3)]
    ac = Actor(role, items, A0, p, h, z, mask=False)
    seat_ground(ac, z)
    return ac

if SHOT == '1a':
    w = bpy.data.worlds.new('space'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
    e = S1215.make_earth('EARTH', 6.0)
    cm_ = bpy.data.materials['EARTH_clouds_m']; cm_.surface_render_method = 'BLENDED'   # clean cloud edges (hashed alpha = speckle at 1 sample)
    e.rotation_euler = (math.radians(20), 0, math.radians(-100))
    e.keyframe_insert('rotation_euler', frame=A0); e.rotation_euler.z += math.radians(4); e.keyframe_insert('rotation_euler', frame=A1)
    for fc in e.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    S1215.starfield()
    S1215.sun_light((-78, 0, 35), 3.0, (0.7, 0.82, 1.0), 'BACKSUN'); S1215.sun_light((80, 0, 15), 0.35, (0.45, 0.55, 1.0), 'FILL')   # moonlight from behind the camera: the night side reads, no city lights
    others += [o for o in sc.objects if o.type == 'MESH']
    def camfn(f, uu):
        e_ = 1 - (1 - uu) ** 2.0                                   # starts moving at once, lands soft on the clouds
        d = 24.0 + (7.1 - 24.0) * e_                              # distance from the centre: 24 -> just above the clouds
        dirv = Vector((0, -1, 0.17)).normalized().lerp(Vector((0.25, -1, 0.45)).normalized(), e_).normalized()
        pos = dirv * d
        look = Vector((0, 0, 0)).lerp(pos * 0.9 + Vector((0.6, 0, -0.9)), e_ ** 2)
        return pos, look, 50 - 10 * e_
    make_cam(camfn, A0, A1)

def crowd():
    """the diners (shots 1b and 2): grass row x 4.75 facing the road (-X), two on the road at x 2.25."""
    acts = {}
    XG, XR = 4.75, 3.05
    spec = [('night_purple', (XG + 0.1, -3.3), -95, GZ, 5.8, 'eat'), ('night_black', (XG, -1.95), -80, GZ, 5.85, 'eat'),
            ('night_red', (XG, -0.62), -140, GZ, 2.0, 'talk_a'), ('night_blue', (XG, 1.12), -40, GZ, 3.1, 'talk_b'),
            ('night_green', (XG, 2.3), -140, GZ, 2.6, 'talk_a'), ('night_navy', (XG, 4.02), -40, GZ, 4.1, 'talk_b'),
            ('night_dark', (XR, 6.2), -90, 0.0, 3.6, 'calm'), ('night_teal', (XR, 7.6), -80, 0.0, 1.9, 'calm')]
    for role, p, h, z, st, kind in spec:
        ac = sitter(role, p, h, z, st); ac.kind = kind; ac.h = h; ac.z = z; ac.p = p; acts[role] = ac
    return acts

if SHOT in ('1b', '2'):
    st, bld = build_night_street(); setm = st + bld; night_light()
    acts = crowd()
    T_TALK0, T_SPLIT, T_TALK1 = fr(5.50), fr(6.48), fr(7.46)
    for k, (role, ac) in enumerate(acts.items()):
        f = fwd_of(ac.h); right = Vector((f.y, -f.x, 0))
        sc.frame_set(A0); bpy.context.view_layer.update()
        hp = ac.P()[0, ac.res.T.map['Hips']]
        BP = Vector((hp[0], hp[1], 0)) + f * 0.38 + right * 0.36       # beside his right thigh
        bl = bowl('BOWL_%s' % role, (BP.x, BP.y, ac.z), k * 0.7); others += bl
        if ac.kind == 'eat' and SHOT == '2':
            # pick a bite out of the bowl, then the clip brings the hand up to the mouth
            fpick = A0 + 20 + (3 if ac.p[1] > -2.5 else 0)
            tgt = np.array((BP.x, BP.y, ac.z + 0.075))
            ac.reach('Right', fpick - 3, fpick + 3, tgt, None, None, 8); ac.fpick = fpick
        if ac.kind in ('talk_a', 'talk_b'): ac.nod(A0 + 30 + k * 7, 1, 7, 0.7)
        if ac.kind == 'talk_b': ac.nod(T_SPLIT - 14, 2, 9, 0.45)
        if ac.kind == 'talk_a': ac.nod(T_TALK1 + 2, 2, 9, 0.45)
        ac.solve(); chars += ac.ms + ac.ex
        if ac.kind == 'eat' and SHOT == '2':
            c, parts = bite('BITE_%s' % role); others += parts
            attach(c, ac.a, 'Right', ac.fpick, in_hand(ac.a, 'Right', ac.fpick, pinch_off(ac.a, 'Right', ac.fpick), 0))
            grip34.autogrip(ac.a, 'Right', parts, list(range(ac.fpick, ac.fpick + 12)) + list(range(ac.fpick + 12, ac.fpick + 44, 3)))
            snug(c, parts, ac.ms, ac.wrist('Right', ac.fpick + 6), ac.fpick + 6)   # rest it ON the fingers
            grip34.autogrip(ac.a, 'Right', parts, list(range(ac.fpick, ac.fpick + 12)) + list(range(ac.fpick + 12, ac.fpick + 44, 3)))   # re-close the fingers on it
            set_qa(contacts=[[ac.a.name, o.name] for o in bl])          # the picking hand touches its own bowl
            # the bite is eaten when the hand reaches the mouth
            hz = [ac.wrist('Right', f)[2] for f in range(ac.fpick, A1)]
            fm = ac.fpick + int(np.argmax(hz)); show(parts, ac.fpick, fm); ac.fmouth = fm
            faces.key(ac.ms, A0, 'smile')
            for j in range(4): faces.key(ac.ms, fm + j * 6, 'talk half'); faces.key(ac.ms, fm + j * 6 + 3, 'smile')
            set_qa(grips=[[ac.a.name, 'Right', [o.name for o in parts], ac.fpick, fm - 1]])
            faces.blinks(ac.ms, A0, A1, FPS, base='smile', seed=k, skip=[(fm - 2, fm + 26)])
        elif ac.kind == 'talk_a':
            faces.key(ac.ms, A0, 'smile'); lipsync(ac.ms, VOICE, T_TALK0, T_SPLIT, 5.50, 'smile', 'talk half', 'smile talk')
            faces.blinks(ac.ms, A0, A1, FPS, base='smile', seed=k, skip=[(T_TALK0 - 2, T_SPLIT + 2)])
        elif ac.kind == 'talk_b':
            faces.key(ac.ms, A0, 'smile'); lipsync(ac.ms, VOICE, T_SPLIT + 1, T_TALK1, (T_SPLIT + 1 - 1) / FPS, 'smile', 'talk half', 'smile talk')
            faces.blinks(ac.ms, A0, A1, FPS, base='smile', seed=k, skip=[(T_SPLIT - 2, T_TALK1 + 2)])
        else:
            faces.key(ac.ms, A0, 'smile'); faces.blinks(ac.ms, A0, A1, FPS, base='smile', seed=k)
    for i, (p, rz, c) in enumerate((((4.05, -2.55), 0.4, (0.3, 1.0, 0.35)), ((4.0, 0.3), 1.2, (1.0, 0.55, 0.2)),
                                    ((4.05, 3.1), 2.1, (0.3, 1.0, 0.35)), ((2.4, 6.9), 0.8, (1.0, 0.55, 0.2)))):
        g = glow('GLOW_%d' % i, (p[0], p[1], GZ if p[0] > 3.6 else 0.0), rz, c); others.append(g)
    if SHOT == '1b':
        def camfn(f, uu):
            e_ = 1 - (1 - uu) ** 1.8
            pos = Vector((1.6, -9.5, 38.0)).lerp(Vector((1.4, -6.0, 3.2)), e_)
            look = Vector((3.8, -1.0, 0.0)).lerp(Vector((3.9, -0.8, 0.6)), e_)
            return pos, look, 30
    else:
        def camfn(f, uu):
            # lateral dolly along the row: the eaters, then it settles on the red/blue pair for the phrase (5.5-7.46)
            k = ease(min(1.0, (f - A0) / 46.0)); c = max(0.0, f - (A0 + 46)) / 54.0
            y = -3.0 + 2.8 * k + 0.3 * c                                # ends centred between red (-0.62) and blue (1.12)
            return Vector((2.15 + 0.65 * k, y - 0.5 + 0.5 * k, 1.05 - 0.1 * k)), Vector((4.7, y + 0.2 + 0.05 * k, 0.6 + 0.15 * k)), 24 + 1.5 * k
    make_cam(camfn, A0, A1)

if SHOT == '3':
    st, bld = build_night_street(); setm = st + bld; night_light()
    # simplified (lying looked like bodies on the ground): they sit back on the grass, leaning on a hand, chins up to
    # the stars (sit_ground 1.6 s+ = right hand back on the ground), soft smiles
    roles = [('night_red', (4.85, -2.9), -100, 1.7), ('night_green', (4.95, -1.6), -80, 2.4), ('night_navy', (4.85, -0.2), -105, 3.2), ('night_dark', (4.95, 1.2), -85, 4.0)]
    for k, (role, p, h, s0) in enumerate(roles):
        ac = Actor(role, [dict(clip='sit_ground', start=s0, end=s0 + NF / FPS + 0.3)], A0, p, h, GZ, mask=False)
        seat_ground(ac, GZ)
        ac.tilt(A0 - 20, A1 + 20, -22, 1)          # chin up: looking at the sky
        ac.solve(); chars += ac.ms + ac.ex
        faces.key(ac.ms, A0, 'smile'); faces.blinks(ac.ms, A0, A1, FPS, base='smile', seed=20 + k)
    for i, (p, c) in enumerate((((4.85, -2.0), (0.3, 1.0, 0.35)), ((4.75, 1.4), (1.0, 0.55, 0.2)))):
        others.append(glow('GLOW_%d' % i, (p[0], p[1], GZ), 0.3 + i, c))
    shooting_star(fr(9.45), fr(10.05), (-14, 46, 26), (14, 42, 19))
    def camfn(f, uu):
        e_ = ease(uu)            # slow crane up from beside their heads: the faces looking up -> the sky they look at
        pos = Vector((3.35, -5.2, 0.75)).lerp(Vector((3.0, -6.8, 2.1)), e_)
        look = Vector((4.8, -0.8, 0.55)).lerp(Vector((4.6, 8.0, 2.9)), e_ ** 1.3)
        return pos, look, 24 - 4 * e_
    make_cam(camfn, A0, A1)

if SHOT == '4a':
    st, bld = build_night_street(); setm = st + bld; night_light()
    APOS, BPOS = (1.0, 10.0), (1.0, 11.1)
    am = Actor('argue_a', [dict(clip='argue', start=0.4, end=1.4), dict(clip='shake_hands_2', start=0.75, end=2.55, blend=0.35),
                           dict(clip='idle_standing', start=11.0, end=12.0, blend=0.4)], A0, APOS, 0 + 180, 0.0)
    bm_ = Actor('argue_b', [dict(clip='argue', start=1.6, end=2.6), dict(clip='shake_hands_2', start=0.7, end=2.5, blend=0.35),
                            dict(clip='idle_standing', start=12.0, end=13.0, blend=0.4)], A0, BPOS, 0, 0.0)
    def nearest(lo, hi): return min(range(lo, hi), key=lambda f: ((am.wrist('Right', f) - bm_.wrist('Right', f)) ** 2).sum())
    SH = nearest(A0 + 26, A0 + 50); SH1 = min(A1 - 6, SH + 24); print('SHAKE', SH)
    MS = (Vector(am.wrist('Right', SH)) + Vector(bm_.wrist('Right', SH))) / 2; MS.x = APOS[0] + 0.02; MS.y = (APOS[1] + BPOS[1]) / 2
    am.reach('Right', SH, SH1, np.array(MS + Vector((0.025, 0.075, 0))), (0, 1.0, 0.05), (1.0, 0, 0), 6)
    bm_.reach('Right', SH, SH1, np.array(MS + Vector((-0.025, -0.075, 0))), (0, -1.0, 0.05), (-1.0, 0, 0), 6)
    am.solve(); bm_.solve()
    grip34.autogrip(am.a, 'Right', bm_.ms, list(range(SH, SH1 + 1, 3)) + [SH1])
    grip34.autogrip(bm_.a, 'Right', am.ms, list(range(SH, SH1 + 1, 3)) + [SH1])
    set_qa(contacts=[[x.a.name, m.name] for x, y in ((am, bm_), (bm_, am)) for m in y.ms + y.ex])
    set_near([[am.a.name, bm_.a.name, SH - 8, SH1 + 10]])
    for ac in (am, bm_):
        faces.key(ac.ms, A0, 'angry'); faces.key(ac.ms, A0 + 4, 'talk'); faces.key(ac.ms, A0 + 8, 'angry'); faces.key(ac.ms, A0 + 12, 'talk'); faces.key(ac.ms, A0 + 16, 'angry')
        faces.key(ac.ms, SH - 8, 'neutral'); faces.key(ac.ms, SH + 2, 'big grin'); faces.key(ac.ms, SH1 + 6, 'smile')
        chars += ac.ms + ac.ex
    # friends behind them: one rests his hand on the other's shoulder and rubs it gently
    FA, FB = (2.75, 10.64), (2.75, 9.96)     # beside the pair (not behind them), facing the handshake
    fb = Actor('friend_b', [dict(clip='idle_standing', start=1.0, end=1.0 + NF / FPS + 0.3)], A0, FB, -90, 0.0)
    fa = Actor('friend_a', [dict(clip='idle_standing', start=3.0, end=3.0 + NF / FPS + 0.3)], A0, FA, -90, 0.0)
    sh = np.array([fb.shoulder('Left', f) for f in range(A0, A0 + len(fb.res.M))])
    tg = sh + np.array((-0.02, 0.0, 0.105))                         # on top of his shoulder
    for k in range(len(tg)): tg[k, 1] += 0.025 * math.sin(k / FPS * 2 * math.pi * 0.7)
    fa.reach('Left', A0 + 6, A1 + 10, tg, (-0.25, -1.0, -0.2), (0, 0, -1.0), 10)   # friends face -x now: fingers toward -y
    fa.solve(); fb.solve()
    grip34.autogrip(fa.a, 'Left', fb.ms, list(range(A0 + 8, A1 + 1, 4)) + [A1])
    set_qa(contacts=[[fa.a.name, m.name] for m in fb.ms + fb.ex] + [[fb.a.name, m.name] for m in fa.ms + fa.ex],
           grips=[[fa.a.name, 'Left', [m.name for m in fb.ms], A0 + 10, A1]]); set_near([[fa.a.name, fb.a.name, A0, A1]])
    for ac in (fa, fb): faces.key(ac.ms, A0, 'smile'); faces.blinks(ac.ms, A0, A1, FPS, base='smile', seed=31); chars += ac.ms + ac.ex
    others.append(glow('GLOW_0', (0.2, 10.5, 0.0), 0.5, (1.0, 0.55, 0.2))); others.append(glow('GLOW_1', (1.9, 12.6, 0.0), 1.9, (0.3, 1.0, 0.35)))
    C = Vector((1.3, 10.7, 1.25))
    def camfn(f, uu):
        e_ = ease(uu); a = math.radians(-70 + 34 * e_); r = 3.7 - 0.3 * e_       # slow slide around them
        return C + Vector((r * math.cos(a) * -1, r * math.sin(a), 0.35)), C + Vector((0.2, 0, 0.1)), 30
    make_cam(camfn, A0, A1)

if SHOT == '4b':
    st, bld = build_night_street(); setm = st + bld; night_light()
    spec = [('night_purple', (4.75, 19.78), -112, 2.2), ('night_red', (4.75, 20.75), -90, 3.3), ('night_green', (4.75, 21.65), -68, 4.4)]
    for k, (role, p, h, s0) in enumerate(spec):
        ac = Actor(role, [dict(clip='sit_ground', start=s0, end=s0 + NF / FPS + 0.3)], A0, p, h, GZ, mask=False)
        seat_ground(ac, GZ)
        ac.nod(A0 + 8 + 9 * k, 2, 5, 1.1); ac.nod(A0 + 52 + 6 * k, 2, 5, 1.1)
        ac.solve(); chars += ac.ms + ac.ex
        faces.key(ac.ms, A0, 'smile')
        for j, fb_ in enumerate(range(A0 + 14 + 11 * k, A1 - 8, 34)): faces.key(ac.ms, fb_, 'eyes closed'); faces.key(ac.ms, fb_ + 9, 'smile')
    others.append(glow('GLOW_0', (4.05, 20.4, GZ), 0.6, (1.0, 0.55, 0.2)))
    sc.frame_set(A0); H = Vector(bpy.data.objects[[o.name for o in sc.objects if o.type == 'ARMATURE'][1]].matrix_world.translation)
    def camfn(f, uu):
        e_ = ease(uu)
        # slow push-in on the middle face, ending wide enough that all three heads stay inside the frame
        pos = Vector((2.3, 20.75, 0.97)).lerp(Vector((2.75, 20.75, 0.93)), e_)
        return pos, Vector((4.6, 20.75, 0.84)), 30 + 1 * e_
    make_cam(camfn, A0, A1)

if setm: ps1_set(setm)
finish(OUT, F0, F1, MODE, [], others, chars, STEP)
