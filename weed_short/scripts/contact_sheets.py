"""contact sheets for the frame-by-frame check: 30 frames per sheet (6 x 5), frame number + time on each.
python3 contact_sheets.py <frames_dir> <out_dir> [first last]"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
fs = sorted(int(f[:4]) for f in os.listdir(src) if f.endswith('.png'))
if len(sys.argv) > 4: fs = [f for f in fs if int(sys.argv[3]) <= f <= int(sys.argv[4])]
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 16)
w, h = 180, 320
for k in range(0, len(fs), 30):
    chunk = fs[k:k + 30]; S = Image.new('RGB', (w * 6, h * 5), 'black'); d = ImageDraw.Draw(S)
    for i, f in enumerate(chunk):
        im = Image.open(os.path.join(src, f'{f:04d}.png')).convert('RGB').resize((w, h)); S.paste(im, (w * (i % 6), h * (i // 6)))
        d.text((w * (i % 6) + 4, h * (i // 6) + 2), f'{f} {(f - 1) / 30:.2f}s', fill='yellow', font=font, stroke_width=2, stroke_fill='black')
    S.save(os.path.join(out, f'sheet_{chunk[0]:04d}-{chunk[-1]:04d}.jpg'), quality=85)
print('sheets ->', out)
