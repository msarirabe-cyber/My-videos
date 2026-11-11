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
DISPLAY = [("During", 1), ("World", 1), ("War", 1), ("Two,", 1), ("a", 1), ("soldier", 1), ("was", 1), ("sent", 1), ("to", 1), ("a", 1),
           ("jungle", 1), ("island", 1), ("in", 1), ("the", 1), ("Philippines.", 1), ("His", 1), ("orders", 1), ("were:", 1),
           ("never", 1), ("surrender.", 1), ("Then", 1), ("in", 1), ("1945,", 3), ("the", 1), ("war", 1), ("ended,", 1), ("and", 1),
           ("the", 1), ("army", 1), ("dropped", 1), ("leaflets", 1), ("from", 1), ("the", 1), ("sky", 1), ("to", 1), ("tell", 1),
           ("him.", 1), ("But", 1), ("he", 1), ("thought", 1), ("they", 1), ("were", 1), ("fake,", 1), ("so", 1), ("he", 1),
           ("kept", 1), ("fighting", 1), ("for", 1), ("29", 2), ("years.", 1), ("Then", 1), ("a", 1), ("young", 1), ("traveler", 1),
           ("found", 1), ("him", 1), ("in", 1), ("the", 1), ("jungle.", 1), ("The", 1), ("soldier", 1), ("still", 1), ("refused.", 1),
           ("Only", 1), ("his", 1), ("commander", 1), ("could", 1), ("stop", 1), ("him.", 1), ("So", 1), ("they", 1), ("found", 1),
           ("his", 1), ("old", 1), ("commander,", 1), ("who", 1), ("now", 1), ("sold", 1), ("books,", 1), ("and", 1), ("flew", 1),
           ("into", 1), ("the", 1), ("jungle", 1), ("to", 1), ("tell", 1), ("him", 1), ("to", 1), ("stop", 1), ("fighting.", 1)]
toks = json.load(open(WORDS))
words = []; i = 0
for txt, n in DISPLAY:
    words.append((txt, toks[i][1], toks[i + n - 1][2])); i += n
assert i == len(toks), (i, len(toks))
SIZES = [1, 3, 2, 2, 3, 2, 2, 3, 2, 3, 3, 3, 2, 3, 3, 3, 3, 3, 1, 3, 3, 1, 2, 3, 2, 2, 3, 3, 3, 3, 2, 2, 2, 3, 3, 3]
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


def load(g):
    for d, f, l in shots:
        if f <= g <= l and os.path.exists(os.path.join(d, f'g{g:04d}.jpg')):
            return d
    return None


def frame_from(d, g):
    return np.asarray(Image.open(os.path.join(d, f'g{g:04d}.jpg')).convert('RGB').resize((W, H)), np.float32)


def whip(a, amount, direction=1):
    if amount < 1: return a
    n = 9; acc = np.zeros_like(a)
    for k in range(n):
        acc += np.roll(a, int(direction * amount * (k / (n - 1) - 0.5)), axis=1)
    return acc / n


def shot_for(g):
    """shot index whose primary range contains g (cut frames start a new shot)"""
    cs = sorted(cuts)
    idx = sum(1 for c in cs if g >= c)
    return idx


for g in range(FIRST, LAST + 1):
    t = (g - 1) / FPS
    img = None
    for c, typ in cuts.items():
        if c - 3 <= g <= c + 2:
            p = (g - (c - 3) + 0.5) / 6.0
            A = shots[shot_for(c - 1)]; B = shots[shot_for(c)]
            fa = frame_from(A[0], min(g, A[2])); fb = frame_from(B[0], max(g, B[1]))
            if typ == 'whip':
                amt = math.sin(math.pi * p) * W * 0.55
                blurA = whip(fa, amt, 1); blurB = whip(fb, amt, 1)
                mix = min(1, max(0, (p - 0.35) / 0.3))
                arr = blurA * (1 - mix) + blurB * mix
                arr = arr * (1 - 0.15 * math.sin(math.pi * p))
            else:
                arr = fa * (1 - p) + fb * p
            img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
            break
    if img is None:
        s = shots[shot_for(g)]
        img = Image.fromarray(frame_from(s[0], g).astype(np.uint8))
    img = draw_caption(img, t)
    img.save(os.path.join(OUT, f'c{g:04d}.jpg'), quality=93)
print('COMP DONE', FIRST, LAST, len(CAPS), 'captions')
