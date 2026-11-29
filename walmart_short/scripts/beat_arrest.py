"""Shots 6-8 (12.14-18.9 s): the stop, the arrest from behind, walking out. Owner: session 2."""
import math, numpy as np


def build(ctx):
    g = globals(); g.update(vars(ctx)); g['sx0'], g['sy0'] = ctx.stop_xy
    exec(compile(BODY, __name__, 'exec'), g)


BODY = r'''
# ------------------------------------------------------------------ arresting cops (beside him from the start, he runs into them)
cops = []
for k, (kind, v, side) in enumerate((('teen', 1, 'Left'), ('girl', 1, 'Right'))):
    s = 1 if side == 'Left' else -1          # his left is +x (he faces -y)... facing -Y: his left = +X
    pos = (sx0 + s * 0.62, sy0 + 0.05)
    head = -90 * s                            # face him
    sq = mocap.Sequence(FPS)
    if kind == 'teen':
        sq.add('idle_still', start=0.0, end=12.3); sq.add('point', start=1.0, end=3.0, blend=0.4); sq.add('idle', start=0.0, end=2.6, blend=0.5)
    else:
        sq.add('idle_still', start=0.0, end=16.5)
    sq.add('walk', start=0.5, end=4.0, speed=0.7, blend=0.5, turn=90 * s)
    root, arm, meshes, R = person(kind, v, sq, pos, head)
    # hand nearest to him holds his upper arm 14.6 .. end
    hand = 'Right' if s > 0 else 'Left'
    tgt = upper_arm_pt(side, 0.5) + np.array([s * 0.055, 0, 0])
    n = len(R.M); tgt = tgt[:n] if len(tgt) >= n else np.vstack([tgt, np.repeat(tgt[-1:], n - len(tgt), 0)])
    wt = np.clip((np.arange(n) - F(14.4)) / 10.0, 0, 1)
    wrist_ik(R, hand, tgt, wt)
    finalize(R)
    cops.append(root)

# ------------------------------------------------------------------ the row of cops + kids between him and the doors
row = [('girl', 2, (-1.3, sy0 - 1.9), 185, [('idle_still', 0, 11.6), ('point_direct_traffic', 6.0, 10.0)]),
       ('kid', 0, (-0.6, sy0 - 2.5), 180, [('idle_still', 0, 20.0)]),
       ('kid', 1, (1.2, sy0 - 2.3), 190, [('idle_still', 0, 20.0)])]
for kind, v, pos, head, clips in row:
    sq = mocap.Sequence(FPS)
    for j, (c, a, b) in enumerate(clips):
        sq.add(c, start=a, end=b, blend=0.5)
    person(kind, v, sq, pos, head)

'''
