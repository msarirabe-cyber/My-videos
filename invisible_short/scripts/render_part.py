"""Render a frame range of the baked scene.
    python render_part.py <scene.blend> <first> <last> <out_dir> [preview|final|sheet]
final   : 720x1280 Cycles, fast settings (upscaled to 1080x1920 afterwards)
preview : 540x960 Cycles, fewer samples
sheet   : 360x640 Workbench (frame-by-frame check)
Skips frames already rendered (safe to restart)."""
import bpy, sys, os, time
blend, f0, f1, out, mode = sys.argv[-5], int(sys.argv[-4]), int(sys.argv[-3]), sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=blend)
s = bpy.context.scene
os.makedirs(out, exist_ok=True)
s.render.use_motion_blur = False
s.render.image_settings.file_format = 'PNG'
if mode == 'sheet':
    s.render.engine = 'BLENDER_WORKBENCH'
    s.display.shading.light = 'STUDIO'; s.display.shading.color_type = 'MATERIAL'
    s.display.shading.show_shadows = True
    s.render.resolution_x, s.render.resolution_y = 360, 640
else:
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
    s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = 0.05
    s.cycles.max_bounces = 4; s.cycles.diffuse_bounces = 2; s.cycles.glossy_bounces = 2
    s.cycles.transmission_bounces = 2; s.cycles.transparent_max_bounces = 6
    s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.render.use_persistent_data = True
    if mode == 'preview':
        s.render.resolution_x, s.render.resolution_y = 540, 960; s.cycles.samples = 6
    else:
        s.render.resolution_x, s.render.resolution_y = 720, 1280; s.cycles.samples = 10
s.render.resolution_percentage = 100
for f in range(f0, f1 + 1):
    p = os.path.join(out, f'{f:04d}.png')
    if os.path.exists(p) and os.path.getsize(p) > 0:
        continue
    t = time.time()
    s.frame_set(f)
    s.render.filepath = p
    bpy.ops.render.render(write_still=True)
    print(f'FRAME {f} {time.time() - t:.1f}s', flush=True)
print('PART DONE', flush=True)
