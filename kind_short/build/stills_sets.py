"""Checkpoint 1: stills of the main sets (from the planned stage camera) and the key props."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from common import *
import sets, common

OUT = sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
which = sys.argv[-2].split(',')
for nm in which:
    su.clear(); common._mats.clear()
    cam = render_setup((540, 960) if nm != 'props' else (1100, 620), int(os.environ.get('KIND_SPP', '40')))
    world_daylight()
    if nm == 'props':
        box('floor', (0, 0, -0.05), (40, 40, 0.1), tiles_mat('paving', (0.80, 0.78, 0.74), (0.66, 0.64, 0.60)))
        box('backwall', (0, 3.2, 4), (40, 0.4, 8), mat('backwall', (0.93, 0.90, 0.84), 0.9))
        apple = load_apple()
        items = []
        s = make_stroller(); s.location = (-1.6, 1.6, 0)
        c = make_cart(); c.location = (0.2, 1.7, 0)
        g = make_guitar(); g.location = (1.55, 2.2, 0.26); g.rotation_euler = (math.radians(-12), 0, 0)
        gc = make_guitar_case(); gc.location = (1.55, 1.2, 0)
        for i, p in enumerate(((1.3, 1.15), (1.5, 1.25), (1.8, 1.18), (1.65, 1.1))):
            make_coin(None, (p[0], p[1], 0.124))
        bs = make_box_stack(4); bs.location = (-1.75, 0.2, 0)
        pb = make_paper_bag(False); pb.location = (-1.0, 0.25, 0)
        for i in range(4):
            a = copy_obj(apple); a.location = (-1.06 + (i % 2) * 0.11, 0.22 + (i // 2) * 0.07, 0.33 + 0.02 * i)
        a = copy_obj(apple); a.location = (-0.72, 0.1, 0.041)
        apple.location = (-0.6, 0.3, 0.041)
        bk = make_ladder_bucket(); bk.location = (-0.25, 0.3, 0)
        br = make_brush(); br.location = (-0.25, 0.02, 0.012); br.rotation_euler = (math.pi / 2, 0, 0.6)
        tr = make_tray(); tr.location = (0.45, 0.25, 0.0)
        for i, p in enumerate(((0.40, 0.30), (0.52, 0.18))):
            gl = make_glass(i == 0, (1.0, 0.55, 0.05) if i == 0 else (0.75, 0.1, 0.15)); gl.location = (p[0], p[1], 0.01)
        k = make_kite(); k.location = (0.75, 2.95, 0.62); k.rotation_euler = (math.radians(-14), 0, 0.1)
        np_ = make_newspaper(); np_.location = (0.85, 0.05, 0.028); np_.rotation_euler = (0, math.pi / 2, 0.4)
        for i in range(5):
            l = make_letter(i); l.location = (1.25 + 0.03 * i, 0.05 + 0.02 * i, 0.002 + i * 0.004); l.rotation_euler = (0, 0, 0.25 * i)
        look_at(cam, (0, -3.6, 2.0), (0, 0.85, 0.42), 40)
    else:
        info = sets.SETS[nm]()
        sets.stage_camera(cam, width=5.0 if nm != 'plaza' else 7.5, lens=35, z=1.45)
    bpy.context.scene.render.filepath = os.path.join(OUT, f'set_{nm}.png')
    bpy.ops.render.render(write_still=True)
    print('DONE', nm)
