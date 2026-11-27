"""Paint out the painted-on brand/shop words in the shop wall texture (plain python3 + PIL/numpy)."""
import sys, numpy as np
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
a = np.asarray(Image.open(src).convert('RGB')).astype(float)
RECTS = [(160, 292, 322, 328), (392, 712, 424, 794), (790, 812, 824, 898), (145, 792, 294, 838)]  # x0,y0,x1,y1
for x0, y0, x1, y1 in RECTS:
    if (x1 - x0) < (y1 - y0):   # tall -> interpolate across each row
        for y in range(y0, y1):
            l, r = a[y, x0 - 2], a[y, x1 + 2]
            for x in range(x0, x1):
                t = (x - x0) / (x1 - x0); a[y, x] = l * (1 - t) + r * t
    else:
        for x in range(x0, x1):
            t0, b0 = a[y0 - 2, x], a[y1 + 2, x]
            for y in range(y0, y1):
                t = (y - y0) / (y1 - y0); a[y, x] = t0 * (1 - t) + b0 * t
Image.fromarray(a.clip(0, 255).astype('uint8')).save(out)
