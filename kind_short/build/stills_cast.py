"""Checkpoint 1: stills of every character (each posed with a mocap frame)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from common import *

OUT = sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
which = sys.argv[-2].split(',')
su.clear()
cam = render_setup((720, 960), 40)
world_daylight()
fl = box('floor', (0, 0, -0.05), (60, 60, 0.1), tiles_mat('paving', (0.80, 0.78, 0.74), (0.66, 0.64, 0.60)))
box('backwall', (0, 7, 5), (80, 0.4, 10), mat('backwall', (0.93, 0.90, 0.84), 0.9))
POSE = {'Hero': ('walk', 1.0), 'Dad': ('idle', 0.6), 'Shopper': ('idle', 1.0), 'Painter': ('idle', 1.4), 'FruitMan': ('idle', 0.8),
        'Musician': ('idle', 1.2), 'Waiter': ('idle', 0.5), 'KiteGuy': ('idle', 1.6), 'Courier': ('idle', 1.0)}
for i, nm in enumerate(which):
    x = (i - len(which) / 2) * 6.0
    c = make_hero((x, 0, 0)) if nm == 'Hero' else make_person(nm, (x, 0, 0))
    clip, t = POSE[nm]
    if nm == 'Hero':
        base = mocap.Sequence(FPS); base.add('walk', start=0.0, end=t + 0.2)
        seq = Layered(base).layer(carry_seq(60), RARM, 1.0)
        res = mocap.apply(c.arm, seq, start_frame=1, at=(x, 0), heading=90)
    else:
        res = pose_from_clip(c, clip, t, at=(x, 0), heading=0)
    f = res.frames[1] - 3
    bpy.context.scene.frame_set(f)
    if nm == 'Hero':
        curl_fingers(c, 'Right', 1.0, 0.8)
    bpy.context.view_layer.update()
    hp = res.hips[f - res.frames[0]]
    for tag, yaw, dist, zc in (('front', 18, 4.3, 0.95), ('back', 150, 4.3, 0.95), ('face', 12, 1.5, c.height - 0.14)):
        a = math.radians(yaw + (90 if nm == 'Hero' else 0))
        hd = bone_world(c, 'Head')
        tgt = (hp[0], hp[1], zc) if tag != 'face' else (hd[0], hd[1], hd[2] + 0.06)
        zc = tgt[2]
        pos = (tgt[0] + math.sin(a) * dist, tgt[1] - math.cos(a) * dist, zc + (0.25 if tag != 'face' else 0.02))
        look_at(cam, pos, tgt, 50 if tag != 'face' else 70)
        bpy.context.scene.render.filepath = os.path.join(OUT, f'{nm}_{tag}.png')
        bpy.ops.render.render(write_still=True)
    print('DONE', nm)
