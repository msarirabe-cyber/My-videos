"""render a strip of a mocap clip on the man: every STEP s.  usage: -- OUT clip start end [step]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sb import *
a = sys.argv[sys.argv.index('--') + 1:]; OUT, CLIP, T0, T1 = a[0], a[1], float(a[2]), float(a[3]); STEP = float(a[4]) if len(a) > 4 else 0.5
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
arm, meshes, objs = load_man()
q = mocap.Sequence(fps=FPS); q.add(CLIP, start=T0, end=T1)
res = mocap.apply(arm, q, start_frame=1, at=(0, 0), heading=-60)
world((0.8, 0.8, 0.8), 1.0); area((1, -2, 3), (40, 0, 20), 3, 400)
bpy.ops.mesh.primitive_plane_add(size=10)
camera((0, -4.2, 1.0), (0, 0, 0.8), 30)
from PIL import Image
ims = []; n = int((T1 - T0) / STEP) + 1
for i in range(n):
    f = 1 + int(i * STEP * FPS); sc.frame_set(f); render(f'{OUT}/_c{i}.png', 200, 300, 4); ims.append(Image.open(f'{OUT}/_c{i}.png').convert('RGB'))
W = Image.new('RGB', (200 * len(ims), 300), 'white')
from PIL import ImageDraw
for i, im in enumerate(ims):
    W.paste(im, (200 * i, 0)); ImageDraw.Draw(W).text((200 * i + 5, 5), '%.1f' % (T0 + i * STEP), fill=(255, 0, 0))
W.save(f'{OUT}/strip_{CLIP}.jpg'); os._exit(0)
