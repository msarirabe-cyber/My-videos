import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cs import *
from PIL import Image
OUT = f'{VID}/stills'; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS
root, bar = load_bar(); bar_lights()
mn_arm, mn_meshes, _ = load_man_seated(60)
wroot, warm, wme = load_woman(); seat_woman(wroot, warm, wme)
# woman placement: x, y, then lower until she sits on the bench
wroot.location = Vector((WOM_X, SEAT_Y - 0.14, 0.9)); bpy.context.view_layer.update()
for _ in range(6):
    z = lowest_over_seat(wme); wroot.location.z -= (z - SEAT_Z - 0.003); bpy.context.view_layer.update()
print('WOMAN LOWEST', lowest_over_seat(wme), 'SEAT', SEAT_Z)
sc.frame_set(2)
def shot(name, loc, look, lens, ps=True):
    camera(loc, look, lens); B.render(f'{OUT}/_raw.png', 270, 480, 8)
    a = np.array(Image.open(f'{OUT}/_raw.png').convert('RGB')); Image.fromarray(ps1.post_array(a, (540, 960))).save(f'{OUT}/{name}.png')
B.ps1_apply(bar, 128, 0.5)
mid = Vector(((MAN_X + WOM_X) / 2, SEAT_Y, 1.0))
shot('c_front', (-5.8, 20.5, 1.35), mid, 30)
shot('c_her', (-6.1, 19.9, 1.3), Vector((WOM_X, SEAT_Y, 1.3)), 85)
shot('c_him', (-5.5, 20.2, 1.25), Vector((MAN_X, SEAT_Y, 1.2)), 45)
shot('c_aisle', (-3.6, 18.9, 1.4), mid, 32)
os._exit(0)
