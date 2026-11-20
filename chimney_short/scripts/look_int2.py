import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from lib import *
reset(); setup_render(900, 1100, 12)
objs = import_any(os.path.join(ASSETS, "buildings/barranco_bar/source/bar_end.fbx"))
bpy.context.view_layer.update()
ms = [o for o in objs if o.type == 'MESH']
for o in ms:
    lo, hi = bounds([o])
    if lo[2] > 3.6 or (hi[2] - lo[2] < 0.5 and lo[2] > 4.0): o.hide_render = True
    if hi[0]-lo[0] > 8 and hi[1]-lo[1] > 8 and lo[2] > 3: o.hide_render = True
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 2
cam = camera(); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 27
aim(cam, (0.3, 24.4, 40), (0.3, 24.41, 0)); render(os.path.join(ROOT, "build/look/int_plan.png"))
