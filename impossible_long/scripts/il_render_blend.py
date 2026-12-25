"""render frames FIRST..LAST of the saved impossible_long scene as JPEG into OUTDIR (skipping frames already there).
  python il_render_blend.py -- SCENE.blend FIRST LAST OUTDIR"""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]
blend, f0, f1, out = a[0], int(a[1]), int(a[2]), a[3]
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
if os.environ.get('SAMP'): sc.cycles.samples = int(os.environ['SAMP'])
st = sc.render.image_settings; st.file_format = 'JPEG'; st.quality = 97; st.color_mode = 'RGB'
os.makedirs(out, exist_ok=True)
for f in range(f0, f1 + 1):
    p = os.path.join(out, f'{f:04d}.jpg')
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p + '.tmp.jpg'; bpy.ops.render.render(write_still=True)
    os.replace(p + '.tmp.jpg', p); print('DONE', f, flush=True)
os._exit(0)
