import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="/home/user/My-videos/lemon_short/work/film.blend")
sc = bpy.context.scene; sc.frame_set(673); dg = bpy.context.evaluated_depsgraph_get()
cam = sc.camera; o = cam.matrix_world.translation; d = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
r = sc.ray_cast(dg, o, d); print("HIT", r[0], r[4].name if r[0] else None, o, d)
s = bpy.data.objects["tv_screen"]; print("screen", s.matrix_world.translation, s.hide_render, [m.name for m in s.data.materials])
img = [n for n in bpy.data.materials["tv_screen_m"].node_tree.nodes if n.type == "TEX_IMAGE"][0].image; print(img.filepath, img.size[:])
