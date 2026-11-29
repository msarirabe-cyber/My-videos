"""contact sheets: every frame of a PNG folder, 30 per sheet (6x5), frame numbers burned in (sheets only).
python3 sheets.py frames_dir out_dir [first last]"""
import sys, os
from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
files = sorted(f for f in os.listdir(src) if f.endswith('.png'))
if len(sys.argv) > 4:
    a, b = int(sys.argv[3]), int(sys.argv[4]); files = [f for f in files if a <= int(f[:4]) <= b]
TW, TH = 360, 640
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)
except Exception:
    font = ImageFont.load_default()
for s in range(0, len(files), 30):
    chunk = files[s:s + 30]
    sheet = Image.new('RGB', (6 * TW, 5 * TH), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(chunk):
        im = Image.open(os.path.join(src, f)).convert('RGB').resize((TW, TH))
        x, y = (i % 6) * TW, (i // 6) * TH
        sheet.paste(im, (x, y))
        d.rectangle((x, y, x + 120, y + 38), fill=(0, 0, 0)); d.text((x + 6, y + 3), f[:4], fill=(255, 255, 0), font=font)
    sheet.save(os.path.join(out, f'sheet_{chunk[0][:4]}_{chunk[-1][:4]}.jpg'), quality=82)
print('sheets', (len(files) + 29) // 30)
