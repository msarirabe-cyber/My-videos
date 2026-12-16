"""contact sheets of every frame: 30 per sheet (6 x 5), frame number on each. usage: contact.py FRAMES_DIR OUT_DIR FIRST LAST [prefix]"""
import sys, os
from PIL import Image, ImageDraw
D, O, A, B = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); pre = sys.argv[5] if len(sys.argv) > 5 else 'f'
os.makedirs(O, exist_ok=True); w, h = 180, 320
for s in range(A, B + 1, 30):
    sh = Image.new('RGB', (w * 6, h * 5), (20, 20, 20)); d = ImageDraw.Draw(sh)
    for k, f in enumerate(range(s, min(B, s + 29) + 1)):
        p = f'{D}/{pre}{f:04d}.png'
        if not os.path.exists(p): continue
        im = Image.open(p).convert('RGB').resize((w, h)); x, y = (k % 6) * w, (k // 6) * h
        sh.paste(im, (x, y)); d.rectangle([x, y, x + 34, y + 14], fill=(0, 0, 0)); d.text((x + 2, y + 1), str(f), fill=(255, 255, 0))
    sh.save(f'{O}/sheet_{s:04d}.png')
