#!/usr/bin/env python3
"""owner pick 'C - arcade pop' subtitles: big chunky white words, black outline, red drop shadow, 1-2 words at a
time, word-timed (Whisper, harvestmen_words.json), hard pixel edges (drawn at the PS1 res 270x480, no anti-aliasing,
nearest x2 onto the 540x960 frames). usage: subtitles.py IN_FRAMES OUT_FRAMES [LAST_FRAME]"""
import os, sys, json, re
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 24
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
W = json.load(open(os.path.join(HERE, '..', 'harvestmen_words.json')))
def clean(w): return re.sub(r"[^A-Za-z0-9']", '', w).upper()
NOEND = {'A', 'THE', 'ITS', 'AND', 'EYE', 'YOUR', 'INTO', 'AS'}     # a chunk never ends on a word that leans on the next
NOSTART = {'AND', 'IN'}                                        # ... and never pairs these with the next word
chunks = []; i = 0
while i < len(W):
    c = [W[i]]
    if clean(W[i][2]) in ('MOMMY', 'DADDY') and i + 2 < len(W) and clean(W[i + 1][2]) == 'LONG':      # harvestmen: keep "MOMMY LONG LEG" together
        chunks.append(W[i:i + 3]); i += 3; continue
    if i + 1 < len(W) and clean(W[i][2]) not in NOSTART and clean(W[i + 1][2]) not in NOEND and not re.search(r'[.,!?]$', W[i][2]) and len(clean(W[i][2])) + len(clean(W[i + 1][2])) <= 11 and W[i + 1][0] - W[i][1] < 0.25:
        c.append(W[i + 1])
    chunks.append(c); i += len(c)
spans = []
for k, c in enumerate(chunks):
    t0 = c[0][0]; t1 = c[-1][1] + 0.2
    if k + 1 < len(chunks): t1 = min(max(t1, chunks[k + 1][0][0] if chunks[k + 1][0][0] - c[-1][1] < 0.4 else t1), chunks[k + 1][0][0])
    spans.append((t0, t1, [clean(w[2]) for w in c]))
FONT = ImageFont.truetype(SANS, 26)
def draw(img, words):
    lo = Image.new('RGBA', (270, 480), (0, 0, 0, 0)); d = ImageDraw.Draw(lo); d.fontmode = '1'
    lines = [' '.join(words)] if d.textlength(' '.join(words), font=FONT) <= 250 else words
    y = 352 - 15 * (len(lines) - 1)
    for ln in lines:
        w = d.textlength(ln, font=FONT); x = int(135 - w / 2)
        d.text((x + 3, y + 3), ln, font=FONT, fill=(200, 20, 20, 255))            # red drop shadow
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx or dy: d.text((x + dx, y + dy), ln, font=FONT, fill=(0, 0, 0, 255))
        d.text((x, y), ln, font=FONT, fill=(255, 255, 255, 255)); y += 30
    lo = lo.resize(img.size, Image.NEAREST)
    return Image.alpha_composite(img.convert('RGBA'), lo).convert('RGB')
if __name__ == '__main__':
    IN, OUT = sys.argv[1], sys.argv[2]; LAST = int(sys.argv[3]) if len(sys.argv) > 3 else 479
    os.makedirs(OUT, exist_ok=True)
    for f in range(1, LAST + 1):
        t = (f - 1) / FPS; img = Image.open(f'{IN}/f_{f:04d}.png').convert('RGB')
        cur = [s for s in spans if s[0] <= t < s[1]]
        if cur: img = draw(img, cur[-1][2])
        img.save(f'{OUT}/f_{f:04d}.png')
    for s in spans: print(f'{s[0]:6.2f}-{s[1]:6.2f}  {" ".join(s[2])}')
