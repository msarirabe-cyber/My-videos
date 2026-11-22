"""python sheets.py <frames_dir> <out_dir> <first> <last>  -> contact sheets, 30 frames each (10x3), frame numbers on every frame"""
import sys, os
from PIL import Image, ImageDraw
d, out, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); os.makedirs(out, exist_ok=True)
for s in range(a, b + 1, 30):
    fs = [f for f in range(s, min(s + 30, b + 1)) if os.path.exists(f'{d}/f{f:04d}.png')]
    if not fs: continue
    sh = Image.new('RGB', (10 * 200, 3 * 356), (0, 0, 0)); dr = ImageDraw.Draw(sh)
    for i, f in enumerate(fs):
        im = Image.open(f'{d}/f{f:04d}.png').convert('RGB').resize((200, 356)); x, y = (i % 10) * 200, (i // 10) * 356
        sh.paste(im, (x, y)); dr.rectangle([x, y, x + 34, y + 12], fill=(0, 0, 0)); dr.text((x + 2, y), str(f), fill=(255, 255, 0))
    sh.save(f'{out}/s{s:04d}.jpg', quality=88)
print('ok')
