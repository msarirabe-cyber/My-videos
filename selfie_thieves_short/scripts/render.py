"""render frames of shots: python render.py <shots e.g. 1-4 or 5,6> <outdir> <res_x> <res_y> <samples> [first_frame] [last_frame]
Writes <outdir>/f%04d.png (global frame numbers). Skips frames that already exist."""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, lib, shots
from bpy_extras.object_utils import world_to_camera_view
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
spec, out, rx, ry, spp = a[0], a[1], int(a[2]), int(a[3]), int(a[4])
fa = int(a[5]) if len(a) > 5 else 1
fb = int(a[6]) if len(a) > 6 else 10 ** 6
if '-' in spec:
    s0, s1 = [int(x) for x in spec.split('-')]
    ns = list(range(s0, s1 + 1))
else:
    ns = [int(x) for x in spec.split(',')]
os.makedirs(out, exist_ok=True)
for n in ns:
    f0, f1 = shots.frames(n)
    todo = [f for f in range(max(f0, fa), min(f1, fb) + 1) if not os.path.exists(f'{out}/f{f:04d}.png')]
    if not todo and n != 1:
        continue
    S = getattr(shots, f'shot{n}')()
    scn = bpy.context.scene
    lib.render_setup((rx, ry), spp)
    scn.camera = S['cam']
    if n == 1:     # head positions for the IDIOT arrows
        heads = {}
        for f in range(f0, f1 + 1):
            scn.frame_set(f)
            d = {}
            for k in ('t1', 't2'):
                arm = S[k].arm
                pb = [b for b in arm.pose.bones if b.name.endswith('Head') or b.name.split(':')[-1].split('_')[0] == 'Head'][0]
                p = arm.matrix_world @ pb.head
                v = world_to_camera_view(scn, S['cam'], p)
                d[k] = (v.x, 1 - v.y)
            heads[f] = d
        json.dump(heads, open(lib.V + 'work/heads_s01.json', 'w'))
    for f in todo:
        t = time.time()
        scn.frame_set(f)
        scn.render.filepath = f'{out}/f{f:04d}.png'
        bpy.ops.render.render(write_still=True)
        print(f'FRAME {f} {time.time() - t:.1f}s', flush=True)
