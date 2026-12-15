"""One in a million: upscale the 720x1280 renders to 1080x1920 (Lanczos), draw the warm glow outline on whoever is the
"one in ..." (masks from om_render.py GLOW mode), and pop the red X over Jake on "aren't human" (positions from XPOS mode).
The X is the only graphic besides the subtitles (owner).
usage: compose.py FRAMES_DIR MASK_DIR XPOS.json OUT_DIR LAST"""
import sys, os, json
from PIL import Image, ImageFilter, ImageChops, ImageDraw
FR, MK, XP, OUT, LAST = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]); os.makedirs(OUT, exist_ok=True)
FPS = 24; T = lambda t: int(round(t * FPS)) + 1
GLOWS = [(T(2.4), T(3.6)), (T(6.4), T(7.5)), (T(9.9), T(11.4))]; FADE = 4
XPOS = {int(k): v for k, v in json.load(open(XP)).items()} if os.path.exists(XP) else {}
INCR = bool(os.environ.get('INCR'))     # compose only frames that are rendered (and settled) and not composed yet
X0 = T(18.8)                                  # "aren't"
POP = [0.0, 0.55, 1.05, 1.22, 1.12, 1.0]      # scale by frame from X0 (quick pop with a small overshoot)


def red_x(im, f):
    (ax, ay), (bx, by) = XPOS[f]
    cx, cy = (ax + bx) / 2 * im.width, (1 - (ay + by) / 2) * im.height
    size = abs(ay - by) * im.height * 1.15
    s = POP[min(len(POP) - 1, f - X0)]
    if s <= 0: return im
    L = size * s / 2; w = max(8, int(size * s * 0.16))
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for (x0, y0, x1, y1) in ((cx - L, cy - L, cx + L, cy + L), (cx - L, cy + L, cx + L, cy - L)):
        d.line((x0, y0, x1, y1), fill=(0, 0, 0, 255), width=w + 12)                 # dark edge so it reads on anything
    for (x0, y0, x1, y1) in ((cx - L, cy - L, cx + L, cy + L), (cx - L, cy + L, cx + L, cy - L)):
        d.line((x0, y0, x1, y1), fill=(230, 20, 25, 255), width=w)
    for (px, py) in ((cx - L, cy - L), (cx + L, cy + L), (cx - L, cy + L), (cx + L, cy - L)):   # round ends
        d.ellipse((px - w / 2, py - w / 2, px + w / 2, py + w / 2), fill=(230, 20, 25, 255))
    return Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB')


import time
for f in range(1, LAST + 1):
    if INCR:
        src = f'{FR}/f{f:04d}.png'
        if os.path.exists(f'{OUT}/f_{f:04d}.png') or not os.path.exists(src) or time.time() - os.path.getmtime(src) < 8: continue
        if f >= X0 and f not in XPOS: continue
    im = Image.open(f'{FR}/f{f:04d}.png').convert('RGB').resize((1080, 1920), Image.LANCZOS)
    mp = f'{MK}/m{f:04d}.png'
    for g0, g1 in GLOWS:
        if g0 <= f <= g1 and os.path.exists(mp):
            a = min(1.0, (f - g0 + 1) / FADE, (g1 - f + 1) / FADE)
            m = Image.open(mp).convert('L').resize((1080, 1920), Image.BILINEAR).point(lambda v: 255 if v > 127 else 0)
            ring = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(11)), m).filter(ImageFilter.GaussianBlur(3))
            halo = m.filter(ImageFilter.MaxFilter(21)).filter(ImageFilter.GaussianBlur(12))
            halo = ImageChops.subtract(halo, m).point(lambda v: int(v * 0.55 * a))
            ring = ring.point(lambda v: int(min(255, v * 1.7) * a))
            gold = Image.new('RGB', im.size, (255, 236, 140))
            im = Image.composite(gold, im, halo); im = Image.composite(gold, im, ring)
    if f >= X0 and f in XPOS: im = red_x(im, f)
    im.save(f'{OUT}/f_{f:04d}.png')
print('composed', LAST)
