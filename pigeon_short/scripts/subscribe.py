#!/usr/bin/env python3
"""owner: PS1-style SUBSCRIBE prompts, 3 times (output-video seconds 3.0 / 8.0 / 12.5, the video plays at 1.2x so
source time = output time x 1.2). Pixel art drawn at the PS1 res 270x480 (no anti-aliasing), nearest x2 onto the
540x960 frames, top of the frame (the subtitles sit lower). Each prompt: pop-in (5 frames), animation, pop-out (4).
  1) red SUBSCRIBE button, a pixel mouse cursor glides in and clicks it -> grey SUBSCRIBED + check
  2) a bell that rings + "TURN ON THE BELL"
  3) thumbs-up LIKE + red SUBSCRIBE side by side
usage: subscribe.py IN_FRAMES OUT_FRAMES [LAST_FRAME]   (run AFTER subtitles.py, BEFORE assemble.sh)"""
import os, sys, math
from PIL import Image, ImageDraw, ImageFont
FPS = 24; SPEED = float(os.environ.get('SPEED', '1.1'))     # pigeon: owner 'a touch slower' -> 1.1x
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F14 = ImageFont.truetype(SANS, 14); F11 = ImageFont.truetype(SANS, 11)
STARTS = (3.0, 10.2, 6.6); LEN = 1.7                     # output seconds: subscribe 3.0, bell 10.2, like 6.6 (pigeon, same widgets as harvestmen)
RED, DRED, GREY, WHITE, BLACK, YEL = (214, 24, 24), (120, 10, 10), (120, 120, 126), (255, 255, 255), (0, 0, 0), (255, 214, 40)
def src_frame(t_out): return int(round(t_out * SPEED * FPS)) + 1
def txt(d, xy, s, font, fill=WHITE, sh=BLACK):
    x, y = xy; d.text((x + 1, y + 1), s, font=font, fill=sh); d.text((x, y), s, font=font, fill=fill)
def button(d, x, y, w, h, col, label, font=F14, pressed=False):
    o = 1 if pressed else 0
    d.rectangle([x + 2, y + 2 + o, x + w + 2, y + h + 2], fill=BLACK)                       # hard drop shadow
    d.rectangle([x + o, y + o, x + w, y + h], fill=col, outline=BLACK)
    d.line([(x + 1 + o, y + 1 + o), (x + w - 1 + o, y + 1 + o)], fill=tuple(min(255, c + 70) for c in col))   # bevel light
    d.line([(x + 1 + o, y + h - 1 + o), (x + w - 1 + o, y + h - 1 + o)], fill=tuple(c // 2 for c in col))    # bevel dark
    tw = d.textlength(label, font=font); txt(d, (x + o + (w - tw) / 2, y + o + (h - 14) / 2 - 1), label, font)
def cursor(d, x, y):
    pts = [(0, 0), (0, 15), (4, 11), (7, 17), (10, 16), (7, 10), (12, 10)]
    d.polygon([(x + px + 1, y + py + 1) for px, py in pts], fill=BLACK)
    d.polygon([(x + px, y + py) for px, py in pts], fill=WHITE, outline=BLACK)
def check(d, x, y):
    for i in range(3): d.line([(x + i, y + 5 + i), (x + i + 1, y + 5 + i)], fill=WHITE)
    for i in range(6): d.line([(x + 3 + i, y + 7 - i), (x + 4 + i, y + 7 - i)], fill=WHITE)
def bell(d, cx, y, swing):
    ox = int(swing)
    d.polygon([(cx - 3 + ox, y), (cx + 3 + ox, y), (cx + 8 + ox, y + 12), (cx + 11 + ox, y + 15), (cx - 11 + ox, y + 15), (cx - 8 + ox, y + 12)], fill=YEL, outline=BLACK)
    d.rectangle([cx - 1 + ox, y - 3, cx + 1 + ox, y - 1], fill=BLACK)
    d.rectangle([cx - 2 - ox, y + 16, cx + 2 - ox, y + 18], fill=YEL, outline=BLACK)         # clapper swings the other way
def thumb(d, x, y):
    d.rectangle([x, y + 8, x + 6, y + 19], fill=WHITE, outline=BLACK)
    d.polygon([(x + 8, y + 8), (x + 12, y), (x + 15, y + 1), (x + 14, y + 7), (x + 22, y + 7), (x + 22, y + 19), (x + 8, y + 19)], fill=WHITE, outline=BLACK)
def widget(kind, k, n):
    """k = frame index inside the prompt, n = its length; returns an RGBA image (pixel art, transparent bg)"""
    im = Image.new('RGBA', (170, 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.fontmode = '1'; u = k / max(1, n - 1)
    if kind == 0:
        click = 0.52; cx0, cy0 = 160, 52; cx1, cy1 = 100, 24
        t = min(1, u / click); t = t * t * (3 - 2 * t); done = u >= click + 0.06
        button(d, 12, 8, 146, 26, GREY if done else RED, 'SUBSCRIBED' if done else 'SUBSCRIBE', pressed=(click <= u < click + 0.16))
        if done: check(d, 18, 14)
        cursor(d, int(cx0 + (cx1 - cx0) * t), int(cy0 + (cy1 - cy0) * t))
    elif kind == 1:
        bell(d, 28, 14, 7 * math.sin(k * 1.3) * (1 - u * 0.5))
        txt(d, (48, 6), 'TURN ON', F14); txt(d, (48, 22), 'THE BELL', F14, YEL)
        for i, a in enumerate((0, 1)):
            if int(k / 3) % 2 == a: d.line([(8 - 3 * i, 16 + 6 * i), (11 - 3 * i, 13 + 6 * i)], fill=WHITE); d.line([(48 + 112 * 0 + 0, 0), (48, 0)], fill=(0, 0, 0, 0))
    else:
        thumb(d, 8, 6); txt(d, (34, 8), 'LIKE', F14)
        button(d, 78, 8, 82, 24, RED, 'SUBSCRIBE', F11, pressed=(u > 0.5 and int(k / 3) % 2 == 0))
    return im
def overlay(img, f):
    for kind, t0 in enumerate(STARTS):
        a = src_frame(t0); n = src_frame(t0 + LEN) - a
        if not (a <= f < a + n): continue
        k = f - a; s = 1.0
        if k < 5: s = (0.45, 1.3, 0.9, 1.1, 1.0)[k]
        elif k >= n - 4: s = (0.9, 0.7, 0.45, 0.2)[k - (n - 4)]
        w = widget(kind, k, n); BIG = 1.55; W, H = max(2, int(w.width * s * BIG)), max(2, int(w.height * s * BIG))      # chunky: bigger pixels
        w = w.resize((W, H), Image.NEAREST)
        lo = Image.new('RGBA', (270, 480), (0, 0, 0, 0)); lo.paste(w, (135 - W // 2, 66 - H // 2), w)
        lo = lo.resize(img.size, Image.NEAREST)
        return Image.alpha_composite(img.convert('RGBA'), lo).convert('RGB')
    return img
if __name__ == '__main__':
    IN, OUT = sys.argv[1], sys.argv[2]; LAST = int(sys.argv[3]) if len(sys.argv) > 3 else 479
    os.makedirs(OUT, exist_ok=True)
    for f in range(1, LAST + 1): overlay(Image.open(f'{IN}/f_{f:04d}.png').convert('RGB'), f).save(f'{OUT}/f_{f:04d}.png')
    for t0 in STARTS: print(f'subscribe prompt: output {t0:.1f}-{t0 + LEN:.1f} s = source frames {src_frame(t0)}-{src_frame(t0 + LEN) - 1}')
