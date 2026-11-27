"""render stills of a shot: python still.py <shot> <frame,frame,..|rel:0.5,..> [scale%] [samples] [tag]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, lib, shots
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
n = int(a[0]); spec = a[1]
pct = int(a[2]) if len(a) > 2 else 50
spp = int(a[3]) if len(a) > 3 else 16
tag = a[4] if len(a) > 4 else 'still'
S = getattr(shots, f'shot{n}')()
f0, f1 = S['f0'], S['f1']
if spec.startswith('rel:'):
    fr = [int(round(f0 + float(x) * (f1 - f0))) for x in spec[4:].split(',')]
else:
    fr = [int(x) for x in spec.split(',')]
scn = bpy.context.scene
lib.render_setup(samples=spp, pct=pct)
os.makedirs(lib.V + 'work/stills', exist_ok=True)
dbg = os.environ.get('DBG')
if dbg:
    import mathutils
    cam = lib.camera('Dbg', 28)
    x, y, z, tx, ty, tz = [float(v) for v in dbg.split(',')]
    lib.look(cam, (x, y, z), (tx, ty, tz))
    scn.camera = cam
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT':
            pass
for f in fr:
    scn.frame_set(f)
    scn.render.filepath = lib.V + f'work/stills/{tag}_s{n:02d}_f{f:04d}.png'
    bpy.ops.render.render(write_still=True)
    print('WROTE', scn.render.filepath)
