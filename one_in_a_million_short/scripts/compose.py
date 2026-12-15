"""One in a million: upscale the 720x1280 renders to 1080x1920 (Lanczos), draw the warm glow outline on whoever is the
"one in ..." (masks from om_render.py GLOW mode), and pop the red X over Jake on "aren't human" (positions from XPOS mode).
The X is the only graphic besides the subtitles, apart from the hearts at the elbow kiss (owner, Dec 15): red hearts pop
out of the kiss and float up (positions from HPOS mode, outputs/hpos.json).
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


import math, random
HP = os.path.join(os.path.dirname(XP), 'hpos.json')
HPOS = {int(k): v for k, v in json.load(open(HP)).items()} if os.path.exists(HP) else {}
H0, H1 = T(16.65), X0 - 8          # hearts start as his lips touch the elbow; all are gone as the X pops
LIFE = 26                          # frames each heart lives
_rnd = random.Random(5)
HEARTS = []                        # (birth frame, drift x, rise, size, wobble phase)
_b = H0
while _b < H1:
    HEARTS.append((_b, _rnd.uniform(-1.1, -0.25), _rnd.uniform(0.9, 1.3), _rnd.uniform(0.8, 1.15), _rnd.uniform(0, 6.3)))
    _b += _rnd.choice((7, 8, 9))
_HS = [(16 * math.sin(t) ** 3, -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)))
       for t in [i / 60 * 2 * math.pi for i in range(60)]]


def hearts(im, f):
    lay = None
    for b, dx, rise, sz, ph in HEARTS:
        a = f - b
        if a < 0 or a >= LIFE or f not in HPOS: continue
        (lx, ly, _), (tx, ty), (nx, ny) = HPOS[f]          # rides with the kiss as the camera moves
        head = 326.0 / max(0.3, HPOS[f][0][2]) * im.height / 1920     # head height in px (from the X's size at 1.62 m)
        cx = lx * im.width - head * 0.28 + dx * head * 0.9 * (a / LIFE) + math.sin(ph + a * 0.35) * head * 0.06   # out to the side, away from his face
        cy = (1 - ly) * im.height - rise * head * 1.8 * (a / LIFE) - head * 0.2
        pop = [0.0, 0.6, 1.1, 1.2, 1.08, 1.0][min(5, a)]
        fade = min(1.0, (LIFE - a) / 6, (X0 + 2 - f) / 5)
        if fade <= 0: continue
        r = head * 0.015 * sz * pop * (0.85 + 0.15 * fade)
        if r <= 0: continue
        if lay is None: lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
        hl = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(hl)
        pts = [(cx + x * r, cy + y * r) for x, y in _HS]
        d.polygon(pts, fill=(0, 0, 0, 255)); d.line(pts + pts[:1], fill=(0, 0, 0, 255), width=max(4, int(r * 3.2)))
        d.polygon(pts, fill=(230, 20, 25, 255))
        if fade < 1: hl.putalpha(hl.getchannel('A').point(lambda v: int(v * fade)))
        lay = Image.alpha_composite(lay, hl)
    return im if lay is None else Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB')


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
    if H0 <= f <= X0 + 2: im = hearts(im, f)
    if f >= X0 and f in XPOS: im = red_x(im, f)
    im.save(f'{OUT}/f_{f:04d}.png')
print('composed', LAST)
