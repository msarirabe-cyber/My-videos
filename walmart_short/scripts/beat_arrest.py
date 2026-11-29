"""Shots 6-8 (12.14-18.9 s): the stop, the arrest from behind, walking out (REAL-LIFE STAGING).
Stop: two cops step INTO his path from the front sides, cop A puts a flat hand on the front of the cart,
cop B raises a palm, a kid next to each cop watches. Arrest: cop C (came up behind him) stands behind him
facing his back, holds his wrists while the cuffs close; cop A walks round the cart to his left side and holds
his left bicep. Walk out: all three turn to -X together, cop A behind-left, cop C at his right, hands on arms."""
import math, numpy as np


def build(ctx):
    g = globals(); g.update(vars(ctx)); g['sx0'], g['sy0'] = ctx.stop_xy
    exec(compile(BODY, __name__, 'exec'), g)


BODY = r'''
fr = np.arange(NF)
def ramp(t0, t1):
    x = np.clip((fr - F(t0)) / max(1, F(t1) - F(t0)), 0, 1); return x * x * (3 - 2 * x)
def fit(a, n):
    return a[:n] if len(a) >= n else np.vstack([a, np.repeat(a[-1:], n - len(a), 0)])
PI = mocap.target_fk(I.T, I.M, I.hips)
def ij(name): return fit(PI[:, I.T.map[name]], NF)
FRONT = sy0 - 1.50          # front of the cart (stops with him)

def walker(kind, v, items, heading, anchor_t, anchor_xy):
    """mocap Sequence, then translate so the hips are at anchor_xy at anchor_t"""
    sq = mocap.Sequence(FPS)
    for it in items:
        c, a, b = it[:3]; kw = it[3] if len(it) > 3 else {}
        sq.add(c, start=a, end=b, **kw)
    root, arm, meshes, R = person(kind, v, sq, (0.0, 0.0), heading)
    k = min(F(anchor_t) - 1, len(R.hips) - 1)
    d = np.array([anchor_xy[0] - R.hips[k, 0], anchor_xy[1] - R.hips[k, 1], 0.0])
    R.hips = R.hips + d
    return root, arm, meshes, R

def hand_on(R, side, target, w):
    n = len(R.M); wrist_ik(R, side, fit(target, n), fit(w[:, None], n)[:, 0])

def toward(src, dst, d):
    v = dst - src; v[:, 2] = 0; return dst + 0 * v - v / np.linalg.norm(v, axis=1, keepdims=True) * d

ARRESTERS = []
# ---- cop A (teen 1): steps in diagonally from the front-left (his left = +X), flat hand on the cart front
hA = -146.0
A_root, A_arm, A_m, A = walker('teen', 1, [
    ('idle_still', 0.0, 11.2),
    ('walk', 0.5, 2.3, dict(speed=0.75, blend=0.4)),             # 11.2 -> ~13.0 steps in
    ('idle_still', 0.0, 1.3, dict(blend=0.4, turn=-34)),         # faces him (+Y), hand on the cart
    ('walk', 0.5, 1.9, dict(speed=0.75, blend=0.4)),             # ~14.2 walks up beside the cart to his side
    ('idle_still', 0.0, 1.6, dict(blend=0.4, turn=90)),          # faces him (-X), holds his left bicep
    ('walk', 0.5, 4.0, dict(speed=0.7, blend=0.5)),              # walks him out (-X)
], hA, 13.0, (sx0 + 0.70, FRONT - 0.36))
# ---- cop B (girl 1): steps in from the front-right, raises a flat palm, stays with her kid
B_root, B_arm, B_m, B = walker('girl', 1, [
    ('idle_still', 0.0, 11.3),
    ('walk', 0.5, 2.2, dict(speed=0.75, blend=0.4)),
    ('idle_still', 0.0, 9.0, dict(blend=0.4, turn=34)),
], 146.0, 13.0, (sx0 - 0.78, FRONT - 0.45))
# ---- cop C (teen 2): comes up behind him during the stop, stands behind him facing his back
C_root, C_arm, C_m, C = walker('teen', 2, [
    ('idle_still', 0.0, 12.6),
    ('walk', 0.5, 2.2, dict(speed=0.7, blend=0.4)),               # after he has run past: from behind-left
    ('idle_still', 0.0, 2.3, dict(blend=0.4, turn=25)),           # stands behind him facing his back
    ('walk', 0.5, 4.0, dict(speed=0.7, blend=0.5, turn=-90)),
], -25.0, 14.3, (sx0 + 0.02, sy0 + 0.56))
# ---- kids next to cops A and B, watching him
for v, pos, hd in ((0, (sx0 + 1.30, FRONT + 0.05), -125.0), (1, (sx0 - 1.40, FRONT + 0.0), 125.0)):
    sq = mocap.Sequence(FPS); sq.add('idle_still', start=0.0, end=20.0)
    person('kid', v, sq, pos, hd)

# ---- hand contacts (IK)  -------------------------------------------------------------
# A: flat hand on the cart's front rail (13.0-13.9)
PA = fit(mocap.target_fk(A.T, A.M, A.hips), NF)
cart_pt = np.tile([sx0 + 0.24, FRONT - 0.035, 0.93], (NF, 1))
hand_on(A, 'Left', cart_pt, ramp(12.75, 13.05) * (1 - ramp(13.85, 14.1)))
# B: raised palm toward him (12.95-14.4)
PB = fit(mocap.target_fk(B.T, B.M, B.hips), NF)
shB = PB[:, B.T.map['RightArm']]
hand_on(B, 'Right', shB + np.array([0.06, 0.36, 0.20]), ramp(12.85, 13.2) * (1 - ramp(14.4, 14.8)))
# C: both hands on his wrists (14.6-16.4), then left hand on his right upper arm for the walk out
lwI, rwI = ij('LeftHand'), ij('RightHand')
hand_on(C, 'Right', rwI + np.array([0, 0.035, 0.035]), ramp(14.55, 14.9) * (1 - ramp(16.25, 16.5)))
hand_on(C, 'Left', lwI + np.array([0, 0.035, 0.035]), ramp(14.55, 14.9) * (1 - ramp(16.25, 16.5)))
PC = fit(mocap.target_fk(C.T, C.M, C.hips), NF)
upR = upper_arm_pt('Right', 0.5); upR = fit(upR, NF)
hand_on(C, 'Left', toward(PC[:, C.T.map['LeftArm']], upR, 0.058), ramp(16.3, 16.6))
# A: left hand on his left bicep (15.0 - end)
PA = fit(mocap.target_fk(A.T, A.M, A.hips), NF)
upL = fit(upper_arm_pt('Left', 0.5), NF)
hand_on(A, 'Left', toward(PA[:, A.T.map['LeftArm']], upL, 0.058), ramp(14.85, 15.2))
for R in (A, B, C):
    finalize(R)
ctx_out = dict(A=A, B=B, C=C)
'''
