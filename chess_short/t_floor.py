from lib_c_scene import *
sc, coll = new_scene('check', 0, 10)
R, cs = room(sc, coll)
dg = bpy.context.evaluated_depsgraph_get()
import numpy as np
rows=[]
for y in np.arange(9.0, 2.9, -0.2):
    line=''
    for x in np.arange(-3.4, 3.41, 0.2):
        r = sc.ray_cast(dg, Vector((x, y, 0.5)), Vector((0, 0, -1)))
        z = r[1].z if r[0] else -9
        line += '#' if abs(z-0.15)<0.03 else ('^' if z>0.18 else '.')
    print('MAP %4.1f %s' % (y, line))
