import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene import *
OUT = sys.argv[sys.argv.index('--') + 1]
su.clear(); render_setup((900, 900), 16); load_apartment()
for o in bpy.data.objects:
    if o.type == 'MESH':
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if min(v.z for v in bb) > 2.0: o.hide_render = True
bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = 8
area('top', (3.5, 1.0, 6), (0, 0, 0), 6, 3000, (1, 1, 1))
cam = make_cam(); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 6.0
cam.location = (3.3, 1.0, 2.25); cam.rotation_euler = (0, 0, 0)
bpy.context.scene.render.filepath = f'{OUT}/top.png'; bpy.ops.render.render(write_still=True)
