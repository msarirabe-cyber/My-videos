import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
from sued_common import *
from sued_env import *
OUT, which = sys.argv[-2], sys.argv[-1]
render_setup((540, 960), 32); sc = bpy.context.scene; cam = cam_obj(24)
shots = []
if which == 'mug':
    S = mugshot_set(); S['placard'].location = (0, -0.25, 1.25)
    area('MugKey', (0, -3, 2.0), (0, 0, 1.5), 160, 1.5); area('MugFill', (-2, -2, 2.5), (0, 0, 1.5), 50, 3); world_color((0.5, 0.5, 0.5), 0.08)
    shots = [((0.0, -3.6, 1.5), (0, 0, 1.4), 26)]
elif which in ('day', 'night'):
    S = street_set(night=(which == 'night'))
    shots = [((7.5, -6, 1.7), (4.5, 6, 1.3), 22), ((2.0, 8.0, 1.6), (5.2, 0.0, 1.2), 22)]
elif which == 'door':
    S = house_front_set(True)
    shots = [((1.6, -4.5, 1.6), (0, 0, 1.3), 24)]
elif which == 'court':
    S = courtroom_set()
    shots = [((0.8, -3.5, 1.7), (0, 3.4, 1.7), 22), ((1.2, 1.3, 1.5), (0, 3.4, 1.5), 28)]
elif which == 'cell':
    S = cell_set()
    shots = [((0.5, -3.3, 1.55), (0, 0.4, 1.0), 20), ((-0.6, -1.2, 1.7), (0.6, 0.6, 0.6), 18)]
for i, (l, t, lens) in enumerate(shots):
    aim(cam, l, t); cam.data.lens = lens; sc.render.filepath = os.path.join(OUT, f'{which}{i}.jpg'); bpy.ops.render.render(write_still=True)
