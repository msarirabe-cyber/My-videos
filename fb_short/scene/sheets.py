"""Contact sheets: 30 frames per sheet (10x3), frame numbers burned in. Usage: sheets.py FRAMEDIR OUTDIR A B"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
fd, od, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
os.makedirs(od, exist_ok=True)
f_ = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 16)
w, h = 216, 384
for s in range(a, b + 1, 30):
    W = Image.new('RGB', (w * 10, h * 3), 'black')
    d = ImageDraw.Draw(W)
    for i, f in enumerate(range(s, min(s + 30, b + 1))):
        p = os.path.join(fd, 'f%04d.png' % f)
        if not os.path.exists(p):
            continue
        x, y = (i % 10) * w, (i // 10) * h
        W.paste(Image.open(p).convert('RGB').resize((w, h)), (x, y))
        d.rectangle([x, y, x + 52, y + 20], fill='black')
        d.text((x + 3, y + 1), str(f), font=f_, fill='yellow')
    W.save(os.path.join(od, 'sheet_%04d.png' % s))
