"""smoke test: build (no town/crowd) and render one frame per hero from the front at low res"""
import bpy, sys, os
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'rare_eyes_short/scripts']
os.environ.setdefault('TOWN', '0'); os.environ.setdefault('CROWD', '0')
import re_build as BB, re_scene as S, om_common as C
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; t = float(a[1]) if len(a) > 1 else 3.0
X = BB.build(360, 640, 8); sc = X['sc']; cam = X['cam']
os.makedirs(OUT, exist_ok=True)
sc.frame_set(S.T(t))
for k, (x, y) in S.SPOTS.items():
    if k not in X: continue
    C.aim(cam, V((x, y - 3.2, 1.3)), V((x, y, 1.0)), 35)
    sc.render.filepath = f'{OUT}/{k}.png'; bpy.ops.render.render(write_still=True)
os._exit(0)
