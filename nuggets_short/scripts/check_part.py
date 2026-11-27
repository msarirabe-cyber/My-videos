"""frame-by-frame check renders (360x640, every frame) + contact sheets:
   python check_part.py <first> <last> <png_dir> <sheet_dir>"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene, anim, stage
f0, f1, out, sheets = int(sys.argv[-4]), int(sys.argv[-3]), sys.argv[-2], sys.argv[-1]
os.makedirs(out, exist_ok=True); os.makedirs(sheets, exist_ok=True)
o = scene.build(); a = anim.animate(o); stage.stage(o, a); stage.make_camera(o, a)
stage.aim_head_at_camera(o, a, 'cashier', [1, 2, 3, 4, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16])
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 360, 640; sc.cycles.samples = 4
for f in range(f0, f1 + 1):
    p = f'{out}/c_{f:04d}.png'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
import subprocess
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sheets.py'), str(f0), str(f1), out, sheets], check=True)
