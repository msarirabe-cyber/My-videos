"""Render frames of a scene .blend with the PS1 look: internal 480x270 render, textures shrunk to <=128 px
with nearest sampling, then 15-bit colour + ordered dither and nearest upscale to the output size.
usage: render6.py <blend> <outdir> <first> <last> [step] [samples] [out_w]"""
import sys
sys.path.insert(0, '/home/user/My-videos/iq30_video/scripts68')
import bpy, os
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
blend, outdir, f0, f1 = argv[0], argv[1], int(argv[2]), int(argv[3])
step = int(argv[4]) if len(argv) > 4 else 1
samples = int(argv[5]) if len(argv) > 5 else 12
out_w = int(argv[6]) if len(argv) > 6 else 960
bpy.ops.wm.open_mainfile(filepath=blend)
from common import ps1_pass
os.makedirs(outdir, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.render.use_motion_blur = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 480, 270, 100
for m in bpy.data.materials:
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE':
                n.interpolation = 'Closest'
for img in bpy.data.images:
    try:
        w, h = img.size
        if w > 128 and img.source == 'FILE':
            img.scale(128, max(1, int(128 * h / w)))
    except Exception:
        pass
for f in range(f0, f1 + 1, step):
    sc.frame_set(f)
    lo = os.path.join(outdir, 'lo_%04d.png' % f)
    sc.render.filepath = lo
    bpy.ops.render.render(write_still=True)
    ps1_pass(lo, os.path.join(outdir, 'f_%04d.png' % f), (out_w, out_w * 9 // 16))
    os.remove(lo)
print('RENDER_DONE')
