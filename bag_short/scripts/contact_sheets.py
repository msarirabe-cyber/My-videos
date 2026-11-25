"""contact sheets: 30 frames per sheet (6x5) with frame numbers.  python3 contact_sheets.py SRC OUTDIR [first last]"""
import sys, os, glob
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
fs = sorted(glob.glob(os.path.join(src, '*.png')))
if len(sys.argv) > 4:
    a, b = int(sys.argv[3]), int(sys.argv[4]); fs = [f for f in fs if a <= int(os.path.basename(f)[:4]) <= b]
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
w, h = 240, 427
for k in range(0, len(fs), 30):
    sheet = Image.new('RGB', (6 * w, 5 * h), (20, 20, 20)); d = ImageDraw.Draw(sheet)
    for i, f in enumerate(fs[k:k + 30]):
        x, y = (i % 6) * w, (i // 6) * h
        sheet.paste(Image.open(f).convert('RGB').resize((w, h)), (x, y))
        n = int(os.path.basename(f)[:4])
        d.text((x + 6, y + 4), f'{n}  {(n - 1) / 30:.2f}s', font=font, fill=(255, 255, 0), stroke_width=3, stroke_fill=(0, 0, 0))
    sheet.save(os.path.join(out, f'sheet_{k // 30 + 1:02d}.jpg'), quality=85)
print('sheets', (len(fs) + 29) // 30)
