"""render frames: render_range.py F0 F1 OUTDIR [W H SPP]"""
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
a = sys.argv[sys.argv.index('--') + 1:]
f0, f1, out = int(a[0]), int(a[1]), a[2]
W, H, spp = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (720, 1280, 32)
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '..', 'build', 'museum_anim.blend'))
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 3; sc.cycles.transmission_bounces = 4
sc.render.use_motion_blur = False
sc.render.image_settings.file_format = 'PNG'
os.makedirs(out, exist_ok=True)
for f in range(f0, f1 + 1):
    p = os.path.join(out, f'f_{f:04d}.png')
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
print('RENDER DONE', f0, f1)
