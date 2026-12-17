"""2D overlays for the Sued Short compositor: thought bubble (G/H), the state check (K)."""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import sued_tex as TX

SW = os.environ.get('SUED_WORK', '')
_cache = {}


def _face():
    if 'face' not in _cache:
        p = os.path.join(SW, 'robert_portrait.png')
        _cache['face'] = Image.open(p).convert('RGBA') if os.path.exists(p) else None
    return _cache['face']


def bubble(img, t, W, H, morph):
    """thought bubble upper-left with a WANTED poster; trail of little clouds toward his head (lower right)"""
    key = round(morph, 2)
    if key not in _cache:
        _cache[key] = TX.bubble_wanted(None, _face(), morph)
    poster = _cache[key]
    a = min(1.0, (t - 19.55) / 0.2) * min(1.0, (24.5 - t) / 0.2)
    pop = 1 + 0.25 * max(0.0, 1 - (t - 19.55) / 0.2)
    S = min(W, H); bw = int(S * 0.5 * pop); bh = int(bw * 0.95)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    cx, cy = int(W * (0.6 if W < H else 0.68)), int(max(H * 0.2, bh * 0.66))
    # cloud: overlapping circles
    rng = np.random.default_rng(2)
    for k in range(14):
        ang = 2 * math.pi * k / 14; rx, ry = bw * 0.45, bh * 0.42
        r = bw * (0.15 + 0.03 * rng.random())
        x, y = cx + rx * math.cos(ang), cy + ry * math.sin(ang)
        d.ellipse((x - r - 4, y - r - 4, x + r + 4, y + r + 4), fill=(30, 30, 30, int(255 * a)))
    for k in range(14):
        ang = 2 * math.pi * k / 14; rx, ry = bw * 0.45, bh * 0.42
        r = bw * (0.15 + 0.03 * rng.random()); x, y = cx + rx * math.cos(ang), cy + ry * math.sin(ang)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(255 * a)))
    d.ellipse((cx - bw * 0.47, cy - bh * 0.44, cx + bw * 0.47, cy + bh * 0.44), fill=(255, 255, 255, int(255 * a)))
    TR = ((0.36, 0.36, 0.045), (0.3, 0.41, 0.032), (0.25, 0.45, 0.02)) if W < H else ((0.5, 0.4, 0.045), (0.455, 0.46, 0.032), (0.42, 0.51, 0.02))
    for k, (fx, fy, fr) in enumerate(TR):
        x, y, r = W * fx, H * fy, S * fr
        d.ellipse((x - r - 3, y - r - 3, x + r + 3, y + r + 3), fill=(30, 30, 30, int(255 * a))); d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(255 * a)))
    pw = int(bw * 0.62); ph = int(pw * poster.size[1] / poster.size[0])
    pp = poster.resize((pw, ph), Image.LANCZOS).rotate(-4, expand=True, resample=Image.BICUBIC)
    if a < 1: pp.putalpha(pp.split()[3].point(lambda v: int(v * a)))
    layer.alpha_composite(pp, (int(cx - pp.size[0] / 2), int(cy - pp.size[1] / 2)))
    return Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')


def check_pop(img, t, W, H):
    if 'check' not in _cache:
        p = os.path.join(SW, 'check.png'); TX.check(p); _cache['check'] = Image.open(p).convert('RGBA')
    c = _cache['check']; u = t - 33.9
    a = min(1.0, u / 0.1) * min(1.0, (35.65 - t) / 0.15)
    sc_ = (0.2 + 0.95 * min(1.0, u / 0.15)) if u < 0.15 else 1 + 0.08 * math.exp(-(u - 0.15) * 8) * math.cos((u - 0.15) * 25)
    w = int(min(W, H) * 0.9 * sc_); h = int(w * c.size[1] / c.size[0])
    cc = c.resize((max(1, w), max(1, h)), Image.LANCZOS).rotate(6 - 3 * min(1.0, u), expand=True, resample=Image.BICUBIC)
    sh = Image.new('RGBA', cc.size, (0, 0, 0, 0)); sh.putalpha(cc.split()[3].point(lambda v: int(v * 0.45 * a)))
    if a < 1: cc.putalpha(cc.split()[3].point(lambda v: int(v * a)))
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    x, y = int((W - cc.size[0]) / 2), int(H * 0.56 - cc.size[1] / 2)
    layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (x + 8, y + 12)); layer.alpha_composite(cc, (x, y))
    return Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')


def apply(img, g, t, W, H, shot):
    if 19.55 <= t < 24.5:
        morph = min(1.0, max(0.0, (t - 22.45) / 0.5))
        img = bubble(img, t, W, H, morph)
    if 33.9 <= t < 35.65:
        img = check_pop(img, t, W, H)
    return img
