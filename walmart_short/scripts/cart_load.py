"""Contents of the idiot's cart (TV box + toy boxes), resting ON the cart.

Cart geometry (props.cart, cart-local, metres):
  top rim     z 0.98, wire r 0.007  -> top of rim wire 0.987; side rims at x +-0.28 (back) .. +-0.25 (front)
  basket floor grid z 0.55, wire r 0.0028 -> top 0.5528; bottom rim (r 0.006) rect y 0.14..0.86,
  x half-width 0.24 (back) .. 0.20 (front); basket walls flare OUTWARD going up.
Every box is placed from its real mesh bottom (toy_box meshes are centred on their origin,
tv_box has its origin at the bottom), with a 0.7-1 mm gap above the surface below it.
"""
import math
import props

RIM_TOP = 0.98 + 0.007
FLOOR_TOP = 0.55 + 0.0028
GAP = 0.001


def _min_z(o):
    """lowest vertex of the object's mesh in its own (unrotated about x/y) space"""
    return min(v.co.z for v in o.data.vertices)


def _rest(o, x, y, z_surface, rot_z=0.0):
    o.rotation_euler = (0, 0, rot_z)
    o.location = (x, y, z_surface + GAP - _min_z(o))
    return z_surface + GAP - _min_z(o) + max(v.co.z for v in o.data.vertices)   # top z


def _wheels_on_floor(cart):
    """casters: lowest wheel point exactly on the floor (cart root sits at z 0)"""
    for ch in cart.children:
        if ch.name.startswith('Wheel') and ch.type == 'MESH':
            lo = min((ch.matrix_basis @ v.co).z for v in ch.data.vertices)
            ch.location.z -= lo


def build(cart, cast):
    _wheels_on_floor(cart)
    # TV box lying flat across the two side rims (1.25 m wide, rims only 0.56 apart)
    tv = props.tv_box('TVBox', cast); tv.parent = cart
    _rest(tv, 0.0, 0.55, RIM_TOP, math.radians(3))
    specs = [((0.32, 0.22, 0.30), (0.8, 0.1, 0.1), (1, 0.8, 0.1)),
             ((0.28, 0.20, 0.26), (0.1, 0.4, 0.8), (1, 1, 1)),
             ((0.40, 0.30, 0.14), (0.95, 0.6, 0.1), (0.2, 0.5, 0.2))]
    boxes = []
    for i, (sz, c1, c2) in enumerate(specs):
        b = props.toy_box(f'CartToy{i}', sz, c1, c2, cast); b.parent = cart; boxes.append(b)
    # flat box on the basket floor at the back (y 0.15..0.45, half-width 0.20 < 0.217 free)
    top2 = _rest(boxes[2], 0.0, 0.30, FLOOR_TOP)
    # tall box standing on the floor in front of it (y ~0.46..0.72)
    # (turned round so its window film faces the open front of the basket, not the flat box)
    _rest(boxes[0], -0.02, 0.60, FLOOR_TOP, math.pi + 0.15)
    # blue box lying on top of the flat box (top 0.953 < TV box bottom 0.988)
    _rest(boxes[1], 0.02, 0.30, top2, -0.08)
