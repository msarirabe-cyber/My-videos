import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from build import *
import mocap
clip, out = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_plane_add(size=20)
you, ym, _ = load_char('you')
seq = mocap.Sequence(fps=24); seq.add(clip)
res = mocap.apply(you, seq, start_frame=1, at=(0, 0), heading=0)
print('FRAMES', res.frames)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = 240; sc.render.resolution_y = 240
pass
import numpy as np
from PIL import Image, ImageDraw
n = res.frames[1]; step = max(1, n // 36); ims = []
for f in range(1, n + 1, step):
    sc.frame_set(f); hp = you.matrix_world @ you.pose.bones[0].head; camera((hp.x + 2.4, hp.y - 2.4, 1.3), (hp.x, hp.y, 0.8), 35); sc.render.filepath = '/tmp/claude-0/x/cv_'+clip+'_t.png'; bpy.ops.render.render(write_still=True)
    im = Image.open('/tmp/claude-0/x/cv_'+clip+'_t.png').convert('RGB'); ImageDraw.Draw(im).text((4, 4), f'{(f-1)/24:.2f}s', fill='red'); ims.append(im)
W = Image.new('RGB', (240 * 9, 240 * ((len(ims) + 8) // 9)))
for i, im in enumerate(ims): W.paste(im, ((i % 9) * 240, (i // 9) * 240))
W.save(out); os._exit(0)
