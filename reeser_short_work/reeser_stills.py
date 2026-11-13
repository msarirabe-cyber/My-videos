"""checkpoint-1 stills: landlady, burned chair with the ash figure, the untouched room. usage: reeser_stills.py OUTDIR [W H samples]"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
from reeser_set import *
from reeser_chars import Landlady, arms_out
from keith_crowd import walk
from chars import stand_pose, remap

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = a[0]; W, H, SPP = (int(a[1]), int(a[2]), int(a[3])) if len(a) > 3 else (540, 960, 32)
os.makedirs(OUT, exist_ok=True)
S = build_set()
L = interior_light()
render_setup((W, H), SPP)
cam = cam_obj(28)
c, f, sd = S['chair_c'], S['fwd'], S['side']
only = os.environ.get('ONLY', 'chair,slipper,room,landlady').split(',')

def shot(name, loc, tgt, lens=28):
    cam.data.lens = lens; aim(cam, loc, tgt)
    bpy.context.scene.render.filepath = os.path.join(OUT, name + '.jpg'); bpy.ops.render.render(write_still=True)
    print('STILL', name)

if 'chair' in only:
    shot('still_chair_ash', c + f * 1.25 - sd * 1.45 + Vector((0, 0, 1.05)), c + f * 0.35 + Vector((0, 0, 0.5)), 26)
if 'debug' in only:
    shot('dbg_top', c + Vector((0, 0, 2.6)) + f * 0.01, c, 24)
    shot('dbg_side', c + sd * 2.4 + Vector((0, 0, 0.8)), c + Vector((0, 0, 0.6)), 30)
if 'slipper' in only:
    s = S['slipper'].matrix_world.translation
    shot('still_slipper', s + f * 0.75 - sd * 0.4 + Vector((0, 0, 0.6)), s + Vector((0, 0, 0.03)) - f * 0.1, 40)
if 'room' in only:
    shot('still_room', Vector((RX1 - 0.4, -4.7, 1.55)), Vector((0.8, -0.4, 1.0)), 16)
    shot('still_room2', Vector((2.6, -0.9, 1.5)), Vector((0.9, -5.0, 1.25)), 18)
if 'landlady' in only:
    LL = Landlady()
    hx = S['hall']['x0'] + 0.75
    pose = remap(stand_pose(), LL.map); arms_out(pose); pose['yaw'] = math.atan2(0, 1)       # facing -Y down the hall
    walk(LL, 0.0, Vector((hx, -1.6, 0)), Vector((0, -1, 0)), 1, lambda x, y: 0.0, w_wk=0.0, extra=arms_out)
    for o in bpy.data.objects:
        if o.name.startswith('Ceiling') or o.name.startswith('HallCeil'): pass
    shot('still_landlady', Vector((hx + 0.35, -4.4, 1.25)), Vector((hx, -1.6, 0.95)), 30)
print('DONE')
