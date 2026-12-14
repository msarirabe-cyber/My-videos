"""Upscale the 432x768 renders to 1080x1920 (Lanczos) and draw the yellow glow outline on the gorilla on "gorilla"
(frames GLOW0-GLOW1, masks from g_render.py GLOW mode = filled projected triangles).
usage: compose.py FRAMES_DIR MASK_DIR OUT_DIR LAST"""
import sys, os, json, math, random
from PIL import Image, ImageFilter, ImageChops, ImageDraw, ImageFont
FR, MK, OUT, LAST = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); os.makedirs(OUT, exist_ok=True)
G0, G1, FADE = 9, 23, 3
# owner Dec 14: powerful sound waves out of the mouth on each burp; heart emojis out of both chests once they are friends.
# Screen points per raw frame come from g_render.py OVL mode (../ovl.json): x, y (0-1, top-down), depth, frame-widths per metre.
OV = json.load(open(os.environ.get('OVL') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ovl.json')))
BURPS = [('jm', 'jt', 7.15, 8.35, 0.09, 0), ('gm', 'gt', 11.84, 12.55, 0.11, 1)]   # mouth, aim, start, end, every (raw s), lip glow
# owner Dec 14: Jake's burp covered his face -> his waves start clear of his face, narrower, no glow on his lips
WLIFE = 0.5
HSTART, HEVERY, HLIFE = 12.9, 0.2, 1.5
try:
    _em = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
    HEART = Image.new('RGBA', (136, 128), (0, 0, 0, 0)); ImageDraw.Draw(HEART).text((0, 0), '\u2764\ufe0f', font=_em, embedded_color=True)
    HEART = HEART.crop(HEART.getbbox())
except Exception:   # fallback: drawn red heart
    HEART = Image.new('RGBA', (200, 180), (0, 0, 0, 0)); d = ImageDraw.Draw(HEART)
    pts = [(100 + 90 * 16 * math.sin(a) ** 3 / 17, 80 - 90 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 17) for a in [i * math.pi / 90 for i in range(180)]]
    d.polygon(pts, fill=(230, 30, 60, 255))
def pt(f, k):
    v = OV.get(str(f), {}).get(k); return v
def overlay(f, size):
    t = (f - 1) / 24; W, H = size
    lay = Image.new('RGBA', size, (0, 0, 0, 0)); glow = Image.new('RGBA', size, (0, 0, 0, 0))
    dl, dg = ImageDraw.Draw(lay), ImageDraw.Draw(glow); any_ = False
    for mk, ak, t0, t1, ev, lip in BURPS:
        m, a = pt(f, mk), pt(f, ak)
        if not m or m[2] <= 0: continue
        sc = max(300, min(2400, m[3] * W))                 # pixels per metre at the mouth
        ang = math.degrees(math.atan2((a[1] - m[1]) * H * 0.4, (a[0] - m[0]) * W))   # aimed at the other one, kept near level
        if lip and t0 - 0.05 <= t <= t1 + 0.35:                     # hot glow at the lips while it burps
            gl = min(1.0, (t - t0 + 0.05) / 0.1, (t1 + 0.35 - t) / 0.35); rr = max(18, min(120, sc * 0.05))
            cx, cy = m[0] * W, m[1] * H
            dg.ellipse((cx - rr * 0.9, cy - rr * 0.9, cx + rr * 0.9, cy + rr * 0.9), fill=(255, 190, 80, int(55 * gl)))
        e = t0
        while e <= t1:
            age = t - e
            if 0 <= age <= WLIFE:
                p = age / WLIFE; r = min(W * 0.5, sc * ((0.04 if lip else 0.09) + (0.42 if lip else 0.26) * p ** 0.7))
                al = (1 - p) ** 1.3; wd = max(5, int(min(22, sc * 0.009) * (1 - 0.5 * p)))
                cx, cy = m[0] * W, m[1] * H; box = (cx - r, cy - r, cx + r, cy + r)
                span = (38 + 22 * p) if lip else (26 + 12 * p)
                dg.arc(box, ang - span, ang + span, fill=(255, 170, 40, int(230 * al)), width=wd * 3)
                dl.arc(box, ang - span, ang + span, fill=(255, 250, 215, int(255 * al)), width=wd)
                any_ = True
            e += ev
    if t >= HSTART:
        n = 0; e = HSTART
        while e <= t:
            age = t - e; k = 'jc' if n % 2 == 0 else 'gc'
            rnd = random.Random(n * 7919)
            if age <= HLIFE:
                f0 = int(round(e * 24)) + 1; c0, c = pt(f0, k), pt(f, k)
                if c0 and c and 0.03 < c0[0] < 0.97 and c[2] > 0:
                    sc = max(250, min(1400, c[3] * W)); p = age / HLIFE
                    pop = min(1.0, p / 0.12); pop = pop * (1 + 0.25 * math.sin(math.pi * pop))
                    sz = int(sc * (0.17 + 0.06 * rnd.random()) * pop)
                    x = c[0] * W + sc * (rnd.uniform(-0.06, 0.06) + 0.05 * math.sin(6 * age + n))
                    y = c[1] * H - sc * 0.55 * p ** 0.8
                    al = 1.0 if p < 0.65 else max(0.0, 1 - (p - 0.65) / 0.35)
                    if sz > 6:
                        h = HEART.resize((sz, int(sz * HEART.height / HEART.width)), Image.LANCZOS)
                        if al < 1: h.putalpha(h.getchannel('A').point(lambda v: int(v * al)))
                        lay.alpha_composite(h, (int(x - h.width / 2), int(y - h.height / 2))); any_ = True
            n += 1; e += HEVERY
    if not any_: return None
    return glow.filter(ImageFilter.GaussianBlur(12)), lay.filter(ImageFilter.GaussianBlur(0.7))
for f in range(1, LAST + 1):
    im = Image.open(f'{FR}/f{f:04d}.png').convert('RGB').resize((1080, 1920), Image.LANCZOS)
    mp = f'{MK}/m{f:04d}.png'
    if G0 <= f <= G1 and os.path.exists(mp):
        a = min(1.0, (f - G0 + 1) / FADE, (G1 - f + 1) / FADE)
        m = Image.open(mp).convert('L').resize((1080, 1920), Image.BILINEAR).point(lambda v: 255 if v > 127 else 0)
        ring = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(9)), m).filter(ImageFilter.GaussianBlur(2.5))
        ring = ring.point(lambda v: int(min(255, v * 1.6) * a))
        im = Image.composite(Image.new('RGB', im.size, (255, 236, 140)), im, ring)
    ov = overlay(f, im.size)
    if ov:
        im = im.convert('RGBA'); im.alpha_composite(ov[0]); im.alpha_composite(ov[0]); im.alpha_composite(ov[1]); im = im.convert('RGB')
    im.save(f'{OUT}/f_{f:04d}.png')
print('composed', LAST)
