"""Dotted eyeline from Jake's eyes to the front panther's eyes on "never taking your eyes off them" - drawn on the finished
(composed, 1080x1920) frames, from the per-frame eye positions exported by pt_render.py (EYES=...).
The dots grow out from his eyes to the gull's (0.35 s), march slowly along the line toward the panther, then fade.
usage: eyeline.py EYES_JSON FRAMES_DIR  (edits f_XXXX.png in place)"""
import sys, json, math
from PIL import Image, ImageDraw, ImageFilter

FPS = 24
def fr(t): return int(round(t * FPS)) + 1
E = json.load(open(sys.argv[1])); D = sys.argv[2]
A, B, C = fr(10.66), fr(12.15), fr(12.45)      # "never taking your eyes off them": grows from his eyes, held, fades
W, H = 1080, 1920
SP, R = 34, 7                                   # dot spacing and radius (px)
for f in range(A, C + 1):
    (jx, jy, jz), (gx, gy, gz) = E[str(f)]
    if jz <= 0 or gz <= 0: continue
    p0 = (jx * W, (1 - jy) * H); p1 = (gx * W, (1 - gy) * H)
    grow = min(1.0, (f - A) / (0.35 * FPS)); grow = 1 - (1 - grow) ** 3                     # eased
    alpha = 1.0 if f <= B else max(0.0, 1 - (f - B) / (C - B))
    L = math.dist(p0, p1); ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    start = 22; end = L - 22                                                                # leave the eyes themselves clear
    off = ((f - A) * 1.2) % SP                                                              # slow march toward the gull
    im = Image.open(f'{D}/f_{f:04d}.png').convert('RGBA')
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay); ds = ImageDraw.Draw(sh)
    s = start + off
    while s <= start + (end - start) * grow:
        x, y = p0[0] + ux * s, p0[1] + uy * s
        ds.ellipse((x - R - 2, y - R + 1, x + R + 2, y + R + 5), fill=(0, 0, 0, int(110 * alpha)))
        d.ellipse((x - R, y - R, x + R, y + R), fill=(255, 255, 255, int(255 * alpha)))
        s += SP
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(3)))
    im = Image.alpha_composite(im, lay)
    im.convert('RGB').save(f'{D}/f_{f:04d}.png')
print('eyeline frames', A, '-', C)
