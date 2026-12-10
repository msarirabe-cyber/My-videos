#!/usr/bin/env python3
"""pigeon_short (clean look): smooth, modern SUBSCRIBE prompts (owner: 'add subscribe', 'not ps1'). Same 3 beats as the
harvestmen prompts, drawn anti-aliased at 2x and downscaled, top of the frame (subtitles sit lower):
  1) red rounded SUBSCRIBE button, a cursor glides in and clicks -> grey SUBSCRIBED + check
  2) thumbs-up LIKE + SUBSCRIBE    3) bell that rings + "TURN ON THE BELL"
Pop-in with a small overshoot, pop-out shrink. Generic shapes only (no real logo).
usage: subscribe_clean.py IN_FRAMES OUT_FRAMES LAST_FRAME   (SPEED env = playback speed, default 1.1)"""
import os, sys, math
from PIL import Image, ImageDraw, ImageFont
FPS = 24; SPEED = float(os.environ.get('SPEED', '1.1'))
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
STARTS = ((0, 3.0), (2, 6.6)); LEN = 1.7                    # output seconds: subscribe, like (owner: no bell)
RED, GREY, WHITE, DARK = (230, 33, 23), (96, 96, 102), (255, 255, 255), (20, 20, 24)
def src_frame(t): return int(round(t * SPEED * FPS)) + 1
def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def pill(d, box, col, r):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0 + 6, y0 + 10, x1 + 6, y1 + 10), r, fill=(0, 0, 0, 90))      # soft drop shadow
    d.rounded_rectangle(box, r, fill=col)
def cursor(d, x, y, s=1.0):
    pts = [(0, 0), (0, 52), (14, 39), (24, 60), (34, 56), (24, 36), (42, 36)]
    d.polygon([(x + px * s, y + py * s) for px, py in pts], fill=WHITE, outline=DARK, width=4)
def check(d, x, y, col=WHITE):
    d.line([(x, y + 18), (x + 14, y + 32), (x + 40, y + 4)], fill=col, width=9, joint='curve')
def bell(d, cx, cy, ang):
    c, s = math.cos(ang), math.sin(ang)
    def R(px, py): return (cx + px * c - py * s, cy + px * s + py * c)
    body = [R(-8, -44), R(8, -44), R(30, 10), R(42, 24), R(-42, 24), R(-30, 10)]
    d.polygon(body, fill=(255, 205, 40), outline=DARK, width=4)
    d.ellipse([R(0, 34)[0] - 10, R(0, 34)[1] - 10, R(0, 34)[0] + 10, R(0, 34)[1] + 10], fill=(255, 205, 40), outline=DARK, width=4)
def thumb(d, x, y):
    d.rounded_rectangle((x, y + 34, x + 26, y + 86), 6, fill=WHITE)
    d.polygon([(x + 34, y + 34), (x + 52, y), (x + 66, y + 4), (x + 62, y + 30), (x + 98, y + 30), (x + 98, y + 86), (x + 34, y + 86)], fill=WHITE)
def widget(kind, k, n):
    W, H = 760, 220; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); u = k / max(1, n - 1)
    if kind == 0:
        click = 0.52; done = u >= click + 0.06; press = click <= u < click + 0.16
        o = 6 if press else 0
        pill(d, (60 + o, 40 + o, 700 - o, 170 - o), GREY if done else RED, 65)
        f = ImageFont.truetype(BOLD, 64); txt = 'SUBSCRIBED' if done else 'SUBSCRIBE'
        tw = d.textlength(txt, font=f); x = 380 - tw / 2 + (28 if done else 0); d.text((x, 70), txt, font=f, fill=WHITE)
        if done: check(d, x - 62, 84)
        t = ease(min(1, u / click)); cursor(d, 700 + (470 - 700) * t, 190 + (110 - 190) * t)
    elif kind == 2:
        pill(d, (40, 40, 330, 170), (40, 40, 46), 65); thumb(d, 70, 62); d.text((190, 72), 'LIKE', font=ImageFont.truetype(BOLD, 56), fill=WHITE)
        press = u > 0.5 and int(k / 3) % 2 == 0; o = 5 if press else 0
        pill(d, (360 + o, 40 + o, 720 - o, 170 - o), RED, 65); f = ImageFont.truetype(BOLD, 52)
        d.text((540 - d.textlength('SUBSCRIBE', font=f) / 2, 78), 'SUBSCRIBE', font=f, fill=WHITE)
    else:
        pill(d, (40, 30, 720, 190), (40, 40, 46), 80); bell(d, 150, 110, 0.35 * math.sin(k * 1.3) * (1 - u * 0.5))
        f = ImageFont.truetype(BOLD, 54); d.text((240, 52), 'TURN ON', font=f, fill=WHITE); d.text((240, 112), 'THE BELL', font=f, fill=(255, 205, 40))
    return im
def overlay(img, f):
    for kind, t0 in STARTS:
        a = src_frame(t0); n = src_frame(t0 + LEN) - a
        if not (a <= f < a + n): continue
        k = f - a; s = 1.0
        if k < 6: s = (0.3, 0.7, 1.08, 1.06, 1.01, 1.0)[k]
        elif k >= n - 5: s = (0.95, 0.8, 0.6, 0.35, 0.12)[k - (n - 5)]
        w = widget(kind, k, n); scale = img.width / 1080 * s
        w = w.resize((max(2, int(w.width * scale)), max(2, int(w.height * scale))), Image.LANCZOS)
        im = img.convert('RGBA'); im.alpha_composite(w, (img.width // 2 - w.width // 2, int(img.height * 0.16) - w.height // 2))
        return im.convert('RGB')
    return img
if __name__ == '__main__':
    IN, OUT, LAST = sys.argv[1], sys.argv[2], int(sys.argv[3]); os.makedirs(OUT, exist_ok=True)
    for f in range(1, LAST + 1): overlay(Image.open(f'{IN}/f_{f:04d}.png').convert('RGB'), f).save(f'{OUT}/f_{f:04d}.png')
    for kind, t0 in STARTS: print(f'prompt {kind}: output {t0:.1f}-{t0 + LEN:.1f} s = source frames {src_frame(t0)}-{src_frame(t0 + LEN) - 1}')
