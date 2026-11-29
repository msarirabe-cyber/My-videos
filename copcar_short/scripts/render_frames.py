"""render frames of a saved scene: render_frames.py -- <blend> <outdir> <f0> <f1> <step> <width> <samples>"""
import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:]
blend, out, f0, f1, step, w, spp = a[0], a[1], int(a[2]), int(a[3]), int(a[4]), int(a[5]), int(a[6])
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = w, w * 16 // 9
sc.cycles.samples = spp
os.makedirs(out, exist_ok=True)
for f in range(f0, f1 + 1, step):
    fp = f"{out}/f{f:04d}.png"
    if os.path.exists(fp):
        continue
    sc.frame_set(f); sc.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    print("FRAME", f, flush=True)
