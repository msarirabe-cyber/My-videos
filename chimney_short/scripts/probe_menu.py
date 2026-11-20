import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from interior import *
reset(); setup_render(960, 540, 8)
root, objs = build_interior(); bpy.context.view_layer.update()
cam = camera(lens=18); aim(cam, (-2.0, 12.6, 1.6), (1.0, 26, 1.4)); bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
# cast rays through the image region where the menu board shows (right side, upper middle)
fr = cam.data.view_frame(scene=sc); mw = cam.matrix_world
hits = {}
for u in [0.90, 0.93, 0.96, 0.99]:
    for v in [0.45, 0.5, 0.55, 0.6, 0.65]:
        # interpolate frame corners: fr = [tr, br, bl, tl]
        tr, br, bl, tl = [mw @ p for p in fr]
        p = bl.lerp(br, u).lerp(tl.lerp(tr, u), v)
        d = (p - mw.translation).normalized()
        h, l, n, i, o, m = sc.ray_cast(dg, mw.translation, d)
        if h: hits[o.name] = hits.get(o.name, 0) + 1
print("HITS", hits)
