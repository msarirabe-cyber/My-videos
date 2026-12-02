"""Blank every shop-sign band in the Buildings.usdz shop textures (no text on screen, no real business names).
The photos are stored rotated 180 deg, so the sign band is at the BOTTOM of each image. The band is replaced by a
plain board in that sign's own median colour with a darker trim line; window posters are flattened by a strong blur.
Run: python3 blank_signs.py <unzipped usdz dir>   -> blank_signs/Shops_*_baseColor.jpg"""
import sys, os, glob, numpy as np
from PIL import Image, ImageFilter
SRC = sys.argv[1]; OUT = os.path.dirname(os.path.abspath(__file__)) + '/blank_signs/'
BAND = {'Shops_11_baseColor.jpg': 0.5, 'Shops_12_baseColor.jpg': 0.46, 'Shops_baseColor.jpg': 0.42, 'Shops_04_baseColor.jpg': 0.42}   # taller signs
for f in sorted(glob.glob(SRC + '/0/Shops*_baseColor.jpg')):
    n = os.path.basename(f); im = Image.open(f).convert('RGB'); a = np.array(im).astype(np.float32); h, w = a.shape[:2]
    frac = BAND.get(n, 0.37); y0 = int(h * (1 - frac))
    band = a[y0:]
    col = np.median(band.reshape(-1, 3), 0)
    board = np.ones_like(band) * col
    # subtle vertical shading so it still reads as a lit board, plus a dark trim at the top edge of the band
    sh = np.linspace(0.92, 1.05, band.shape[0])[:, None, None]; board = board * sh
    t = max(2, h // 90); board[:t] = col * 0.45
    a[y0:] = board
    # flatten small posters/stickers in the windows (text) - blur the rest lightly
    top = Image.fromarray(a[:y0].astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=w / 160))
    a[:y0] = np.array(top).astype(np.float32)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(OUT + n, quality=92)
    print(n)
