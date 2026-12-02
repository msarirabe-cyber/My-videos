"""contact sheets: every frame at 320x180 (16:9), 30 per sheet (6x5), frame number + time on each."""
import sys, os
from PIL import Image, ImageDraw
F, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
fs = sorted(x for x in os.listdir(F) if x.startswith('f') and x.endswith('.png'))
for k in range(0, len(fs), 30):
    W = Image.new('RGB', (6 * 320, 5 * 180), (0, 0, 0)); d = ImageDraw.Draw(W)
    for i, f in enumerate(fs[k:k + 30]):
        im = Image.open(os.path.join(F, f)).convert('RGB').resize((320, 180)); x, y = (i % 6) * 320, (i // 6) * 180
        W.paste(im, (x, y)); n = int(f[1:5]); d.rectangle([x, y, x + 92, y + 14], fill=(0, 0, 0)); d.text((x + 3, y + 2), f'{n} {(n - 1) / 24:.2f}s', fill=(255, 255, 0))
    W.save(os.path.join(OUT, 'sheet_%03d.jpg' % (k // 30)), quality=80)
print(len(fs), 'frames')
