"""Contact sheets of EVERY frame at 360x640, 30 per sheet (6x5), frame number + time on each.
usage: contact.py FRAMES_DIR OUT_DIR LAST [pattern=f{:04d}.png]"""
import sys, os
from PIL import Image, ImageDraw
D, OUT, LAST = sys.argv[1], sys.argv[2], int(sys.argv[3]); pat = sys.argv[4] if len(sys.argv) > 4 else 'f{:04d}.png'
os.makedirs(OUT, exist_ok=True)
for s0 in range(1, LAST + 1, 30):
    sh = Image.new('RGB', (360 * 6, 640 * 5), 'black'); d = ImageDraw.Draw(sh)
    for k, f in enumerate(range(s0, min(LAST, s0 + 29) + 1)):
        p = os.path.join(D, pat.format(f))
        if not os.path.exists(p): continue
        x, y = (k % 6) * 360, (k // 6) * 640
        sh.paste(Image.open(p).convert('RGB').resize((360, 640)), (x, y))
        d.rectangle((x, y, x + 120, y + 18), fill=(0, 0, 0)); d.text((x + 4, y + 3), f'{f}  {(f - 1) / 24:.2f}s', fill=(255, 255, 0))
    sh.save(f'{OUT}/sheet_{s0:04d}.jpg', quality=82)
print('sheets', (LAST + 29) // 30)
