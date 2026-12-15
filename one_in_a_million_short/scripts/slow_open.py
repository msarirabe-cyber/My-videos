"""Slow the opening (voice 0 .. CUT s) to SLOW x from the frames already made, no re-render.
Picture and voice slow together (voice tempo SLOW, pitch kept), so every word still lands on its frame.
The two camera jumps (frames 31-35 face -> sun, 52-55 street -> overhead) become short cross-dissolves; the subtitle
over a dissolve is the nearest frame's own. Rest of the video: 1.1x as before.
usage: slow_open.py COMP SUB OUTDIR -> OUTDIR/f_%04d.png (frames 1-60 play at 24*SLOW fps, the rest at 26.4)"""
import sys, os, cv2, numpy as np
COMP, SUB, OUT = sys.argv[1:4]
SLOW = float(os.environ.get('SLOW', '0.8')); REST = 1.1; CUT = 2.5; LAST = 494; FR = 24 * REST
DISS = [(31, 35), (52, 55)]
os.makedirs(OUT, exist_ok=True)
rd = lambda d, f: cv2.imread(f'{d}/f_{f:04d}.png')
def text_of(f):
    s = rd(SUB, f).astype(np.int16); c = rd(COMP, f).astype(np.int16)
    m = (np.abs(s - c).max(2) > 18).astype(np.uint8)
    m = cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3), np.uint8)).astype(np.float32), (3, 3), 0)[..., None]
    return s.astype(np.float32), np.clip(m * 1.4, 0, 1)
# every source frame of the opening once (shown at 24*SLOW fps: an even, slower pace, no repeated frames)
n_sec = int(round(CUT * 24)); k = 0
for i in range(n_sec):
    p = 1 + i; f = p
    hit = [(a, b) for a, b in DISS if a < p < b]
    if hit:
        a, b = hit[0]; t = (p - a) / (b - a); t = t * t * (3 - 2 * t)
        img = rd(COMP, a).astype(np.float32) * (1 - t) + rd(COMP, b).astype(np.float32) * t
        s, m = text_of(f); img = img * (1 - m) + s * m
        img = np.clip(img, 0, 255).astype(np.uint8)
    else:
        img = rd(SUB, f)
    k += 1; cv2.imwrite(f'{OUT}/f_{k:04d}.png', img)
for f in range(61, LAST + 1):
    k += 1; dst = f'{OUT}/f_{k:04d}.png'
    if os.path.lexists(dst): os.remove(dst)
    os.symlink(f'{SUB}/f_{f:04d}.png', dst)
print(k, n_sec)
