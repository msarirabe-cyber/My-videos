from sets import *
bpy.ops.wm.read_factory_settings(use_empty=True)
e, new = police_car((0, 0, 0), rot_z=90)
mn, mx = bounds(new); print('car', mn.round(2), mx.round(2))
for o in new:
    if o.type != 'MESH': continue
    a, b = bounds([o]); print(o.name, a.round(2), b.round(2))
it = [o for o in new if o.name.startswith('interior') and o.type == 'MESH'][0]
mw = it.matrix_world
ups = []
for p in it.data.polygons:
    n = (mw.to_3x3() @ p.normal).normalized(); c = mw @ p.center
    if n.z > 0.8: ups.append((round(c.x, 2), round(c.y, 2), round(c.z, 2), round(p.area * 1e4 * 0.0081 ** 2, 4)))
ups.sort()
for u in ups: print('up', u)
