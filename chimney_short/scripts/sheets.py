"""Contact sheets: 30 frames per sheet (6 x 5) with frame numbers. usage: sheets.py <frames_dir> <out_prefix> [start end]"""
import sys, glob, os, re
from PIL import Image, ImageDraw, ImageFont
d, pre = sys.argv[1], sys.argv[2]
a, b = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (1, 99999)
fs = [f for f in sorted(glob.glob(os.path.join(d, "f_*.png"))) if a <= int(re.findall(r"(\d+)", os.path.basename(f))[0]) <= b and os.path.getsize(f)]
F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
tw, th = 180, 320
for k in range(0, len(fs), 30):
    g = fs[k:k + 30]; s = Image.new("RGB", (6 * tw, 5 * th), (0, 0, 0)); dr = ImageDraw.Draw(s)
    for i, f in enumerate(g):
        im = Image.open(f).convert("RGB").resize((tw, th)); x, y = (i % 6) * tw, (i // 6) * th; s.paste(im, (x, y))
        n = re.findall(r"(\d+)", os.path.basename(f))[0]
        dr.text((x + 4, y + 2), n, font=F, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    s.save(f"{pre}_{k // 30:02d}.png")
print(len(fs), "frames", (len(fs) + 29) // 30, "sheets")
