import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from interior import *
from sets import world_night
reset(); setup_render(540, 960, 24)
root, objs = build_interior(); bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
for y in (14, 15, 16, 17, 18, 19):
    for z in (1.8, 2.3, 2.8):
        h, l, n, i, ob, m = sc.ray_cast(dg, Vector((2.0, y, z)), Vector((1, 0, 0)))
        if h: print("RAY", y, z, ob.name, round(l.x, 2), [s.material.name for s in ob.material_slots][:2], len(ob.data.vertices))
interior_lights(); build_fireplace()
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0.05
cam = camera(lens=20)
aim(cam, (FP["x"] + 1.2, FP["wall_y"] - 3.2, FP["floor_z"] + 1.5), (FP["x"], FP["wall_y"] - 0.4, FP["floor_z"] + 0.8)); render(os.path.join(ROOT, "build/look/int_fp.png"))
cam.data.lens = 16; aim(cam, (-1.0, 12.8, 1.7), (1.5, 28, 1.3)); render(os.path.join(ROOT, "build/look/int_bar.png"))
