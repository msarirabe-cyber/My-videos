"""Set test frames for scenes 6-8: raw render + PS1 pass, side by side."""
import sys; sys.path.insert(0, '/home/user/My-videos/iq30_video/scripts68')
import bpy, math
from mathutils import Vector
from common import *
import sets as S, props68 as P

which = sys.argv[-1]
SMP = int(sys.argv[-2])
reset()
sun = daylight(1.0, sky_str=0.6)

if which == 'street':  # protest street / salon queue street / launch-day street
    S.street()
    camera((-14, -3.2, 1.6), (6, 1.5, 3.2), lens=26)
elif which == 'restaurant':
    root, objs = S.restaurant()
    mn, mx = S.bounds(objs)
    area('in', ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mx.z - 0.3), ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 0), energy=600, size=4)
    camera((mx.x - 0.4, mx.y - 0.4, 1.6), (mn.x, mn.y, 0.9), lens=22)
elif which == 'gym':
    P.gym_room()
    S.gym()
    for k, (x, y) in enumerate([(-3, -3), (3, 3)]):
        area('g%d' % k, (x, y, 3.4), (x, y, 0), energy=500, size=3)
    camera((4.5, -5.5, 1.7), (-1.0, 2.0, 0.9), lens=22)
elif which == 'stage':
    P.stage()
    S.podium(loc=(0, 0.6, 0.7))
    bpy.ops.mesh.primitive_plane_add(size=80)
    bpy.context.object.data.materials.append(mat('HallFloor', (0.30, 0.27, 0.24), rough=0.6))
    area('front', (0, -6, 4), (0, 0, 1.5), energy=250, size=4)
    camera((2.2, -7.5, 1.5), (0, 0.6, 1.4), lens=30)
elif which == 'salon':
    root, objs = S.salon()
    mn, mx = S.bounds(objs)
    area('in', ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mx.z - 0.3), ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 0), energy=500, size=4)
    camera((mn.x + 0.4, mn.y + 0.5, 1.6), (mx.x, mx.y, 1.0), lens=22)
elif which == 'salon_out':  # salon exterior on the street
    root, objs = S.salon()
    root.location = (0, 0, 0)
    camera((6.5, -9, 1.7), (0, -2, 1.4), lens=26)
    bpy.ops.mesh.primitive_plane_add(size=80)
    bpy.context.object.data.materials.append(mat('Pave', (0.45, 0.44, 0.42), rough=0.9))
elif which == 'launch':
    root, objs = S.rocket(height=28.0)
    keep = [o for o in objs if o.type == 'MESH']
    mn, mx = S.bounds(keep)
    P.launch_tower(height=34.0, loc=(-(mx.x - mn.x) / 2 - 3.6, 0, 0))
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.6))
    bpy.context.object.data.materials.append(mat('Grass', (0.25, 0.38, 0.15), rough=0.95))
    camera((30, -48, 5), (-4, 0, 14), lens=35)

p = OUT + '/set68_%s.png' % which
render(p, samples=SMP)
side_by_side(p, p.replace('.png', '_ps1.png'), OUT + '/set68_%s_raw_vs_ps1.png' % which)
