"""render frames FIRST..LAST of a saved six_million_short scene (made by SAVE=... sm_render.py), skipping frames already
there.  usage: python render_blend.py SCENE.blend FIRST LAST OUTDIR [EVERY]   env REVERSE=1 goes backwards, LIST=a,b,c renders those frames first"""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
blend, f0, f1, out = a[0], int(a[1]), int(a[2]), a[3]
every = int(a[4]) if len(a) > 4 else 1
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
if os.environ.get('RES'):
    w, h = os.environ['RES'].split('x'); sc.render.resolution_x, sc.render.resolution_y = int(w), int(h)
if os.environ.get('SAMP'): sc.cycles.samples = int(os.environ['SAMP'])
os.makedirs(out, exist_ok=True)
fr = list(range(f0, f1 + 1, every))
if os.environ.get('REVERSE'): fr = fr[::-1]
if os.environ.get('LIST'): fr = [int(x) for x in os.environ['LIST'].split(',')] + [x for x in fr if str(x) not in os.environ['LIST'].split(',')]
for f in fr:
    p = os.path.join(out, f'{f:04d}.png')
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p + '.tmp.png'; bpy.ops.render.render(write_still=True)
    os.replace(p + '.tmp.png', p); print('DONE', f, flush=True)
os._exit(0)
