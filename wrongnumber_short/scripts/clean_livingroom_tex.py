"""Living Room asset: replace posters with words / film & show brands and the TV's streaming menu
with text-free pictures (plain python3 + PIL). Writes tex/lr_<material>.jpg"""
import os, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
src, out = sys.argv[1], sys.argv[2]
random.seed(4)
PALS = [[(222, 120, 60), (40, 70, 110), (240, 214, 170)], [(30, 110, 120), (230, 190, 90), (20, 30, 40)],
        [(170, 40, 50), (240, 230, 210), (40, 40, 60)], [(90, 120, 70), (220, 200, 160), (60, 40, 30)],
        [(60, 60, 140), (240, 170, 120), (250, 240, 230)]]

def art(w, h, k):
    p = PALS[k % len(PALS)]
    im = Image.new('RGB', (w, h), p[2]); d = ImageDraw.Draw(im)
    # simple mid-century abstract: horizon band, sun, hills
    d.rectangle([0, int(h * 0.55), w, h], fill=p[0])
    r = int(w * 0.22); cx, cy = int(w * (0.3 + 0.4 * random.random())), int(h * 0.38)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=p[1])
    for i in range(3):
        y0 = h * (0.62 + 0.1 * i)
        d.polygon([(0, h), (0, y0), (w * 0.35, y0 - h * 0.08), (w * 0.7, y0 + h * 0.03), (w, y0 - h * 0.05), (w, h)],
                  fill=tuple(int(c * (0.85 - 0.15 * i)) for c in p[0]))
    return im.filter(ImageFilter.GaussianBlur(1.2))

for f in sorted(os.listdir(src)):
    key = f.split('_baseColor')[0]
    im = Image.open(os.path.join(src, f)).convert('RGB'); a = np.asarray(im)
    H, W = a.shape[:2]
    if key == 'lambert12SG':          # TV picture -> switched-off screen
        b = a.copy(); x0, x1 = int(W * 0.0), W
        reg = a[:, :, :].mean(-1) > 18
        ys, xs = np.where(reg)
        b[ys.min():ys.max() + 1, xs.min():xs.max() + 1] = (8, 9, 11)
        Image.fromarray(b).save(os.path.join(out, 'lr_' + key + '.jpg'), quality=92)
    elif key in ('lambert27SG', 'lambert28SG', 'lambert29SG', 'lambert30SG', 'lambert31SG'):
        b = a.copy()
        L = a.mean(-1)
        reg = L[:, : int(W * 0.86)] > 25
        ys, xs = np.where(reg)
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        bw = max(4, int((x1 - x0) * 0.05))
        b[y0:y1 + 1, x0:x1 + 1] = (238, 234, 226)
        pic = art(x1 - x0 - 2 * bw, y1 - y0 - 2 * bw, int(key[7:9])).transpose(Image.FLIP_TOP_BOTTOM)   # texture is stored upside down
        b[y0 + bw:y0 + bw + pic.size[1], x0 + bw:x0 + bw + pic.size[0]] = np.asarray(pic)
        Image.fromarray(b).save(os.path.join(out, 'lr_' + key + '.jpg'), quality=92)
print('ok')
