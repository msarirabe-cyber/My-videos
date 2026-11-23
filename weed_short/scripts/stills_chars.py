"""Checkpoint 1 stills: the three characters (idle mocap pose), front/back + face."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
OUT = sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
clear(); cam = render_setup((540, 960), 32)
daylight(sun=2.0, sky=0.35)
g = plane('Ground', (40, 40), (0, 0, 0), ph_material('concrete', 'concrete_pavement', 0.5))
chars = [('idiot', idiot(), 0.0), ('officer_a', officer('cool_man', 'OfficerA', 1.83), -1.1),
         ('officer_b', officer('mr_man_walking', 'OfficerB', 1.80, skin=(0.78, 0.66, 0.58), hair=(0.35, 0.3, 0.28)), 1.1)]
for i, (n, c, x) in enumerate(chars):
    seq = mocap.Sequence(30); seq.add('idle_still', start=1.0, end=4.0)
    res = mocap.apply(c['arm'], seq, start_frame=1, at=(x, 0), heading=0)
    c['res'] = res
bpy.context.scene.frame_set(40)
rim((0, 0, 1.2), (0.3, 1), 3.5, 400, 1.0)
for i, (n, c, x) in enumerate(chars):
    aim(cam, (x + 0.2, -4.2, 1.15), (x, 0, 0.92), 45); still(f'{OUT}/{n}_front.png')
    aim(cam, (x - 0.3, 4.2, 1.2), (x, 0, 0.92), 45); still(f'{OUT}/{n}_back.png')
    P = mocap.target_fk(c['res'].T, c['res'].M, c['res'].hips)
    hd = P[39, c['res'].T.map['Head']]
    aim(cam, (hd[0] + 0.15, hd[1] - 0.75, hd[2] + 0.05), (hd[0], hd[1], hd[2] + 0.03), 70); still(f'{OUT}/{n}_face.png')
