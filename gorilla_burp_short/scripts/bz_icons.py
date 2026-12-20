"""Draws the vibration icon (curved sound-wave lines either side of the mouth, shaking) on the burp frames.
usage: python3 bz_icons.py FRAMES_DIR icon.json   (frames fNNNN.png, edited in place; no text)"""
import sys, json, math
from PIL import Image, ImageDraw
D, js = sys.argv[1], json.load(open(sys.argv[2]))
for f, d in js.items():
    p = f'{D}/f{int(f):04d}.png'; im = Image.open(p).convert('RGB'); W, H = im.size
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
    cx, cy = d['x'] * W, d['y'] * H; u = max(18.0, min(160.0, d['s'] * W))      # u = pixels for the face size
    env = min(1.0, d['k'] / 0.15, (1 - d['k']) / 0.15) if d['k'] < 1 else 0.0        # grows in, fades out at the ends
    env = max(0.0, env); jit = (1 if int(f) % 2 else -1) * 0.05 * u                   # shake: alternate frames
    for side in (-1, 1):
        for i in range(3):
            r = u * (0.55 + 0.32 * i); gap = u * 0.45
            x0 = cx + side * (gap + 0.0) + jit * side
            box = [x0 - r if side > 0 else x0 - r, cy - r, x0 + r, cy + r]
            a0, a1 = (-38, 38) if side > 0 else (142, 218)
            col = (255, 255, 255, int(255 * env)); w = max(3, int(u * 0.09))
            dr.arc([box[0], box[1], box[2], box[3]], a0, a1, fill=(0, 0, 0, int(200 * env)), width=w + 4)
            dr.arc([box[0], box[1], box[2], box[3]], a0, a1, fill=col, width=w)
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB'); im.save(p)
print('icons drawn on', len(js), 'frames')
