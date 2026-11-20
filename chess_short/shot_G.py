"""Scene G (26.0 - 30.8 s):
G1 "Now this is compound interest": the grains on the board turn into gold coins (wave across the squares);
G2 "Your money makes money": one coin, then a second coin pops out beside it on "makes money";
G3 "and then that money makes money too": they make more and more - a growing pile."""
from lib_c_scene import *
import lib_anim as LA

quality, only = args()
F, wn = SH.F, SH.wn
Z = Vector((0, 0, 1))
f0, f1 = SH.SHOTS['G1'][0], SH.SHOTS['G3'][1]
sc, coll = new_scene(quality, f0 - 5, f1)
R, cs = room(sc, coll, treasure=False, pieces=False)
sq = cs['square']; rnd = random.Random(5)


def pop(o, f_in, s_final=1.0, dur=6):
    """scale from 0 with a little overshoot, landing at f_in + dur."""
    o.scale = (0.001,) * 3; o.keyframe_insert('scale', frame=f_in - 1)
    for j, k in enumerate((0.5, 1.15, 1.25, 1.05, 0.97, 1.0)):
        o.scale = (s_final * k,) * 3; o.keyframe_insert('scale', frame=f_in + j)


COIN_R, COIN_T = 0.0125, 0.0028
PLACED = []          # (x, y, top_z, radius)


def place_coins(specs):
    """Coins lie flat, ON the board or ON the coins already under them (in pop order): nothing intersects."""
    for t, name, p, rz, sc_ in sorted(specs, key=lambda s: s[0]):
        r, th = COIN_R * sc_, COIN_T * sc_
        z = p.z
        for (x, y, zt, r2) in PLACED:
            if math.hypot(p.x - x, p.y - y) < r + r2 + 0.0004: z = max(z, zt + 0.0002)
        c = PR.coin(coll, name, Vector((p.x, p.y, z + th / 2)), (0, 0, rz)); pop(c, t, sc_)
        PLACED.append((p.x, p.y, z + th, r))


# ------------------------------------------------------------------ G1: grains -> coins
COINS = []
T_NOW, T_COMP = F(wn('now', 26.14)), F(wn('compound', 26.88))
for i in range(0, 6):
    pts = PR.grains_on_square(sq(i), 2 ** i, rnd=random.Random(100 + i))
    for k, p in enumerate(pts):
        g = bpy.data.objects.new(f'G{i}_{k}', PR.grain_mesh()); coll.objects.link(g)
        g.location = p + Z * 0.00095; g.rotation_euler = (0, 0, rnd.uniform(0, 6.3))
        t = T_NOW + 6 + i * 3 + rnd.randint(0, 3)              # a wave across the squares
        g.scale = (1, 1, 1); g.keyframe_insert('scale', frame=t - 1)
        g.scale = (0.001,) * 3; g.keyframe_insert('scale', frame=t + 2)
        if k % max(1, (2 ** i) // 4) == 0:                     # fewer, bigger coins than grains
            COINS.append((t + 1, f'C{i}_{k}', p, rnd.uniform(0, 6.3), 0.9))
place_coins(COINS)
# sparkle lights
for i in range(6):
    Lg = bpy.data.lights.new(f'Spark{i}', 'POINT'); Lg.energy = 0.0; Lg.color = (1.0, 0.8, 0.4); Lg.shadow_soft_size = 0.01
    lo = bpy.data.objects.new(f'Spark{i}', Lg); coll.objects.link(lo); lo.location = sq(i) + Z * 0.05
    t = T_NOW + 6 + i * 3
    for ff, e in ((t - 2, 0.0), (t + 1, 0.7), (t + 6, 0.0)): Lg.energy = e; Lg.keyframe_insert('energy', frame=ff)

# ------------------------------------------------------------------ G2/G3: one coin makes another, then more
c0 = sq(27) + Z * 0.0014                                       # a clear square near the board centre
T_MAKES, T_MONEY2 = F(wn('makes', 28.28)), F(wn('money', 28.62))
B0 = c0 - Z * 0.0014                                            # board surface
PLACED.clear()
SPEC = [(SH.SHOTS['G2'][0] - 2, 'Seed', B0, 0.3, 1.0), (T_MAKES + 2, 'Second', B0 + Vector((0.028, 0.004, 0)), 1.1, 1.0)]
# G3 wave: 2 -> 4 -> 8 -> 16 -> 32, stacking into a pile
times = [F(wn('that', 29.36)), F(wn('money', 29.6)), F(wn('makes', 29.82)), F(wn('money', 30.04)), F(wn('too', 30.24))]
n_prev = 2; k_ = 0
pile_pts = []
for gi, t in enumerate(times):
    n_new = n_prev
    for j in range(n_new):
        r = 0.012 + 0.030 * math.sqrt(rnd.random()) * (1 + gi * 0.35); a = rnd.random() * 6.28
        p = B0 + Vector((0.014 + r * math.cos(a), r * math.sin(a), 0.0))
        SPEC.append((t + rnd.randint(0, 4), f'M{gi}_{j}', p, rnd.uniform(0, 6.3), 1.0))
        k_ += 1
    n_prev *= 2
place_coins(SPEC)

cam = LA.Cam(sc); cam.cam.data.clip_start = 0.005
cam.cam.data.dof.use_dof = True; cam.cam.data.dof.aperture_fstop = 2.8
dof = bpy.data.objects.new('Dof', None); coll.objects.link(dof); cam.cam.data.dof.focus_object = dof
s2 = sq(2)
a, b = SH.SHOTS['G1']
cam.key(a, s2 + Vector((0.0, -0.32, 0.28)), s2 + Vector((0.0, 0.03, 0)), 38)      # high-angle sweep across the first squares
cam.key(b - 1, s2 + Vector((0.12, -0.26, 0.16)), s2 + Vector((0.03, 0.03, 0)), 42)
cam.cut(b - 1)
a, b = SH.SHOTS['G2']
cam.key(a, c0 + Vector((-0.10, -0.12, 0.05)), c0 + Vector((0.012, 0, 0.003)), 70)   # macro on one coin
cam.key(b - 1, c0 + Vector((-0.08, -0.13, 0.06)), c0 + Vector((0.014, 0, 0.003)), 70)
cam.cut(b - 1)
a, b = SH.SHOTS['G3']
cam.key(a, c0 + Vector((0.0, -0.14, 0.09)), c0 + Vector((0.014, 0, 0.004)), 55)      # pulls up as the pile grows
cam.key(b - 1, c0 + Vector((0.02, -0.22, 0.24)), c0 + Vector((0.014, 0, 0.01)), 45)
cam.finish()
for f, p in [(SH.SHOTS['G1'][0], s2), (SH.SHOTS['G2'][0] - 1, s2), (SH.SHOTS['G2'][0], c0), (f1, c0)]:
    dof.location = p; dof.keyframe_insert('location', frame=f)
LA.set_interp(dof, {SH.SHOTS['G2'][0] - 1}, 'CONSTANT')

render_shots(sc, ['G1', 'G2', 'G3'], quality, only)
