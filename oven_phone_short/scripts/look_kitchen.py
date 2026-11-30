import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene import *
OUT = sys.argv[sys.argv.index('--') + 1]
su.clear(); render_setup((540, 960), 16); load_apartment()
for i, (x, y) in enumerate([(3.0, -1.2), (4.4, 0.6), (1.2, -0.6), (2.6, 0.9), (3.5, 1.8)]):
    area(f'Ceil{i}', (x, y, 2.30), (0, 0, 0), 0.8, 250, (1.0, 0.8, 0.6), 'DISK')
cam = make_cam()
views = {'k_back': ((3.4, 0.2, 1.6), (3.4, 2.6, 0.6), 18), 'k_island': ((1.5, 1.2, 1.6), (4.0, 0.6, 0.6), 18),
         'k_side': ((5.2, 1.0, 1.5), (2.5, 2.0, 0.6), 18), 'k_wide': ((0.0, -2.5, 1.9), (3.5, 1.5, 0.5), 16),
         'desk': ((1.5, -3.2, 1.6), (3.3, -1.2, 0.7), 20), 'room_w': ((5.0, -3.5, 2.0), (-2.0, 0.5, 0.6), 14)}
for n, (l, t, lens) in views.items():
    aim(cam, l, t, lens); bpy.context.scene.render.filepath = f'{OUT}/{n}.png'; bpy.ops.render.render(write_still=True)
