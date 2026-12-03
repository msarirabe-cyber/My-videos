import sys; sys.path.insert(0, '/home/user/My-videos/iq30_video/scripts68')
import bpy, math
from mathutils import Vector
from common import *
import toeprops as T, props68 as P

S = int(sys.argv[-2])
which = sys.argv[-1]
reset()
sun = daylight(1.0, sky_str=0.5)
bpy.ops.mesh.primitive_plane_add(size=60)
bpy.context.object.data.materials.append(mat('Ground', (0.42, 0.42, 0.43), rough=0.9))

if which == 'big':  # protest sign, inflatable foot, tripod+phone, stall + coin tower, planet
    P.protest_sign('Sign1', loc=(-2.2, 0, 0))
    P.inflatable_foot(loc=(-0.6, 0, 0))
    P.tripod(loc=(0.9, 0, 0))
    st, tiles = P.market_stall(loc=(3.4, 0.4, 0))
    P.coin_tower(loc=(3.4, 0.25, 0.99), n=120)
    P.red_planet(r=0.55, loc=(5.6, 0.4, 1.4))
    area('key', (2, -6, 6), (1.5, 0, 1.2), energy=900, size=4)
    camera((1.6, -9.5, 2.4), (1.6, 0, 1.4), lens=30)
    render(OUT + '/props68_big.png', samples=S)
elif which == 'bowl':  # scene 6 shot 3: bowl of toenail clippings held in two hands (macro)
    P.clipping_bowl()
    sun.data.energy = 0.6
    area('key', (0.25, -0.3, 0.45), (0, 0, 0.03), energy=1.5, size=0.5)
    camera((0.0, -0.19, 0.17), (0, 0, 0.03), lens=50)
    render(OUT + '/s6_clipping_bowl.png', samples=S)
elif which == 'gfoot':  # scene 6 shot 2: low angle on the giant inflatable foot
    P.inflatable_foot(loc=(0, 0, 0))
    area('key', (2, -5, 3), (0, 0, 2.6), energy=90, size=3)
    camera((0.6, -3.4, 1.5), (0, -0.3, 2.9), lens=35)
    render(OUT + '/s6_giant_foot.png', samples=S)
else:  # small: phone w/ salad screen, lettuce head, heart, thumbs-up, bowl of clippings, coins close
    P.phone('Phone1', loc=(-0.36, 0.02, 0.0735 + 0.0))
    core, leaves = T.lettuce(r=0.075)
    core.location = (-0.19, 0.05, 0.075 * 0.5 + 0.03)
    P.heart(size=0.12, loc=(0.0, 0, 0.11))
    P.thumbs_up(size=0.12, loc=(0.16, 0, 0.1))
    P.clipping_bowl(loc=(0.36, 0.02, 0))
    for k, c in enumerate(P.coin_tower(loc=(0.52, 0.0, 0), n=14)):
        pass
    area('key', (0.2, -0.9, 0.9), (0.05, 0, 0.06), energy=60, size=1)
    camera((0.08, -1.0, 0.5), (0.08, 0, 0.06), lens=38)
    render(OUT + '/props68_small.png', samples=S)
