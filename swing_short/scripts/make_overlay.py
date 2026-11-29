"""IDIOT pop-up (0-1.2 s) with a red arrow pointing at the idiot's head.
usage: python3 make_overlay.py HEAD_X HEAD_Y(0=bottom) W H OUT.png"""
import sys, math
from PIL import Image, ImageDraw, ImageFont
hx, hy, W, H, out = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
px, py = hx * W, (1 - hy) * H
im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(W * 0.17))
txt = 'IDIOT'
tw = d.textlength(txt, font=font)
tx, ty = (W - tw) / 2, H * 0.10
d.text((tx, ty), txt, font=font, fill=(255, 255, 255, 255), stroke_width=int(W * 0.012), stroke_fill=(0, 0, 0, 255))
# arrow from under the word to just above his head
sx, sy = W / 2, ty + W * 0.22
ex, ey = px, py - H * 0.035
ang = math.atan2(ey - sy, ex - sx); L = math.hypot(ex - sx, ey - sy)
wd = W * 0.022; hl = W * 0.07; hw = W * 0.06
def P(t, n):
    return (sx + math.cos(ang) * t - math.sin(ang) * n, sy + math.sin(ang) * t + math.cos(ang) * n)
poly = [P(0, -wd), P(L - hl, -wd), P(L - hl, -hw), P(L, 0), P(L - hl, hw), P(L - hl, wd), P(0, wd)]
d.polygon(poly, fill=(0, 0, 0, 255))
inner = [P(3, -wd + 4), P(L - hl, -wd + 4), P(L - hl, -hw + 6), P(L - 7, 0), P(L - hl, hw - 6), P(L - hl, wd - 4), P(3, wd - 4)]
d.polygon(inner, fill=(230, 20, 20, 255))
im.save(out)
