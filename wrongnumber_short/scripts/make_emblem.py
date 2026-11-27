"""Paint a made-up, text-free coffee emblem over the 3 logo circles of the shop's logo texture (plain python3 + PIL)."""
import math, os, sys
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB')
W = im.size[0] / 1024.0
CIRCLES = [(180, 180, 152), (505, 140, 118), (180, 545, 152)]
def emblem(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(122, 44, 22))           # brick-red ring
    r2 = r * 0.84; d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], fill=(246, 226, 186))  # cream
    r3 = r * 0.74; d.ellipse([cx - r3, cy - r3, cx + r3, cy + r3], fill=(232, 150, 40))   # orange disk
    # cup
    cw, ch = r * 0.62, r * 0.55; top = cy - ch * 0.15
    d.polygon([(cx - cw / 2, top), (cx + cw / 2, top), (cx + cw * 0.36, top + ch), (cx - cw * 0.36, top + ch)], fill=(246, 226, 186))
    d.ellipse([cx + cw * 0.33, top + ch * 0.12, cx + cw * 0.75, top + ch * 0.6], outline=(246, 226, 186), width=int(r * 0.07))
    d.rectangle([cx - cw * 0.55, top + ch + r * 0.03, cx + cw * 0.55, top + ch + r * 0.1], fill=(246, 226, 186))
    # steam
    for k in (-1, 0, 1):
        x0 = cx + k * cw * 0.25
        pts = [(x0 + math.sin(t / 6.0 * math.pi * 2) * r * 0.05, top - r * 0.08 - t * r * 0.05) for t in range(7)]
        d.line(pts, fill=(246, 226, 186), width=int(r * 0.05))
d = ImageDraw.Draw(im)
for cx, cy, r in CIRCLES:
    emblem(d, cx * W, cy * W, r * W)
im.save(out)
