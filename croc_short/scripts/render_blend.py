"""render frames from a saved scene: python render_blend.py SCENE.blend OUTDIR WxH SAMPLES F0 F1 [STEP] [OFFSET]
(the saved scene already holds every fix; frames that exist are skipped)"""
import sys, os, bpy
a = sys.argv[1:]
blend, out, res, smp, f0, f1 = a[0], a[1], a[2], int(a[3]), int(a[4]), int(a[5])
step = int(a[6]) if len(a) > 6 else 1; off = int(a[7]) if len(a) > 7 else 0
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene
w, h = (int(v) for v in res.split('x'))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
sc.cycles.samples = smp; sc.render.use_motion_blur = False
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93
os.makedirs(out, exist_ok=True)
for f in range(f0 + off, f1 + 1, step):
    p = os.path.join(out, 'f%04d.jpg' % f)
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True); print('frame', f, flush=True)
os._exit(0)
