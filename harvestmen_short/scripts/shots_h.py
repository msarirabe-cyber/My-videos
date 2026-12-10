"""harvestmen_short v2 (owner's Bunny Harvestman) - the whole video as one scene, one continuous camera.
usage: shots_h.py -- MODE OUT F0 F1 [frames...]     MODE = ps1 (270x480 -> 15-bit dither -> 540x960) | blend
Beats (voice word times, harvestmen_words.json): hook / him / HE PINS HER LEGS DOWN / she rises (bigger) / she GRABS and LIFTS
his leg / tug, tug, POP (leg comes off, cartoon star burst, no gore) / she tosses it and walks off free."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hs import *
from PIL import Image

WORDS = json.load(open(os.path.join(VID, 'harvestmen_words.json')))
def tw(word, k=0, end=False):
    hits = [w for w in WORDS if w[2].strip('.,?!\'').lower() == word.lower()]; return hits[k][1 if end else 0]
T = dict(daddy=tw('daddy'), holding=tw('holding'), down_end=tw('down', end=True), the3=tw('the', 2), which=tw('which'), bigger=tw('bigger'),
         grab=tw('grab'), legs2=tw('legs', 2), and_=tw('and'), pull=tw('pull'), off=tw('off'), as_=tw('as'), goes=tw('goes'), free_end=tw('free', end=True))
END = fr(T['free_end'] + 0.85)
LOGO0 = 4
POP = fr(T['off'])
FS = 1.25
MX0, FX0 = -0.32, 0.42
F_TINT = dict(hue=0.39, sat=1.8, val=0.95)
PIN_Y = 0.21

def noise(f, seed, a=1.0):
    r = np.random.default_rng(seed).uniform(0, 6.28, 3)
    return a * (0.6 * math.sin(2 * math.pi * f / 5.3 + r[0]) + 0.4 * math.sin(2 * math.pi * f / 3.1 + r[1]))
def bump(f, c, up=3, down=6):
    """0 -> 1 -> 0 pulse peaking at frame c"""
    if f <= c: return ss((f - (c - up)) / up)
    return 1 - ss((f - c) / down)

def key_root(H, f, x, y, z, hd, pitch=0.0, roll=0.0):
    H.root.location = (x, y, z); H.root.rotation_euler = (roll, pitch, hd)
    H.root.keyframe_insert('location', frame=f); H.root.keyframe_insert('rotation_euler', frame=f)
def key_body(H, f, off=(0, 0, 0), rot=(0, 0, 0)):
    H.body.location = off; H.body.rotation_euler = rot; H.body.keyframe_insert('location', frame=f); H.body.keyframe_insert('rotation_euler', frame=f)
def key_tgt(L, f, p):
    L['tgt'].location = p; L['tgt'].keyframe_insert('location', frame=f)

def make_pop(name='POP'):
    """cartoon white/yellow star burst (spikes + ring of puffs), emissive, no text"""
    m = mat('popmat', (1.0, 0.95, 0.6), 0.5, emit=2.5); root = empty(name)
    for k in range(10):
        a = 2 * math.pi * k / 10; d = Vector((math.cos(a), 0, math.sin(a))); L = 0.05 if k % 2 == 0 else 0.032
        t = tube(f'{name}_s{k}', d * 0.012, d * (0.012 + L), 0.007, 0.0015, m, 4); t.parent = root
    mw = mat('puffmat', (0.95, 0.95, 0.95), 0.9, emit=0.6)
    for k in range(7):
        a = 2 * math.pi * k / 7 + 0.3; p = ico(f'{name}_p{k}', 0.011, mw, 1); p.parent = root; p.location = (math.cos(a) * 0.03, 0.005, math.sin(a) * 0.03)
    return root

def make_dust(name, at, f0):
    """small dust puffs where his feet slam down (grow, drift up, shrink away)"""
    m = mat(name + 'm', (0.55, 0.47, 0.36), 0.95, emit=0.25); objs = []
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.4; d = Vector((math.cos(a), math.sin(a), 0))
        p = ico(f'{name}{k}', 0.010, m, 1); objs.append(p)
        for f, u, sc_ in ((1, 0, 0.001), (f0 - 1, 0, 0.001), (f0, 0.1, 0.6), (f0 + 4, 0.6, 1.0), (f0 + 10, 1.0, 0.7), (f0 + 14, 1.1, 0.001)):
            p.location = at + d * (0.012 + 0.03 * u) + Vector((0, 0, 0.008 + 0.012 * u)); p.scale = (sc_,) * 3
            p.keyframe_insert('location', frame=f); p.keyframe_insert('scale', frame=f)
    return objs

FR_ = dict(D=fr(T['daddy']), H=fr(T['holding']), DN=fr(T['down_end']), WH=fr(T['which']), BIG=fr(T['bigger']), G=fr(T['grab']),
           AND=fr(T['and_']), PULL=fr(T['pull']))
FR_['SLAM'] = FR_['H'] + 3
FR_['LIFT0'] = FR_['G'] + 12; FR_['LIFT1'] = FR_['LIFT0'] + 12
FR_['TOSS'] = POP + 10; FR_['LAND'] = FR_['TOSS'] + 10; FR_['WALK'] = FR_['TOSS'] + 4
TUGS = [FR_['H'] + 8, FR_['H'] + 20, FR_['H'] + 32, FR_['H'] + 43]
LEG_FLOOR = dict(root=Vector((0.20, -1.05, 0.0105)), dir=Vector((1.0, -0.20, 0)).normalized())

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, END
    lights(); setobjs = forest_set()
    M = Harvestman('M', 1.0); F = Harvestman('F', FS, **F_TINT)
    allf = list(range(1, END + 1)); g = FR_
    mz, fz = BODY_H, BODY_H * FS
    # ---------------- bodies
    def m_x(f):
        x = MX0 + 0.03 * ss((f - 50) / 20.0) + 0.025 * bump(f, g['SLAM'], 4, 8)
        x -= 0.03 * ss((f - (g['BIG'] - 4)) / 8.0)
        x += 0.03 * bump(f, g['AND'] + 4, 4, 6) + 0.035 * bump(f, g['PULL'] + 4, 4, 6)
        x += 0.05 * ss((f - (POP - 6)) / 6.0) * (1 - ss((f - POP) / 2.0))
        x -= 0.03 * ss((f - POP) / 5.0)
        return x
    def m_z(f): return mz - 0.02 * ss((f - (g['BIG'] - 4)) / 8.0) - 0.02 * ss((f - POP) / 6.0) + 0.008 * bump(f, POP + 9, 3, 5)
    def m_pitch(f):   # + = nose down (pressing), - = nose up (falls on his bottom)
        return math.radians(6 * ss((f - 60) / 20.0) + 6 * bump(f, g['SLAM'], 3, 8) - 6 * ss((f - (g['BIG'] - 4)) / 8.0) - 8 * ss((f - POP) / 5.0))
    def f_x(f):
        x = FX0 + sum(0.045 * bump(f, c, 3, 7) for c in TUGS)
        x -= 0.04 * ss((f - g['G']) / 10.0) * (1 - ss((f - g['LIFT0']) / 8.0))
        x += 0.03 * bump(f, g['AND'] + 4, 4, 6) + 0.04 * bump(f, g['PULL'] + 4, 4, 6) + 0.07 * ss((f - (POP - 3)) / 5.0)
        return x
    def f_z(f): return fz + 0.09 * ss((f - (g['WH'] - 2)) / 10.0) - 0.03 * ss((f - g['G']) / 10.0) - 0.04 * ss((f - g['WALK']) / 10.0)
    def f_path(f):
        if f < g['WALK']: return (f_x(f), 0.0, math.pi)
        u = ss((f - g['WALK']) / 30.0); hd = math.pi - math.pi * 0.85 * u
        d = max(0, f - g['WALK'] - 4) * 0.011
        return (f_x(g['WALK']) + d, 0.02 * d, hd)
    for f in allf:
        key_root(M, f, m_x(f), 0.0, m_z(f), 0.0, m_pitch(f))
        x, y, hd = f_path(f)
        tug = sum(bump(f, c, 3, 7) for c in TUGS)
        key_root(F, f, x, y, f_z(f), hd, math.radians(-7 * tug - 4 * ss((f - g['WH']) / 8.0) * (1 - ss((f - g['WALK']) / 6.0))))
        key_body(F, f, (0, 0.01 * noise(f * 3.0, 4, tug), 0), (0, 0, math.radians(4 * noise(f * 2.9, 6, tug))))
        key_body(M, f, (0, 0, 0), (0, 0, 0))
    ML = M.legs; FL = F.legs
    for L in list(ML.values()) + list(FL.values()): L['k2dir'] = None
    # ---------------- feet that just stand
    for k in ML:
        if k[1] != 1:
            for f in (1, END): key_tgt(ML[k], f, M.nominal_world(ML[k], (MX0 + 0.03, 0), 0))
    for k in FL:
        if k[1] in (3, 4):
            for f in (1, g['WALK'] - 1): key_tgt(FL[k], f, F.nominal_world(FL[k], (FX0, 0), math.pi))
    PIN = {'L': Vector((0.03, -PIN_Y, FL[('L', 2)]['r_tip'])), 'R': Vector((0.03, PIN_Y, FL[('R', 2)]['r_tip']))}   # her L2 is on -Y (she faces -X)
    release = {'L': g['LIFT1'], 'R': POP + 2}
    for side in 'LR':
        L = FL[(side, 2)]; rest = F.nominal_world(L, (FX0, 0), math.pi)
        for f in allf:
            if f >= g['WALK']: break
            u = ss((f - release[side]) / 8.0); p = PIN[side].lerp(rest, u); p.z += 0.05 * math.sin(math.pi * u)
            key_tgt(L, f, p)
    # ---------------- his front legs: raised and waving, SLAM down on her two long legs, press
    def her_pose(side, f):
        sc.frame_set(f); L = FL[(side, 2)]
        return leg_pose(L, L['sock_o'].matrix_world.translation.copy(), L['tgt'].matrix_world.translation.copy())
    gap_pin = leg_radius(FL[('L', 2)], 'Bot', 0.86) + leg_radius(ML[('R', 1)], 'Bot', 0.97) + 0.002
    Q = {}
    for f in allf:
        for side, her in (('R', 'L'), ('L', 'R')):
            _, _, K2, Tt = her_pose(her, f); Q[(side, f)] = Tt.lerp(K2, 0.14) + Vector((0, 0, gap_pin))
    raised = {}
    for f in allf:
        sc.frame_set(f); hp = M.root.matrix_world.translation.copy()
        for side, sg in (('L', 1), ('R', -1)):
            L = ML[(side, 1)]; ground = M.nominal_world(L, (MX0 + 0.03, 0), 0)
            up = hp + Vector((0.20, 0.12 * sg, 0.12 + 0.05 * ss((f - (g['H'] - 6)) / 5.0))) + Vector((0.01 * noise(f, 21 + sg), 0.01 * noise(f, 23 + sg), 0.012 * noise(f * 1.3, 25 + sg))) * (1 - ss((f - (g['H'] - 6)) / 4.0))
            raised[(side, f)] = up
            r = ss((f - 46) / 10.0)
            p = ground.lerp(up, r)
            if f >= g['H']:
                p = up.lerp(Q[(side, f)], ss((f - g['H']) / 3.0))
            L['k2dir'] = None
            if side == 'L' and f >= POP:    # he flails his other front leg as he falls, then puts it down
                fl_ = up + Vector((-0.06, 0.22, 0.0)); p = Q[(side, POP - 1)].lerp(fl_, ss((f - POP) / 4.0)).lerp(ground + Vector((-0.04, 0.14, 0)), ss((f - POP - 16) / 8.0))
            if side == 'R' and f >= g['LIFT0']: continue      # her grab takes over
            key_tgt(L, f, p)
    def k2dir_m(f, side):
        L = ML[(side, 1)]
        raised_w = ss((f - 46) / 10.0) * (1 - ss((f - g['H']) / 3.0))
        if side == 'L' and f >= POP: raised_w = bump(f, POP + 5, 5, 10)
        if side == 'R' and f >= g['LIFT0']: raised_w = ss((f - g['LIFT0']) / 8.0)
        if raised_w <= 0: return None
        sc.frame_set(f); hp = L['sock_o'].matrix_world.translation; tp = L['tgt'].matrix_world.translation
        out = Vector((tp.x - hp.x, tp.y - hp.y, 0)).normalized(); std = Vector((0, 0, 1)) * math.cos(BOT_TILT) - out * math.sin(BOT_TILT)
        flat = (-out * 0.5 + Vector((0, 0, 1.0))).normalized()
        return std.lerp(flat, raised_w).normalized()
    # ---------------- she grabs his right front leg, lifts it off her foot, tug, tug, POP
    LR1 = ML[('R', 1)]
    hp0 = None
    sc.frame_set(g['LIFT0']); Qg = LR1['tgt'].matrix_world.translation.copy()
    hang0 = Vector((MX0 + 0.33, -0.25, 0.20))
    for f in range(g['LIFT0'], POP):
        u = ss((f - g['LIFT0']) / 12.0); p = Qg.lerp(hang0, u); p.z += 0.03 * math.sin(math.pi * u)
        p = p + Vector((f_x(f) - f_x(g['LIFT1']), 0, 0)) * ss((f - g['LIFT1']) / 2.0)
        key_tgt(LR1, f, p)
    # solve his R1 pose per frame up to the pop (needed for her grab points and the detach)
    def m_pose(side, f):
        sc.frame_set(f); L = ML[(side, 1)]; d = k2dir_m(f, side)
        Hp = L['sock_o'].matrix_world.translation.copy(); Tt = L['tgt'].matrix_world.translation.copy()
        if d is None: return leg_pose(L, Hp, Tt)
        K2 = Tt + d * L['l3']; K1, K2b = ik_knee(Hp, K2, L['l1'], L['l2'], knee_pole(L, Vector((Tt.x - Hp.x, Tt.y - Hp.y, 0)).normalized())); return Hp, K1, K2b, Tt + (K2b - K2)
    for side in 'LR': ML[(side, 1)]['pose_fn'] = (lambda s_: (lambda f: m_pose(s_, f)))(side)
    poseR = {f: m_pose('R', f) for f in range(1, POP)}
    P0 = poseR[POP - 1]
    def grab_pt(P, t=0.45): return P[2].lerp(P[3], t)
    def held(f):    # rigid detached leg: held in her grip, yanked, then tossed in an arc onto the ground
        sh = Vector((f_x(f) - f_x(POP - 1), 0, f_z(f) - f_z(POP - 1)))
        pts = [p + sh for p in P0]
        if f < g['TOSS']: return tuple(pts)
        fl = floor_pose(f); u = ss((f - g['TOSS']) / (g['LAND'] - g['TOSS']))
        return tuple(a.lerp(b, u) + Vector((0, 0, 0.20 * math.sin(math.pi * u))) for a, b in zip(pts, fl))
    def floor_pose(f):
        j = 0.0
        if f > g['LAND'] + 4:
            q = f - g['LAND'] - 4; ph = (q % 13) / 13.0; j = math.sin(math.pi * min(1, ph / 0.35)) if ph < 0.35 else 0.0
        def rot(v, deg): return Matrix.Rotation(math.radians(deg), 3, 'Z') @ v
        d0 = LEG_FLOOR['dir']; a = LEG_FLOOR['root'].copy()
        b = a + rot(d0, 22) * LR1['l1']; c = b + rot(d0, -24 - 14 * j) * LR1['l2']; e = c + rot(d0, 12 + 40 * j) * LR1['l3']
        return a, b, c, e
    LR1['pose_fn'] = lambda f: (poseR[f] if f < POP else held(f))
    # her two front legs clamp his leg from both sides at 45 % along its last section
    for f in allf:
        if f >= g['WALK']: break
        if f < POP: P = poseR[f]
        else: P = held(f)
        G = grab_pt(P); axis = (P[3] - P[2]).normalized(); n = axis.cross(Vector((0, 0, 1)))
        n = n.normalized() if n.length > 1e-6 else Vector((1, 0, 0))
        gap = leg_radius(LR1, 'Bot', 0.45) + leg_radius(FL[('L', 1)], 'Bot', 0.97) + 0.002
        reach = ss((f - g['G']) / 10.0) * (1 - ss((f - g['TOSS']) / 4.0))
        a_, b_ = G + n * gap, G - n * gap
        if a_.y > b_.y: a_, b_ = b_, a_          # her left front leg (world -Y side) takes the -Y side of his leg
        for k, c in ((('L', 1), a_), (('R', 1), b_)):
            rest = F.nominal_world(FL[k], (FX0, 0), math.pi)
            key_tgt(FL[k], f, rest.lerp(c, reach))
    # her front-leg last sections point back toward her while clamping (horizontal pinch, not stabbing down)
    def k2dir_f(f, side):
        L = FL[(side, 1)]; w = ss((f - g['G']) / 10.0) * (1 - ss((f - g['TOSS']) / 4.0))
        if w <= 0 or f >= g['WALK']: return None
        sc.frame_set(f); hp = L['sock_o'].matrix_world.translation; tp = L['tgt'].matrix_world.translation
        out = Vector((tp.x - hp.x, tp.y - hp.y, 0)).normalized(); std = Vector((0, 0, 1)) * math.cos(BOT_TILT) - out * math.sin(BOT_TILT)
        return std.lerp((-out + Vector((0, 0, 0.35))).normalized(), w).normalized()
    def f_pose(side, f):
        sc.frame_set(f); L = FL[(side, 1)]; d = k2dir_f(f, side)
        Hp = L['sock_o'].matrix_world.translation.copy(); Tt = L['tgt'].matrix_world.translation.copy()
        if d is None: return leg_pose(L, Hp, Tt)
        K2 = Tt + d * L['l3']; K1, K2b = ik_knee(Hp, K2, L['l1'], L['l2'], knee_pole(L, Vector((Tt.x - Hp.x, Tt.y - Hp.y, 0)).normalized())); return Hp, K1, K2b, Tt + (K2b - K2)
    # her walk away
    sc.frame_set(g['WALK'] - 1); init = {k: FL[k]['tgt'].matrix_world.translation.copy() for k in FL}
    walk_feet(F, list(FL.keys()), f_path, g['WALK'], END, cycle=7, lift=0.08, init=init)
    for side in 'LR': FL[(side, 1)]['pose_fn'] = (lambda s_: (lambda f: f_pose(s_, f)))(side)
    # ---------------- eyes
    for f in allf:
        blink = any(0 <= f - b < 4 for b in (30, 160, 312))
        tug = max(bump(f, c, 3, 7) for c in TUGS)
        ann = 0.45 - 0.2 * ss((f - g['H']) / 4.0) * (1 - ss((f - g['DN']) / 6.0)) + 0.2 * ss((f - g['WH']) / 4.0) * (1 - ss((f - g['WALK']) / 8.0)) - 0.15 * ss((f - g['WALK']) / 8.0)
        F.lid(f, 1.0 if blink else ann - 0.2 * tug)
        F.eye_size(f, 1.0 + 0.12 * tug)
        F.eye_look(f, 0, 25 * ss((f - g['H']) / 4.0) * (1 - ss((f - g['WH']) / 6.0)) - 12 * ss((f - g['WH']) / 6.0) * (1 - ss((f - g['G'] + 4) / 5.0)) + 22 * ss((f - g['G'] + 4) / 5.0) * (1 - ss((f - g['WALK']) / 6.0)))
        mblink = any(0 <= f - b < 4 for b in (80, 236, 325))
        mlid = 0.25 * (1 - ss((f - g['BIG'] + 6) / 4.0)) + 0.4 * ss((f - (END - 30)) / 10.0)
        M.lid(f, 1.0 if mblink else (0.0 if POP - 2 <= f < POP + 30 else mlid))
        M.eye_size(f, 1.0 + 0.25 * ss((f - g['BIG'] + 6) / 4.0) * (1 - ss((f - POP) / 3.0)) + 0.55 * ss((f - POP) / 2.0) * (1 - ss((f - POP - 30) / 10.0)))
        look_leg = ss((f - g['LAND']) / 8.0)
        M.eye_look(f, -30 * look_leg, 28 * ss((f - g['H'] + 2) / 4.0) * (1 - ss((f - g['WH']) / 4.0)) - 25 * ss((f - g['WH']) / 4.0) * (1 - ss((f - POP - 6) / 6.0)) + 30 * look_leg)
    # ---------------- solve every leg
    LR1['sock_o_orig'] = LR1['sock_o']
    solve_legs([M, F], allf)
    pop = make_pop(); pp = P0[0]
    for f in (1, POP - 1, POP, POP + 2, POP + 5, POP + 9, POP + 10):
        k = {POP: 0.5, POP + 2: 1.25, POP + 5: 1.0, POP + 9: 0.4}.get(f, 0.0001)
        pop.scale = (k * 1.6,) * 3; pop.location = pp + Vector((0.02, -0.03, 0.01)); pop.rotation_euler = (0, math.radians(15 * (f - POP)), 0)
        for dp in ('scale', 'location', 'rotation_euler'): pop.keyframe_insert(dp, frame=f)
    dust = make_dust('DUSTA', Q[('R', g['SLAM'])] - Vector((0, 0, gap_pin)), g['SLAM']) + make_dust('DUSTB', Q[('L', g['SLAM'])] - Vector((0, 0, gap_pin)), g['SLAM'])
    M.meshes = M.body_meshes + [m for L in M.legs.values() for m in L['meshes']]
    return dict(sc=sc, M=M, F=F, setobjs=setobjs, pop=pop, dust=dust, Q=Q, poseR=poseR, held=held, m_x=m_x, f_x=f_x)

def cameras(ctx):
    sc = ctx['sc']; M, F = ctx['M'], ctx['F']; g = FR_
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.01
    look = empty('LOOK'); c = cam.constraints.new('TRACK_TO'); c.target = look; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    def eyes(H, f): sc.frame_set(f); return (H.eyes[0].matrix_world.translation + H.eyes[1].matrix_world.translation) / 2
    fe = eyes(F, 1); me = eyes(M, 60)
    Qs = ctx['Q'][('R', g['SLAM'])]; fe2 = eyes(F, g['DN'])
    G = ctx['poseR'][g['LIFT1']][2].lerp(ctx['poseR'][g['LIFT1']][3], 0.45); G0 = ctx['poseR'][g['G']][2].lerp(ctx['poseR'][g['G']][3], 0.45)
    pin = Vector((0.03, 0, 0.03))
    legf = sum((p for p in ctx['held'](END)), Vector()) / 4
    K = [  # frame, cam location, look point, lens  -- FOCUS in the comment
        (1, fe + Vector((-0.16, -0.10, 0.05)), fe, 30),                                   # her annoyed face, tight (inside her leg cage)
        (fr(0.85), Vector((-0.10, -1.55, 1.25)), Vector((0.05, 0.0, 0.10)), 24),           # FAST pull-back up and out: both of them, high
        (fr(1.9), me + Vector((0.17, -0.12, 0.03)), me + Vector((0.0, 0.0, 0.0)), 24),     # glide down to his face: grin, front legs raised
        (fr(3.4), me + Vector((0.15, -0.14, 0.05)), me + Vector((0.0, 0.0, 0.01)), 26),
        (g['H'] - 6, Qs + Vector((-0.05, 0.28, 0.16)), Qs + Vector((0, 0, 0.10)), 24),
        (g['SLAM'] + 3, Qs + Vector((0.0, 0.20, 0.035)), Qs + Vector((0, 0, 0.03)), 24),                          # MACRO: his leg slams onto her leg, dust
        (g['SLAM'] + 16, Qs + Vector((0.02, 0.18, 0.045)), Qs + Vector((0.01, 0, 0.03)), 26),   # top-down: his legs slam onto her two legs, she yanks back
        (g['SLAM'] + 26, Qs + Vector((0.0, 0.17, 0.12)), Qs + Vector((0.08, 0.0, 0.08)), 24),
        (g['DN'] + 2, Vector((0.02, 0.10, 0.17)), fe2, 24),      # up between them to her face: she yanks, can't get free      # glide up her pinned leg to her: she yanks, can't get free
        (g['WH'] - 2, Vector((-0.10, 0.06, 0.07)), fe2 + Vector((0, 0, 0.05)), 22),         # low behind him looking up: she rises, bigger
        (g['BIG'] + 12, Vector((-0.13, 0.05, 0.06)), fe2 + Vector((0, 0, 0.12)), 22),
        (g['G'], Vector((0.05, -0.80, 0.80)), G0, 26),                             # crane up and over
        (g['G'] + 10, G0 + Vector((0.02, -0.12, 0.25)), G0, 26),                          # top-down macro: her two front legs pinch his leg    # side-on: her front legs clamp his leg and lift it
        (g['LIFT1'], G + Vector((0.04, -0.20, 0.20)), G, 27),                              # ...and lift it off her foot
        (g['AND'] + 2, Vector((0.05, -0.42, 1.30)), Vector((0.05, -0.08, 0.10)), 27),        # top-down: both of them, his leg stretched between - tug, tug, POP
        (POP + 8, Vector((0.08, -0.40, 1.22)), Vector((0.05, -0.08, 0.10)), 25),
        (g['WALK'] + 14, Vector((0.55, -1.90, 0.55)), Vector((0.55, 0.0, 0.15)), 32),      # she walks off free
        (END, Vector((0.55, -1.80, 0.12)), Vector((0.25, -0.95, 0.04)), 28),   # low: his leg twitching in front, him behind
    ]
    for f, p, l, lens in K:
        cam.location = p; look.location = l; cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); look.keyframe_insert('location', frame=f); cam.data.keyframe_insert('lens', frame=f)
    for o in (cam, look, cam.data):
        ad = o.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'
    return cam

def logo(img, f):
    if not (LOGO0 <= f < LOGO0 + 38): return img
    lg0 = Image.open(f'{VID}/graphics/logo/logo_{f - LOGO0 + 1:04d}.png').convert('RGBA').resize((img.size[0] // 2, img.size[1] // 2), Image.NEAREST)
    lg = Image.new('RGBA', img.size, (0, 0, 0, 0)); lg.paste(lg0, (img.size[0] // 4, -img.size[1] // 10), lg0)      # half size, top of the frame
    return Image.alpha_composite(img.convert('RGBA'), lg).convert('RGB')

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; MODE, OUTD = a[0], a[1]; F0, F1 = int(a[2]), int(a[3]); LIST = [int(x) for x in a[4:]]
    os.makedirs(OUTD, exist_ok=True)
    ctx = build(); cam = cameras(ctx); sc = ctx['sc']
    ps1.textures(ctx['setobjs'], 128); ps1.decimate(ctx['setobjs'], 0.5); ps1.wobble(ctx['setobjs'])
    ps1.wobble(ctx['M'].body_meshes + ctx['F'].body_meshes, 0.002)
    if MODE == 'blend': bpy.ops.wm.save_as_mainfile(filepath=f'{OUTD}/harvestmen.blend'); os._exit(0)
    import time
    for f in (LIST or range(F0, min(F1, END) + 1)):
        if os.path.exists(f'{OUTD}/f_{f:04d}.png'): continue
        t0_ = time.time(); sc.frame_set(f); render(f'{OUTD}/lo_{f:04d}.png', 270, 480, int(os.environ.get('SPL', 8)))
        print('FRAMETIME', f, round(time.time() - t0_, 1), flush=True)
        arr = ps1.post_array(np.array(Image.open(f'{OUTD}/lo_{f:04d}.png').convert('RGB')), (540, 960)); logo(Image.fromarray(arr), f).save(f'{OUTD}/f_{f:04d}.png')
    os._exit(0)
