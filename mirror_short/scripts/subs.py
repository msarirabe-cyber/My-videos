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
FONT = ImageFont.truetype('/home/user/My-videos/nyshark_short/assets/fonts/PixelifySans-Medium.ttf', 13)
FONT_S = ImageFont.truetype('/home/user/My-videos/nyshark_short/assets/fonts/PixelifySans-Medium.ttf', 11)
PXS = 4
def subtitle(im, f):
    for text, a, b in SUBS:
        if a <= f <= b:
            W, H = im.size; fn = FONT if f > a else FONT_S
            lw, lh = W // PXS, H // PXS
            lay = Image.new('RGBA', (lw, lh), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); d.fontmode = '1'
            cx, cy = lw // 2, int(lh * 0.74); t = text.upper()
            d.text((cx + 1, cy + 2), t, font=fn, fill=(20, 10, 30, 255), stroke_width=1, stroke_fill=(20, 10, 30, 255), anchor='mm')
            d.text((cx, cy), t, font=fn, fill=(255, 255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0, 255), anchor='mm')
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
