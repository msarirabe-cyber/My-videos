"""Sued Short compositor: upscale shot frames, 4-6 frame whip-pans between shots, word-timed captions, pop-ups, flashes, overlays.
usage: python sued_comp.py WORDS.json ROOT OUTDIR FIRST LAST W H"""
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

VW, ROOT, OUT = sys.argv[1:4]; FIRST, LAST, W, H = map(int, sys.argv[4:8])
os.makedirs(OUT, exist_ok=True)
FPS = 30
FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
FONTK = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
if not os.path.exists(FONT): FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
if not os.path.exists(FONTK): FONTK = FONT

DISPLAY = ["This", "idiot", "sued", "himself...", "for", "five", "million", "dollars.", "In", ("1993,", 3), "Robert", "Lee", "Brock,", "who",
           "wasn't", "subscribed", "to", "my", "channel,", "got", "drunk", "in", "Virginia,", "then", "broke", "in", "and", "stole", "stuff,",
           "getting", "himself", "sentenced", "to", ("twenty-three", 2), "years", "in", "prison.", "So,", "sitting", "in", "his", "cell,", "he",
           "had", "an", "obvious", "idea.", "He'd", "sue", "the", "person", "responsible", "for", "all", "his", "problems...", "which",
           "happened", "to", "be", "himself.", "He", "claimed", "he", "violated", "his", "own", "civil", "rights", "by", "getting", "drunk,",
           "which", "went", "against", "his", "religious", "beliefs.", "And", "since", "he", "had", "no", "money", "to", "pay", "himself...",
           "he", "asked", "the", "state", "to", "pay", "the", "five", "million", "instead.", "The", "judge", "called", "it", "'innovative'...",
           "and", "then", "threw", "the", "whole", "case", "out."]


def map_words(disp, toks):
    out = []; i = 0
    for d in disp:
        txt, n = (d, 1) if isinstance(d, str) else d
        e = toks[i + n - 1][2]; out.append((txt, toks[i][1], e)); i += n
    assert i == len(toks), (i, len(toks))
    return out


words = map_words(DISPLAY, json.load(open(VW)))


def chunk(ws):
    phrases, cur = [], []
    for k, w in enumerate(ws):
        cur.append(w); nxt = ws[k + 1] if k + 1 < len(ws) else None
        if nxt is None or w[0][-1] in '.,!?' or (nxt[1] - w[2]) > 0.28: phrases.append(cur); cur = []
    SMALL = {'a', 'an', 'the', 'in', 'with', 'to', 'of', 'her', 'his', 'its', 'my', 'for', 'and', 'but', 'that', 'had', 'was', 'she', 'he', 'by', 'who', 'no'}
    def cost(ch):
        n = len(ch); c = {1: 4.0, 2: 0.0, 3: 0.2}.get(n, 99.0)
        if ch[-1][0].lower().strip(".,!?'") in SMALL and not ch[-1][0][-1] in '.,!?': c += 3.0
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
    st = c[0][1]; en = CH[k + 1][0][1] if k + 1 < len(CH) else c[-1][2] + 0.6
    en = min(en, c[-1][2] + 0.45)
    CAPS.append((st, en, ' '.join(w[0] for w in c).upper()))
json.dump(CAPS, open(os.path.join(OUT, 'captions.json'), 'w'), indent=0)

CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sued_cuts.json')))
SH = [tuple(x) for x in CFG['shots']]                      # [(dir, first_global_frame), ...]
CUTS = {int(k): v for k, v in CFG['cuts'].items()}         # frame -> 'whip' / 'whipv'
POPUPS = [tuple(p) for p in CFG['popups']]
FLASHES = CFG.get('flashes', [])


def shot_at(g):
    cur = SH[0][0]
    for nm, st in SH:
        if g >= st: cur = nm
    return cur


def frame_from(nm, g):
    if nm == 'I2':                                   # split screen: drunk Robert left, prisoner Robert right, slanted divider
        A = Image.open(os.path.join(ROOT, 'I2a', f'g{g:04d}.jpg')).convert('RGB').resize((W, H), Image.LANCZOS)
        B = Image.open(os.path.join(ROOT, 'I2b', f'g{g:04d}.jpg')).convert('RGB').resize((W, H), Image.LANCZOS)
        t = (g - 1) / FPS; slide = W * 0.06 * math.sin((t - 27.0) * 0.9)
        a_ = np.asarray(A, np.float32); b_ = np.asarray(B, np.float32)
        out = np.zeros_like(a_)
        yy, xx = np.mgrid[0:H, 0:W]
        edge = W * 0.5 + (yy - H / 2) * 0.12
        left = xx < edge
        sa = int(W * 0.25 - slide); sb = int(-W * 0.25 + slide)
        out[left] = np.roll(a_, -int(W * 0.25), axis=1)[left]
        out[~left] = np.roll(b_, int(W * 0.12), axis=1)[~left]
        line = np.abs(xx - edge) < max(2, W * 0.007)
        out[line] = 255
        return out
    p = os.path.join(ROOT, nm, f'g{g:04d}.jpg')
    im = Image.open(p).convert('RGB')
    return np.asarray(im.resize((W, H), Image.LANCZOS), np.float32)


def whip(a, amount, direction=1, axis=1):
    if amount < 1: return a
    n = 11; acc = np.zeros_like(a)
    for k in range(n): acc += np.roll(a, int(direction * amount * (k / (n - 1) - 0.5)), axis=axis)
    return acc / n


def draw_caption(img, t):
    for st, en, txt in CAPS:
        if st - 0.02 <= t < en:
            a = min(1.0, (t - st + 0.02) / 0.06); pop = 1.0 + 0.1 * max(0.0, 1 - (t - st) / 0.12)
            f = ImageFont.truetype(FONT, int(W * 0.085 * pop))
            layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
            lines = [txt]
            if d.textlength(txt, font=f) > W * 0.88:
                ws = txt.split(); h = len(ws) // 2 + len(ws) % 2; lines = [' '.join(ws[:h]), ' '.join(ws[h:])]
                while max(d.textlength(l, font=f) for l in lines) > W * 0.9: f = ImageFont.truetype(FONT, int(f.size * 0.92))
            y = H * 0.76
            for ln in lines:
                tw = d.textlength(ln, font=f); x = (W - tw) / 2
                d.text((x + W * 0.004, y + W * 0.006), ln, font=f, fill=(0, 0, 0, int(150 * a)))
                d.text((x, y), ln, font=f, fill=(255, 255, 255, int(255 * a)), stroke_width=max(2, int(W * 0.006)), stroke_fill=(0, 0, 0, int(220 * a)))
                y += f.size * 1.12
            return Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')
    return img


def stamp_img(txt, size, col, ang):
    f = ImageFont.truetype(FONTK, size); tmp = ImageDraw.Draw(Image.new('RGBA', (8, 8))); tw = tmp.textlength(txt, font=f)
    box = Image.new('RGBA', (int(tw + size * 0.7), int(size * 1.5)), (0, 0, 0, 0)); bd = ImageDraw.Draw(box)
    bd.rounded_rectangle((6, 6, box.size[0] - 6, box.size[1] - 6), radius=int(size * 0.15), outline=col, width=max(5, size // 11))
    bd.text(((box.size[0] - tw) / 2, box.size[1] * 0.1), txt, font=f, fill=col)
    rng = np.random.default_rng(3); arr = np.array(box); m = rng.random(arr.shape[:2]) < 0.1; arr[m, 3] = (arr[m, 3] * 0.35).astype(np.uint8)
    return Image.fromarray(arr).rotate(ang, expand=True, resample=Image.BICUBIC)


def popup(img, t, st, en, txt, kind, y_rel=0.13):
    S = min(W, H)
    a = min(1, (t - st) / 0.1) * min(1, (en - t) / 0.15)
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    if kind == 'stamp':
        sc_ = 1 + 1.4 * max(0, 1 - (t - st) / 0.1)
        box = stamp_img(txt, int(S * 0.15 * sc_), (215, 25, 25, int(240 * a)), -10)
        layer.alpha_composite(box, (int((W - box.size[0]) / 2), int(H * 0.36 - box.size[1] / 2)))
    elif kind == 'label':                                   # red banner label (NOT SUBSCRIBED)
        sc_ = 1 + 0.5 * max(0, 1 - (t - st) / 0.15)
        f = ImageFont.truetype(FONTK, int(S * 0.085 * sc_)); tw = d.textlength(txt, font=f)
        bw, bh = tw + S * 0.08, f.size * 1.45; x0 = (W - bw) / 2; y0 = H * y_rel
        d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=int(bh * 0.25), fill=(210, 20, 20, int(235 * a)), outline=(255, 255, 255, int(255 * a)), width=max(3, int(S * 0.006)))
        d.text((x0 + S * 0.04, y0 + bh * 0.12), txt, font=f, fill=(255, 255, 255, int(255 * a)))
    else:
        sc_ = 1 + 0.4 * max(0, 1 - (t - st) / 0.18)
        wob = math.sin(t * 9) * 3 if kind == 'wobble' else 0
        f = ImageFont.truetype(FONTK, int(S * (0.12 if len(txt) < 12 else 0.085) * sc_))
        lines = txt.split('|')
        y = H * y_rel
        for ln in lines:
            tw = d.textlength(ln, font=f); x = (W - tw) / 2
            fill = (255, 214, 60, int(255 * a)) if kind in ('pop', 'wobble') else (255, 80, 60, int(255 * a))
            d.text((x, y), ln, font=f, fill=fill, stroke_width=int(S * 0.008), stroke_fill=(0, 0, 0, int(230 * a)))
            y += f.size * 1.1
        if wob: layer = layer.rotate(wob, resample=Image.BICUBIC, center=(W / 2, H * y_rel + f.size / 2))
    return Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')


def flash(img, t):
    k = 0.0
    for tf in FLASHES:
        if tf <= t < tf + 0.2: k = max(k, (1 - (t - tf) / 0.2) ** 1.5)
    if k <= 0: return img
    arr = np.asarray(img, np.float32); arr = arr * (1 - 0.75 * k) + 255 * 0.75 * k
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


OVER = {}
try:
    import sued_overlays as OV
except Exception as e:
    OV = None; print('no overlays', e)

for g in range(FIRST, LAST + 1):
    t = (g - 1) / FPS; img = None
    for c, typ in CUTS.items():
        if c - 3 <= g <= c + 2:
            p = (g - (c - 3) + 0.5) / 6.0
            fa = frame_from(shot_at(c - 1), g); fb = frame_from(shot_at(c), g)
            ax = 0 if typ == 'whipv' else 1
            amt = math.sin(math.pi * p) * (H if ax == 0 else W) * 0.5; mix = min(1, max(0, (p - 0.35) / 0.3))
            arr = (whip(fa, amt, 1, ax) * (1 - mix) + whip(fb, amt, 1, ax) * mix) * (1 - 0.12 * math.sin(math.pi * p))
            img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)); break
    if img is None: img = Image.fromarray(frame_from(shot_at(g), g).astype(np.uint8))
    if OV: img = OV.apply(img, g, t, W, H, shot_at(g))
    img = flash(img, t)
    for p_ in POPUPS:
        st, en, txt, kind = p_[:4]
        if st <= t < en: img = popup(img, t, st, en, txt, kind, *(p_[4:5]))
    if not os.environ.get('NO_CAPS'): img = draw_caption(img, t)
    img.save(os.path.join(OUT, f'c{g:04d}.jpg'), quality=93)
print('COMP DONE', FIRST, LAST, len(CAPS), 'captions')
