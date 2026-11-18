"""Build the whole short (or a part of it) into a .blend.

usage: python build.py -- OUT.blend [last_frame]
"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import chars, rig, prep, sets, common, cast, anim
from anim import Track, Shot, idle, bake, key_root, key_shape, FPS
from mathutils import Vector
from poses import ARMS_CROSSED

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]
LAST = int(argv[1]) if len(argv) > 1 else 1455
NF = 1455

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.frame_start, S.frame_end = 0, LAST
S.render.fps = FPS

F = sets.build_factory(NF)
OFF = sets.build_office()
BATH = sets.build_bathroom()
LET = sets.build_letters()
sets.build_world()
for b in sets.BOXES:
    f0 = int(((-2.75 - b['x0']) / sets.BELT_V) * FPS)
    sets.set_flaps(b, f0, f0 + 12)
EMPTY_IDX = None
import scenes as _sc
sets.animate_robots(min(NF, LAST + 5), list(_sc.EMPTIES))

# fan spins all film
rot = F['fan']['rotor']
rot.rotation_euler = (0, 0, 0); rot.keyframe_insert('rotation_euler', index=1, frame=0)
rot.rotation_euler = (0, 2 * math.pi * 14 * NF / FPS, 0); rot.keyframe_insert('rotation_euler', index=1, frame=NF)
sets.lin(rot)

worker = cast.worker()
W = Vector((sets.FAN_X - 0.85, 0.95, 0))

cam = common.camera(lens=24)
S.render.use_motion_blur = True
S.render.motion_blur_shutter = 0.5

# =========================================================== SCENE A  0.00-4.20 (f0-126)
wink_track = Track()
wt = Track()
wt.key(0.0, head=(0.0, 0, 0.0))
wt.key(1.6, head=(0.04, 0, 0.12))               # turns to the camera as it arrives
wt.key(2.15, head=(0.06, -0.10, 0.14))          # cheeky head tilt with the wink
wt.key(2.6, head=(0.03, -0.04, 0.10))
wt.key(4.2, head=(0.0, 0, 0.35))                # glances at his fan


def worker_A(t, f):
    P = idle(worker, t, seed=0.3)
    o = wt.at(t)
    P['head'] = tuple(a + b for a, b in zip(P['head'], o['head']))
    return P


WORKER_A = worker_A
if getattr(worker, 'wink', None) is not None:
    for f, v in ((0, 0), (64, 0), (67, 1), (73, 1), (77, 0)):
        key_shape(worker.wink, f, v)

FAN = F['fan']['root'].location.copy()
face = W + Vector((0, -0.04, 1.60))
shots = [
    Shot(0, 62, [(0.0, (-4.6, -0.42, 1.18), (-1.0, 0.0, 1.0), 22),
                 (0.45, (-1.6, -0.45, 1.22), (1.8, 0.3, 1.15), 22),
                 (0.80, (1.3, -0.85, 1.45), (W.x, W.y, 1.45), 24),
                 (1.0, (W.x + 0.30, -0.80, 1.55), (W.x, W.y, 1.50), 26)], 'linear'),
    Shot(63, 78, [(0.0, (W.x + 0.30, -0.80, 1.55), (W.x, W.y, 1.50), 26),
                  (1.0, (W.x + 0.10, W.y - 0.70, 1.64), face, 42)], 'out'),
    Shot(79, 126, [(0.0, (FAN.x - 0.75, -1.15, 1.45), (FAN.x, FAN.y, 1.12), 28),
                   (0.6, (FAN.x - 0.15, -0.55, 1.25), (FAN.x, FAN.y, 1.12), 36),
                   (1.0, (FAN.x + 0.12, -0.42, 1.2), (FAN.x, FAN.y, 1.12), 40)], 'out'),
    # =========================================================== SCENE B 4.20-7.30 (f127-219)
    Shot(127, 219, [(0.0, (-62, -72, 36), (0, 0, 8), 24),
                    (0.40, (-24, -34, 30), (0, 0, 8), 22),
                    (0.72, (-1.0, -5.0, 20), (0, -1, 9), 20),
                    (0.88, (0.0, -2.8, 9.5), (0.5, 1.5, 2.0), 20),
                    (1.0, (0.4, -1.3, 4.2), (1.0, 2.0, 1.0), 20)], 'linear'),
]
whips = [(74, 78, -55, 0), (121, 126, 0, 70), (215, 219, 0, -40)]
import scenes
ceo = cast.ceo()
engs = [cast.engineer(i) for i in range(3)]
customer = cast.customer(os.environ['TP_TEX'])
bear = cast.mascot()
scenes.build(S, F, OFF, BATH, LET, worker, ceo, engs, customer, bear, cam, LAST, shots, whips,
             worker_segs=[(0, 126, lambda t, f: (worker_A(t, f), W, 0.0))])
anim.bake_camera(cam, [s for s in shots if s.f0 <= LAST], whips)
anim.cut_keys(cam, [s.f1 for s in shots])   # hard cuts: hold the last frame of each shot
S.render.motion_blur_position = 'START'

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('BUILT', OUT)
