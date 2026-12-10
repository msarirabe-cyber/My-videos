"""harvestmen_short - the whole video as one scene, one continuous camera.  usage: shots_h.py -- MODE OUT F0 F1 [frames...]
MODE = ps1 (270x480 render -> 15-bit dither -> 540x960) | blend (save .blend)
All times come from the voice word timings (harvestmen_words.json)."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hs import *
from PIL import Image

WORDS = json.load(open(os.path.join(VID, 'harvestmen_words.json')))
def tw(word, k=0, end=False):
    hits = [w for w in WORDS if w[2].strip('.,?!').lower() == word.lower()]; return hits[k][1 if end else 0]
# owner's voice: "If a mommy long leg doesn't like the daddy long leg, but the daddy long leg is holding the mommy long legs down,
# the mommy long leg, which is bigger, will grab one of daddy long legs' legs and pull it off as mommy long leg goes free."
T = dict(no=0.9, when=1.88, hint=1.88, grabs=tw('daddy'), shakes=tw('holding'), legs_end=tw('down', end=True),
         but=tw('the', 2), bigger=tw('which'), she_grabs=tw('grab'), pops=tw('off'), off=tw('off', end=True),
         walks=11.6, free=tw('free', end=True), wiggling=12.2, consent=12.4, brutal_end=tw('free', end=True))
END = fr(T['brutal_end'] + 0.85)              # end frames: voice ends ~0.8 s (output 0.66 s at 1.2x) before the last frame
LOGO0 = 4
POP = fr(T['pops']) + 1

M_COL = dict(body_col=(0.10, 0.05, 0.02), saddle=(0.05, 0.025, 0.01), leg_col=(0.09, 0.05, 0.022), band=(0.03, 0.015, 0.008))
F_COL = dict(body_col=(0.42, 0.22, 0.07), saddle=(0.2, 0.1, 0.03), leg_col=(0.36, 0.21, 0.08), band=(0.12, 0.06, 0.02))
FS = 1.25
MX0, FX0 = -0.30, 0.34

def noise(f, seed, a=1.0):
    r = np.random.default_rng(seed).uniform(0, 6.28, 3)
    return a * (0.6 * math.sin(2 * math.pi * f / 5.3 + r[0]) + 0.4 * math.sin(2 * math.pi * f / 3.1 + r[1]))

def key_root(H, f, x, y, z, hd, pitch=0.0):
    H.root.location = (x, y, z); H.root.rotation_euler = (0, pitch, hd)
    H.root.keyframe_insert('location', frame=f); H.root.keyframe_insert('rotation_euler', frame=f)

def key_body(H, f, off=(0, 0, 0), rot=(0, 0, 0)):
    H.body.location = off; H.body.rotation_euler = rot; H.body.keyframe_insert('location', frame=f); H.body.keyframe_insert('rotation_euler', frame=f)

def key_tgt(L, f, p):
    L['tgt'].location = p; L['tgt'].keyframe_insert('location', frame=f)

def make_pop(name='POP'):
    """cartoon white/yellow star burst (spikes + ring of puffs), emissive, no text"""
    m = mat('popmat', (1.0, 0.95, 0.6), 0.5, emit=2.5); root = empty(name)
    for k in range(10):
        a = 2 * math.pi * k / 10; d = Vector((math.cos(a), 0, math.sin(a)))
        L = 0.05 if k % 2 == 0 else 0.032
        t = tube(f'{name}_s{k}', d * 0.012, d * (0.012 + L), 0.007, 0.0015, m, 4); t.parent = root
    mw = mat('puffmat', (0.95, 0.95, 0.95), 0.9, emit=0.6)
    for k in range(7):
        a = 2 * math.pi * k / 7 + 0.3; p = ico(f'{name}_p{k}', 0.011, mw, 1); p.parent = root; p.location = (math.cos(a) * 0.03, 0.005, math.sin(a) * 0.03)
    return root

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, END
    lights(); setobjs = forest_set()
    M = Harvestman('M', 1.0, **M_COL); F = Harvestman('F', FS, **F_COL)
    allf = list(range(1, END + 1))
    mz, fz = BODY_H, BODY_H * FS
    fB, fG, fBig, fSG, fGrip, fWalk = fr(T['but']), fr(T['grabs']), fr(T['bigger']), fr(T['she_grabs']), fr(T['she_grabs']) + 14, fr(T['walks'])
    fDrop = fr(T['off']) + 4
    # ---------------- bodies
    def m_x(f):
        x = MX0 + 0.05 * ss((f - (fG - 3)) / 6.0)                     # lunges on "grabs"
        x -= 0.04 * ss((f - (fBig - 2)) / 8.0)                         # shrinks back when she rises
        x += 0.045 * ss((f - (POP - 7)) / 6.0) * (1 - ss((f - POP) / 2.0))   # pulled toward her, snaps back at the pop
        x -= 0.05 * ss((f - POP) / 4.0)
        return x
    def shake_amp(f):
        a = 0.5 * (1 - ss((f - fr(T['when'])) / 6.0))
        a += 1.0 * ss((f - fr(T['shakes']) + 2) / 4.0) * (1 - ss((f - fr(T['legs_end']) - 4) / 5.0))
        return a
    def f_x(f):
        x = FX0 + 0.10 * ss((f - (POP - 6)) / 8.0)                     # she leans back and yanks
        return x
    def f_z(f): return fz + 0.075 * ss((f - (fBig - 4)) / 9.0) - 0.02 * ss((f - fWalk) / 8.0)
    def f_path(f):
        if f < fWalk: return (f_x(f), 0.0, math.pi)
        u = ss((f - fWalk) / 14.0); hd = math.pi - math.pi * 0.85 * u      # turns away (to the right of the screen) and walks off
        d = max(0, f - fWalk - 6) * 0.011
        return (f_x(fWalk) + d * math.cos(hd) * -1 * 0 + d, 0.02 * d, hd)
    for f in allf:
        sa = shake_amp(f)
        key_root(M, f, m_x(f), 0.0, mz - 0.025 * ss((f - (fBig - 2)) / 8.0), 0.0, math.radians(-6 * (1 - ss((f - fBig) / 8.0)) + 4 * ss((f - POP) / 3.0) * (1 - ss((f - POP - 10) / 8.0))))
        x, y, hd = f_path(f)
        key_root(F, f, x, y, f_z(f), hd, math.radians(-3 * ss((f - fBig) / 6.0) * (1 - ss((f - fWalk) / 6.0))))
        # sympathetic shake of both bodies while he shakes her (intentional, cartoon)
        key_body(F, f, (0.012 * noise(f * 3.1, 3, sa), 0.016 * noise(f * 3.3, 4, sa), 0.008 * noise(f * 2.7, 5, sa)), (0, 0, math.radians(5 * noise(f * 2.9, 6, sa))))
        key_body(M, f, (0.0, 0.006 * noise(f * 3.1, 7, sa), 0.004 * noise(f * 2.9, 8, sa)), (0, 0, 0))
    # ---------------- feet
    ML = M.legs; FL = F.legs
    mstand = [k for k in ML if k not in (('L', 1), ('R', 1))]; fstand = [k for k in FL if k[1] in (3, 4)]
    sc.frame_set(1)
    for f in allf:
        mx = m_x(f)
        for k in mstand:
            if f in (1, END): key_tgt(ML[k], f, M.nominal_world(ML[k], (MX0 + 0.02, 0), 0))
    for k in fstand + [('L', 1), ('R', 1)]:
        for f in (1, fWalk - 1): key_tgt(FL[k], f, F.nominal_world(FL[k], (FX0 + 0.04, 0), math.pi)) if k[1] != 1 or f == 1 else None
    # grip point on her two sensory legs (leg II), between the two of them, shaken by him
    def grip(sg, f):
        sa = shake_amp(f); base = Vector((-0.02 + 0.03 * ss((f - (fG - 3)) / 6.0), 0.16 * sg, 0.17))
        pull = ss((f - fr(T['hint'])) / 6.0) * (1 - ss((f - (fG - 2)) / 5.0))   # she pulls back on "hint", he grabs again on "grabs"
        base += Vector((0.06, 0.02 * sg, 0.03)) * pull
        return base + Vector((0.03 * noise(f * 2.3, 11 + sg, sa) * 0.6, 0.035 * noise(f * 2.5, 13 + sg, sa), 0.04 * noise(f * 2.1, 17 + sg, sa)))
    m_off = lambda sg: Vector((-0.0125, 0, 0.0))     # his tip sits just on his side of her tip (touching, not inside)
    for f in allf:
        for sg, side in ((1, 'L'), (-1, 'R')):
            fs_ = 'R' if sg == 1 else 'L'       # she faces -X: her right legs are on +Y
            g = grip(sg, f)
            free = ss((f - (fBig - 3)) / 8.0)            # she rises and pulls her sensory legs out of his grip
            her = g.lerp(Vector((g.x + 0.12, 0.22 * sg, 0.34)) if f < fWalk else g, free)
            if f < fWalk: key_tgt(FL[(fs_, 2)], f, her)
            # his front legs: grip until she pulls free; then his left one drops to the ground, his right one stays raised (she grabs it)
            if side == 'L':
                p = (g + m_off(sg)).lerp(M.nominal_world(ML[('L', 1)], (MX0 + 0.02, 0), 0), ss((f - fBig) / 8.0))
            else:
                hang = Vector((m_x(fSG) + 0.30, -0.13, 0.14))
                p = (g + m_off(sg)).lerp(hang, ss((f - fBig) / 8.0)) if f < fBig + 9 else hang.copy()
                if f >= fBig + 9: p = hang.copy() + Vector((m_x(f) - m_x(fSG), 0, 0))
            if not (side == 'R' and f >= POP): key_tgt(ML[(side, 1)], f, p)
    # ---------------- she grabs his right front leg and pops it off
    LR1 = ML[('R', 1)]
    det = empty('DETACH_S'); LR1['sock_free'] = det
    pops = {}
    for f in allf:
        sc.frame_set(f)
        if f < POP:
            S = LR1['sock_o'].matrix_world.translation.copy(); Tp = LR1['tgt'].matrix_world.translation.copy()
            kn, T2 = ik_knee(S, Tp, LR1['fl'], LR1['sl'])
            det.location = S; det.keyframe_insert('location', frame=f)
            pops[f] = (S, kn, T2)
    S0, K0, T0 = pops[POP - 1]
    # after the pop the detached leg is rigid: its root and tip move together with her grip, then it drops and twitches
    yank = Vector((0.16, -0.02, 0.05))
    floor_root = Vector((0.15, -0.30, 0.011)); floor_dir = Vector((0.95, -0.30, 0)).normalized(); span0 = (T0 - S0).length
    for f in range(POP, END + 1):
        if f < fDrop:
            d = yank * ss((f - POP) / 5.0); S, Tt = S0 + d, T0 + d
        else:
            u = ss((f - fDrop) / 7.0); fall_z = max(0, 1 - (f - fDrop) / 7.0)
            S = (S0 + yank).lerp(floor_root, u); Tt = (T0 + yank).lerp(floor_root + floor_dir * span0 * 0.92, u)
            if f > fDrop + 8:      # twitching on its own: quick jerks with rests
                g = f - fDrop - 8; ph = (g % 14) / 14.0; jerk = math.sin(math.pi * min(1, ph / 0.35)) if ph < 0.35 else 0.0
                jerk *= 0.8 + 0.2 * math.sin(g * 0.9)
                Tt = floor_root + floor_dir * span0 * (0.92 - 0.34 * jerk); Tt.z = LR1['r_tip']
                S = floor_root.copy()
        det.location = S; det.keyframe_insert('location', frame=f); key_tgt(LR1, f, Tt)
    LR1['root_fn'] = lambda f: det
    # her front legs clamp his shin from both sides
    for f in allf:
        if f >= fWalk: break
        if f < POP: S, kn, Tt = pops[f]
        else:
            sc.frame_set(f); S = det.matrix_world.translation.copy(); Tt = LR1['tgt'].matrix_world.translation.copy(); kn, Tt = ik_knee(S, Tt, LR1['fl'], LR1['sl'])
        P = kn.lerp(Tt, 0.42); axis = (Tt - kn).normalized(); n = axis.cross(Vector((0, 0, 1))).normalized()
        gap = FL[('L', 1)]['r_tip'] + 0.0072 * 0.58 + 0.0048 * 0.42 + 0.0012
        reach = ss((f - fSG) / 10.0) * (1 - ss((f - fDrop) / 4.0))
        for sg, k in ((1, ('L', 1)), (-1, ('R', 1))):
            rest = F.nominal_world(FL[k], (FX0 + 0.04, 0), math.pi)
            key_tgt(FL[k], f, rest.lerp(P + n * gap * sg, reach))
    # her walk away (all legs), his standing legs hold
    sc.frame_set(fWalk - 1); init = {k: FL[k]['tgt'].matrix_world.translation.copy() for k in FL}
    walk_feet(F, list(FL.keys()), f_path, fWalk, END, cycle=9, lift=0.08, init=init)
    # ---------------- eyes
    for f in allf:
        blink = any(0 <= f - b < 4 for b in (40, 150, 330, 420))
        ann = 0.45 * (1 - ss((f - fBig) / 4.0)) + 0.62 * ss((f - fBig) / 4.0) * (1 - ss((f - fWalk - 10) / 8.0)) + 0.25 * ss((f - fWalk - 10) / 8.0)
        F.lid(f, 1.0 if blink else ann)
        mlid = 0.15 + 0.35 * ss((f - (END - 60)) / 12.0)
        M.lid(f, 1.0 if any(0 <= f - b < 4 for b in (95, 270, 380)) else (0.0 if POP - 2 <= f < POP + 30 else mlid))
        M.eye_size(f, 1.0 + 0.35 * ss((f - POP) / 2.0) * (1 - ss((f - POP - 30) / 10.0)) + 0.2 * ss((f - fBig) / 4.0) * (1 - ss((f - POP) / 3.0)))
        F.eye_size(f, 1.0)
        # pupils: at each other; he looks down at his leg on "wiggling"
        M.eye_look(f, -25 * ss((f - fr(T['wiggling']) + 6) / 8.0), 30 * ss((f - fr(T['wiggling']) + 6) / 8.0))
        F.eye_look(f, 0, -10 * ss((f - fBig) / 6.0) + 25 * ss((f - fSG + 4) / 6.0) * (1 - ss((f - fWalk) / 6.0)))
    # ---------------- solve every leg (detached leg uses its own root)
    LR1['sock_o_orig'] = LR1['sock_o']; LR1['sock_o'] = det
    cx = [m for m in LR1['meshes'] if m.name.endswith('_coxa')][0]; LR1['meshes'].remove(cx); M.body_meshes.append(cx)   # the coxa stays on his body
    solve_legs([M, F], allf)
    pop = make_pop(); sc.frame_set(POP - 1); pp = LR1['sock_o_orig'].matrix_world.translation.copy()
    for f in (1, POP - 1, POP, POP + 2, POP + 5, POP + 9, POP + 10):
        k = {POP: 0.5, POP + 2: 1.25, POP + 5: 1.0, POP + 9: 0.4}.get(f, 0.0001)
        pop.scale = (k * 1.8,) * 3; pop.location = pp + Vector((0.02, -0.02, 0.02)); pop.rotation_euler = (0, math.radians(15 * (f - POP)), 0)
        for dp in ('scale', 'location', 'rotation_euler'): pop.keyframe_insert(dp, frame=f)
    M.meshes = M.body_meshes + [m for L in M.legs.values() for m in L['meshes']]
    return dict(sc=sc, M=M, F=F, setobjs=setobjs, pop=pop, det=det)

def cameras(ctx):
    sc = ctx['sc']; M, F = ctx['M'], ctx['F']
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.01
    look = empty('LOOK'); c = cam.constraints.new('TRACK_TO'); c.target = look; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    def eyes(H, f): sc.frame_set(f); return (H.eyes[0].matrix_world.translation + H.eyes[1].matrix_world.translation) / 2
    fBig, fSG, fWalk, fW = fr(T['bigger']), fr(T['she_grabs']), fr(T['walks']), fr(T['wiggling'])
    fe = eyes(F, 1); me = eyes(M, 1)
    grabp = Vector((0.0, -0.13, 0.19)); legfloor = Vector((0.18, -0.21, 0.03))
    LR = M.legs[('R', 1)]
    sc.frame_set(fSG + 12); grabp = LR['shin'].matrix_world.translation.lerp(LR['tgt'].matrix_world.translation, 0.42)
    sc.frame_set(END); legfloor = (ctx['det'].matrix_world.translation + LR['tgt'].matrix_world.translation) / 2
    K = [  # frame, cam location, look point, lens   (FOCUS in the comment). Camera kept outside the leg spans (legs reach ~0.55 / 0.69 m)
        (1, fe + Vector((-0.15, -0.12, 0.06)), fe, 30),                          # her annoyed eyes, tight
        (fr(0.85), Vector((0.05, -1.05, 0.62)), Vector((0.02, 0.0, 0.18)), 22),   # FAST pull-back in the first second: he is holding her
        (fr(1.9), me + Vector((0.34, -0.60, 0.02)), me, 46),                      # glide to the daddy long leg's face
        (fr(2.8), me + Vector((0.30, -0.56, 0.03)), me, 50),
        (fr(3.5), Vector((-0.30, -0.80, 0.62)), Vector((-0.02, -0.02, 0.17)), 24),   # high side view: his front legs holding her sensory legs down, shaking
        (fr(5.9), Vector((0.10, -0.74, 0.58)), Vector((0.02, -0.02, 0.17)), 27),
        (fr(7.0), Vector((0.20, -0.80, 0.04)), fe + Vector((0, 0, 0.05)), 26),      # low angle up at her: she is bigger
        (fr(8.2), Vector((0.24, -0.74, 0.05)), fe + Vector((0, 0, 0.07)), 28),
        (fr(9.0), grabp + Vector((0.02, -0.40, -0.10)), grabp + Vector((0, 0, 0.02)), 30),   # macro from below, sky behind: her front legs clamp his leg                  # side on, level: her front legs grab his leg
        (fr(10.9), grabp + Vector((0.03, -0.33, -0.09)), grabp + Vector((0, 0, 0.02)), 34),
        (fr(11.7), Vector((0.08, -1.22, 0.50)), Vector((0.10, -0.08, 0.18)), 22),   # pull back: the pop
        (fr(12.6), Vector((0.45, -1.05, 0.48)), Vector((0.55, 0.0, 0.20)), 22),     # she walks away free
        (END, Vector((0.80, -0.78, 0.09)), Vector((0.05, -0.20, 0.07)), 26),   # low: the twitching leg in front, him behind it   # last image: his leg twitching on the ground, him beside it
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
    ps1.wobble(ctx['M'].meshes + ctx['F'].meshes, 0.002)
    if MODE == 'blend': bpy.ops.wm.save_as_mainfile(filepath=f'{OUTD}/harvestmen.blend'); os._exit(0)
    import time
    for f in (LIST or range(F0, min(F1, END) + 1)):
        if os.path.exists(f'{OUTD}/f_{f:04d}.png'): continue
        t0_ = time.time(); sc.frame_set(f); render(f'{OUTD}/lo_{f:04d}.png', 270, 480, int(os.environ.get('SPL', 8)))
        print('FRAMETIME', f, round(time.time() - t0_, 1), flush=True)
        arr = ps1.post_array(np.array(Image.open(f'{OUTD}/lo_{f:04d}.png').convert('RGB')), (540, 960)); logo(Image.fromarray(arr), f).save(f'{OUTD}/f_{f:04d}.png')
    os._exit(0)
