"""Remove the red 'wound' patches from the alligator textures (no gore): red pixels -> olive skin tone. python3 + PIL/numpy"""
import os, sys, numpy as np
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
for f in os.listdir(src):
    if 'normal' in f: continue
    a = np.asarray(Image.open(os.path.join(src, f)).convert('RGB')).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    red = np.clip((r - np.maximum(g, b) - 12) / 40.0, 0, 1)
    olive = np.stack([lum * 0.95, lum * 1.05, lum * 0.75], -1)
    out = a * (1 - red[..., None]) + olive * red[..., None]
    # whole animal: a touch of olive green so it reads as an alligator
    l2 = 0.3 * out[..., 0] + 0.59 * out[..., 1] + 0.11 * out[..., 2]
    out = out * 0.6 + np.stack([l2 * 0.92, l2 * 1.08, l2 * 0.7], -1) * 0.4
    out = out * 1.7 + 8          # the source is very dark; lift it so the animal reads on a phone
    Image.fromarray(out.clip(0, 255).astype('uint8')).save(os.path.join(dst, f))
    print('ok', f)
