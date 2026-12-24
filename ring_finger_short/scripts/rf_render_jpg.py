"""render frames FIRST..LAST of the saved ring finger scene as JPEG (quality 95, to save project storage), skipping
frames already there.  usage: python rf_render_jpg.py SCENE.blend FIRST LAST OUTDIR"""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]
blend, f0, f1, out = a[0], int(a[1]), int(a[2]), a[3]
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
if os.environ.get('SAMP'): sc.cycles.samples = int(os.environ['SAMP'])
st = sc.render.image_settings; st.file_format = 'JPEG'; st.quality = 95; st.color_mode = 'RGB'
os.makedirs(out, exist_ok=True)
for f in range(f0, f1 + 1):
    p = os.path.join(out, f'{f:04d}.jpg')
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p + '.tmp.jpg'; bpy.ops.render.render(write_still=True)
    os.replace(p + '.tmp.jpg', p); print('DONE', f, flush=True)
