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
TITLES = [('NEW YORKER', 43, 78, GRAD, 0.13, 0.74), ('SHARK', 86, 101, SHARK_GRAD, 0.14, 0.6), ('SHARK', 175, 186, SHARK_GRAD, 0.13, 0.6)]
POP = [0.4, 1.14, 1.06, 0.98, 1.0]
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
    im.save(os.path.join(OUT, fn))
print('titled', len(files))
