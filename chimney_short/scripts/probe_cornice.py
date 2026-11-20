import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from sets import *
reset(); root, ms = build_bar_ext(); bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
for y in (-1.2, -0.9, -0.7, -0.5, -0.3, 0.0, 0.3):
    h, l, n, i, o, m = sc.ray_cast(dg, Vector((0, y, 20)), Vector((0, 0, -1))); print("down y", y, round(l.z, 2) if h else None, o.name if h else "")
for z in (4.3, 4.6, 5.0, 11.5, 12.0, 12.4, 12.7):
    h, l, n, i, o, m = sc.ray_cast(dg, Vector((0, -5, z)), Vector((0, 1, 0))); print("fwd z", z, round(l.y, 2) if h else None, o.name if h else "")
for x in (-6.0, -6.5, -7.0, 6.0):
    h, l, n, i, o, m = sc.ray_cast(dg, Vector((x, -5, 4.5)), Vector((0, 1, 0))); print("x", x, round(l.y, 2) if h else None)
