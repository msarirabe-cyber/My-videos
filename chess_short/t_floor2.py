from lib_c_scene import *
sc, coll = new_scene('check', 0, 10)
R, cs = room(sc, coll)
dg = bpy.context.evaluated_depsgraph_get()
import numpy as np
rows=[]
for y in np.arange(13.6, 10.9, -0.1):
    line=''
    for x in np.arange(-1.2, 1.21, 0.1):
        r = sc.ray_cast(dg, Vector((x, y, 3.0)), Vector((0, 0, -1)))
        z = r[1].z if r[0] else -9
        line += '%3d' % round((z - 0.687) * 100) if r[0] else '  X'
    print('MAP %4.1f %s' % (y, line))
