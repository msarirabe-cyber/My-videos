"""cut-like jumps: mean absolute difference between neighbouring frames (downscaled), flags any step > 2.2x the median
of its 8 neighbours' steps and > 12 (0-255). usage: jumps.py FRAMES_DIR FIRST LAST"""
import sys, numpy as np
from PIL import Image
D, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
im = lambda f: np.asarray(Image.open(f'{D}/f{f:04d}.png').convert('L').resize((90, 160)), np.float32)
prev = im(A); d = []
for f in range(A + 1, B + 1):
    cur = im(f); d.append(np.abs(cur - prev).mean()); prev = cur
d = np.array(d)
for i, x in enumerate(d):
    nb = np.concatenate([d[max(0, i - 4):i], d[i + 1:i + 5]])
    if x > 12 and x > 2.2 * np.median(nb): print(f'jump {A + i}->{A + i + 1}: {x:.1f} (neighbours {np.median(nb):.1f})')
print('max step %.1f at %d' % (d.max(), A + int(d.argmax())), 'median %.1f' % np.median(d))
