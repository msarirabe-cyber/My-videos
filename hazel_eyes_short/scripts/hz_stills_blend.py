"""render the named beat stills (or a frame list) from a scene saved by hz_render.py (SAVE=...).
usage: python hz_stills_blend.py SCENE.blend OUTDIR [W H SAMPLES]   env ONLY=a,b  FRAMES=1,2,3"""
import bpy, sys, os, json
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); OUT = a[1]; os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
if len(a) > 4:
    sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples = int(a[2]), int(a[3]), int(a[4])
beats = json.loads(sc['beats'])
json.dump(json.loads(sc['xpos']), open(os.path.join(OUT, 'xpos.json'), 'w'))
if os.environ.get('FRAMES'):
    jobs = [(f'{int(f):04d}', int(f)) for f in os.environ['FRAMES'].split(',')]
else:
    only = os.environ.get('ONLY'); jobs = [(k, v) for k, v in beats.items() if not only or k in only.split(',')]
for nm, f in jobs:
    p = os.path.join(OUT, nm + '.png')
    if os.path.exists(p) and not os.environ.get('FORCE'): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True); print('STILL', nm, f, flush=True)
os._exit(0)
