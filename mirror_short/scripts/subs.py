"""PS1 pixel subtitles (same style as nyshark): word-timed (Whisper), 2-3 words, bottom.
usage: python3 subs.py IN_DIR OUT_DIR"""
import sys, os, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
W_ = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audio', 'whisper_words.json')))
GROUPS = [(0, 2), (2, 6), (6, 8), (8, 11), (11, 14), (14, 15), (15, 17), (17, 18), (18, 20), (20, 23),
          (23, 25), (25, 27), (27, 28), (28, 30), (30, 31), (31, 33), (33, 36), (36, 38), (38, 40),
          (40, 42), (42, 44), (44, 46), (46, 48), (48, 51), (51, 54)]
SENT_END = {14, 22, 39, 53}
def pf(t): return 1 + int(round(t * 24))
SUBS = []
for gi, (a, b) in enumerate(GROUPS):
    t0 = W_[a][1]
    if (b - 1) in SENT_END: t1 = W_[b - 1][2] + 0.2
    else: t1 = W_[b][1]
    SUBS.append((' '.join(w[0] for w in W_[a:b]).rstrip('.,'), pf(t0), pf(t1) - 1))
# style F (owner 2026-12-10): arcade pixel font (Press Start 2P, OFL), up to 2 centred lines, the word being
# spoken turns yellow; drawn on a 1/4-res layer with no anti-aliasing, black outline + shadow, nearest upscale
FONT = ImageFont.truetype('/home/user/My-videos/nyshark_short/assets/fonts/PressStart2P-Regular.ttf', 8)
PXS = 4; MAXC = 14
GW = []                                                    # per group: list of (word, start frame)
for (a, b) in GROUPS: GW.append([(W_[i][0].rstrip('.,').upper(), pf(W_[i][1])) for i in range(a, b)])
def lines_of(words):
    L = [[]]
    for w in words:
        if L[-1] and len(' '.join(x[0] for x in L[-1] + [w])) > MAXC: L.append([])
        L[-1].append(w)
    return L
def subtitle(im, f):
    for gi, (text, a, b) in enumerate(SUBS):
        if not (a <= f <= b): continue
        W, H = im.size; lw, lh = W // PXS, H // PXS
        lay = Image.new('RGBA', (lw, lh), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); d.fontmode = '1'
        words = GW[gi]; cur = max(i for i, (w, s0) in enumerate(words) if s0 <= f or i == 0)
        L = lines_of(list(enumerate(words))and [(w, i) for i, (w, s0) in enumerate(words)])
        cy0 = int(lh * 0.74) - (len(L) - 1) * 6
        for li, line in enumerate(L):
            full = ' '.join(w for w, i in line); x = lw / 2 - FONT.getlength(full) / 2; y = cy0 + li * 12
            for w, i in line:
                col = (255, 230, 0, 255) if i == cur else (255, 255, 255, 255)
                d.text((x + 1, y + 1), w, font=FONT, fill=(20, 10, 30, 255), stroke_width=1, stroke_fill=(20, 10, 30, 255), anchor='lm')
                d.text((x, y), w, font=FONT, fill=col, stroke_width=1, stroke_fill=(0, 0, 0, 255), anchor='lm')
                x += FONT.getlength(w + ' ')
        A = np.array(lay); A[..., 3] = np.where(A[..., 3] > 0, 255, 0)
        lay = Image.fromarray(A, 'RGBA').resize((lw * PXS, lh * PXS), Image.NEAREST)
        base = im.convert('RGBA'); base.alpha_composite(lay); return base.convert('RGB')
    return im
if __name__ == '__main__':
    for t in SUBS: print(t)
    n = 0
    for fn in sorted(os.listdir(SRC)):
        if not fn.endswith('.png'): continue
        im = subtitle(Image.open(os.path.join(SRC, fn)).convert('RGB'), int(fn[:4])); im.save(os.path.join(OUT, fn)); n += 1
    print('subtitled', n)
