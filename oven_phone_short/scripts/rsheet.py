"""render selected frames of a .blend at low res and make a numbered contact sheet
   python rsheet.py file.blend outdir f0 f1 step [w h samples]"""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]
blend, out, f0, f1, st = a[0], a[1], int(a[2]), int(a[3]), int(a[4])
w, h, spp = (int(a[5]), int(a[6]), int(a[7])) if len(a) > 7 else (270, 480, 8)
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100
sc.cycles.samples = spp
os.makedirs(out, exist_ok=True)
for f in range(f0, f1 + 1, st):
    sc.frame_set(f); sc.render.filepath = f'{out}/f{f:04d}.png'
    bpy.ops.render.render(write_still=True)
