"""render a frame range of the final (720x1280):
   python render_part.py <first_frame> <last_frame> <out_dir>
   (builds the scene from the scripts first, so every session gets the exact same look)"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene, anim, stage
f0, f1, out = int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]
os.makedirs(out, exist_ok=True)
o = scene.build(); a = anim.animate(o); stage.stage(o, a); stage.make_camera(o, a)
stage.aim_head_at_camera(o, a, 'cashier', [1, 2, 3, 4, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16])
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 720, 1280
sc.cycles.samples = 16
sc.render.image_settings.file_format = 'PNG'
for f in range(f0, f1 + 1):
    p = f'{out}/f_{f:04d}.png'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    print('DONE', f, flush=True)
