"""contact sheet: sheet.py out.jpg frame_dir [cols] [w] -- frame numbers drawn on each tile (plain python3)"""
import sys, os
from PIL import Image, ImageDraw
out, d = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 10
w = int(sys.argv[4]) if len(sys.argv) > 4 else 180
fs = sorted(f for f in os.listdir(d) if f.endswith('.png') or f.endswith('.jpg'))
if not fs: sys.exit()
im0 = Image.open(os.path.join(d, fs[0])); h = int(w * im0.size[1] / im0.size[0])
rows = (len(fs) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * h), (20, 20, 20)); dr = ImageDraw.Draw(S)
for i, f in enumerate(fs):
    t = Image.open(os.path.join(d, f)).convert('RGB').resize((w, h))
    x, y = (i % cols) * w, (i // cols) * h
    S.paste(t, (x, y)); dr.rectangle([x, y, x + 44, y + 14], fill=(0, 0, 0)); dr.text((x + 2, y + 1), f[1:5], fill=(255, 255, 0))
S.save(out, quality=88)
