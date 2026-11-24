"""contact sheets: every frame at 360x640 (shown at 180x320), 30 per sheet (6x5), frame numbers on each"""
import sys, os
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
FR = sys.argv[1]; OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
SCENES = [('A', 1, 143), ('B', 139, 379), ('C', 375, 480), ('D', 476, 801)]
def pick(f):
    for n, a, b in SCENES:
        if a <= f <= b and os.path.exists(f'{FR}/{n}_{f:04d}.png'): return f'{FR}/{n}_{f:04d}.png'
fs = list(range(1, 802))
for s in range(0, len(fs), 30):
    W = Image.new('RGB', (6 * 180, 5 * 320), (30, 30, 30)); d = ImageDraw.Draw(W)
    for i, f in enumerate(fs[s:s + 30]):
        p = pick(f)
        if not p: continue
        im = Image.open(p).resize((180, 320)); W.paste(im, ((i % 6) * 180, (i // 6) * 320))
        d.rectangle([(i % 6) * 180, (i // 6) * 320, (i % 6) * 180 + 44, (i // 6) * 320 + 16], fill=(0, 0, 0)); d.text(((i % 6) * 180 + 3, (i // 6) * 320 + 2), str(f), fill=(255, 255, 0))
    W.save(f'{OUT}/sheet_{s // 30 + 1:02d}_{fs[s]:03d}-{fs[min(s + 29, len(fs) - 1)]:03d}.jpg', quality=80)
print('sheets done')
