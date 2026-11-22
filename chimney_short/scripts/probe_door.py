import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from sets import *
reset(); root, ms = build_bar_ext(); bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
for x in [i * 0.4 - 6.4 for i in range(33)]:
    r = []
    for z in (0.5, 1.2, 2.0, 2.6, 3.2):
        h, l, n, i, o, m = sc.ray_cast(dg, Vector((x, -3, z)), Vector((0, 1, 0))); r.append((round(l.y, 2), o.name[:8]) if h else None)
    print(round(x, 1), r)
