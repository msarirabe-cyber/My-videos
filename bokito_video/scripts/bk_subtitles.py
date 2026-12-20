#!/usr/bin/env python3
"""Bokito video captions (16:9 1920x1080). Owner rules: white bold words with a black outline, 2-3 words at a time,
centred lower-middle, word-timed to the recording, and the captions say exactly what the voice says.

Words + times: /mnt/project-files/bokito_video/voice_final_words.json (forced alignment of voice_final.mp3).
The text below is the recording, word for word, with punctuation added only to find phrase breaks. Numbers are
written as digits (the voice says "nineteen ninety six" -> "1996"). The script is checked against the word list on
every run: if the recording changes, it stops instead of showing wrong words.

usage:
  python3 bk_subtitles.py list                 print the caption chunks with times
  python3 bk_subtitles.py sheet OUT.jpg        contact sheet of every caption drawn on grey (for checking)
module: spans() -> [(t0, t1, text)], Captions().at(t) -> (rgba_band, y) or None
"""
import os, sys, json, re, math
from PIL import Image, ImageDraw, ImageFont

WORDS = os.environ.get('BK_WORDS', '/mnt/project-files/bokito_video/voice_final_words.json')
W, H = 1920, 1080
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
SIZE = 74                      # cap height ~54 px at 1080p
STROKE = 7                     # black outline (no shadow)
Y_CENTER = int(H * 0.80)       # lower-middle

TEXT = """In 1996, a baby gorilla was born at the Berlin Zoo. His name was Bokito. Four months later, a Dutch woman named
Yvonne de Horde saw him for the first time. And she fell in love. Literally. She started collecting photos of him. Then
videos. She watched him grow from a tiny baby into a huge silverback. And as the gorilla grew, so did her love. In 2005,
Bokito was moved to another zoo, in Rotterdam. So Yvonne followed him there. Four times a week, she would come to his
enclosure, often with her husband. And every visit, she would do the same thing. She would press her hand flat against
the glass. She would stare straight into his eyes. And she would smile. She was convinced they shared a special bond.
But she didn't know that to a gorilla, staring into his eyes and showing your teeth isn't love. It's a challenge. The
zookeepers saw what she was doing and warned her to stop touching the glass and stop looking him in the eyes. She
ignored them. Then came May 18, 2007. Yvonne and her husband finished their visit and turned to walk away. Behind them,
there was a loud splash. Bokito had leaped across the moat around his enclosure. He ran past every other visitor,
straight for her. He grabbed her. He dragged her across the ground. He bit her again and again. By the time the keepers
got him back inside, she had over a hundred bite wounds, a broken wrist, a broken arm, and a crushed hand. But here's
the strange part. From her hospital bed, she wasn't angry at him. She told reporters that when she smiled at him, he
smiled back. She called him her darling. The gorilla who nearly killed her? He was still her sweetheart."""

SPOKEN = {'1996': 'nineteen ninety six', '2005': 'two thousand five', '2007': 'two thousand seven', '18': 'eighteen'}
SHOW_PUNCT = {'18,': '18,'}    # the only punctuation kept on screen (the date)
NOEND = {'a', 'the', 'to', 'of', 'his', 'her', 'their', 'your', 'de', 'it\'s', 'may', 'every', 'other', 'tiny', 'huge',
         'broken', 'crushed', 'special', 'loud', 'hospital', 'bite', 'into'}           # never end a caption on these (strong)
WEAK = {'and', 'as', 'at', 'from', 'into', 'with', 'for', 'in', 'that', 'when', 'who', 'by', 'so', 'she', 'he', 'over',
        'then', 'named', 'would', 'was', 'had', 'got', 'saw', 'told', 'called', 'they', 'what', 'him', 'stop'}  # rather not
KEEP = {('berlin', 'zoo'), ('yvonne', 'de'), ('de', 'horde'), ('may', '18'), ('18', '2007'), ('fell', 'in'), ('in', 'love'), ('hospital', 'bed'),
        ('bite', 'wounds'), ('gorilla', 'grew')}
MAXCH = 22                     # characters per caption (incl. spaces)


def norm(w): return re.sub(r"[^a-z0-9']", '', w.lower())


def tokens():
    """script tokens with times from the word list: [(t0, t1, shown, raw)]"""
    wl = json.load(open(WORDS)); k = 0; out = []
    for raw in TEXT.split():
        key = norm(raw)
        spoken = SPOKEN.get(key, key).split()
        got = [norm(w[2]) for w in wl[k:k + len(spoken)]]
        if got != spoken:
            ctx = ' '.join(norm(w[2]) for w in wl[max(0, k - 3):k + 6])
            sys.exit(f'caption text does not match the recording at "{raw}" (recording: ...{ctx}...)')
        shown = SHOW_PUNCT.get(raw, re.sub(r"[^A-Za-z0-9']", '', raw)).upper()
        out.append((wl[k][0], wl[k + len(spoken) - 1][1], shown, raw)); k += len(spoken)
    if k != len(wl): sys.exit(f'recording has {len(wl) - k} words after the caption text ends')
    return out


def phrases(tk):
    """split at sentence ends and commas (captions never run across a comma)"""
    ph, cur = [], []
    for t in tk:
        cur.append(t)
        if re.search(r'[.,?!]$', t[3]) and not t[3] == '18,': ph.append(cur); cur = []
    if cur: ph.append(cur)
    return ph


def split_phrase(p):
    """best split of one phrase into chunks of 1-3 words (DP): few chunks, no chunk ending on a word that leans on
    the next, nothing over MAXCH characters, breaks where the voice pauses"""
    n = len(p); INF = 1e9; best = [0.0] + [INF] * n; prev = [0] * (n + 1)
    for j in range(1, n + 1):
        for s in (1, 2, 3, 4):
            i = j - s
            if i < 0 or best[i] >= INF: continue
            ch = p[i:j]; txt = ' '.join(c[2] for c in ch); c = 10.0
            if s == 4:      # 4 only when one is a little article ("FROM A TINY BABY" reads as 3 words) and it is short
                if not any(norm(x[3]) in ('a', 'the') for x in ch) or len(txt) > 22: continue
                c += 6
            if s == 1 and n > 1: c += 14
            if s == 2: c += 1.0
            if len(txt) > MAXCH: c += 40 + 4 * (len(txt) - MAXCH)
            if j < n:
                last = norm(ch[-1][3])
                if last in NOEND: c += 35
                elif last in WEAK: c += 9
                if (last, norm(p[j][3])) in KEEP: c += 60
                gap = p[j][0] - ch[-1][1]; c -= min(gap, 0.6) * 20        # break where the voice pauses
            dur = (p[j][0] if j < n else ch[-1][1] + 0.3) - ch[0][0]
            if dur < 0.45: c += (0.45 - dur) * 130                          # too quick to read
            c += 5 * sum(1 for x in ch[1:] if norm(x[3]) == 'and')        # 'and' starts a caption, not mid-way
            for a, b in zip(ch, ch[1:]):
                if b[0] - a[1] > 0.45: c += 30                             # don't hold a word across a long pause
            if best[i] + c < best[j]: best[j] = best[i] + c; prev[j] = i
    out, j = [], n
    while j > 0: out.append(p[prev[j]:j]); j = prev[j]
    return out[::-1]


def spans():
    ch = [c for p in phrases(tokens()) for c in split_phrase(p)]
    sp = []
    for k, c in enumerate(ch):
        t0 = c[0][0]; t1 = c[-1][1] + 0.30
        if k + 1 < len(ch):
            nx = ch[k + 1][0][0]
            t1 = nx if nx - c[-1][1] < 0.6 else min(t1, nx)               # run on to the next caption unless a real pause
        sp.append((round(t0, 3), round(max(t1, t0 + 0.30), 3), ' '.join(x[2] for x in c)))
    return sp


def draw_band(text, w=W):
    """RGBA band (w x 150) with the caption centred; returns (img, top_y)"""
    f = ImageFont.truetype(FONT, SIZE); band = Image.new('RGBA', (w, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(band)
    tw = d.textlength(text, font=f)
    if tw > w * 0.86: f = ImageFont.truetype(FONT, int(SIZE * w * 0.86 / tw)); tw = d.textlength(text, font=f)
    d.text((w / 2, 75), text, font=f, anchor='mm', fill=(255, 255, 255, 255), stroke_width=STROKE, stroke_fill=(0, 0, 0, 255))
    return band, Y_CENTER - 75


class Captions:
    def __init__(self):
        self.sp = spans(); self.cache = {}

    def at(self, t):
        cur = [s for s in self.sp if s[0] <= t < s[1]]
        if not cur: return None
        txt = cur[-1][2]
        if txt not in self.cache: self.cache[txt] = draw_band(txt)
        return self.cache[txt]


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'list'
    sp = spans()
    if mode == 'list':
        for a, b, t in sp: print(f'{a:7.2f} - {b:7.2f}  {t}')
        print(len(sp), 'captions')
    elif mode == 'sheet':
        cols, cw, chh = 3, 640, 90; rows = math.ceil(len(sp) / cols)
        sheet = Image.new('RGB', (cols * cw, rows * chh), (96, 104, 96)); d = ImageDraw.Draw(sheet)
        sf = ImageFont.truetype(FONT, 14)
        for i, (a, b, t) in enumerate(sp):
            band, _ = draw_band(t); band = band.resize((cw, 50), Image.LANCZOS)
            x, y = (i % cols) * cw, (i // cols) * chh
            sheet.paste(band, (x, y + 22), band); d.text((x + 6, y + 3), f'{a:.2f}-{b:.2f}', font=sf, fill=(255, 255, 0))
        sheet.save(sys.argv[2], quality=90); print('wrote', sys.argv[2])
