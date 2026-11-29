"""Final render of a frame range (used by the main session and the helper session):
    ~/bvenv/bin/python render_part.py -- <blend> <outdir> <f0> <f1>   (720x1280, 16 samples + denoise, PNG)"""
import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 720, 1280
sc.cycles.samples = 14; sc.cycles.use_denoising = True
sc.render.use_motion_blur = False
sc.render.use_persistent_data = True
os.makedirs(a[1], exist_ok=True)
for f in range(int(a[2]), int(a[3]) + 1):
    fp = f"{a[1]}/f{f:04d}.png"
    if os.path.exists(fp):
        continue
    sc.frame_set(f); sc.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    print("FRAME", f, flush=True)
