"""PS1-style SUBSCRIBE button + pixel cursor (shared by the ending and the opening). 270x480 grid."""
import os
from PIL import Image, ImageDraw, ImageFont
font = ImageFont.truetype('/usr/share/fonts/opentype/unifont/unifont.otf', 16)
def bold(d, xy, t, fill):
    for dx in (0, 1): d.text((xy[0] + dx, xy[1]), t, font=font, fill=fill)
def button(done, pressed):
    w, h = 112, 26; B = Image.new('RGBA', (w + 2, h + 2), (0, 0, 0, 0)); d = ImageDraw.Draw(B); d.fontmode = '1'
    c, hi, lo = ((120, 120, 120), (175, 175, 175), (70, 70, 70)) if done else ((200, 24, 24), (250, 110, 110), (110, 0, 0))
    if pressed: hi, lo = lo, hi
    d.rectangle([1, 1, w, h], fill=c); d.line([(2, 2), (w - 1, 2)], fill=hi); d.line([(2, 2), (2, h - 1)], fill=hi)
    d.line([(2, h - 1), (w - 1, h - 1)], fill=lo); d.line([(w - 1, 2), (w - 1, h - 1)], fill=lo)
    d.rectangle([0, 0, w + 1, h + 1], outline=(0, 0, 0)); t = 'SUBSCRIBED' if done else 'SUBSCRIBE'
    x = (w + 2 - font.getlength(t) - 1) // 2 + (1 if pressed else 0); y = 5 + (1 if pressed else 0)
    d.text((x + 1, y + 1), t, font=font, fill=(0, 0, 0)); bold(d, (x, y), t, (255, 255, 255)); return B
ARROW = ["X", "XX", "X.X", "X..X", "X...X", "X....X", "X.....X", "X......X", "X.......X", "X....XXXX", "X..X..X", "X.X X..X", "XX  X..X", "X    X..X", "     X..X", "      XX"]
def cursor(sc=1.0):
    C = Image.new('RGBA', (10, 16), (0, 0, 0, 0))
    for y, r in enumerate(ARROW):
        for x, ch in enumerate(r):
            if ch == 'X': C.putpixel((x, y), (0, 0, 0, 255))
            elif ch == '.': C.putpixel((x, y), (255, 255, 255, 255))
    return C if sc == 1 else C.resize((max(1, int(10 * sc)), max(1, int(16 * sc))), Image.NEAREST)

def draw(L, t, B_IN, C_IN, CLICK, BX, BY, B_OUT=None, cstart=(235, 250)):
    """composite button + cursor at time t (s) onto the 270x480 RGBA layer L"""
    if t < B_IN or (B_OUT is not None and t >= B_OUT + 0.17): return
    k = int((t - B_IN) * 30); sc = [0.3, 0.7, 1.15, 1.05, 1.0][min(k, 4)]
    done = t >= CLICK + 0.12; Bt = button(done, CLICK <= t < CLICK + 0.12)
    if done: sc = [1.1, 1.05, 1.0][min(int((t - CLICK - 0.12) * 30), 2)]
    if B_OUT is not None and t >= B_OUT: sc = [1.05, 0.7, 0.3, 0.1, 0.05][min(int((t - B_OUT) * 30), 4)]
    Bt = Bt.resize((max(1, int(Bt.width * sc)), max(1, int(Bt.height * sc))), Image.NEAREST)
    L.alpha_composite(Bt, (BX - Bt.width // 2, BY - Bt.height // 2))
    if t >= C_IN and (B_OUT is None or t < B_OUT):
        u = min(1, (t - C_IN) / 0.6); u = 1 - (1 - u) ** 3
        cx = int(cstart[0] + (BX + 18 - cstart[0]) * u); cy = int(cstart[1] + (BY + 2 - cstart[1]) * u)
        L.alpha_composite(cursor(0.85 if CLICK <= t < CLICK + 0.12 else 1.0), (cx, cy))
def sfx(SR, B_IN, CLICK):
    """(sample offset, signal) list: pop-in blip + square-wave menu click"""
    import numpy as np
    tc = np.arange(int(0.06 * SR)) / SR; tp = np.arange(int(0.12 * SR)) / SR
    return [(int(B_IN * SR), np.sign(np.sin(2 * np.pi * (600 + 3000 * tp) * tp)) * np.exp(-tp * 25) * 0.15),
            (int(CLICK * SR), np.sign(np.sin(2 * np.pi * 1400 * tc)) * np.exp(-tc * 70) * 0.25)]
