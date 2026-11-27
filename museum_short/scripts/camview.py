"""render camera views at frames: camview.py f1,f2,..  -> build/q/cv_sheet.jpg"""
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index('--') + 1:]
frs = [int(x) for x in args[0].split(',')]
spp = int(args[1]) if len(args) > 1 else 10
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum_anim.blend'))
sc = bpy.context.scene; sc.cycles.samples = spp; sc.render.resolution_x, sc.render.resolution_y = 270, 480; sc.render.resolution_percentage = 100
out = []
for f in frs:
    sc.frame_set(f); p = os.path.join(HERE, '..', 'build', 'q', f'cv_{f:04d}.png'); sc.render.filepath = p
    bpy.ops.render.render(write_still=True); out.append(p)
from PIL import Image, ImageDraw
ims = [Image.open(p).convert('RGB') for p in out]
n = len(ims); cols = min(n, 8); rows = (n + cols - 1) // cols
W = Image.new('RGB', (270 * cols, 480 * rows))
for i, (im, f) in enumerate(zip(ims, frs)):
    ImageDraw.Draw(im).text((5, 5), str(f), fill=(255, 0, 0)); W.paste(im, ((i % cols) * 270, (i // cols) * 480))
W.save(os.path.join(HERE, '..', 'build', 'q', 'cv_sheet.jpg'))
