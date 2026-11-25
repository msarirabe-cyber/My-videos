"""contact sheets: python sheets.py <frames_dir> <out_dir> [per_sheet=30]"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 30
os.makedirs(out, exist_ok=True)
files = sorted(f for f in os.listdir(src) if f.endswith('.png'))
cols, tw, th = 10, 180, 320
font = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 22)
for s in range(0, len(files), n):
    chunk = files[s:s + n]
    rows = (len(chunk) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * tw, rows * th), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(chunk):
        im = Image.open(os.path.join(src, f)).convert('RGB').resize((tw, th))
        x, y = (i % cols) * tw, (i // cols) * th
        sheet.paste(im, (x, y))
        fr = int(f[:4])
        d.text((x + 6, y + 4), f'{fr} ({(fr - 1) / 30:.2f}s)', fill=(255, 255, 0), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
    sheet.save(os.path.join(out, f'sheet_{s // n + 1:02d}.jpg'), quality=82)
print('sheets', (len(files) + n - 1) // n)
