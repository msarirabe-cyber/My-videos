"""scene 2B shot 2: the TV's animated "WORLD IQ" graph, made from the owner's reference image
(iq30_video/reference/ps1_tv_iq_graph.png) so the screen looks EXACTLY like it.
3.60-4.00 the line draws flat at 100; 4.06-4.70 it crashes to 30; 4.70 the red dot + red "30" pop on; hold to 5.80.
usage: python3 make_tv_graph.py OUTDIR   -> graph_0087.png ... graph_0139.png (scene-2B frame numbers)"""
import sys, os
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, '..', 'reference', 'ps1_tv_iq_graph.png')
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
im = np.array(Image.open(REF).convert('RGB')).astype(np.int32)
X0, Y0, X1, Y1 = 440, 212, 1262, 818              # the screen (rounded rect) inside the bezel
scr = im[Y0:Y1, X0:X1].copy(); H, W = scr.shape[:2]
r, g, b = scr[..., 0], scr[..., 1], scr[..., 2]
# graph area (inside the axes)
gx0, gx1, gy0, gy1 = 585 - X0, 1225 - X0, 352 - Y0, 708 - Y0
inarea = np.zeros((H, W), bool); inarea[gy0:gy1, gx0:gx1] = True
from scipy.ndimage import binary_dilation
med = np.median(scr[gy0:gy1, gx0:gx1], axis=1)                       # per-row background (keeps scanlines)
diff = np.zeros((H, W)); diff[gy0:gy1, gx0:gx1] = np.abs(scr[gy0:gy1, gx0:gx1] - med[:, None, :]).sum(2)
odd = inarea & (diff > 45)
redzone = np.zeros((H, W), bool); redzone[585 - Y0:715 - Y0, 1030 - X0:1230 - X0] = True
red = binary_dilation(odd & redzone & (r > g + 25), iterations=2) & redzone & (diff > 15)
line = binary_dilation(odd & ~red & (g >= r), iterations=1) & inarea & (diff > 15) & ~red
bg = scr.copy()
for y in range(gy0, gy1):
    bg[y, gx0:gx1][line[y, gx0:gx1] | red[y, gx0:gx1]] = med[y - gy0].astype(np.int32)
# also clear antialias halo around removed pixels
lx = np.nonzero(line.any(0))[0]; print('line x range', lx.min() + X0, lx.max() + X0)
cols_line = np.array([np.nonzero(line[:, x])[0].mean() if line[:, x].any() else -1 for x in range(W)])
FPS = 24
def fr(t): return int(round(t * FPS)) + 1
xa, xflat_end, xb = lx.min(), 905 - X0, lx.max()
for f in range(fr(3.60), fr(5.80)):
    t = (f - 1) / FPS
    if t < 4.00: rev = xa + (xflat_end - xa) * min(1.0, (t - 3.60) / 0.40)
    elif t < 4.06: rev = xflat_end
    elif t < 4.70: u = (t - 4.06) / 0.64; rev = xflat_end + (xb - xflat_end) * (u * u * (3 - 2 * u))
    else: rev = xb
    out = bg.copy(); mask = line & (np.arange(W)[None, :] <= rev)
    out[mask] = scr[mask]
    if t >= 4.70: out[red] = scr[red]
    flick = 1.0 + 0.03 * np.sin(f * 2.3) * (t > 4.7)
    Image.fromarray(np.clip(out * flick, 0, 255).astype(np.uint8)).save(os.path.join(OUT, f'graph_{f:04d}.png'))
print('frames', fr(3.60), fr(5.80) - 1, 'size', W, H)
