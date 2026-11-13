import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ['reeser_shots.py', 'GH', '/tmp/claude-0/-home-user-My-videos/37a8ee23-0606-5807-814a-d245a8a0bc24/scratchpad/reeser/dbg', '928', '935', '1', '100', '100']
os.environ['ONLY'] = '99999'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reeser_shots.py')).read())
import bpy
from mathutils import Vector
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
for n in ('CandleSaucer', 'Vase', 'Shelf'):
    o = bpy.data.objects[n]; bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = min(bb, key=lambda p: p.z)
    c = sum(bb, Vector()) / 8
    hit, loc, nr, i, ob, M = sc.ray_cast(dg, Vector((c.x, c.y, lo.z + 0.15)), Vector((0, 0, -1)))
    print('DBG2', n, 'lowz', round(lo.z, 3), 'center', tuple(round(x, 3) for x in c), 'first hit', ob.name if hit else None, round(loc.z, 3) if hit else None)
