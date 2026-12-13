"""Dotted eyeline from Jake's eyes to the front panther's eyes on "never taking your eyes off them" (owner: camera
rides along it). Drawn on the finished 1080x1920 frames from 61 points along the 3D line per frame (pt_render.py EYES=),
so the dots keep their perspective and stay right when one end is off screen or behind the camera.
Grows from his eyes to the panther (0.35 s), marches slowly toward the panther, fades out.
usage: eyeline.py EYES_JSON FRAMES_DIR  (edits f_XXXX.png in place)"""
import sys, json
from PIL import Image, ImageDraw, ImageFilter
FPS = 24
def fr(t): return int(round(t * FPS)) + 1
E = json.load(open(sys.argv[1])); D = sys.argv[2]
A, B, C = fr(10.66), fr(12.15), fr(12.45)
W, H = 1080, 1920; N = 60; STEP = 4            # a dot every 4th sample (~0.22 m)
for f in range(A, C + 1):
    P = E.get(str(f))
    if not P: continue
    grow = min(1.0, (f - A) / (0.35 * FPS)); grow = 1 - (1 - grow) ** 3
    alpha = 1.0 if f <= B else max(0.0, 1 - (f - B) / (C - B))
    off = ((f - A) // 3) % STEP                  # slow march toward the panther
    import os
    if not os.path.exists(f"{D}/f_{f:04d}.png"): continue
    im = Image.open(f'{D}/f_{f:04d}.png').convert('RGBA')
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay); ds = ImageDraw.Draw(sh)
    for k in range(2 + off, int(N * grow) - 1, STEP):     # leave the eyes themselves clear
        x, y, z = P[k]
        if z <= 0.15: continue
        px, py = x * W, (1 - y) * H
        if not (-20 < px < W + 20 and -20 < py < H + 20): continue
        R = max(4.0, min(16.0, 9.0 / max(z, 0.3) * 1.2))
        ds.ellipse((px - R - 2, py - R + 1, px + R + 2, py + R + 5), fill=(0, 0, 0, int(110 * alpha)))
        d.ellipse((px - R, py - R, px + R, py + R), fill=(255, 255, 255, int(255 * alpha)))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(3)))
    im = Image.alpha_composite(im, lay)
    im.convert('RGB').save(f'{D}/f_{f:04d}.png')
print('eyeline frames', A, '-', C)
