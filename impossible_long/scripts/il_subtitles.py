#!/usr/bin/env python3
"""impossible_long subtitles (16:9): the blue_eyes/ring_finger 'clean' look (chunky white words, black outline, red drop
shadow), word-timed from il_words.json, 1-3 words at a time (a new group at each sentence or clause end), lower middle
of the 1920x1080 frame. The only text on screen. Also does the Lanczos upscale of the 1280x720 renders.
Input frames 0001.png.. ; output f_0001.png.. (what assemble.sh reads).  usage: il_subtitles.py IN OUT LAST"""
import os, sys, json, re
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 24; SIZE = (1920, 1080)
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
W = json.load(open(os.path.join(HERE, '..', 'il_words.json')))
def clean(w): return re.sub(r"[^A-Za-z0-9']", '', w).upper()
chunks, cur = [], []
for w in W:
    cur.append(w)
    end = w[2][-1] in '.,!?'
    if end or len(cur) == 3 or (len(cur) == 2 and sum(len(clean(x[2])) for x in cur) > 13):
        chunks.append(cur); cur = []
if cur: chunks.append(cur)
spans = []
for k, c in enumerate(chunks):
    t0 = c[0][0]; t1 = c[-1][1] + 0.2
    if k + 1 < len(chunks):
        nxt = chunks[k + 1][0][0]
        t1 = min(max(t1, nxt if nxt - c[-1][1] < 0.4 else t1), nxt)
    spans.append((t0, t1, ' '.join(clean(x[2]) for x in c)))
F = ImageFont.truetype(SANS, 70)


def layer(text):
    lo = Image.new('RGBA', SIZE, (0, 0, 0, 0)); d = ImageDraw.Draw(lo)
    w = d.textlength(text, font=F); assert w < 1700, text
    x = int(SIZE[0] / 2 - w / 2); y = 860
    d.text((x + 5, y + 5), text, font=F, fill=(200, 20, 20, 255))
    for dx in range(-4, 5):
        for dy in range(-4, 5):
            if dx * dx + dy * dy <= 18 and (dx or dy): d.text((x + dx, y + dy), text, font=F, fill=(0, 0, 0, 255))
    d.text((x, y), text, font=F, fill=(255, 255, 255, 255))
    return lo


LAYERS = {}
def job(a):
    IN, OUT, f = a
    t = (f - 1) / FPS; img = Image.open(f'{IN}/{f:04d}.png').convert('RGB')
    if img.size != SIZE: img = img.resize(SIZE, Image.LANCZOS)
    cur = [s for s in spans if s[0] <= t < s[1]]
    if cur:
        key = cur[-1][2]
        if key not in LAYERS: LAYERS[key] = layer(key)
        img = Image.alpha_composite(img.convert('RGBA'), LAYERS[key]).convert('RGB')
    img.save(f'{OUT}/f_{f:04d}.png', compress_level=1)


if __name__ == '__main__':
    if len(sys.argv) < 4:
        for s in spans: print(f'{s[0]:6.2f}-{s[1]:6.2f}  {s[2]}')
        sys.exit()
    IN, OUT, LAST = sys.argv[1], sys.argv[2], int(sys.argv[3])
    os.makedirs(OUT, exist_ok=True)
    miss = [f for f in range(1, LAST + 1) if not os.path.exists(f'{IN}/{f:04d}.png')]
    if miss: sys.exit(f'missing {len(miss)} frames in {IN}, first {miss[0]:04d}.png')
    with Pool(min(4, os.cpu_count() or 1)) as p: p.map(job, [(IN, OUT, f) for f in range(1, LAST + 1)], chunksize=8)
    print('subtitles', len(spans))
