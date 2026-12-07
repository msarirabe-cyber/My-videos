"""contact sheets of EVERY frame at 360x640, 30 per sheet (10 x 3), frame number + time on each.
usage: python3 contact.py FRAMES_DIR OUT_DIR [F0 F1]"""
import sys, os, glob
from PIL import Image, ImageDraw
F, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
fs = sorted(glob.glob(f'{F}/f_*.png'))
if len(sys.argv) > 4:
    a, b = int(sys.argv[3]), int(sys.argv[4]); fs = [f for f in fs if a <= int(f[-8:-4]) <= b]
W, H, N = 360, 640, 30
for s in range(0, len(fs), N):
    part = fs[s:s + N]; c = Image.new('RGB', (W * 10, H * 3), 'black'); d = ImageDraw.Draw(c)
    for i, f in enumerate(part):
        n = int(f[-8:-4]); x, y = W * (i % 10), H * (i // 10)
        c.paste(Image.open(f).convert('RGB').resize((W, H), Image.NEAREST), (x, y))
        d.rectangle((x, y, x + 120, y + 22), fill=(0, 0, 0)); d.text((x + 5, y + 5), f'{n}  {(n - 1) / 24:.2f}s', fill=(255, 255, 0))
    a, b = int(part[0][-8:-4]), int(part[-1][-8:-4])
    c.save(f'{OUT}/sheet_{a:04d}-{b:04d}.jpg', quality=80)
    print('sheet', a, b)
