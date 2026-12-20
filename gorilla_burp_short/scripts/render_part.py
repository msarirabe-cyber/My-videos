"""Render one share of the gorilla burp final. usage: python render_part.py K [N=3]
Renders every frame f (1..350) with (f-1) % N == K-1 that isn't already in OUT, then writes build/DONE_K."""
import bpy, sys, os, time
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
K = int(a[0]); N = int(a[1]) if len(a) > 1 else 3
B = '/mnt/project-files/gorilla_burp_short/build'; OUT = '/mnt/project-files/gorilla_burp_short/frames'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=B + '/final_scene.blend')
for im in bpy.data.images:
    if im.source == 'SEQUENCE': im.filepath = B + '/phone_seq/0001.png'; im.reload()
sc = bpy.context.scene
todo = [f for f in range(sc.frame_start, sc.frame_end + 1) if (f - 1) % N == K - 1 and not os.path.exists(f'{OUT}/f{f:04d}.png')]
print('TODO', len(todo), flush=True)
for f in todo:
    t0 = time.time(); sc.frame_set(f); p = f'{OUT}/f{f:04d}.png'; sc.render.filepath = p + '.tmp.png'
    bpy.ops.render.render(write_still=True); os.replace(p + '.tmp.png', p)
    print('DONE FRAME', f, round(time.time() - t0, 1), flush=True)
open(f'{B}/DONE_{K}', 'w').write('done\n'); print('ALL DONE', K)
