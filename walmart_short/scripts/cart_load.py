"""Contents of the idiot's cart (TV box + toy boxes), resting ON the cart."""
import math, props


def build(cart, cast):
    # what is in the cart: TV box on the rim, toy boxes in the basket
    tv = props.tv_box('TVBox', cast); tv.parent = cart; tv.location = (0, 0.55, 0.99); tv.rotation_euler = (0, 0, math.radians(3))
    for i, (sz, c1, c2, pos) in enumerate([((0.32, 0.22, 0.3), (0.8, 0.1, 0.1), (1, 0.8, 0.1), (-0.1, 0.35)),
                                            ((0.28, 0.2, 0.26), (0.1, 0.4, 0.8), (1, 1, 1), (0.12, 0.7)),
                                            ((0.4, 0.3, 0.14), (0.95, 0.6, 0.1), (0.2, 0.5, 0.2), (0.0, 0.42))]):
        b = props.toy_box(f'CartToy{i}', sz, c1, c2, cast); b.parent = cart
        b.location = (pos[0], pos[1], 0.57 + (0.3 if i == 2 else 0)); b.rotation_euler = (0, 0, 0.2 * i)
    