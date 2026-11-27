"""contact sheets, 30 frames each (6x5), frame numbers on each: python sheets.py first last png_dir sheet_dir"""
import sys, os
from PIL import Image, ImageDraw
f0, f1, src, dst = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
os.makedirs(dst, exist_ok=True)
fr = list(range(f0, f1 + 1))
for k in range(0, len(fr), 30):
    chunk = fr[k:k + 30]
    sheet = Image.new('RGB', (6 * 180, 5 * 320), (0, 0, 0)); d = ImageDraw.Draw(sheet)
    for i, f in enumerate(chunk):
        p = f'{src}/c_{f:04d}.png'
        if not os.path.exists(p): continue
        im = Image.open(p).convert('RGB').resize((180, 320))
        x, y = (i % 6) * 180, (i // 6) * 320
        sheet.paste(im, (x, y)); d.rectangle((x, y, x + 46, y + 16), fill=(0, 0, 0)); d.text((x + 3, y + 2), str(f), fill=(255, 255, 0))
    sheet.save(f'{dst}/sheet_{chunk[0]:04d}-{chunk[-1]:04d}.jpg', quality=85)
