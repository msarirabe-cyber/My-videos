import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene import *
OUT = sys.argv[sys.argv.index('--') + 1]
su.clear(); render_setup((540, 960), 16)
bpy.ops.import_scene.gltf(filepath=REPO + '/assets/buildings/bathroom_interior/scene.gltf')
bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = 3
area('C', (3.7, 3.6, 2.7), (0, 0, 0), 1.5, 400, (1, 0.9, 0.8))
cam = make_cam()
views = {'b1': ((3.7, 2.3, 1.6), (3.7, 5.3, 0.6), 16), 'b2': ((3.7, 5.2, 1.6), (3.7, 2.2, 0.6), 16),
         'b3': ((4.6, 3.6, 1.6), (2.6, 3.6, 0.6), 16), 'b4': ((2.7, 3.6, 1.6), (4.8, 3.6, 0.6), 16)}
for n, (l, t, lens) in views.items():
    aim(cam, l, t, lens); bpy.context.scene.render.filepath = f'{OUT}/{n}.png'; bpy.ops.render.render(write_still=True)
