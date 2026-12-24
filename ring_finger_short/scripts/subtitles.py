#!/usr/bin/env python3
"""ring_finger_short subtitles (copied from hazel_eyes_short): words from rf_words.json.
six_million subtitles: the same look as blue_eyes_short (clean 'arcade pop': big chunky white words, black outline,
red drop shadow), drawn at 540x960 and Lanczos-scaled onto 1080x1920 frames. Word-timed from sm_words.json.
No glow and no comment card in this video, so there is no compose step: this script also does the Lanczos upscale of
the 540x960 renders. The only text on screen is these subtitles.
Input frames are named 0001.png .. (Blender output); output frames are f_0001.png .. (what assemble.sh reads).
usage: subtitles.py IN_FRAMES OUT_FRAMES LAST_FRAME"""
import os, sys, json, re
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 24; SIZE = (1080, 1920)
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
W = json.load(open(os.path.join(HERE, '..', 'rf_words.json')))
def clean(w): return re.sub(r"[^A-Za-z0-9']", '', w).upper()
# hand-picked phrases, 1-3 words, in voice order; '/' = line break (used where a phrase is too wide for one line, so a
# number or a noun phrase stays together on screen)
GROUPS = ["IF YOU CAN", "TOUCH YOUR", "NOSE WITH", "YOUR TONGUE", "YOU'RE ONE IN", "TEN",
          "IF YOU HAVE", "GREY EYES", "YOU'RE ONE IN", "THIRTY",
          "IF YOU HAVE", "GREEN EYES", "YOU'RE ONE IN", "FIFTY",
          "IF YOU HAVE", "TWO DIFFERENT", "COLORED EYES", "YOU'RE ONE IN", "TWO HUNDRED",
          "IF YOU HAVE", "THREE NIPPLES", "YOU'RE ONE IN", "A THOUSAND",
          "IF YOU'RE", "SUBSCRIBED", "TO THIS / CHANNEL", "YOU'RE ONE IN", "THREE MILLION",
          "AND IF YOU", "CAN LIFT", "YOUR RING / FINGER", "WHILE YOUR", "MIDDLE / FINGER", "IS FOLDED", "UNDER", "YOUR PALM",
          "YOU PROBABLY", "AREN'T / HUMAN"]
chunks = []; i = 0
for g in GROUPS:
    words = g.replace('/', ' ').split(); c = W[i:i + len(words)]; i += len(words)
    assert [clean(w[2]) for w in c] == words, (g, [w[2] for w in c])
    chunks.append((c, [ln.strip() for ln in g.split('/')]))
assert i == len(W), (i, len(W))
spans = []
for k, (c, lines) in enumerate(chunks):
    t0 = c[0][0]; t1 = c[-1][1] + 0.2
    if k + 1 < len(chunks):
        nxt = chunks[k + 1][0][0][0]
        t1 = min(max(t1, nxt if nxt - c[-1][1] < 0.4 else t1), nxt)
    spans.append((t0, t1, lines))
F = ImageFont.truetype(SANS, 52)


def layer(lines):                                   # blue_eyes 'clean' look, drawn on a 540x960 canvas
    k = 2; lo = Image.new('RGBA', (270 * k, 480 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(lo)
    for ln in lines: assert d.textlength(ln, font=F) <= 250 * k, ('subtitle line too wide', ln)
    y = (352 - 15 * (len(lines) - 1)) * k
    for ln in lines:
        w = d.textlength(ln, font=F); x = int(135 * k - w / 2)
        d.text((x + 3 * k, y + 3 * k), ln, font=F, fill=(200, 20, 20, 255))            # red drop shadow
        for dx in range(-k, k + 1):
            for dy in range(-k, k + 1):
                if dx or dy: d.text((x + dx, y + dy), ln, font=F, fill=(0, 0, 0, 255))
        d.text((x, y), ln, font=F, fill=(255, 255, 255, 255)); y += 30 * k
    return lo.resize(SIZE, Image.LANCZOS)


LAYERS = {}
def job(a):
    IN, OUT, f = a
    if os.environ.get('INCR') and os.path.exists(f'{OUT}/f_{f:04d}.png'): return
    t = (f - 1) / FPS; img = Image.open(f'{IN}/{f:04d}.png').convert('RGB')
    if img.size != SIZE: img = img.resize(SIZE, Image.LANCZOS)
    cur = [s for s in spans if s[0] <= t < s[1]]
    if cur:
        key = tuple(cur[-1][2])
        if key not in LAYERS: LAYERS[key] = layer(cur[-1][2])
        img = Image.alpha_composite(img.convert('RGBA'), LAYERS[key]).convert('RGB')
    img.save(f'{OUT}/f_{f:04d}.png', compress_level=1)


if __name__ == '__main__':
    IN, OUT, LAST = sys.argv[1], sys.argv[2], int(sys.argv[3])
    os.makedirs(OUT, exist_ok=True)
    miss = [f for f in range(1, LAST + 1) if not os.path.exists(f'{IN}/{f:04d}.png')]
    if miss: sys.exit(f'missing {len(miss)} frames in {IN}, first {miss[0]:04d}.png')
    with Pool(min(4, os.cpu_count() or 1)) as p: p.map(job, [(IN, OUT, f) for f in range(1, LAST + 1)], chunksize=8)
    for s in spans: print(f'{s[0]:6.2f}-{s[1]:6.2f}  {" / ".join(s[2])}')
