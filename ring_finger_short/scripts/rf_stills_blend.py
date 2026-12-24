"""stills of the key beats from the saved scene: python rf_stills_blend.py -- SCENE.blend OUTDIR [W H SAMP] [FRAMES=a,b]"""
import bpy, sys, os, json
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); sc = bpy.context.scene; out = a[1]; os.makedirs(out, exist_ok=True)
if len(a) > 4: sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples = int(a[2]), int(a[3]), int(a[4])
beats = json.loads(sc['beats'])
extra = os.environ.get('FRAMES')
items = list(beats.items()) + ([(f'f{int(x):04d}', int(x)) for x in extra.split(',')] if extra else [])
only = os.environ.get('SHOTS')
for nm, f in items:
    if only and nm not in only.split(','): continue
    sc.frame_set(f); sc.render.filepath = os.path.join(out, f'{nm}.png'); bpy.ops.render.render(write_still=True)
    print('STILL', nm, f, flush=True)
os._exit(0)
