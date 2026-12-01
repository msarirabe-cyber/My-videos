"""Contact sheets: frames 1..510 (360x640 renders, dissolves blended), 30 per sheet (6x5), frame numbers + times.
usage: python3 sheets.py MAIN_DIR FLASH_DIR MAINX_DIR OUT_DIR [first last]"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw

main, flash, mainx, out = sys.argv[1:5]
f0, f1 = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (1, 510)
os.makedirs(out, exist_ok=True)
D_IN, D_OUT = range(135, 140), range(228, 233)

def frame(f):
    p = os.path.join(main, f'{f:04d}.png')
    a = np.asarray(Image.open(p).convert('RGB').resize((360, 640)), np.float32)
    if f in D_IN or f in D_OUT:
        rng = D_IN if f in D_IN else D_OUT
        w = (f - rng[0] + 1) / 6.0
        so = os.path.join(main if ((f in D_IN and f < 137) or (f in D_OUT and f >= 230)) else mainx, f'{f:04d}.png')
        fl = os.path.join(main if 137 <= f < 230 else flash, f'{f:04d}.png')
        if os.path.exists(so) and os.path.exists(fl):
            A = np.asarray(Image.open(so).convert('RGB').resize((360, 640)), np.float32); Fz = np.asarray(Image.open(fl).convert('RGB').resize((360, 640)), np.float32)
            a = A * (1 - w) + Fz * w if f in D_IN else Fz * (1 - w) + A * w
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

W, H = 180, 320
fs = list(range(f0, f1 + 1))
for s in range(0, len(fs), 30):
    chunk = fs[s:s + 30]
    sheet = Image.new('RGB', (W * 6, (H + 18) * 5), (12, 12, 12)); d = ImageDraw.Draw(sheet)
    for i, f in enumerate(chunk):
        x, y = (i % 6) * W, (i // 6) * (H + 18)
        sheet.paste(frame(f).resize((W, H)), (x, y))
        d.text((x + 4, y + H + 3), f'{f}  {(f - 1) / 30:.2f}s', fill=(255, 235, 60))
    sheet.save(os.path.join(out, f'sheet_{chunk[0]:03d}-{chunk[-1]:03d}.jpg'), quality=85)
print('sheets ok')
