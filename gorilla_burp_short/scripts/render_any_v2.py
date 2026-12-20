"""Render any frame of the gorilla burp final that is still missing. usage: python render_any.py K [N=3]
Own share (f-1)%N==K-1 first, then every other missing frame from the end backwards. Each frame is claimed
with a .lock file so several sessions never render the same frame. Writes build/DONE_ANY_K when nothing is left."""
import bpy, sys, os, time
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
K = int(a[0]); N = int(a[1]) if len(a) > 1 else 3
B = '/mnt/project-files/gorilla_burp_short/build_v2'; OUT = '/mnt/project-files/gorilla_burp_short/frames_v2'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=B + '/final_scene.blend')
for im in bpy.data.images:
    if im.source == 'SEQUENCE': im.filepath = B + '/phone_seq/0001.png'; im.reload()
sc = bpy.context.scene
allf = list(range(sc.frame_start, sc.frame_end + 1))
order = [f for f in allf if (f - 1) % N == K - 1] + [f for f in reversed(allf) if (f - 1) % N != K - 1]
def claim(f):
    p = f'{OUT}/f{f:04d}.png'; lk = p + '.lock'
    if os.path.exists(p): return False
    if os.path.exists(lk) and time.time() - os.path.getmtime(lk) < 600: return False
    try:
        if os.path.exists(lk): os.remove(lk)
        os.close(os.open(lk, os.O_CREAT | os.O_EXCL | os.O_WRONLY)); return True
    except OSError: return False
n = 0
for f in order:
    if not claim(f): continue
    t0 = time.time(); sc.frame_set(f); p = f'{OUT}/f{f:04d}.png'; sc.render.filepath = p + f'.tmp{K}.png'
    bpy.ops.render.render(write_still=True); os.replace(p + f'.tmp{K}.png', p)
    try: os.remove(p + '.lock')
    except OSError: pass
    n += 1; print('DONE FRAME', f, round(time.time() - t0, 1), flush=True)
open(f'{B}/DONE_ANY_{K}', 'w').write(f'{n}\n'); print('ALL DONE', K, n)
