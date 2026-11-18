"""Post for the bullet / plane shorts: whip-blur transitions (direction measured from the frames), white
flashes, pop-ups, map overlay, word-timed 2-3 word captions, synthesized sound design + music bed, encode.
usage: python post_common.py SHORT FRAMES_DIR OUT.mp4 [--start F] [--end F] [--upscale W H]"""
import sys, os, json, math, re, glob, argparse, subprocess, importlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FPS = 24
FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
SR = 48000
SPOKEN = {'twenty-first': 2, '1863': 3, '1912': 2, '1859': 3, '1883': 3, '1954': 3, '1989': 3, '513': 2, 'thirty-five': 2, 'ninety-two': 2, 'thirty-five.': 2}

# ------------------------------------------------------------------ captions
def caption_groups(T, words):
    disp = T.SCRIPT.split()
    toks = []; wi = 0
    for d in disp:
        n = SPOKEN.get(d.strip('.,!?').lower(), 1)
        seg = words[wi:wi + n]; wi += n
        toks.append((d, seg[0][1], seg[-1][2]))
    assert wi == len(words), (wi, len(words))
    phrases, cur = [], []
    for i, tk in enumerate(toks):
        cur.append(tk)
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        if nxt is None or re.search(r'[.,!?]$', tk[0]) or (nxt[1] - tk[2]) > 0.22:
            phrases.append(cur); cur = []
    out = []
    for ph in phrases:
        n = len(ph); c = max(1, math.ceil(n / 3))
        sizes = [n // c + (1 if k < n % c else 0) for k in range(c)]
        i = 0
        for sz in sizes: out.append(ph[i:i + sz]); i += sz
    res = []
    for i, g in enumerate(out):
        t0 = g[0][1]
        t1 = out[i + 1][0][1] if i + 1 < len(out) else g[-1][2] + 0.6
        t1 = min(t1, g[-1][2] + 0.6)
        text = ' '.join(w for w, _, _ in g).replace('...', '').strip(' ,.')
        res.append((t0, t1, text.upper()))
    return res

def draw_caption(img, text, t, t0, scale):
    W, H = img.size; d = ImageDraw.Draw(img)
    k = min(1.0, (t - t0) / 0.08)
    fs = int(66 * scale * (0.86 + 0.14 * k))
    font = ImageFont.truetype(FONT, fs)
    sw = int(6 * scale)
    bb = d.textbbox((0, 0), text, font=font, stroke_width=sw)
    if bb[2] - bb[0] > W * 0.9: font = ImageFont.truetype(FONT, int(fs * W * 0.9 / (bb[2] - bb[0])))
    d.text((W / 2, int(H * 0.69)), text, font=font, fill=(255, 255, 255), stroke_width=sw, stroke_fill=(0, 0, 0), anchor='mm')

def draw_popup(img, text, f, f0, f1, scale, style):
    W, H = img.size
    t = (f - f0) / FPS
    p = min(1.0, t / 0.22)
    s = max(0.05, 1 + 2.2 * (p - 1) ** 3 + 1.2 * (p - 1) ** 2 if p < 1 else 1.0)
    alpha = min(1.0, (f1 - f) / FPS / 0.12)
    if style == 'slam':      # slams in from huge
        s = 1.0 + 1.6 * max(0.0, 1 - t / 0.12) ** 2 if t < 0.12 else 1.0 + 0.06 * math.exp(-(t - 0.12) * 18) * math.cos((t - 0.12) * 60)
    base = {'big': 96, 'red': 96, 'gold': 96, 'slam': 190, 'bluebig': 150, 'orangebig': 150, 'blue': 90, 'orange': 90, 'orange2': 76}.get(style, 70)
    fs = int(base * scale * s)
    font = ImageFont.truetype(FONT, max(8, fs))
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    cx, cy = W / 2, H * 0.25
    bb = d.textbbox((cx, cy), text, font=font, anchor='mm'); pad = int(22 * scale * s)
    if (bb[2] - bb[0]) + 2 * pad > W * 0.9:        # fit long pop-ups inside the frame
        k = W * 0.9 / ((bb[2] - bb[0]) + 2 * pad)
        font = ImageFont.truetype(FONT, max(8, int(fs * k))); pad = int(pad * k)
        bb = d.textbbox((cx, cy), text, font=font, anchor='mm')
    col = {'big': (205, 25, 30), 'red': (205, 25, 30), 'loc': (15, 15, 18), 'gold': (170, 120, 20), 'slam': (215, 20, 25), 'blue': (25, 75, 205),
           'bluebig': (25, 75, 205), 'orange': (230, 100, 10), 'orangebig': (230, 100, 10), 'orange2': (230, 100, 10)}[style]
    if style == 'red':      # crossed-out style: red box, white text, a strike line
        d.rounded_rectangle((bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad), radius=int(14 * scale), fill=(*col, int(235 * alpha)))
        d.text((cx, cy), text, font=font, fill=(255, 255, 255, int(255 * alpha)), anchor='mm')
    else:
        d.rounded_rectangle((bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad), radius=int(14 * scale), fill=(*col, int(235 * alpha)))
        d.text((cx, cy), text, font=font, fill=(255, 255, 255, int(255 * alpha)), anchor='mm')
    img.alpha_composite(layer)

def draw_map(img, f, f0, f1, scale):
    """Stylised map: GERMANY -> BRAZIL dotted route drawing across the Atlantic (plane B2)."""
    W, H = img.size
    u = max(0.0, min(1.0, (f - f0) / (f1 - f0 - 8)))
    a_in = min(1.0, (f - f0) / 6.0); a_out = min(1.0, (f1 - f) / 4.0); al = min(a_in, a_out)
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = W * 0.08, H * 0.08, W * 0.92, H * 0.42
    d.rounded_rectangle((x0, y0, x1, y1), radius=int(18 * scale), fill=(14, 40, 72, int(215 * al)), outline=(255, 255, 255, int(200 * al)), width=max(1, int(3 * scale)))
    # crude continents
    def poly(pts, col):
        d.polygon([(x0 + (x1 - x0) * px, y0 + (y1 - y0) * py) for px, py in pts], fill=(*col, int(235 * al)))
    poly([(0.62, 0.05), (0.95, 0.05), (0.97, 0.35), (0.8, 0.45), (0.66, 0.38), (0.6, 0.2)], (70, 120, 70))      # Europe
    poly([(0.6, 0.42), (0.85, 0.45), (0.9, 0.7), (0.78, 0.98), (0.66, 0.85), (0.58, 0.55)], (90, 130, 70))     # Africa
    poly([(0.05, 0.42), (0.3, 0.48), (0.38, 0.62), (0.25, 0.98), (0.12, 0.95), (0.06, 0.66)], (70, 120, 70))   # S. America
    A = (x0 + (x1 - x0) * 0.78, y0 + (y1 - y0) * 0.18); B = (x0 + (x1 - x0) * 0.24, y0 + (y1 - y0) * 0.68)
    ctrl = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2 - (y1 - y0) * 0.35)
    def bez(t): return ((1 - t) ** 2 * A[0] + 2 * (1 - t) * t * ctrl[0] + t * t * B[0], (1 - t) ** 2 * A[1] + 2 * (1 - t) * t * ctrl[1] + t * t * B[1])
    n = 40
    for i in range(int(n * u)):
        if i % 2 == 0:
            d.line([bez(i / n), bez((i + 1) / n)], fill=(255, 210, 60, int(255 * al)), width=max(2, int(6 * scale)))
    for (px, py), label in ((A, 'GERMANY'), (B, 'BRAZIL')):
        r = int(9 * scale); d.ellipse((px - r, py - r, px + r, py + r), fill=(230, 40, 40, int(255 * al)))
        font = ImageFont.truetype(FONT, int(30 * scale))
        d.text((px, py + 26 * scale), label, font=font, fill=(255, 255, 255, int(255 * al)), anchor='mm', stroke_width=int(3 * scale), stroke_fill=(0, 0, 0, int(255 * al)))
    if u > 0:
        px, py = bez(u)
        font = ImageFont.truetype(FONT, int(34 * scale))
        d.text((px, py), '✈', font=font, fill=(255, 255, 255, int(255 * al)), anchor='mm')
    img.alpha_composite(layer)

def draw_crashx(img, f, f0, f1, scale):
    """Crossed-out crash icon (falling plane + red X) for 'No crash'."""
    W, H = img.size; t = (f - f0) / FPS
    p = min(1.0, t / 0.2); s = max(0.05, 1 + 2.2 * (p - 1) ** 3 + 1.2 * (p - 1) ** 2 if p < 1 else 1.0)
    al = min(1.0, (f1 - f) / FPS / 0.12)
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    cx, cy, R = W / 2, H * 0.3, 150 * scale * s
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(255, 255, 255, int(225 * al)))
    d.text((cx, cy), '✈', font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', int(170 * scale * s)) if os.path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') else ImageFont.truetype(FONT, int(170 * scale * s)), fill=(30, 30, 30, int(255 * al)), anchor='mm')
    wd = int(26 * scale * s)
    d.line((cx - R * 0.75, cy - R * 0.75, cx + R * 0.75, cy + R * 0.75), fill=(220, 20, 25, int(255 * al)), width=wd)
    d.line((cx - R * 0.75, cy + R * 0.75, cx + R * 0.75, cy - R * 0.75), fill=(220, 20, 25, int(255 * al)), width=wd)
    img.alpha_composite(layer)

def draw_radar(img, f, f0, f1, scale):
    """Empty radar screen: green rings and a sweeping line, nothing on it."""
    W, H = img.size; al = min(1.0, (f - f0) / 3.0, (f1 - f) / 3.0 + 0.0001)
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    cx, cy, R = W / 2, H * 0.36, 250 * scale
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(4, 30, 10, int(240 * al)), outline=(60, 255, 110, int(255 * al)), width=int(6 * scale))
    for k in (0.33, 0.66):
        r = R * k; d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(40, 200, 80, int(200 * al)), width=int(3 * scale))
    d.line((cx - R, cy, cx + R, cy), fill=(40, 200, 80, int(160 * al)), width=int(2 * scale)); d.line((cx, cy - R, cx, cy + R), fill=(40, 200, 80, int(160 * al)), width=int(2 * scale))
    a = (f - f0) * 0.35
    for k in range(10):
        aa = a - k * 0.06
        d.line((cx, cy, cx + R * math.cos(aa), cy + R * math.sin(aa)), fill=(120, 255, 150, int(255 * al * (1 - k / 10))), width=int(5 * scale))
    img.alpha_composite(layer)

def draw_bridgeline(img, f, f0, f1, scale):
    """Dotted yellow line drawing across the bay where the bridge should go, with a label."""
    W, H = img.size
    u = max(0.0, min(1.0, (f - f0) / 20.0)); al = min(1.0, (f - f0) / 4.0, (f1 - f) / 4.0 + 0.001)
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    y = H * 0.5; x0, x1 = W * 0.04, W * 0.96
    n = 22
    for i in range(int(n * u)):
        if i % 2 == 0:
            d.line((x0 + (x1 - x0) * i / n, y, x0 + (x1 - x0) * (i + 1) / n, y), fill=(255, 215, 60, int(255 * al)), width=max(3, int(10 * scale)))
    if u >= 1:
        f_ = ImageFont.truetype(FONT, int(44 * scale))
        d.text((W / 2, y - 50 * scale), 'BRIDGE HERE!', font=f_, fill=(255, 215, 60, int(255 * al)), anchor='mm', stroke_width=int(4 * scale), stroke_fill=(0, 0, 0, int(255 * al)))
    img.alpha_composite(layer)

def draw_subscribe(img, f, f0, scale):
    W, H = img.size
    t = (f - f0) / FPS
    if t < 0: return
    p = min(1.0, t / 0.25); s = max(0.05, 1 + 2.4 * (p - 1) ** 3 + 1.4 * (p - 1) ** 2 if p < 1 else 1.0 + 0.04 * math.sin(t * 6))
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    cx, cy = W * 0.5, H * 0.53
    w, h = 330 * scale * s, 92 * scale * s
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), radius=int(16 * scale * s), fill=(230, 20, 25, 255))
    d.text((cx, cy), 'SUBSCRIBE', font=ImageFont.truetype(FONT, max(8, int(52 * scale * s))), fill=(255, 255, 255, 255), anchor='mm')
    img.alpha_composite(layer)

# ------------------------------------------------------------------ tracked overlays (Adar)
TRACKS = {}
def load_tracks(short):
    TRACKS.clear()
    for p in glob.glob(os.path.join(REPO, 'build', short, 'track_*.json')):
        for k, v in json.load(open(p)).items():
            TRACKS.setdefault(k, {}).update({int(f): xy for f, xy in v.items()})
def tpos(name, f, W, H):
    d = TRACKS.get(name, {})
    if f not in d: return None
    x, y, z = d[f]
    if z <= 0: return None
    return x * W, y * H

def tag(img, text, x, y, col, scale, al=1.0, size=40, arrow=True):
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    font = ImageFont.truetype(FONT, int(size * scale))
    bb = d.textbbox((x, y), text, font=font, anchor='mb'); pad = int(12 * scale)
    box = (bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad)
    d.rounded_rectangle(box, radius=int(10 * scale), fill=(*col, int(235 * al)))
    if arrow:
        cx = (box[0] + box[2]) / 2; by = box[3]; w = 14 * scale
        d.polygon([(cx - w, by - 1), (cx + w, by - 1), (cx, by + w * 1.2)], fill=(*col, int(235 * al)))
    d.text((x, y), text, font=font, fill=(255, 255, 255, int(255 * al)), anchor='mb')
    img.alpha_composite(layer)

def draw_labels(img, f, f0, f1, scale):
    W, H = img.size
    al = min(1.0, (f - f0) / 4.0, (f1 - f) / 4.0 + 0.0001)
    for name, text, col in (('b1', 'OLDER', (25, 75, 205)), ('b2', 'YOUNGER', (230, 100, 10))):
        p = tpos(name, f, W, H)
        if p and -0.1 * W < p[0] < 1.1 * W: tag(img, text, p[0], p[1] - 20 * scale, col, scale, al, 34)

def draw_elevendays(img, f, f0, f1, scale):
    W, H = img.size
    a = tpos('c21', f, W, H); b = tpos('c2', f, W, H)
    if not a or not b: return
    al = min(1.0, (f - f0) / 3.0, (f1 - f) / 5.0 + 0.0001)
    u = max(0.0, min(1.0, (f - f0) / 22.0)); n = min(11, int(u * 11 + 0.999)) if f > f0 else 0
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    ctrl = ((a[0] + b[0]) / 2, min(a[1], b[1]) - 0.16 * H)
    def bez(t): return ((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * ctrl[0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * ctrl[1] + t * t * b[1])
    N = 44
    for i in range(int(N * u)):
        if i % 2 == 0: d.line([bez(i / N), bez((i + 1) / N)], fill=(255, 255, 255, int(255 * al)), width=max(3, int(9 * scale)))
    for k in range(1, n + 1):
        px, py = bez(k / 11.0); r = 7 * scale
        d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 200, 40, int(255 * al)))
    img.alpha_composite(layer)
    if n > 0:
        px, py = bez(0.5)
        tag(img, f'+{n} DAY' + ('S' if n > 1 else ''), px, py - 26 * scale, (20, 20, 24), scale, al, 46, arrow=False)

def draw_olderarrow(img, f, f0, f1, scale):
    W, H = img.size
    p = tpos('bb1', f, W, H)
    if not p: return
    t = (f - f0) / FPS; k = min(1.0, t / 0.2); bounce = 18 * scale * math.sin(t * 9) * math.exp(-t * 1.5)
    al = min(1.0, (f1 - f) / 4.0 + 0.0001)
    x, y = p[0], p[1] - 70 * scale - bounce
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    s_ = scale * (0.4 + 0.6 * k)
    d.polygon([(x - 26 * s_, y - 70 * s_), (x + 26 * s_, y - 70 * s_), (x + 26 * s_, y - 30 * s_), (x + 52 * s_, y - 30 * s_), (x, y + 18 * s_), (x - 52 * s_, y - 30 * s_), (x - 26 * s_, y - 30 * s_)],
              fill=(25, 75, 205, int(245 * al)), outline=(255, 255, 255, int(255 * al)))
    img.alpha_composite(layer)
    tag(img, 'OLDER', x, y - 80 * s_, (25, 75, 205), s_, al, 52, arrow=False)

def draw_togo(img, f, f0, f1, scale):
    W, H = img.size
    p = tpos('b1', f, W, H)
    if not p: return
    k = min(1.0, (f - f0) / 5.0); al = min(k, (f1 - f) / 4.0 + 0.0001)
    x = min(max(p[0], 150 * scale), W - 150 * scale)
    tag(img, '19 DAYS TO GO', x, p[1] - 10 * scale, (25, 75, 205), scale * (0.6 + 0.4 * k), al, 32)

def draw_saw(img, f, f0, f1, scale):
    """A small surgeon's bone-saw icon above the SKILLED SURGEON pop-up."""
    W, H = img.size; t = (f - f0) / FPS; k = min(1.0, t / 0.2); al = min(1.0, (f1 - f) / 4.0 + 0.0001)
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    cx, cy, s_ = W / 2, H * 0.17, scale * (0.5 + 0.5 * k)
    d.rounded_rectangle((cx - 120 * s_, cy - 55 * s_, cx + 120 * s_, cy + 55 * s_), radius=int(18 * s_), fill=(255, 255, 255, int(230 * al)))
    blade = [(cx - 85 * s_, cy - 22 * s_), (cx + 55 * s_, cy - 22 * s_), (cx + 55 * s_, cy + 8 * s_), (cx - 85 * s_, cy + 8 * s_)]
    d.polygon(blade, fill=(150, 155, 160, int(255 * al)))
    for i in range(14):
        x = cx - 85 * s_ + i * 10 * s_
        d.polygon([(x, cy + 8 * s_), (x + 10 * s_, cy + 8 * s_), (x + 5 * s_, cy + 17 * s_)], fill=(150, 155, 160, int(255 * al)))
    d.rounded_rectangle((cx + 52 * s_, cy - 32 * s_, cx + 95 * s_, cy + 26 * s_), radius=int(10 * s_), fill=(90, 55, 30, int(255 * al)))
    img.alpha_composite(layer)

def draw_bubble(img, text, f, f0, f1, scale, track='jhead'):
    W, H = img.size
    p = tpos(track, f, W, H)
    if not p: return
    t = (f - f0) / FPS; k = min(1.0, t / 0.18); al = min(k, (f1 - f) / 4.0 + 0.0001)
    font = ImageFont.truetype(FONT, int(56 * scale * (0.6 + 0.4 * k)))
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    x = min(max(p[0] + 120 * scale, 170 * scale), W - 170 * scale); y = max(p[1] - 150 * scale, 120 * scale)
    bb = d.textbbox((x, y), text, font=font, anchor='mm'); pad = int(24 * scale)
    box = (bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad)
    d.ellipse((box[0] - 10 * scale, box[1] - 6 * scale, box[2] + 10 * scale, box[3] + 6 * scale), fill=(255, 255, 255, int(240 * al)), outline=(20, 20, 20, int(255 * al)), width=max(2, int(4 * scale)))
    tail = [((box[0] + box[2]) / 2 - 18 * scale, box[3]), ((box[0] + box[2]) / 2 + 10 * scale, box[3]), (p[0] + 10 * scale, p[1] - 30 * scale)]
    d.polygon(tail, fill=(255, 255, 255, int(240 * al)))
    d.text((x, y), text, font=font, fill=(20, 20, 20, int(255 * al)), anchor='mm')
    img.alpha_composite(layer)

def draw_langs(img, f, f0, f1, scale, T):
    """ENGLISH, FRENCH, LATIN, ITALIAN, SPANISH pop up one by one, each struck through with a red X."""
    W, H = img.size
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    font = ImageFont.truetype(FONT, int(50 * scale))
    al = min(1.0, (f1 - f) / 4.0 + 0.0001)
    for i, (t0, word) in enumerate(T.LANG_T):
        if f < t0: continue
        k = min(1.0, (f - t0) / 4.0)
        y = H * 0.1 + i * 78 * scale; x = W / 2
        bb = d.textbbox((x, y), word, font=font, anchor='mm'); pad = int(14 * scale)
        d.rounded_rectangle((bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad), radius=int(10 * scale), fill=(255, 255, 255, int(235 * al * k)))
        d.text((x, y), word, font=font, fill=(25, 25, 30, int(255 * al * k)), anchor='mm')
        if f >= t0 + 9:
            kx = min(1.0, (f - t0 - 9) / 3.0); wd = int(9 * scale)
            x0, y0, x1, y1 = bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad
            d.line((x0, y0, x0 + (x1 - x0) * kx, y0 + (y1 - y0) * kx), fill=(220, 20, 25, int(255 * al)), width=wd)
            d.line((x1, y0, x1 - (x1 - x0) * kx, y0 + (y1 - y0) * kx), fill=(220, 20, 25, int(255 * al)), width=wd)
    img.alpha_composite(layer)

def draw_counter(img, f, f0, f1, scale):
    W, H = img.size
    u = max(0.0, min(1.0, (f - f0) / max(1, (f1 - f0 - 8))))
    year = int(round(1863 + (1912 - 1863) * u))
    al = min(1.0, (f - f0) / 3.0, (f1 - f) / 3.0 + 0.0001)
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    font = ImageFont.truetype(FONT, int(110 * scale)); f2 = ImageFont.truetype(FONT, int(40 * scale))
    cx, cy = W / 2, H * 0.2
    d.rounded_rectangle((cx - 210 * scale, cy - 85 * scale, cx + 210 * scale, cy + 95 * scale), radius=int(18 * scale), fill=(15, 15, 18, int(220 * al)))
    d.text((cx, cy - 20 * scale), str(year), font=font, fill=(255, 215, 120, int(255 * al)), anchor='mm')
    d.text((cx, cy + 62 * scale), '1863  →  1912', font=f2, fill=(255, 255, 255, int(255 * al)), anchor='mm')
    img.alpha_composite(layer)

# ------------------------------------------------------------------ whip
def whip(arr, w, dx, dy):
    if w <= 0: return arr
    H, W, _ = arr.shape
    L = W * 0.25 * w
    acc = np.zeros_like(arr, dtype=np.float32); n = 12
    for i in range(n):
        k = L * i / (n - 1)
        acc += np.roll(np.roll(arr, int(k * dx), axis=1), int(k * dy), axis=0)
    out = acc / n
    return np.roll(np.roll(out, int(W * 0.08 * w * dx), axis=1), int(W * 0.08 * w * dy), axis=0)

def motion_dir(a, b):
    """Dominant image motion (unit dx, dy) between two frames by phase correlation."""
    A = np.asarray(Image.fromarray(a.astype(np.uint8)).convert('L').resize((180, 320)), np.float32)
    B = np.asarray(Image.fromarray(b.astype(np.uint8)).convert('L').resize((180, 320)), np.float32)
    FA = np.fft.fft2(A - A.mean()); FB = np.fft.fft2(B - B.mean())
    R = FA * np.conj(FB); R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real
    y, x = np.unravel_index(np.argmax(r), r.shape)
    if y > r.shape[0] / 2: y -= r.shape[0]
    if x > r.shape[1] / 2: x -= r.shape[1]
    v = np.array([-x, -y], np.float32)          # content moves opposite to the camera
    n = np.linalg.norm(v)
    return (1.0, 0.0) if n < 0.5 else (float(v[0] / n), float(v[1] / n))

# ------------------------------------------------------------------ audio
def env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / r)
def lowpass(x, c):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, c, btype='low', fs=SR, output='sos'), x)
def highpass(x, c):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, c, btype='high', fs=SR, output='sos'), x)
def bandpass(x, lo, hi):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [lo, hi], btype='band', fs=SR, output='sos'), x)
def norm(x): return x / (np.abs(x).max() + 1e-9)

RNG = np.random.default_rng(5)
def noise(n): return RNG.standard_normal(n)

def sfx(kind):
    x, g = _sfx(kind)
    return np.nan_to_num(x), g

def _sfx(kind):
    """Synthesized sound effects. Returns (mono array, gain)."""
    if kind == 'whoosh_fast':
        n = int(0.45 * SR); t = np.arange(n) / SR
        x = noise(n); y = np.zeros(n)
        for i in range(0, n, 2400):          # moving band-pass sweep
            seg = slice(i, min(n, i + 2400)); c = 600 + 3500 * math.sin(math.pi * i / n)
            y[seg] = bandpass(x, c * 0.6, c * 1.4)[seg]
        return norm(y * np.sin(np.pi * t / t[-1]) ** 2), 0.16
    if kind == 'whoosh_slow':
        n = int(1.6 * SR); t = np.arange(n) / SR
        x = lowpass(noise(n), 900) + 0.6 * np.sin(2 * np.pi * (70 - 25 * t) * t)
        return norm(x * np.clip(np.sin(np.pi * t / t[-1]), 0, 1) ** 1.5), 0.2
    if kind == 'ring':
        n = int(0.5 * SR); t = np.arange(n) / SR
        return norm(np.sin(2 * np.pi * (180 - 120 * t) * t) * env(n, 0.01, 0.15)), 0.05
    if kind == 'step_wood':
        n = int(0.16 * SR); t = np.arange(n) / SR
        return norm(np.sin(2 * np.pi * 95 * t) * env(n, 0.002, 0.035) + 0.4 * bandpass(noise(n), 400, 2500) * env(n, 0.001, 0.02)), 0.12
    if kind == 'step_dirt':
        n = int(0.16 * SR); t = np.arange(n) / SR
        return norm(np.sin(2 * np.pi * 70 * t) * env(n, 0.002, 0.03) + 0.7 * bandpass(noise(n), 600, 3500) * env(n, 0.001, 0.03)), 0.1
    if kind == 'match':
        n = int(0.5 * SR); t = np.arange(n) / SR
        return norm(highpass(noise(n), 2000) * env(n, 0.002, 0.08) + 0.4 * lowpass(noise(n), 800) * np.minimum(1, t / 0.1) * np.exp(-t / 0.3)), 0.2
    if kind == 'wind_soft':
        n = int(4.5 * SR); t = np.arange(n) / SR
        return norm(bandpass(noise(n), 150, 900) * np.minimum(1, t / 0.6) * np.minimum(1, (t[-1] - t) / 0.8)), 0.08
    if kind == 'breath':
        n = int(1.0 * SR); t = np.arange(n) / SR
        return norm(bandpass(noise(n), 300, 2000) * np.sin(np.pi * t / t[-1]) ** 2), 0.05
    if kind == 'crowd_murmur':
        n = int(4.8 * SR); t = np.arange(n) / SR
        x = sum(bandpass(noise(n), 250 + 60 * k, 900 + 80 * k) * (0.5 + 0.5 * np.sin(2 * np.pi * (0.7 + 0.3 * k) * t + k)) for k in range(5))
        return norm(x * np.minimum(1, t / 0.5) * np.minimum(1, (t[-1] - t) / 0.6)), 0.1
    if kind == 'street':
        n = int(4.8 * SR); t = np.arange(n) / SR
        x = bandpass(noise(n), 200, 2500) * 0.4 + sum(bandpass(noise(n), 300, 1200) * np.exp(-((t - c) / 0.4) ** 2) for c in (0.8, 2.1, 3.5))
        return norm(x * np.minimum(1, t / 0.4) * np.minimum(1, (t[-1] - t) / 0.5)), 0.08
    if kind == 'run_step':
        n = int(0.14 * SR); t = np.arange(n) / SR
        return norm(np.sin(2 * np.pi * 80 * t) * env(n, 0.002, 0.03) + 0.6 * bandpass(noise(n), 800, 4000) * env(n, 0.001, 0.02)), 0.12
    if kind == 'sting':
        n = int(1.4 * SR); t = np.arange(n) / SR
        x = sum(np.sin(2 * np.pi * f * t) for f in (110, 155.6, 233, 311)) * env(n, 0.005, 0.5) + 0.5 * lowpass(noise(n), 300) * env(n, 0.001, 0.08)
        return norm(x), 0.22
    if kind == 'gunshot':
        n = int(1.2 * SR); t = np.arange(n) / SR
        x = noise(n) * env(n, 0.0005, 0.05) + 0.8 * lowpass(noise(n), 400) * env(n, 0.001, 0.25) + 0.6 * np.sin(2 * np.pi * 55 * t) * env(n, 0.001, 0.15)
        return norm(x), 0.55
    if kind == 'bark_crack':
        n = int(0.5 * SR)
        x = bandpass(noise(n), 1500, 7000) * env(n, 0.0005, 0.03) + 0.7 * lowpass(noise(n), 500) * env(n, 0.001, 0.09)
        return norm(x), 0.4
    if kind == 'axe':
        n = int(0.5 * SR); t = np.arange(n) / SR
        x = np.sin(2 * np.pi * 140 * t) * env(n, 0.001, 0.06) + 0.8 * bandpass(noise(n), 300, 3000) * env(n, 0.0005, 0.03)
        return norm(x), 0.45
    if kind == 'fuse':
        n = int(1.8 * SR); t = np.arange(n) / SR
        x = highpass(noise(n), 3000) * (0.6 + 0.4 * (RNG.random(n) > 0.97)) * np.minimum(1, t / 0.05)
        return norm(x), 0.12
    if kind == 'explosion':
        n = int(3.0 * SR); t = np.arange(n) / SR
        x = lowpass(noise(n), 160) * env(n, 0.002, 0.9) * 2 + noise(n) * env(n, 0.001, 0.12) + np.sin(2 * np.pi * (40 - 12 * t) * t) * env(n, 0.003, 0.7)
        return norm(x), 0.7
    if kind == 'impact':
        n = int(0.8 * SR); t = np.arange(n) / SR
        return norm(np.sin(2 * np.pi * (60 - 30 * t) * t) * env(n, 0.002, 0.2) + 0.4 * lowpass(noise(n), 600) * env(n, 0.001, 0.06)), 0.45
    if kind == 'engine':
        n = int(4.5 * SR); t = np.arange(n) / SR
        f = 34 + 3 * np.sin(2 * np.pi * 0.3 * t)
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = sum(np.sin(k * ph) / k for k in range(1, 9)) * (0.7 + 0.3 * np.sin(2 * np.pi * 17 * t)) + 0.5 * lowpass(noise(n), 700)
        x *= np.minimum(1, t / 0.1) * np.minimum(1, (t[-1] - t) / 0.6)
        return norm(lowpass(x, 1800)), 0.32
    if kind == 'screech':
        n = int(0.6 * SR); t = np.arange(n) / SR
        x = bandpass(noise(n), 1800, 4200) * env(n, 0.005, 0.18) + 0.3 * np.sin(2 * np.pi * 2600 * t) * env(n, 0.01, 0.15)
        return norm(x), 0.3
    if kind == 'thump':
        n = int(0.5 * SR); t = np.arange(n) / SR
        return norm(np.sin(2 * np.pi * 55 * t) * env(n, 0.002, 0.12)), 0.45
    if kind == 'wind':
        n = int(3.3 * SR); t = np.arange(n) / SR
        x = bandpass(noise(n), 200, 1400) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t)) * np.minimum(1, t / 0.4) * np.minimum(1, (t[-1] - t) / 0.4)
        return norm(x), 0.14
    if kind == 'vanish':
        n = int(1.2 * SR); t = np.arange(n) / SR
        x = bandpass(noise(n), 300, 6000) * np.exp(-t / 0.4) * np.minimum(1, t / 0.05) + 0.5 * np.sin(2 * np.pi * (900 * np.exp(-t * 3)) * t) * np.exp(-t / 0.5)
        return norm(x), 0.3
    if kind == 'beep':
        n = int(0.16 * SR); t = np.arange(n) / SR
        return norm(np.sin(2 * np.pi * 1320 * t) * np.minimum(1, t / 0.004) * np.minimum(1, (t[-1] - t) / 0.02)), 0.12
    if kind == 'door':
        n = int(1.1 * SR); t = np.arange(n) / SR
        f = 220 * (1 + 0.3 * np.sin(2 * np.pi * 1.6 * t)); ph = 2 * np.pi * np.cumsum(f) / SR
        saw = (ph / (2 * np.pi)) % 1.0 * 2 - 1
        return norm(bandpass(saw, 400, 3000) * np.minimum(1, t / 0.05) * np.minimum(1, (t[-1] - t) / 0.2)), 0.16
    if kind == 'stamp':
        n = int(0.6 * SR); t = np.arange(n) / SR
        return norm(np.sin(2 * np.pi * 70 * t) * env(n, 0.001, 0.08) + 0.6 * lowpass(noise(n), 1200) * env(n, 0.0005, 0.03)), 0.55
    if kind == 'pop':
        n = int(0.2 * SR); t = np.arange(n) / SR
        return norm(np.sin(2 * np.pi * (500 + 900 * t) * t) * env(n, 0.001, 0.05)), 0.3
    if kind == 'cheer':
        n = int(1.6 * SR); t = np.arange(n) / SR
        x = sum(bandpass(noise(n), 400 + 150 * k, 1500 + 300 * k) * (0.6 + 0.4 * np.sin(2 * np.pi * (3 + k) * t + k)) for k in range(6))
        return norm(x * np.minimum(1, t / 0.08) * np.exp(-t / 0.8)), 0.16
    if kind == 'clunk':
        n = int(0.7 * SR); t = np.arange(n) / SR
        x = np.sin(2 * np.pi * (85 - 30 * t) * t) * env(n, 0.001, 0.14) + 0.5 * np.sin(2 * np.pi * 210 * t) * env(n, 0.001, 0.05) + 0.4 * lowpass(noise(n), 900) * env(n, 0.0005, 0.03)
        return norm(x), 0.5
    if kind == 'coo':
        n = int(0.55 * SR); t = np.arange(n) / SR
        f = 420 + 160 * np.sin(np.pi * t / t[-1]); ph = 2 * np.pi * np.cumsum(f) / SR
        x = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)) * np.sin(np.pi * t / t[-1]) ** 1.5
        return norm(bandpass(x, 300, 2500)), 0.12
    if kind == 'tick':
        n = int(0.06 * SR); t = np.arange(n) / SR
        return norm(np.sin(2 * np.pi * 2200 * t) * env(n, 0.0005, 0.008) + 0.3 * highpass(noise(n), 3000) * env(n, 0.0003, 0.004)), 0.14
    if kind == 'scratch':
        n = int(0.5 * SR); t = np.arange(n) / SR
        f = 900 * (1 - t / t[-1]) ** 2 + 120; ph = 2 * np.pi * np.cumsum(f) / SR
        x = bandpass(noise(n), 500, 4000) * (0.5 + 0.5 * np.sign(np.sin(ph))) + 0.4 * np.sin(ph * 0.5)
        return norm(x * env(n, 0.002, 0.25)), 0.32
    if kind == 'clap':
        n = int(0.12 * SR)
        return norm(bandpass(noise(n), 900, 4500) * env(n, 0.0005, 0.018)), 0.07
    if kind == 'candy':
        n = int(0.08 * SR); t = np.arange(n) / SR
        return norm(bandpass(noise(n), 2500, 7000) * env(n, 0.0003, 0.01) + 0.4 * np.sin(2 * np.pi * 1800 * t) * env(n, 0.0005, 0.01)), 0.08
    if kind == 'ding':
        n = int(1.0 * SR); t = np.arange(n) / SR
        return norm(np.sin(2 * np.pi * 1318.5 * t) * env(n, 0.002, 0.35) + 0.5 * np.sin(2 * np.pi * 1975.5 * t) * env(n, 0.002, 0.2)), 0.14
    if kind == 'waves':
        n = int(4.0 * SR); t = np.arange(n) / SR
        x = lowpass(noise(n), 900) * (0.35 + 0.65 * np.sin(np.pi * np.clip(t / 3.6, 0, 1)) ** 2) + 0.3 * bandpass(noise(n), 1500, 5000) * np.exp(-((t - 1.6) / 0.5) ** 2)
        return norm(x * np.minimum(1, t / 0.3) * np.minimum(1, (t[-1] - t) / 0.4)), 0.18
    if kind == 'gull':
        n = int(1.1 * SR); t = np.arange(n) / SR; x = np.zeros(n)
        for k, t0 in enumerate((0.0, 0.32, 0.6)):
            m = (t >= t0) & (t < t0 + 0.28); tt = t[m] - t0
            f = 1700 - 900 * tt / 0.28; ph = 2 * np.pi * np.cumsum(f) / SR
            x[m] = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * np.sin(np.pi * tt / 0.28)
        return norm(bandpass(x, 600, 5000)), 0.07
    if kind == 'cloth':
        n = int(0.7 * SR); t = np.arange(n) / SR
        return norm(bandpass(noise(n), 800, 5000) * np.sin(np.pi * t / t[-1]) ** 2), 0.1
    if kind == 'mumble':
        n = int(0.7 * SR); t = np.arange(n) / SR
        f = 105 + 15 * np.sin(2 * np.pi * 3 * t); ph = 2 * np.pi * np.cumsum(f) / SR
        x = sum(np.sin(k * ph) / k for k in range(1, 8)) * (0.6 + 0.4 * np.sin(2 * np.pi * 5 * t)) * np.sin(np.pi * t / t[-1])
        return norm(lowpass(x, 900)), 0.12
    if kind == 'buzzer':
        n = int(0.35 * SR); t = np.arange(n) / SR
        x = np.sign(np.sin(2 * np.pi * 150 * t)) * 0.6 + np.sign(np.sin(2 * np.pi * 155 * t)) * 0.4
        return norm(lowpass(x, 2500) * np.minimum(1, t / 0.01) * np.minimum(1, (t[-1] - t) / 0.03)), 0.16
    if kind == 'fire':
        n = int(0.4 * SR); t = np.arange(n) / SR
        x = lowpass(noise(n), 500) * 0.4 + highpass(noise(n), 2000) * (RNG.random(n) > 0.993) * 3
        return norm(x * np.minimum(1, t / 0.05) * np.minimum(1, (t[-1] - t) / 0.05)), 0.06
    if kind in ('coins', 'coin'):
        n = int(0.6 * SR); t = np.arange(n) / SR; x = np.zeros(n)
        for k, t0 in enumerate((0.0, 0.07, 0.15, 0.22) if kind == 'coins' else (0.0,)):
            i = int(t0 * SR); m = n - i; tt = np.arange(m) / SR
            x[i:] += (np.sin(2 * np.pi * (3200 + 300 * k) * tt) + 0.6 * np.sin(2 * np.pi * (5100 + 200 * k) * tt)) * np.exp(-tt / 0.06)
        return norm(x), 0.12
    if kind == 'tick_fast':
        n = int(1.8 * SR); t = np.arange(n) / SR; x = np.zeros(n)
        for t0 in np.arange(0, 1.75, 0.07):
            i = int(t0 * SR); m = min(int(0.02 * SR), n - i); tt = np.arange(m) / SR
            x[i:i + m] += np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt / 0.004)
        return norm(x), 0.1
    if kind == 'horn':
        n = int(3.0 * SR); t = np.arange(n) / SR
        x = sum(np.sin(2 * np.pi * f * t) / (k + 1) for k, f in enumerate((92.0, 184.0, 276.0)))
        return norm(lowpass(x, 700) * np.minimum(1, t / 0.4) * np.exp(-t / 1.6)), 0.2
    if kind == 'sob':
        return np.zeros(10), 0.0
    if kind == 'yell':
        return np.zeros(10), 0.0
    return np.zeros(10), 0.0

def karplus(freq, dur, decay=0.996):
    n = int(dur * SR); N = int(SR / freq)
    buf = RNG.uniform(-1, 1, N); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % N]
        buf[i % N] = decay * 0.5 * (buf[i % N] + buf[(i + 1) % N])
    return out

def music(style, dur):
    N = int(dur * SR); t = np.arange(N) / SR; out = np.zeros(N)
    if style == 'western':
        bpm = 112; beat = 60 / bpm
        notes = {'A2': 110.0, 'C3': 130.8, 'D3': 146.8, 'E3': 164.8, 'G3': 196.0, 'A3': 220.0, 'C4': 261.6, 'D4': 293.7, 'E4': 329.6, 'G4': 392.0, 'A4': 440.0}
        bass = ['A2', 'E3', 'A2', 'E3', 'D3', 'A3', 'E3', 'A2']
        k = 0; tt = 0.0
        while tt < dur:
            n = bass[k % len(bass)]
            s = karplus(notes[n], beat * 1.0, 0.994)
            i = int(tt * SR); m = min(len(s), N - i); out[i:i + m] += 0.5 * s[:m]
            if k % 2 == 1:
                for nn in ('A3', 'C4', 'E4') if (k // 2) % 2 == 0 else ('A3', 'D4', 'G3'):
                    s2 = karplus(notes[nn], beat * 0.6, 0.99); out[i:i + min(len(s2), N - i)] += 0.18 * s2[:min(len(s2), N - i)]
            tt += beat / 2 * 2 if False else beat; k += 1
        # whistle melody (sine with vibrato), quirky and sparse
        mel = [('E4', 1), ('G4', 0.5), ('A4', 1.5), ('G4', 0.5), ('E4', 0.5), ('D4', 1), (None, 1), ('C4', 0.5), ('D4', 0.5), ('E4', 1.5), (None, 1.5),
               ('A4', 1), ('G4', 0.5), ('E4', 0.5), ('D4', 1), ('E4', 2), (None, 2)]
        tt = 0.5
        while tt < dur:
            for n, L in mel:
                d_ = L * beat
                if n and tt < dur:
                    i = int(tt * SR); m = min(int(d_ * SR), N - i); ts = np.arange(m) / SR
                    f = notes[n] * 2 * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * ts))
                    out[i:i + m] += 0.12 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, ts / 0.04) * np.minimum(1, (d_ - ts) / 0.08)
                tt += d_
        out = norm(out) * 0.11
    elif style == 'piano':
        # light, playful old-timey (ragtime-ish) piano: oom-pah left hand + bouncy right-hand melody
        bpm = 132; beat = 60 / bpm
        def tone(f, d, a=0.3):
            m = int(d * SR); ts = np.arange(m) / SR
            x = sum(np.sin(2 * np.pi * f * k * ts) * (0.6 ** (k - 1)) for k in range(1, 6)) * np.exp(-ts / (0.35 + 0.15 * (f < 200)))
            x *= np.minimum(1, ts / 0.004)
            return a * x
        bass = [(98.0, (196.0, 246.9, 293.7)), (146.8, (220.0, 261.6, 293.7)), (98.0, (196.0, 246.9, 293.7)), (130.8, (196.0, 261.6, 329.6))]
        mel = [392.0, 440.0, 493.9, 587.3, 523.3, 493.9, 440.0, 392.0, 329.6, 392.0, 440.0, 392.0, 493.9, 440.0, 392.0, 349.2]
        i = 0; tt = 0.0
        while tt < dur:
            b, chord = bass[(i // 2) % len(bass)]
            a0 = int(tt * SR)
            src = tone(b, beat * 0.9, 0.35) if i % 2 == 0 else sum(tone(c, beat * 0.6, 0.12) for c in chord)
            m = min(len(src), N - a0); out[a0:a0 + m] += src[:m]
            for h in (0, 0.5):
                note = mel[(2 * i + int(h * 2)) % len(mel)]
                a1 = int((tt + h * beat) * SR); s2 = tone(note * (1 if (i // 8) % 2 == 0 else 1.125), beat * 0.45, 0.16)
                m = min(len(s2), N - a1)
                if m > 0: out[a1:a1 + m] += s2[:m]
            tt += beat; i += 1
        out = norm(lowpass(out, 3500)) * 0.11
    elif style == 'playful':
        # light, bouncy pizzicato + glockenspiel bed (major key), plus soft claps on 2 and 4
        bpm = 120; beat = 60 / bpm
        def pluck(fq, d, a=0.3):
            m = int(d * SR); ts = np.arange(m) / SR
            return a * (np.sin(2 * np.pi * fq * ts) + 0.3 * np.sin(4 * np.pi * fq * ts)) * np.exp(-ts / 0.12) * np.minimum(1, ts / 0.003)
        def glock(fq, d, a=0.12):
            m = int(d * SR); ts = np.arange(m) / SR
            return a * (np.sin(2 * np.pi * fq * ts) + 0.25 * np.sin(2 * np.pi * fq * 2.76 * ts)) * np.exp(-ts / 0.5) * np.minimum(1, ts / 0.002)
        bass = [130.8, 196.0, 174.6, 196.0, 220.0, 196.0, 174.6, 164.8]
        mel = [523.3, 659.3, 784.0, 659.3, 587.3, 698.5, 880.0, 784.0, 659.3, 587.3, 523.3, 587.3, 659.3, 784.0, 1046.5, 784.0]
        i = 0; tt = 0.0
        while tt < dur:
            a0 = int(tt * SR)
            for src in (pluck(bass[(i // 2) % len(bass)], beat, 0.35), pluck(bass[(i // 2) % len(bass)] * 1.5, beat * 0.5, 0.12)):
                m = min(len(src), N - a0)
                if m > 0: out[a0:a0 + m] += src[:m]
            if i % 2 == 0:
                src = glock(mel[(i // 2) % len(mel)], beat * 2, 0.14); m = min(len(src), N - a0)
                if m > 0: out[a0:a0 + m] += src[:m]
            if i % 4 in (1, 3):
                m = min(int(0.1 * SR), N - a0)
                if m > 0: out[a0:a0 + m] += 0.15 * bandpass(noise(m), 1000, 4000) * env(m, 0.0005, 0.02)
            tt += beat / 2; i += 1
        out = norm(lowpass(out, 6000)) * 0.11
    else:  # 'mystery': fast pulsing minor arpeggio + low drone
        bpm = 128; step = 60 / bpm / 4
        arp = [220.0, 261.6, 329.6, 392.0, 329.6, 261.6, 207.7, 246.9]
        for i in range(int(dur / step)):
            f = arp[i % len(arp)] * (1 if (i // 32) % 2 == 0 else 0.89)
            a = int(i * step * SR); m = min(int(step * SR), N - a); ts = np.arange(m) / SR
            out[a:a + m] += 0.25 * np.sign(np.sin(2 * np.pi * f * ts)) * np.exp(-ts / 0.08)
        out = lowpass(out, 2400)
        out += 0.5 * np.sin(2 * np.pi * 55 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * t)) + 0.25 * np.sin(2 * np.pi * 82.4 * t)
        for i in range(0, int(dur * bpm / 60)):
            a = int(i * 60 / bpm * SR); n = int(0.12 * SR); m = min(n, N - a)
            out[a:a + m] += 0.4 * np.sin(2 * np.pi * 50 * np.arange(m) / SR) * np.exp(-np.arange(m) / SR / 0.05)
        out = norm(out) * 0.1
    fade = np.minimum(1, t / 0.8) * np.minimum(1, (dur - t) / 1.2)
    return out * fade

def build_audio(T, voice_path, dur, events, out_wav, style):
    from scipy.io import wavfile
    N = int(dur * SR)
    tmp = out_wav + '.voice.wav'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', voice_path, '-ac', '1', '-ar', str(SR), tmp], check=True)
    sr, v = wavfile.read(tmp); v = v.astype(np.float64) / 32768; v = v / (np.abs(v).max() + 1e-9) * 0.9
    voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]
    for t0, t1 in getattr(T, 'MUTE', []):                      # spoken words taken out (short fades, no clicks)
        a0, a1 = int(t0 * SR), int(t1 * SR); fd = int(0.03 * SR)
        voice[a0:a1] = 0.0
        voice[max(0, a0 - fd):a0] *= np.linspace(1, 0, a0 - max(0, a0 - fd))
        voice[a1:a1 + fd] *= np.linspace(0, 1, len(voice[a1:a1 + fd]))
    mix = music(style, dur)
    for kind, frames in events.items():
        x, g = sfx(kind)
        if g <= 0: continue
        for fr in frames:
            i = int(fr / FPS * SR)
            if i >= N: continue
            m = min(len(x), N - i); mix[i:i + m] += g * x[:m]
    # voice first: compress the voice (even level), duck music + effects hard while anyone speaks
    env_v = lowpass(np.abs(voice), 8.0); ref = np.percentile(env_v[env_v > 1e-4], 90) if (env_v > 1e-4).any() else 1.0
    gain = np.clip((ref / np.maximum(env_v, 1e-4)) ** 0.5, 1.0, 2.5)            # lift quiet words up to +8 dB
    gain = lowpass(gain, 20.0)
    voice = voice * gain
    voice = voice / (np.abs(voice).max() + 1e-9) * 0.95
    for t0, t1, db in getattr(T, 'BOOST', []):                    # single words made louder (smooth 40 ms edges, soft limit)
        env = np.zeros(N); a0, a1 = int(t0 * SR), int(t1 * SR); env[a0:a1] = 1.0
        env = np.convolve(env, np.ones(int(0.04 * SR)) / int(0.04 * SR), mode='same')
        voice = voice * (1 + (10 ** (db / 20) - 1) * env)
    av = np.abs(voice); voice = np.where(av > 0.8, np.sign(voice) * (0.8 + 0.17 * np.tanh((av - 0.8) / 0.17)), voice)
    speaking = np.clip(lowpass(np.abs(voice), 3.0) / (ref + 1e-9) * 4.0, 0, 1)
    speaking = np.maximum.accumulate(speaking[::-1])[::-1] * 0 + speaking            # (keep shape)
    mix = highpass(mix, 120.0) * 0.5 + lowpass(mix, 120.0) * 0.6                      # keep effects out of the low voice band
    mix = mix * (1 - 0.93 * speaking)                                                 # about -25 dB under speech
    # limit effect peaks so no transient beats the voice
    peak = np.abs(voice).max()
    over = np.abs(mix) > 0.35 * peak
    mix[over] = np.sign(mix[over]) * (0.35 * peak + 0.15 * (np.abs(mix[over]) - 0.35 * peak))
    final = np.nan_to_num(voice + mix)
    final = final / max(1.0, np.abs(final).max() / 0.97)
    wavfile.write(out_wav, SR, (final * 32767).astype(np.int16))
    os.remove(tmp)

def load_events(short):
    ev = {}
    for p in glob.glob(os.path.join(REPO, 'build', short, 'events_*.json')):
        for k, v in json.load(open(p)).items(): ev.setdefault(k, []).extend(v)
    return {k: sorted(set(v)) for k, v in ev.items()}

# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('short'); ap.add_argument('frames'); ap.add_argument('out')
    ap.add_argument('--start', type=int, default=0); ap.add_argument('--end', type=int, default=None)
    ap.add_argument('--upscale', nargs=2, type=int, default=None)
    a = ap.parse_args()
    sys.path.insert(0, os.path.join(REPO, f'{a.short}_short'))
    T = importlib.import_module(f'{a.short}_timing')
    end = a.end if a.end is not None else T.TOTAL_FRAMES - 1
    words = [(w, s, e) for w, s, e in json.load(open(os.path.join(REPO, f'{a.short}_short', getattr(T, 'WORDS', 'words.json'))))]
    words = [x for x in words if not any(t0 <= (x[1] + x[2]) / 2 <= t1 for t0, t1 in getattr(T, 'MUTE', []))]
    groups = caption_groups(T, words)
    extra = getattr(T, 'OVERLAYS', [])
    load_tracks(a.short)
    nowhip = set(getattr(T, 'NOCUT_WHIP', []))
    tmpdir = os.path.join(REPO, 'build', a.short, 'post_' + os.path.basename(a.out).split('.')[0])
    os.makedirs(tmpdir, exist_ok=True)
    def load(f):
        p = os.path.join(a.frames, f'{f:04d}.png')
        return np.asarray(Image.open(p).convert('RGB')).astype(np.float32) if os.path.exists(p) else None
    # whip directions from the frames around each cut
    dirs = {}
    for c in T.CUTS:
        if c in nowhip: continue
        if a.start <= c <= end + 3:
            A_, B_ = load(c - 2), load(c - 1)
            dirs[c] = motion_dir(A_, B_) if A_ is not None and B_ is not None else (1.0, 0.0)
    for f in range(a.start, end + 1):
        arr = load(f)
        H, W, _ = arr.shape; scale = W / 720.0
        for c in T.CUTS:
            if c in nowhip: continue
            k = f - c
            if -3 <= k <= 2:
                w = [0.35, 0.7, 1.0, 1.0, 0.7, 0.35][k + 3]
                dx, dy = dirs.get(c, (1.0, 0.0))
                arr = whip(arr, w, dx, dy)
        for fl in T.FLASHES:
            k = f - fl
            if 0 <= k <= 2:
                al = [1.0, 0.7, 0.35][k]; arr = arr * (1 - al) + 255 * al
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert('RGBA')
        for text, f0, f1, style in T.POPUPS:
            if f0 <= f <= f1: draw_popup(img, text, f, f0, f1, scale, style)
        for kind, f0, f1 in extra:
            if f0 <= f <= f1:
                if kind == 'map': draw_map(img, f, f0, f1, scale)
                if kind == 'subscribe': draw_subscribe(img, f, f0, scale)
                if kind == 'crashx': draw_crashx(img, f, f0, f1, scale)
                if kind == 'radar': draw_radar(img, f, f0, f1, scale)
                if kind == 'bridgeline': draw_bridgeline(img, f, f0, f1, scale)
                if kind == 'labels': draw_labels(img, f, f0, f1, scale)
                if kind == 'elevendays': draw_elevendays(img, f, f0, f1, scale)
                if kind == 'olderarrow': draw_olderarrow(img, f, f0, f1, scale)
                if kind == 'togo': draw_togo(img, f, f0, f1, scale)
                if kind == 'saw': draw_saw(img, f, f0, f1, scale)
                if kind == 'bubble_jerome': draw_bubble(img, 'JEROME', f, f0, f1, scale)
                if kind == 'bubble_dots': draw_bubble(img, '...', f, f0, f1, scale)
                if kind == 'langs': draw_langs(img, f, f0, f1, scale, T)
                if kind == 'counter': draw_counter(img, f, f0, f1, scale)
        t = f / FPS
        for t0, t1, text in groups:
            if t0 <= t < t1: draw_caption(img, text, t, t0, scale); break
        img.convert('RGB').save(os.path.join(tmpdir, f'{f:04d}.png'))
    wav = os.path.join(REPO, 'build', a.short, 'mix.wav')
    build_audio(T, os.path.join(REPO, T.VOICE), T.TOTAL_FRAMES / FPS, load_events(a.short), wav, getattr(T, 'MUSIC', 'western'))
    dur = (end - a.start + 1) / FPS
    vf = ['-vf', f'scale={a.upscale[0]}:{a.upscale[1]}:flags=lanczos'] if a.upscale else []
    cmd = ['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-start_number', str(a.start), '-i', os.path.join(tmpdir, '%04d.png'),
           '-ss', f'{a.start / FPS:.4f}', '-t', f'{dur:.4f}', '-i', wav] + vf + \
          ['-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', a.out]
    rm = getattr(T, 'REMOVE_FRAMES', None)               # a stretch of picture + sound taken out of the finished video
    if rm:
        full = a.out[:-4] + '.full.mp4'; cmd[-1] = full
    subprocess.run(cmd, check=True)
    if rm:
        r0, r1 = rm[0] - a.start, rm[1] - a.start; xf = 0.04
        ta, tb = r0 / FPS, (r1 + 1) / FPS
        fc = (f'[0:v]trim=end_frame={r0},setpts=PTS-STARTPTS[v0];[0:v]trim=start_frame={r1 + 1},setpts=PTS-STARTPTS[v1];'
              f'[v0][v1]concat=n=2:v=1:a=0[v];'
              f'[0:a]atrim=end={ta + xf / 2:.5f},asetpts=PTS-STARTPTS[a0];[0:a]atrim=start={tb - xf / 2:.5f},asetpts=PTS-STARTPTS[a1];'
              f'[a0][a1]acrossfade=d={xf}[a]')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', full, '-filter_complex', fc, '-map', '[v]', '-map', '[a]',
                        '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                        '-movflags', '+faststart', a.out], check=True)
        os.remove(full)
    print('wrote', a.out)

if __name__ == '__main__':
    main()
