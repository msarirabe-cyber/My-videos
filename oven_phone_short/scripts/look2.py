import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene import *
OUT = sys.argv[sys.argv.index('--') + 1]
su.clear(); render_setup((540, 960), 16); load_apartment()
for i, (x, y) in enumerate([(3.0, -1.2), (4.4, 0.6), (1.2, -0.6), (2.6, 0.9), (3.5, 1.8), (-1.5, -1.5), (-1.5, 1.5), (0.5, -2.5), (4.5, -2.5)]):
    area(f'Ceil{i}', (x, y, 2.30), (0, 0, 0), 0.8, 250, (1.0, 0.8, 0.6), 'DISK')
cam = make_cam()
views = {'w1': ((2.9, -0.6, 1.5), (2.9, -2.7, 1.1), 20), 'w2': ((5.0, 0.0, 1.6), (5.5, 2.5, 0.8), 18),
         'w3': ((1.0, 1.0, 1.6), (-3.0, 2.0, 0.8), 16), 'w4': ((1.0, -1.0, 1.6), (-3.0, -2.5, 0.8), 16),
         'w5': ((4.0, 0.5, 1.6), (5.5, -2.0, 0.8), 18), 'w6': ((2.0, 1.0, 1.6), (2.0, 2.7, 0.6), 18)}
for n, (l, t, lens) in views.items():
    aim(cam, l, t, lens); bpy.context.scene.render.filepath = f'{OUT}/{n}.png'; bpy.ops.render.render(write_still=True)
