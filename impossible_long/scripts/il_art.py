"""impossible_long - repaint the living room's posters and screens (they show real people, film posters, anime art, Netflix
and console logos: CLAUDE.md, no real brands/people/text). Each poster area becomes a calm painting made here (no text);
the TV is switched off.  python3 il_art.py -> impossible_long/textures/lr_*.png"""
import os, zipfile, io, math, random
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'textures')
SRC = os.path.join(HERE, '..', '..', 'assets', 'buildings', 'living_room', 'Living_Room.usdz')


def painting(w, h, seed):
    """soft landscape: sky gradient, a low sun, layered hills, a lake band; painted look (blur + grain)"""
    r = random.Random(seed); y = np.linspace(0, 1, h)[:, None]; x = np.linspace(0, 1, w)[None, :]
    pal = [((0.95, 0.72, 0.45), (0.45, 0.62, 0.86)), ((0.98, 0.84, 0.62), (0.55, 0.75, 0.88)),
           ((0.93, 0.62, 0.55), (0.38, 0.44, 0.72)), ((0.85, 0.88, 0.80), (0.52, 0.70, 0.80))][seed % 4]
    a, b = np.array(pal[0]), np.array(pal[1])
    img = (b[None, None] * (1 - y[..., None]) + a[None, None] * y[..., None]) * np.ones((h, w, 1))
    sx, sy, sr = r.uniform(0.3, 0.7), r.uniform(0.35, 0.5), 0.07
    d = np.sqrt(((x - sx) * w / h) ** 2 + (y - sy) ** 2)
    img += (np.clip(1 - d / sr, 0, 1) ** 0.5)[..., None] * np.array([0.35, 0.25, 0.10])
    cols = [(0.36, 0.48, 0.42), (0.26, 0.38, 0.33), (0.18, 0.27, 0.24), (0.12, 0.19, 0.17)]
    for i, c in enumerate(cols):
        base = 0.50 + i * 0.11; amp = 0.06 - i * 0.008; ph = r.uniform(0, 6.28); fq = r.uniform(1.5, 3.5)
        top = base + amp * np.sin(x * fq * 6.28 + ph) + 0.02 * np.sin(x * 23 + ph * 2)
        m = (y > top).astype(float)
        img = img * (1 - m[..., None]) + np.array(c)[None, None] * m[..., None]
    lake = (y > 0.80) & (y < 0.88)
    img[np.broadcast_to(lake, (h, w))] = img[np.broadcast_to(lake, (h, w))] * 0.4 + np.array([0.55, 0.68, 0.80]) * 0.6
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6))
    g = np.array(im).astype(float) + np.random.RandomState(seed).normal(0, 5, (h, w, 1))
    return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))


def poster_box(arr):
    """the poster's rectangle in the atlas: bright pixels in the left part of the image"""
    lum = arr.mean(-1); h, w = lum.shape
    m = lum > 35; m[:, int(w * 0.72):] = False
    ys, xs = np.where(m)
    return xs.min(), ys.min(), xs.max(), ys.max()


def main():
    os.makedirs(OUT, exist_ok=True)
    z = zipfile.ZipFile(SRC)
    jobs = {'lambert27SG_baseColor_scale1': 0, 'lambert28SG_baseColor_scale2': 1, 'lambert29SG_baseColor_scale3': 2,
            'lambert30SG_baseColor_scale0': 3, 'lambert31SG_baseColor_scale4': 5}
    for nm, seed in jobs.items():
        im = Image.open(io.BytesIO(z.read('0/%s.jpg' % nm))).convert('RGB'); a = np.array(im)
        x0, y0, x1, y1 = poster_box(a)
        if nm.startswith('lambert27'):          # anime picture only (top-left), keep the grey frame parts
            pass
        p = painting(x1 - x0 + 1, y1 - y0 + 1, seed).transpose(Image.FLIP_TOP_BOTTOM)   # the atlas stores posters upside down
        im.paste(p, (x0, y0)); im.save(os.path.join(OUT, 'lr_%s.png' % nm.split('SG')[0])); print(nm, (x0, y0, x1, y1))
    # the long painting over the couch (silhouettes that may come from a film): three calm landscapes instead
    im = Image.open(io.BytesIO(z.read('0/lambert18SG_baseColor_scale0.jpg'))).convert('RGB'); arr = np.array(im)
    lum = arr.mean(-1); ys, xs = np.where(lum > 35); x0, y0, x1, y1 = xs.min(), ys.min(), xs.max(), ys.max()
    w = (x1 - x0 + 1) // 3
    for k in range(3):
        im.paste(painting(w, y1 - y0 + 1, 7 + k).transpose(Image.FLIP_TOP_BOTTOM), (x0 + k * w, y0))
    im.save(os.path.join(OUT, 'lr_lambert18.png')); print('lambert18', (x0, y0, x1, y1))
    # the TV switched off (glossy black), the console's logos gone (plain black plastic)
    for nm in ('lambert12SG_baseColor', 'lambert13SG_baseColor'):
        im = Image.open(io.BytesIO(z.read('0/%s.jpg' % nm))).convert('RGB')
        Image.new('RGB', im.size, (9, 9, 10)).save(os.path.join(OUT, 'lr_%s.png' % nm.split('SG')[0]))
    painting(1200, 800, 11).save(os.path.join(OUT, 'lr_painting_x.png'))
    print('done')


if __name__ == '__main__':
    main()
