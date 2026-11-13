"""Reeser Short compositor: upscale shot frames, 6-frame whip/dissolve at location changes, word-timed captions, pop-ups.
usage: python reeser_comp.py VOICE_WORDS.json OUTRO_WORDS.json ROOT OUTDIR FIRST LAST W H
ROOT holds one sub-dir per shot (AB, CDE, F, GH) with gNNNN.jpg (global frame numbers)."""
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VW, OW, ROOT, OUT = sys.argv[1:5]; FIRST, LAST, W, H = map(int, sys.argv[5:9])
os.makedirs(OUT, exist_ok=True)
FPS = 30; OUTRO_AT = 34.5
FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
if not os.path.exists(FONT): FONT = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'

VOICE_DISPLAY = ["The", "woman's", "body", "was", "completely", "burnt...", "except", "for", "one", "slipper.", "In", ("1951,", 3), "Mary", "Reeser",
                 "lived", "alone", "in", "a", "small", "apartment", "in", "Florida.", "One", "morning,", "her", "landlady", "came", "by", "with", "a",
                 "telegram.", "But", "the", "metal", "doorknob...", "was", "hot.", "Inside...", "Mary", "was", "gone.", "Her", "armchair", "had",
                 "burned", "down", "to", "ashes.", "But", "the", "room", "around", "it...", "was", "barely", "touched.", "Only", "her", "foot", "was",
                 "left,", "still", "in", "its", "slipper.", "Newspapers", "called", "it", "spontaneous", "human", "combustion.", "But", "the", "FBI",
                 "said", "she", "burnt", "like", "a", "candle."]
OUTRO_DISPLAY = ["Some", "people", "say", "she", "burned", "because", "she", "didn't", "subscribe", "to", "my", "channel...", "but", "that",
                 "wasn't", "confirmed."]


def map_words(disp, toks, off):
    out = []; i = 0
    for d in disp:
        txt, n = (d, 1) if isinstance(d, str) else d
        out.append((txt, toks[i][1] + off, toks[i + n - 1][2] + off)); i += n
    assert i == len(toks), (i, len(toks))
    return out


words = map_words(VOICE_DISPLAY, json.load(open(VW)), 0.0) + map_words(OUTRO_DISPLAY, json.load(open(OW)), OUTRO_AT)


def chunk(ws):
    """phrases end at punctuation or a pause; each phrase is split into balanced 2-3 word captions"""
    phrases, cur = [], []
    for k, w in enumerate(ws):
        cur.append(w); nxt = ws[k + 1] if k + 1 < len(ws) else None
        if nxt is None or w[0][-1] in '.,!?' or (nxt[1] - w[2]) > 0.28: phrases.append(cur); cur = []
    SMALL = {'a', 'an', 'the', 'in', 'with', 'to', 'of', 'her', 'his', 'its', 'my', 'for', 'and', 'but', 'that', 'had', 'was', 'she', 'he'}
    def cost(ch):
        n = len(ch); c = {1: 4.0, 2: 0.0, 3: 0.2}.get(n, 99.0)
        if ch[-1][0].lower().strip('.,!?') in SMALL and not ch[-1][0][-1] in '.,!?': c += 3.0
        if ch[0][0].lower() == 'it': c += 3.0                      # 'IT' belongs with the verb before it
        return c
    out = []
    for ph in phrases:
        n = len(ph)
        if n <= 3: out.append(ph); continue
        best = [0.0] + [1e9] * n; prev = [0] * (n + 1)
        for j in range(1, n + 1):
            for k in (1, 2, 3):
                if j - k >= 0 and best[j - k] + cost(ph[j - k:j]) < best[j]: best[j] = best[j - k] + cost(ph[j - k:j]); prev[j] = j - k
        cuts = []; j = n
        while j > 0: cuts.append((prev[j], j)); j = prev[j]
        for a_, b_ in reversed(cuts): out.append(ph[a_:b_])
    return out


CH = chunk(words); CAPS = []
for k, c in enumerate(CH):
    st = c[0][1]; en = CH[k + 1][0][1] if k + 1 < len(CH) else c[-1][2] + 0.5
    en = min(en, c[-1][2] + 0.45)
    CAPS.append((st, en, ' '.join(w[0] for w in c).upper()))
json.dump(CAPS, open(os.path.join(OUT, 'captions.json'), 'w'), indent=0)

SH = [('AB', 1), ('CDE', 319), ('F', 832), ('GH', 931)]
CUTS = {319: 'whip', 832: 'dissolve', 931: 'whip'}
POPUPS = [(5.68, 7.0, '1951', 'pop'), (9.76, 10.55, 'FLORIDA', 'pop'), (15.6, 16.5, 'HOT!', 'hot'), (31.4, 33.4, 'FBI', 'stamp')]


def shot_at(g):
    cur = SH[0][0]
    for nm, st in SH:
        if g >= st: cur = nm
    return cur


FOOT = {}
for _nm in ('AB', 'CDE', 'F', 'GH'):
    try: FOOT[_nm] = json.load(open(os.path.join(ROOT, _nm, 'foot_screen.json')))
    except Exception: FOOT[_nm] = {}


def foot_blur(im, nm, g):
    """blur out the foot in the slipper: feathered outline of its visible part, strong blur + slight mosaic"""
    from PIL import ImageDraw, ImageFilter
    e = FOOT.get(nm, {}).get(str(g))
    if not e or len(e['hull']) < 3: return im
    Wi, Hi = im.size
    P = [(u * Wi, v * Hi) for u, v in e['hull']]
    xs = [p[0] for p in P]; ys = [p[1] for p in P]; ext = max(max(xs) - min(xs), max(ys) - min(ys))
    if ext < Wi * 0.012: return im                                    # a few pixels: nothing to see
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    P = [(cx + (x - cx) * 1.15, cy + (y - cy) * 1.15) for x, y in P]     # a little margin
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).polygon(P, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(max(2, ext * 0.06)))
    k = max(5, int(ext / 6))
    mos = im.resize((max(1, Wi // k), max(1, Hi // k)), Image.BILINEAR).resize(im.size, Image.BILINEAR)
    bl = mos.filter(ImageFilter.GaussianBlur(max(4, ext * 0.07)))
    return Image.composite(bl, im, m)


def frame_from(nm, g):
    im = Image.open(os.path.join(ROOT, nm, f'g{g:04d}.jpg')).convert('RGB')
    im = foot_blur(im, nm, g)
    return np.asarray(im.resize((W, H), Image.LANCZOS), np.float32)


def whip(a, amount, direction=1):
    if amount < 1: return a
    n = 9; acc = np.zeros_like(a)
    for k in range(n): acc += np.roll(a, int(direction * amount * (k / (n - 1) - 0.5)), axis=1)
    return acc / n


def draw_caption(img, t):
    for st, en, txt in CAPS:
        if st - 0.02 <= t < en:
            a = min(1.0, (t - st + 0.02) / 0.06); pop = 1.0 + 0.08 * max(0.0, 1 - (t - st) / 0.12)
            f = ImageFont.truetype(FONT, int(W * 0.082 * pop))
            layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
            lines = [txt]
            if d.textlength(txt, font=f) > W * 0.88:
                ws = txt.split(); h = len(ws) // 2 + len(ws) % 2; lines = [' '.join(ws[:h]), ' '.join(ws[h:])]
                while max(d.textlength(l, font=f) for l in lines) > W * 0.9:
                    f = ImageFont.truetype(FONT, int(f.size * 0.92))
            y = H * 0.64
            for ln in lines:
                tw = d.textlength(ln, font=f); x = (W - tw) / 2
                d.text((x + W * 0.004, y + W * 0.006), ln, font=f, fill=(0, 0, 0, int(150 * a)))
                d.text((x, y), ln, font=f, fill=(255, 255, 255, int(255 * a)), stroke_width=max(2, int(W * 0.005)), stroke_fill=(0, 0, 0, int(200 * a)))
                y += f.size * 1.12
            return Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')
    return img


def popup(img, t, st, en, txt, kind):
    a = min(1, (t - st) / 0.12) * min(1, (en - t) / 0.15); sc_ = 1 + 0.35 * max(0, 1 - (t - st) / 0.2)
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    if kind == 'stamp':                                    # red rubber-stamp "FBI", slammed on, slightly rotated
        sc_ = 1 + 1.2 * max(0, 1 - (t - st) / 0.12)
        f = ImageFont.truetype(FONT, int(W * 0.2 * sc_)); tw = d.textlength(txt, font=f)
        box = Image.new('RGBA', (int(tw + W * 0.12), int(f.size * 1.45)), (0, 0, 0, 0)); bd = ImageDraw.Draw(box)
        col = (200, 30, 30, int(235 * a))
        bd.rounded_rectangle((4, 4, box.size[0] - 4, box.size[1] - 4), radius=int(W * 0.02), outline=col, width=max(4, int(W * 0.012)))
        bd.text(((box.size[0] - tw) / 2, box.size[1] * 0.08), txt, font=f, fill=col)
        rng = np.random.default_rng(3); arr = np.array(box); m = rng.random(arr.shape[:2]) < 0.12; arr[m, 3] = (arr[m, 3] * 0.3).astype(np.uint8)
        box = Image.fromarray(arr).rotate(-12, expand=True, resample=Image.BICUBIC)
        layer.alpha_composite(box, (int((W - box.size[0]) / 2), int(H * 0.14)))
    else:
        f = ImageFont.truetype(FONT, int(W * 0.13 * sc_)); tw = d.textlength(txt, font=f); x = (W - tw) / 2; y = H * 0.14
        fill = (255, 214, 90, int(255 * a)) if kind == 'pop' else (255, 120, 40, int(255 * a))
        if kind == 'hot':                                  # wobble like heat
            x += W * 0.006 * math.sin(t * 40)
        d.text((x, y), txt, font=f, fill=fill, stroke_width=int(W * 0.007), stroke_fill=(0, 0, 0, int(220 * a)))
    return Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')


KS = {}
try: KS = {int(k): v for k, v in json.load(open(os.path.join(ROOT, 'CDE', 'knob_screen.json'))).items()}
except Exception: pass


def shimmer(img, g, t):
    """heat shimmer around the hot knob (15.45-16.6 s): refraction-like wobble + faint orange glow"""
    if g not in KS or not (15.4 <= t < 16.7): return img
    u, v, z = KS[g]
    if z <= 0: return img
    a = min(1, (t - 15.4) / 0.2) * min(1, (16.7 - t) / 0.3)
    arr = np.asarray(img, np.float32); Hh, Ww = arr.shape[:2]
    cx, cy = u * Ww, (1 - v) * Hh; R = Ww * 0.16
    yy, xx = np.mgrid[0:Hh, 0:Ww].astype(np.float32)
    r = np.sqrt((xx - cx) ** 2 + ((yy - cy) * 0.8) ** 2); m = np.clip(1 - r / R, 0, 1) ** 1.5 * a
    dx = (np.sin(yy * 0.09 + t * 23) + 0.6 * np.sin(yy * 0.21 - t * 31 + xx * 0.03)) * Ww * 0.006 * m
    dy = np.sin(xx * 0.07 - t * 19) * Ww * 0.004 * m - Ww * 0.004 * m * np.sin(t * 9)
    sx = np.clip(xx + dx, 0, Ww - 1).astype(np.int32); sy = np.clip(yy + dy, 0, Hh - 1).astype(np.int32)
    out = arr[sy, sx]
    out += (m ** 2)[..., None] * np.array([40, 14, 0], np.float32) * 0.8
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def haze(img, t):
    """light haze hanging in the room as the camera comes in (16.6-19.2 s)"""
    k = min(1, max(0, (t - 16.7) / 0.6)) * min(1, max(0, (19.4 - t) / 0.8)) * 0.35
    if k <= 0: return img
    from PIL import ImageFilter
    bl = img.filter(ImageFilter.GaussianBlur(W * 0.03))
    arr = np.asarray(img, np.float32) * (1 - k) + (np.asarray(bl, np.float32) * 0.85 + 30) * k
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


for g in range(FIRST, LAST + 1):
    t = (g - 1) / FPS; img = None
    for c, typ in CUTS.items():
        if c - 3 <= g <= c + 2:
            p = (g - (c - 3) + 0.5) / 6.0
            fa = frame_from(shot_at(c - 1), g); fb = frame_from(shot_at(c), g)
            if typ == 'whip':
                amt = math.sin(math.pi * p) * W * 0.55; mix = min(1, max(0, (p - 0.35) / 0.3))
                arr = (whip(fa, amt) * (1 - mix) + whip(fb, amt) * mix) * (1 - 0.15 * math.sin(math.pi * p))
            else:
                arr = fa * (1 - p) + fb * p
            img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)); break
    if img is None: img = Image.fromarray(frame_from(shot_at(g), g).astype(np.uint8))
    img = shimmer(img, g, t); img = haze(img, t)
    for (t0, t1, txt, kind) in POPUPS:
        if t0 <= t < t1: img = popup(img, t, t0, t1, txt, kind)
    img = draw_caption(img, t)
    img.save(os.path.join(OUT, f'c{g:04d}.jpg'), quality=93)
print('COMP DONE', FIRST, LAST, len(CAPS), 'captions')
