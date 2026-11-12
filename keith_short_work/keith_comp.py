"""Composite rendered shots into the final frame sequence: whip-blur / dissolve transitions + timed captions.
usage: python comp.py WORDS.json OUTDIR FIRST LAST W H  shotdir:first:last ...  [--cuts g:type,...]
"""
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

args = sys.argv[1:]
WORDS, OUT, FIRST, LAST, W, H = args[0], args[1], int(args[2]), int(args[3]), int(args[4]), int(args[5])
shots = []; cuts = {}
for a in args[6:]:
    if a.startswith('--cuts='):
        for c in a[7:].split(','):
            g, typ = c.split(':'); cuts[int(g)] = typ
    else:
        d, f, l = a.split(':'); shots.append((d, int(f), int(l)))
os.makedirs(OUT, exist_ok=True)
FPS = 30
FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
if not os.path.exists(FONT): FONT = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'

# ---------------- captions: canonical display words mapped onto aligned tokens
DISPLAY = [("They", 1), ("found", 1), ("a", 1), ("two-year-old...", 3), ("lying", 1), ("face", 1), ("down", 1), ("in", 1), ("the", 1), ("snow.", 1),
           ("In", 1), ("1952,", 3), ("little", 1), ("Keith", 1), ("was", 1), ("visiting", 1), ("his", 1), ("grandparents'", 1), ("ranch", 1), ("in", 1), ("Oregon.", 1),
           ("One", 1), ("afternoon,", 1), ("he", 1), ("wandered", 1), ("off", 1), ("near", 1), ("the", 1), ("barn.", 1), ("But", 1), ("he", 1), ("was", 1),
           ("nowhere", 1), ("to", 1), ("be", 1), ("seen.", 1), ("Dozens", 1), ("of", 1), ("people", 1), ("searched", 1), ("until", 1), ("dark.", 1),
           ("Hours", 1), ("later,", 1), ("they", 1), ("found", 1), ("tiny", 1), ("footprints...", 1), ("three", 1), ("miles", 1), ("away.", 1),
           ("The", 1), ("search", 1), ("went", 1), ("on", 1), ("all", 1), ("night.", 1), ("At", 1), ("dawn,", 1), ("his", 1), ("father's", 1), ("search", 1),
           ("party", 1), ("found", 1), ("him.", 1), ("Face", 1), ("down", 1), ("in", 1), ("the", 1), ("snow...", 1), ("yet", 1), ("still", 1), ("alive.", 1),
           ("Newspapers", 1), ("said", 1), ("he'd", 1), ("walked", 1), ("twelve", 1), ("miles.", 1), ("In", 1), ("one", 1), ("night.", 1), ("At", 1), ("two", 1),
           ("years", 1), ("old.", 1), ("No", 1), ("one", 1), ("has", 1), ("ever", 1), ("explained", 1), ("how.", 1)]
toks = json.load(open(WORDS))
words = []; i = 0
for txt, n in DISPLAY:
    words.append((txt, toks[i][1], toks[i + n - 1][2])); i += n
assert i == len(toks), (i, len(toks))
SIZES = [2, 2, 3, 3, 2, 2, 2, 2, 3, 2, 3, 3, 3, 2, 2, 3, 3, 2, 2, 2, 3, 3, 3, 2, 2, 2, 2, 2, 3, 3, 2, 2, 2, 3, 2, 2, 2, 2, 2]
assert sum(SIZES) == len(words), (sum(SIZES), len(words))
chunks = []; i = 0
for n in SIZES: chunks.append(words[i:i + n]); i += n
CAPS = []
for k, ch in enumerate(chunks):
    st = ch[0][1]; en = chunks[k + 1][0][1] if k + 1 < len(chunks) else ch[-1][2] + 0.4
    en = min(en, ch[-1][2] + 0.45)
    CAPS.append((st, en, ' '.join(w[0] for w in ch).upper()))
json.dump(CAPS, open(os.path.join(OUT, 'captions.json'), 'w'), indent=0)

font = ImageFont.truetype(FONT, int(W * 0.082))


def draw_caption(img, t):
    for st, en, txt in CAPS:
        if st - 0.02 <= t < en:
            a = min(1.0, (t - st + 0.02) / 0.06)
            pop = 1.0 + 0.08 * max(0.0, 1 - (t - st) / 0.12)
            f = ImageFont.truetype(FONT, int(W * 0.082 * pop))
            layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
            lines = [txt]
            if d.textlength(txt, font=f) > W * 0.88:
                ws = txt.split(); lines = [' '.join(ws[:len(ws) // 2 + len(ws) % 2]), ' '.join(ws[len(ws) // 2 + len(ws) % 2:])]
            y = H * 0.64
            for ln in lines:
                tw = d.textlength(ln, font=f)
                x = (W - tw) / 2
                d.text((x + W * 0.004, y + W * 0.006), ln, font=f, fill=(0, 0, 0, int(150 * a)))
                d.text((x, y), ln, font=f, fill=(255, 255, 255, int(255 * a)), stroke_width=max(2, int(W * 0.005)), stroke_fill=(0, 0, 0, int(200 * a)))
                y += f.size * 1.12
            img = Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')
            break
    return img


import random
SH = [('A', 1), ('B', 133)] + [x for x in [('C', 433), ('D', 523), ('E', 655), ('F', 718), ('G', 904), ('H', 988), ('I', 1075)]]
CUTS = {133: 'whip', 433: 'whip', 523: 'whip', 655: 'whip', 718: 'whip', 904: 'whip', 988: 'whip', 1075: 'whip'}
ROOT = shots[0][0] if shots else '.'                       # dir that holds one sub-dir per shot: ROOT/<shot>/gNNNN.jpg


def shot_at(g):
    cur = SH[0]
    for nm, st in SH:
        if g >= st: cur = (nm, st)
    return cur[0]


POPUPS = [(20.4, 21.8, '3 MILES'), (33.0, 34.3, '1 NIGHT'), (34.3, 35.8, 'AGE 2')]


def popup_txt(img, t, st, txt):
    a = min(1, (t - st) / 0.12); sc_ = 1 + 0.35 * max(0, 1 - (t - st) / 0.2)
    f = ImageFont.truetype(FONT, int(W * 0.13 * sc_)); layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    tw = d.textlength(txt, font=f); x = (W - tw) / 2; y = H * 0.14
    d.text((x, y), txt, font=f, fill=(255, 214, 90, int(255 * a)), stroke_width=int(W * 0.007), stroke_fill=(0, 0, 0, int(220 * a)))
    return Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')


def crop_for(nm, g):
    """(zoom, centre x, centre y) in normalised frame coords; zoom 1 = full frame."""
    if False and nm == '12':                                   # bookshop: push in on his head/shoulders so the hand moving back stays out of frame
        k = ss_(814, 828, g)
        z = 1 + 1.3 * k + 0.2 * ss_(828, 882, g)
        cx = 0.45 - 0.15 * min(1, max(0, (g - 815) / 55)); cy = 0.39
        return z, 0.5 + (cx - 0.5) * k, 0.5 + (cy - 0.5) * k
    if False and nm == '13':                                   # dawn: crop just above the feet
        k = min(1, max(0, (g - 880) / 191))
        return 1.3, 0.47 + 0.05 * ss_(930, 1000, g) + 0.09 * ss_(1000, 1060, g), 0.385
    return 1.0, 0.5, 0.5


def ss_(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


SRC_OFFSET = {}        # dawn: skip the awkward paper-reading start; begin after he lowers the order (orig. 31.5 s)


def frame_from(nm, g):
    g = g + SRC_OFFSET.get(nm, 0)
    fn = os.path.join(ROOT, nm, f'g{g:04d}.jpg')
    im = Image.open(fn).convert('RGB')
    z, cx, cy = crop_for(nm, g)
    if z > 1.001:
        w, h = im.size; cw, ch = w / z, h / z
        x0 = min(max(0, cx * w - cw / 2), w - cw); y0 = min(max(0, cy * h - ch / 2), h - ch)
        im = im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch)))
    return np.asarray(im.resize((W, H), Image.LANCZOS), np.float32)


def whip(a, amount, direction=1):
    if amount < 1: return a
    n = 9; acc = np.zeros_like(a)
    for k in range(n): acc += np.roll(a, int(direction * amount * (k / (n - 1) - 0.5)), axis=1)
    return acc / n


def rain(img, g):
    r = random.Random(g); d = ImageDraw.Draw(img, 'RGBA')
    for _ in range(260):
        x = r.uniform(-50, W); y = r.uniform(-100, H); L = r.uniform(0.04, 0.09) * H
        d.line((x, y, x + L * 0.12, y + L), fill=(200, 215, 235, r.randint(35, 90)), width=max(1, int(W / 540)))
    return img


def popup(img, t):
    st = 18.0
    if t < st: return img
    a = min(1, (t - st) / 0.15); sc_ = 1 + 0.35 * max(0, 1 - (t - st) / 0.2)
    f = ImageFont.truetype(FONT, int(W * 0.12 * sc_)); layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    txt = '1945 \u2192 1974'; tw = d.textlength(txt, font=f); x = (W - tw) / 2; y = H * 0.12
    d.text((x, y), txt, font=f, fill=(255, 214, 90, int(255 * a)), stroke_width=int(W * 0.007), stroke_fill=(0, 0, 0, int(220 * a)))
    return Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')


def bubble(img, t):
    st = 24.55
    if t < st: return img
    gk = min(1, (t - st) / 0.5); gk = 1 - (1 - gk) ** 3
    cx, cy, R = W * 0.5, H * 0.27, W * 0.36 * gk
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    r = random.Random(4)
    for i in range(16):                                    # cloud puffs around the rim
        a = i / 16 * 6.283; pr = R * (0.28 + 0.06 * r.random())
        d.ellipse((cx + math.cos(a) * R * 0.92 - pr, cy + math.sin(a) * R * 0.82 - pr, cx + math.cos(a) * R * 0.92 + pr, cy + math.sin(a) * R * 0.82 + pr), fill=(236, 240, 246, 245))
    d.ellipse((cx - R, cy - R * 0.9, cx + R, cy + R * 0.9), fill=(236, 240, 246, 250))
    for k, (dx, dy, rr) in enumerate(((0.05, 1.25, 0.12), (0.08, 1.55, 0.08), (0.1, 1.8, 0.05))):
        if gk > 0.3 + 0.2 * k:
            d.ellipse((cx + dx * W - rr * W * gk, cy + dy * R + 0.0 - rr * W * gk, cx + dx * W + rr * W * gk, cy + dy * R + rr * W * gk), fill=(236, 240, 246, 240))
    if R > 10:
        inner = int(R * 1.5)
        b = BUB.resize((inner, inner), Image.LANCZOS)
        warm = Image.new('RGBA', b.size, (255, 236, 200, 0)); b = Image.alpha_composite(warm, b)
        mask = Image.new('L', b.size, 0); ImageDraw.Draw(mask).ellipse((inner * 0.12, inner * 0.1, inner * 0.88, inner * 0.82), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(inner * 0.03))
        ba = b.split()[3]; from PIL import ImageChops; b.putalpha(ImageChops.multiply(ba, mask))
        layer.alpha_composite(b, (int(cx - inner / 2), int(cy - inner * 0.48)))
    out = Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')
    zk = max(0.0, (t - 25.55) / 0.75); zk = zk * zk * (3 - 2 * zk) if zk < 1 else 1
    if zk > 0:                                              # zoom into the bubble
        z = 1 + 1.8 * zk; w2, h2 = W / z, H / z
        x0 = cx - w2 / 2; y0 = (cy + 0.05 * H) - h2 / 2
        x0 = min(max(0, x0), W - w2); y0 = min(max(0, y0), H - h2)
        out = out.crop((int(x0), int(y0), int(x0 + w2), int(y0 + h2))).resize((W, H), Image.LANCZOS)
    return out


for g in range(FIRST, LAST + 1):
    t = (g - 1) / FPS
    img = None
    for c, typ in CUTS.items():
        if c - 3 <= g <= c + 2:
            p = (g - (c - 3) + 0.5) / 6.0
            A = shot_at(c - 1); B = shot_at(c)
            fa = frame_from(A, g); fb = frame_from(B, g)
            if typ == 'whip':
                amt = math.sin(math.pi * p) * W * 0.55
                mix = min(1, max(0, (p - 0.35) / 0.3))
                arr = whip(fa, amt) * (1 - mix) + whip(fb, amt) * mix
                arr = arr * (1 - 0.15 * math.sin(math.pi * p))
            else:
                arr = fa * (1 - p) + fb * p
            img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)); break
    if img is None:
        img = Image.fromarray(frame_from(shot_at(g), g).astype(np.uint8))
    for (t0, t1, txt) in POPUPS:
        if t0 <= t < t1: img = popup_txt(img, t, t0, txt)
    img = draw_caption(img, t)
    img.save(os.path.join(OUT, f'c{g:04d}.jpg'), quality=93)
print('COMP DONE', FIRST, LAST, len(CAPS), 'captions')
