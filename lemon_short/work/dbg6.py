import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="/home/user/My-videos/lemon_short/work/film.blend")
sc = bpy.context.scene; sc.frame_set(131); dg = bpy.context.evaluated_depsgraph_get()
for p in [(0, 3000, 50), (-50, 3000, 50), (30, 2980, 50), (-100, 3010, 50)]:
    r = sc.ray_cast(dg, Vector(p), Vector((0, 0, -1)))
    print(p, r[0], r[4].name if r[0] else None, r[4].data.materials[0].name if r[0] and r[4].data.materials else None)
