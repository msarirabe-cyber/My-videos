import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from lib import *
reset(); objs = import_any(os.path.join(ASSETS, "buildings/barranco_bar/source/bar_end.fbx")); bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
def rc(o, d):
    h, l, n, i, ob, m = sc.ray_cast(dg, Vector(o), Vector(d)); return (round(l.x,2), round(l.y,2), round(l.z,2), ob.name) if h else None
for x, y in [(-2, 33.5), (-2, 30.5), (-2, 25), (3, 33), (-6, 33)]:
    print("floor", x, y, rc((x, y, 4.5), (0, 0, -1)), "ceil", rc((x, y, 0.5), (0, 0, 1)))
for z in (0.5, 1.5, 2.6, 3.3):
    print("wall +y z", z, rc((-2, 33, z), (0, 1, 0)), "wall +x", rc((-2, 33, z), (1, 0, 0)), "wall -x", rc((-2, 33, z), (-1, 0, 0)))
    print("   from bar area +x", rc((0, 20, z), (1, 0, 0)), " -y", rc((0, 20, z), (0, -1, 0)))
