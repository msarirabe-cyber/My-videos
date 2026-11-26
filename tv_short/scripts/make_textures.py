"""Generic, logo-free replacement art for the living-room posters, the black TV
screen, and the spiderweb crack. Run with any python that has Pillow + numpy."""
import os, sys, glob, math, random, zipfile, io
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(REPO, 'tv_short', 'textures')
os.makedirs(OUT, exist_ok=True)
rng = random.Random(7)


def grad(w, h, top, bot):
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top, float)[None, None]; b = np.array(bot, float)[None, None]
    return np.repeat(a * (1 - t) + b * t, w, 1)


def hills(w, h, layers, base):
    im = Image.fromarray(base.astype(np.uint8)); d = ImageDraw.Draw(im)
    for k, col in enumerate(layers):
        y0 = h * (0.55 + 0.1 * k); pts = [(0, h)]
        ph = rng.random() * 6
        for x in range(0, w + 8, 8):
            pts.append((x, y0 - h * 0.06 * math.sin(x / w * (3 + k) + ph) - h * 0.03 * math.sin(x / w * 11 + ph * 2)))
        pts.append((w, h)); d.polygon(pts, fill=col)
    return im


def art(kind, w, h):
    if kind == 'sunset':
        im = hills(w, h, [(120, 60, 90), (80, 40, 70), (45, 25, 50)], grad(w, h, (250, 170, 90), (200, 90, 110)))
        d = ImageDraw.Draw(im); r = w * 0.16
        d.ellipse([w * 0.6 - r, h * 0.42 - r, w * 0.6 + r, h * 0.42 + r], fill=(255, 220, 150))
        im = hills(w, h, [(120, 60, 90), (80, 40, 70), (45, 25, 50)], np.array(im))
    elif kind == 'lake':
        im = hills(w, h, [(70, 110, 130), (40, 80, 100)], grad(w, h, (170, 205, 225), (120, 170, 200)))
        d = ImageDraw.Draw(im); d.rectangle([0, h * 0.78, w, h], fill=(60, 110, 140))
    elif kind == 'blocks':
        im = Image.new('RGB', (w, h), (236, 228, 214)); d = ImageDraw.Draw(im)
        cols = [(214, 120, 80), (70, 110, 140), (230, 190, 90), (60, 60, 64), (150, 170, 140)]
        for i in range(9):
            x0, y0 = rng.random() * w * 0.8, rng.random() * h * 0.8
            d.rectangle([x0, y0, x0 + w * (0.15 + rng.random() * 0.3), y0 + h * (0.1 + rng.random() * 0.25)], fill=cols[i % 5])
    elif kind == 'circles':
        im = Image.new('RGB', (w, h), (30, 52, 64)); d = ImageDraw.Draw(im)
        for i, c in enumerate([(230, 150, 90), (240, 200, 120), (120, 180, 170)]):
            r = w * (0.35 - 0.09 * i); d.ellipse([w / 2 - r, h * 0.45 - r, w / 2 + r, h * 0.45 + r], outline=c, width=max(3, w // 40))
    elif kind == 'leaf':
        im = Image.new('RGB', (w, h), (232, 226, 210)); d = ImageDraw.Draw(im)
        for i in range(5):
            cx, cy = w * 0.5, h * (0.2 + 0.15 * i); s = w * 0.28
            d.ellipse([cx - s, cy - s * 0.25, cx, cy + s * 0.25], fill=(90, 130, 90))
            d.ellipse([cx, cy - s * 0.25, cx + s, cy + s * 0.25], fill=(110, 150, 100))
        d.line([w * 0.5, h * 0.1, w * 0.5, h * 0.95], fill=(70, 90, 60), width=max(2, w // 60))
    im = Image.fromarray(np.array(im).astype(np.uint8))
    # faint paper grain
    a = np.array(im).astype(float) + np.random.default_rng(1).normal(0, 4, (h, w, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def replace_poster(src_name, kind, flip, box):
    zf = zipfile.ZipFile(os.path.join(REPO, 'assets/buildings/living_room/Living_Room.usdz'))
    name = [n for n in zf.namelist() if n.endswith(src_name)][0]
    im = Image.open(io.BytesIO(zf.read(name))).convert('RGB'); a = np.array(im)
    # poster area = the UV box of the poster's front face (from the mesh);
    # (pixel row = (1 - v) * H; the art itself is stored upside down like the originals)
    W, H = im.size; u0, u1, v0, v1 = box
    x0, x1, y0, y1 = int(u0 * W), int(u1 * W), int((1 - v1) * H), int((1 - v0) * H)
    pad = int(0.035 * min(x1 - x0, y1 - y0))   # keep a thin light mat border
    out = Image.new('RGB', im.size, (12, 12, 12)); d = ImageDraw.Draw(out)
    d.rectangle([x0, y0, x1, y1], fill=(238, 234, 226))
    p = art(kind, (x1 - x0) - 2 * pad, (y1 - y0) - 2 * pad)
    if flip: p = p.transpose(Image.FLIP_TOP_BOTTOM)
    out.paste(p, (x0 + pad, y0 + pad))
    out.save(os.path.join(OUT, src_name.replace('.jpg', '.png')))
    print('poster', src_name, im.size, (x0, y0, x1, y1))


def crack(w=2048, h=1152, cx=0.47, cy=0.44, seed=3):
    """white cracks on transparent: radial jagged lines + concentric rings"""
    r = random.Random(seed)
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
    C = (w * cx, h * cy)
    rays = []
    n = 17
    for i in range(n):
        ang = 2 * math.pi * i / n + r.uniform(-0.15, 0.15)
        L = r.uniform(0.35, 0.95) * w * 0.55
        pts = [C]; x, y = C; seg = 0
        while seg < L:
            st = r.uniform(18, 45); seg += st
            ang += r.uniform(-0.12, 0.12)
            x += math.cos(ang) * st; y += math.sin(ang) * st; pts.append((x, y))
        rays.append(pts)
        wd = 4
        for k in range(len(pts) - 1):
            d.line([pts[k], pts[k + 1]], fill=255, width=max(1, int(wd * (1 - k / len(pts)) + 1)))
        # small side branches
        for k in range(2, len(pts) - 2, 4):
            if r.random() < 0.6:
                a2 = ang + r.choice([-1, 1]) * r.uniform(0.5, 1.0); bx, by = pts[k]
                q = [(bx, by)]
                for _ in range(r.randint(2, 5)):
                    a2 += r.uniform(-0.2, 0.2); bx += math.cos(a2) * 22; by += math.sin(a2) * 22; q.append((bx, by))
                d.line(q, fill=200, width=1)
    # rings joining neighbouring rays
    for ring in (0.12, 0.25, 0.42, 0.62):
        for i in range(n):
            a, b = rays[i], rays[(i + 1) % n]
            ka, kb = int(len(a) * ring), int(len(b) * ring)
            if ka < len(a) and kb < len(b) and r.random() < 0.85:
                mid = ((a[ka][0] + b[kb][0]) / 2 + r.uniform(-8, 8), (a[ka][1] + b[kb][1]) / 2 + r.uniform(-8, 8))
                d.line([a[ka], mid, b[kb]], fill=230, width=2)
    # shattered centre
    d.ellipse([C[0] - 26, C[1] - 22, C[0] + 26, C[1] + 22], fill=255)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    im.save(os.path.join(OUT, 'crack_mask.png'))
    print('crack', C)


if __name__ == '__main__':
    P = (0.055, 0.671, 0.059, 0.941)
    for src, kind, flip, box in [('lambert18SG_baseColor_scale0.jpg', 'sunset', True, (0.0, 1.0, 0.005, 0.517)),
                                 ('lambert28SG_baseColor_scale2.jpg', 'blocks', True, P),
                                 ('lambert29SG_baseColor_scale3.jpg', 'lake', True, P),
                                 ('lambert30SG_baseColor_scale0.jpg', 'circles', True, P),
                                 ('lambert31SG_baseColor_scale4.jpg', 'leaf', True, P)]:
        replace_poster(src, kind, flip, box)
    crack()


def tv_black():
    """the TV's own texture with the screen area painted glossy black (no power)"""
    zf = zipfile.ZipFile(os.path.join(REPO, 'assets/buildings/living_room/Living_Room.usdz'))
    name = [n for n in zf.namelist() if n.endswith('lambert12SG_baseColor.jpg')][0]
    im = Image.open(io.BytesIO(zf.read(name))).convert('RGB'); W, H = im.size
    d = ImageDraw.Draw(im)
    u0, u1, v0, v1 = 0.046, 0.967, 0.047, 0.569
    d.rectangle([int(u0 * W) - 4, int((1 - v1) * H) - 4, int(u1 * W) + 4, int((1 - v0) * H) + 4], fill=(6, 6, 8))
    im.save(os.path.join(OUT, 'lambert12SG_baseColor.png'))


tv_black()
