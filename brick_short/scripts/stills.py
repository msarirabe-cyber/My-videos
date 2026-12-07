import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import bk, math
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
S = bk.build_set(); L = bk.night_lights()
pane = bk.Pane((-0.55, 2.68))
r1, m1, b1 = bk.load_robber('r1'); r2, m2, b2 = bk.load_robber('r2')
bk.scale_to(r1, m1, 1.79); bk.scale_to(r2, m2, 1.76)
for a in (r1, r2): print('HEIGHT', a.name, a.scale)
import mocap
for arm, at, hd in ((r1, (4.1, -0.15), -90), (r2, (3.5, -0.75), -90)):
    seq = mocap.Sequence(fps=24); seq.add('idle_still', start=0.5, end=1.0)
    mocap.apply(arm, seq, start_frame=1, at=at, heading=hd, floor_z=bk.FLOOR)
bpy.context.scene.frame_set(5)
brick = bk.make_brick(); brick.location = (4.4, 0.6, bk.FLOOR + 0.034)
tape, blade = bk.make_tape_measure(); tape.location = (4.3, 0.9, bk.FLOOR); blade.scale.x = 2.0
lab = bk.label('3"', 'LAB3', 0.06); lab.location = (4.6, 0.75, bk.FLOOR + 0.2)
lab2 = bk.label('15 lb', 'LAB15', 0.05); lab2.location = (4.45, 0.6, bk.FLOOR + 0.2)
bird = bk.make_bird('BIRD0'); bird.location = (4.3, 0.4, bk.FLOOR + 0.25)
tooth = bk.make_tooth(); tooth.location = (4.25, 0.55, bk.FLOOR + 0.01)
bpy.context.view_layer.update()
for nm, loc, look, lens in (('set_street', (11.0, 2.5, 2.2), (3.0, -0.4, 2.6), 22),
                           ('robbers_back', (6.2, -0.5, 2.5), (3.6, -0.45, 2.1), 30),
                           ('robbers_side', (3.6, -4.2, 2.0), (3.6, -0.4, 2.0), 30),
                           ('robbers_front_inside', (1.2, -0.4, 2.3), (3.8, -0.4, 2.0), 30),
                           ('props', (4.75, 0.62, bk.FLOOR + 0.35), (4.35, 0.65, bk.FLOOR + 0.07), 35)):
    bk.camera(loc, look, lens)
    bk.render(f'{OUT}/{nm}_raw.png', 540, 960, 16)
# PS1 versions
bk.ps1.textures([o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(('R1', 'R2'))], 128)
bk.ps1.textures([o for o in bpy.data.objects if o.name.startswith(('R1', 'R2'))], 128)
bk.ps1.decimate(S['bank'], 0.5); bk.ps1.wobble(S['bank'])
from PIL import Image
import numpy as np
for nm, loc, look, lens in (('set_street', (11.0, 2.5, 2.2), (3.0, -0.4, 2.6), 22), ('robbers_back', (6.2, -0.5, 2.5), (3.6, -0.45, 2.1), 30),
                            ('robbers_side', (3.6, -4.2, 2.0), (3.6, -0.4, 2.0), 30), ('robbers_front_inside', (1.2, -0.4, 2.3), (3.8, -0.4, 2.0), 30),
                            ('props', (4.75, 0.62, bk.FLOOR + 0.35), (4.35, 0.65, bk.FLOOR + 0.07), 35)):
    bk.camera(loc, look, lens)
    bk.render(f'{OUT}/lo.png', 270, 480, 8)
    a = np.array(Image.open(f'{OUT}/lo.png').convert('RGB'))
    Image.fromarray(bk.ps1.post_array(a, (540, 960))).save(f'{OUT}/{nm}_ps1.png')
os.remove(f'{OUT}/lo.png')
