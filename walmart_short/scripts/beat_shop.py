"""Shots 3-4 (4.44-9.80 s): Shop With a Cop - every cop WITH a kid at the shelves. Owner: session 1."""
import math, numpy as np


def build(ctx):
    g = globals(); g.update(vars(ctx)); g['sx0'], g['sy0'] = ctx.stop_xy
    exec(compile(BODY, __name__, 'exec'), g)


BODY = r'''
# ------------------------------------------------------------------ entrance: cop kneels to a kid (shot 3)
sq = mocap.Sequence(FPS); sq.add('idle', 0, 3.2); sq.add('kneel', start=0.4, end=4.4, blend=0.5); sq.add('idle_still', 0, 12, blend=0.6)
person('teen', 0, sq, (-6.0, -10.2), 30)
sq = mocap.Sequence(FPS); sq.add('idle_still', 0, 20)
person('kid', 3, sq, (-6.45, -9.55), 210)

# ------------------------------------------------------------------ aisle x=-5.2: toy box into a cart + high five (shot 5)
sq = mocap.Sequence(FPS); sq.add('idle', 0, 5.4); sq.add('place_object', start=1.6, end=5.0, blend=0.5); sq.add('idle_still', 0, 12, blend=0.5)
root, arm, meshes, R = person('girl', 0, sq, (-5.0, 3.2), 90)
PR = mocap.target_fk(R.T, R.M, R.hips)
fset = F(8.9) - 1
hand = PR[fset, R.T.map['RightHand']]
cart2, _ = props.cart('Cart2', (hand[0] + 0.35, hand[1] - 0.45, 0), math.radians(20), cast)
toy = props.toy_box('ToyLift', (0.3, 0.2, 0.26), (0.85, 0.15, 0.5), (0.2, 0.7, 0.9), cast)
for f in range(NF):
    if f < F(7.7) - 1:   # sitting on the shelf
        toy.location = (-5.0 - 1.0, 3.2, 0.66);
    elif f <= fset:
        h = PR[min(f, len(PR) - 1), R.T.map['RightHand']]; toy.location = (h[0], h[1], h[2] - 0.2)
    else:
        toy.location = (hand[0], hand[1], hand[2] - 0.2)
    toy.keyframe_insert('location', frame=f + 1)
sq = mocap.Sequence(FPS); sq.add('idle', 0, 7.6); sq.add('high_five', start=0.3, end=4.0, blend=0.4); sq.add('idle_still', 0, 12, blend=0.5)
person('teen', 2, sq, (5.4, 3.2), 180)
person('kid', 4, mocap.Sequence(FPS).add('idle', 0, 7.6).add('high_five', start=0.3, end=4.0, blend=0.4).add('idle_still', 0, 12, blend=0.5), (5.5, 2.3), 0)

# ------------------------------------------------------------------ crowd: cops with kids spread around (shot 4)
crowd = [('kid', 5, (-5.6, 2.6), 300), ('girl', 3, (6.0, -7.2), 200), ('kid', 3, (5.4, -6.8), 220)]
for kind, v, pos, head in crowd:
    person(kind, v, mocap.Sequence(FPS).add('idle_still', 0, 20.0), pos, head)

'''
