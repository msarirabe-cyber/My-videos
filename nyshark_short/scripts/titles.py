"""Retro arcade titles over the finished 540x960 frames (owner 2026-12-09: 'by shark add SHARK in retro style letters,
also by New Yorker'). 5x7 pixel letters, yellow->orange->red gradient rows, black outline, 3-block extruded shadow,
pop-in (scale bounce), a slow breathing scale while held, pop-out. usage: python3 titles.py SRC_DIR OUT_DIR"""
import sys, os, math, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import retrofont
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
GRAD = [(255, 246, 120), (255, 226, 70), (255, 196, 40), (255, 160, 25), (250, 120, 20), (235, 80, 20), (205, 45, 20)]
SHARK_GRAD = [(220, 245, 255), (170, 225, 255), (120, 200, 250), (80, 165, 240), (50, 125, 225), (35, 90, 200), (25, 60, 170)]
def sprite(text, grad):
    m = retrofont.mask(text); h, w = m.shape; E = 3                       # E = extrusion depth in blocks
    H, W = h + 2 + E, w + 2 + E; rgba = np.zeros((H, W, 4), np.uint8)
    ol = np.zeros((H, W), bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): ol[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] |= m
    for k in range(E, 0, -1):                                              # extruded shadow (dark), down-right
        sh = np.zeros((H, W), bool); sh[k:k + h + 2, k:k + w + 2] = ol[:h + 2, :w + 2]
        rgba[sh] = (40 + 10 * (E - k), 10, 30, 255)
    rgba[ol] = (10, 5, 15, 255)                                            # black outline
    for r in range(h):                                                     # gradient fill, one colour per pixel row
        row = np.zeros((H, W), bool); row[1 + r, 1:1 + w] = m[r]; rgba[row] = (*grad[r], 255)
    hl = np.zeros((H, W), bool); hl[1, 1:1 + w] = m[0] & np.roll(m[0], 1); rgba[hl] = (255, 255, 235, 255)  # top shine
    return rgba
# (text, first picture frame, last picture frame, gradient, centre y as a fraction of the height)
SNAIL_GRAD = [(255, 236, 200), (250, 205, 140), (240, 170, 90), (220, 135, 60), (195, 100, 40), (165, 72, 30), (130, 50, 25)]
TITLES = [('NEW YORKER', 43, 78, GRAD, 0.13, 0.74), ('SHARK', 86, 101, SHARK_GRAD, 0.14, 0.6), ('SHARK', 175, 186, SHARK_GRAD, 0.13, 0.6),
          # owner 2026-12-09: "FRESHWATER" on "freshwater" (5.86 s), "SNAIL" under it on "snail" (6.18 s), same lead as the others
          ('FRESHWATER', 143, 159, SNAIL_GRAD, 0.125, 0.72), ('SNAIL', 150, 159, SNAIL_GRAD, 0.2, 0.42)]
POP = [0.4, 1.14, 1.06, 0.98, 1.0]
# --- channel logo (owner 2026-12-09): "SLIMEY FILMS", slime-green pixel letters with growing slime drips
SLIME_GRAD = [(230, 255, 150), (190, 250, 90), (150, 235, 50), (110, 215, 35), (80, 190, 30), (55, 160, 25), (40, 125, 20)]
FILM_GRAD = [(255, 255, 255), (240, 245, 250), (220, 230, 240), (200, 215, 230), (180, 195, 215), (160, 175, 200), (140, 155, 185)]
DRIPS = [(0, 4), (9, 3), (14, 4), (22, 3), (28, 4), (34, 3)]     # (column in SLIMEY's mask, max length in blocks)
def logo(t):
    """SLIMEY (2x blocks, slime green, dripping) over FILMS (1x blocks, white)."""
    top = sprite('SLIMEY', SLIME_GRAD).repeat(2, 0).repeat(2, 1); bot = sprite('FILMS', FILM_GRAD)
    hd = 2 * (max(d for _, d in DRIPS) + 1)
    W = top.shape[1]; yb = top.shape[0] + 1; H = max(yb + bot.shape[0], 2 * 8 + hd + 3)
    L = np.zeros((H, W, 4), np.uint8)
    m = retrofont.mask('SLIMEY')
    xb = (W - bot.shape[1]) // 2
    L[yb:yb + bot.shape[0], xb:xb + bot.shape[1]][bot[..., 3] > 0] = bot[bot[..., 3] > 0]
    L[:top.shape[0]][top[..., 3] > 0] = top[top[..., 3] > 0]
    for c, mx in DRIPS:                                          # drips run down from the letters' bottom row (over FILMS)
        if c >= m.shape[1] or not m[6, c]: continue
        n = min(mx, max(0, (t - 2 - (c % 3)) // 2))
        if not n: continue
        x = 2 * (1 + c); y0 = 2 * (1 + 7) - 1; y1 = y0 + 2 * n
        L[y0:y1 + 2, x - 1:x + 3] = (10, 5, 15, 255)              # outline
        L[y0:y1, x:x + 2] = (*SLIME_GRAD[3], 255); L[y0:y1, x] = (*SLIME_GRAD[1], 255)
        L[y1 - 1:y1 + 1, x - 1:x + 3] = (*SLIME_GRAD[4], 255); L[y1 + 1, x - 1:x + 3] = (10, 5, 15, 255)  # round drop
        L[y1 + 2, x:x + 2] = (10, 5, 15, 255)
    return L
LOGO = (250, 273, 0.66, 0.70)   # (old pixel logo, v6 - replaced by the 3D logo in v7)
LOGO3D = '/tmp/claude-0/x/logo3d'                                   # picture frames (after the splash), centre y, width
# --- subtitles (owner 2026-12-09): white bold, black outline, 2-3 words, lower-middle, word-timed (Whisper)
from PIL import ImageDraw, ImageFont
import json
WORDS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audio', 'whisper_words.json')))
WORDS = WORDS if isinstance(WORDS, list) else WORDS['words']
GROUPS = [(0, 3), (3, 6), (6, 9), (9, 11), (11, 14), (14, 17), (17, 18),          # word index ranges [a, b)
          (18, 21), (21, 24), (24, 26), (26, 28), (28, 30), (30, 33),
          (33, 36), (36, 39), (39, 40)]
SENT_END = {17, 32, 39}                                                  # last word of each sentence
def pf(t): return 7 + int(round(t * 24))                                 # voice time -> picture frame (output starts at 7)
SUBS = []
for gi, (a, b) in enumerate(GROUPS):
    t0 = WORDS[a][1]
    if (b - 1) in SENT_END or gi == len(GROUPS) - 1: t1 = max(WORDS[b - 1][2], WORDS[b - 1][1] + 0.35) + 0.15
    else: t1 = WORDS[b][1]
    SUBS.append((' '.join(w[0] for w in WORDS[a:b]).rstrip('.'), pf(t0), pf(t1) - 1))
# PS1-style subtitles (owner 2026-12-09): pixel font drawn on a 1/4-res layer with NO anti-aliasing, hard black outline
# + hard drop shadow, then upscaled with nearest neighbour -> chunky PS1 game-dialogue pixels.
SUBFONT_PATH = '/home/user/My-videos/nyshark_short/assets/fonts/PixelifySans-Medium.ttf'
PXS = 4                                                                  # 1 text pixel = 4x4 frame pixels (8x8 in 1080p)
_fonts = {}
def _font(sz):
    if sz not in _fonts: _fonts[sz] = ImageFont.truetype(SUBFONT_PATH, sz)
    return _fonts[sz]
def subtitle(im, f):
    for text, a, b in SUBS:
        if a <= f <= b:
            W, H = im.size; k = f - a; sz = 13 if k > 0 else 11    # small pop-in
            lw, lh = W // PXS, H // PXS
            lay = Image.new('RGBA', (lw, lh), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); d.fontmode = '1'   # no AA
            cx, cy = lw // 2, int(lh * 0.92); t = text.upper(); fn = _font(sz)
            d.text((cx + 1, cy + 2), t, font=fn, fill=(20, 10, 30, 255), stroke_width=1, stroke_fill=(20, 10, 30, 255), anchor='mm')  # shadow
            d.text((cx, cy), t, font=fn, fill=(255, 255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0, 255), anchor='mm')
            A = np.array(lay); A[..., 3] = np.where(A[..., 3] > 0, 255, 0); lay = Image.fromarray(A, 'RGBA')
            lay = lay.resize((lw * PXS, lh * PXS), Image.NEAREST)
            base = im.convert('RGBA'); base.alpha_composite(lay, (0, 0)); im.paste(base.convert('RGB'))
files = sorted(f for f in os.listdir(SRC) if f.endswith('.png'))
for fn in files:
    f = int(fn[:4]); im = Image.open(os.path.join(SRC, fn)).convert('RGB')
    for text, a, b, grad, cy, wf in TITLES:
        if not (a <= f <= b): continue
        i = f - a; s = POP[i] if i < len(POP) else 1.0 + 0.03 * math.sin((i - len(POP)) * 0.5)
        if f > b - 2: s *= (0.7 if f == b - 1 else 0.4) if b - f < 2 else 1
        sp = sprite(text, grad); W, H = im.size
        blk = max(2, int(round((W * wf / sp.shape[1]) * s / 2)) * 2)     # block size: even pixels (PS1 2x grid)
        spr = Image.fromarray(sp, 'RGBA').resize((sp.shape[1] * blk, sp.shape[0] * blk), Image.NEAREST)
        im.paste(spr, (W // 2 - spr.width // 2, int(H * cy) - spr.height // 2), spr)
    subtitle(im, f)
    lp = os.path.join(LOGO3D, '%04d.png' % f)                    # owner's style: low-poly PS1 3D logo (logo3d.py)
    if os.path.exists(lp):
        im = im.convert('RGBA'); im.alpha_composite(Image.open(lp).convert('RGBA')); im = im.convert('RGB')
    im.save(os.path.join(OUT, fn))
print('titled', len(files))
