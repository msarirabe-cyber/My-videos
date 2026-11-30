import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from world_bits import *
import oven as OV
OUT = sys.argv[sys.argv.index('--') + 1]
su.clear(); render_setup((540, 960), 24); load_apartment()
W = apt_basics()
ov = OV.load_oven(); OV.cut_counter(ov)
OV.door_angle(ov, float(os.environ.get('DOOR', '0')))
print('rack z', ov['rack_z'])
cam = make_cam()
for n, (l, t, lens) in {'oven_front': ((3.0, 0.9, 1.45), (3.33, 2.3, 0.55), 24), 'oven_side': ((2.2, 1.3, 1.2), (3.33, 2.2, 0.5), 22)}.items():
    aim(cam, l, t, lens); bpy.context.scene.render.filepath = f'{OUT}/{n}_{os.environ.get("DOOR","0")}.png'; bpy.ops.render.render(write_still=True)
