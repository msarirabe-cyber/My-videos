"""Shots 3-4 (4.44-9.80 s): Shop With a Cop - every cop WITH a kid, at the shelves of aisle x=-5.2
(between gondola rows x=-7.8 and x=-2.6; free floor x=-7.2..-3.2, shelves from y=-3).
  A  teen cop kneels at eye level by a kid near the aisle mouth and hands over a toy box (shot-3 landing)
  B  girl cop + kid push a cart together up the aisle (cop both hands on the grip, kid both hands on the grip end)
  C  kid holds the cop's hand and points at the shelf (point clip on the kid, hand-in-hand via IK)"""
import math, numpy as np


def build(ctx):
    g = globals(); g.update(vars(ctx)); g['sx0'], g['sy0'] = ctx.stop_xy
    exec(compile(BODY, __name__, 'exec'), g)


BODY = r'''
from mathutils import Vector
def tag(meshes, k):
    for m in meshes: m['shop_char'] = k
def fk(R): return mocap.target_fk(R.T, R.M, R.hips)
def pad(a, n):
    a = np.asarray(a); return a[:n] if len(a) >= n else np.concatenate([a, np.repeat(a[-1:], n - len(a), 0)])
def win(t0, t1, n):
    x = np.clip((np.arange(n) - (F(t0) - 1)) / max(1, F(t1) - F(t0)), 0, 1); return x * x * (3 - 2 * x)
def lbl(R, j):
    return R.T.map[j]
X = np.array([1.0, 0, 0]); Y = np.array([0, 1.0, 0]); Z = np.array([0, 0, 1.0])

# ================================================================== A: kneel + hand a toy box
sq = mocap.Sequence(FPS); sq.add('idle', 0, 3.0); sq.add('kneel', start=0.4, end=4.4, speed=0.6, blend=0.5); sq.add('idle_still', 0, 12, blend=0.6)
_, aCop, mA, RA = person('teen', 0, sq, (-4.25, -1.75), 180)
PA = fk(RA); n = len(RA.M)
kneelF = F(6.0) - 1
cop_h = PA[kneelF, lbl(RA, 'Hips')]
kid_at = (cop_h[0], cop_h[1] + 0.72)
sq = mocap.Sequence(FPS); sq.add('idle_still', 0, 20)
_, aKid, mK, RK = person('kid', 3, sq, kid_at, 0)
PK = fk(RK); nk = len(RK.M)
N = max(n, nk, NF)
toy = props.toy_box('ShopToy', (0.30, 0.20, 0.22), (0.85, 0.15, 0.5), (0.2, 0.7, 0.9), cast)
toy['shop_prop'] = 1
hw = 0.15 + 0.035; sz = 0.22
chest = pad(PK[:, lbl(RK, 'Spine1')], N)
H = np.array([kid_at[0], (cop_h[1] + kid_at[1]) / 2, chest[F(6.4) - 1][2] - 0.18])   # handover box centre
hold = chest + np.array([0, -0.24, -0.20])                                               # kid holds it at his belly
cpalm = pad(PA[:, lbl(RA, 'RightHand')], N)
# cop: wrist to the +x face of the box at the handover point, then lets go
wc = win(5.3, 6.1, N) * (1 - win(6.6, 7.2, N))
tgt = np.repeat((H + X * hw - Y * 0.05)[None], N, 0)
wrist_ik(RA, 'Right', tgt[:n], wc[:n]); PA = fk(RA); cpalm = pad(PA[:, lbl(RA, 'RightHand')], N)
# box centre: in the cop's hand until 6.5 s, then eases to the kid's belly
c_cop = cpalm - X * hw + Y * 0.05
c_kid = H + (hold - H) * win(6.5, 7.2, N)[:, None]
s = win(6.4, 6.55, N)[:, None]
box = c_cop * (1 - s) + c_kid * s
wk = win(5.8, 6.45, N)
for side, sgn in (('Right', -1), ('Left', 1)):
    wrist_ik(RK, side, (box + X * sgn * hw + Y * 0.05)[:nk], wk[:nk])
for f in range(NF):
    toy.location = Vector(box[f] - Z * sz / 2); toy.keyframe_insert('location', frame=f + 1)
finalize(RA); finalize(RK); mocap.fix_floor(aCop, RA, every=2); tag(mA, 'A_cop'); tag(mK, 'A_kid')

# ================================================================== B: cop + kid push a cart together
def walk_seq(sp):
    q = mocap.Sequence(FPS); q.add('idle', 0, 2.6); q.add('walk_casual', start=0.3, end=None, speed=sp, blend=0.5)
    q.add('walk_casual', start=0.3, end=None, speed=sp, blend=0.4); return q
B0 = (-5.55, 2.2)
_, bCop, mBc, RBc = person('girl', 1, walk_seq(0.62), B0, 163)
_, bKid, mBk, RBk = person('kid', 1, walk_seq(0.62), (B0[0] + 0.56, B0[1]), 163)
def avg_v(R):
    h = R.hips; a, b = F(5.0) - 1, min(F(9.8) - 1, len(h) - 1)
    return np.hypot(*(h[b, :2] - h[a, :2])) / ((b - a) / FPS), h[b, :2] - h[a, :2]
vc, dc = avg_v(RBc); vk, dk = avg_v(RBk)
print('cart pair speeds', vc, vk, dc, dk)
if vk > 0.05:
    RBk = mocap.apply(bKid, walk_seq(0.62 * vc / vk), start_frame=1, at=(B0[0] + 0.56, B0[1]), heading=163)
nb = len(RBc.M); nbk = len(RBk.M)
RBk.hips = RBk.hips - np.array([0, 0, 0.08])   # re-applied clip left the feet 8 cm up
N = max(N, nb, nbk)
hb = pad(RBc.hips, N); bx = smooth1(hb[:, 0], 6); by = smooth1(hb[:, 1], 6)
cart3, _ = props.cart('ShopCart', (0, 0, 0), 0.0, cast)
cxy = np.stack([bx + 0.06, by + 0.42], 1)
for f in range(NF):
    cart3.location = (cxy[f, 0], cxy[f, 1], 0); cart3.keyframe_insert('location', frame=f + 1)
for fc in cart3.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
cart3['shop_prop'] = 1
gy = cxy[:, 1] - 0.07; gz = 1.06
wB = np.ones(N)
for side, lx in (('Left', -0.17), ('Right', 0.13)):
    wrist_ik(RBc, side, np.stack([cxy[:, 0] + lx, gy - 0.03, np.full(N, gz)], 1)[:nb], wB[:nb])
for side, lx in (('Left', 0.20), ('Right', 0.265)):
    wrist_ik(RBk, side, np.stack([cxy[:, 0] + lx, gy - 0.03, np.full(N, gz)], 1)[:nbk], wB[:nbk])
finalize(RBc); finalize(RBk); tag(mBc, 'B_cop'); tag(mBk, 'B_kid')

# ================================================================== C: kid holds the cop's hand, points at the shelf
sq = mocap.Sequence(FPS); sq.add('idle_still', 0, 20)
_, cCop, mCc, RCc = person('teen', 2, sq, (-6.15, 8.3), 270)
sq = mocap.Sequence(FPS); sq.add('idle', 0, 4.6); sq.add('point', start=0.0, end=None, blend=0.4); sq.add('idle_still', 0, 12, blend=0.5)
_, cKid, mCk, RCk = person('kid', 4, sq, (-6.15, 8.92), 270)
PCc = fk(RCc); PCk = fk(RCk); nc, nck = len(RCc.M), len(RCk.M)
a = pad(PCc[:, lbl(RCc, 'RightHand')], N); b = pad(PCk[:, lbl(RCk, 'LeftHand')], N)
mid = (a + b) / 2; mid[:, 2] = np.minimum(mid[:, 2], 0.74)
mid = np.stack([smooth1(mid[:, i], 4) for i in range(3)], 1)
N = max(N, nc, nck); a = pad(a, N); b = pad(b, N)
mid = (a + b) / 2; mid[:, 2] = np.minimum(mid[:, 2], 0.74)
mid = np.stack([smooth1(mid[:, i], 4) for i in range(3)], 1)
wrist_ik(RCc, 'Right', (mid - Y * 0.035)[:nc], np.ones(nc))
wrist_ik(RCk, 'Left', (mid + Y * 0.035)[:nck], np.ones(nck))
finalize(RCc); finalize(RCk); tag(mCc, 'C_cop'); tag(mCk, 'C_kid')

'''
