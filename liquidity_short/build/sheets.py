"""contact sheets: 30 frames per sheet (6x5), frame number + time on each.  python3 sheets.py <frames> <out dir>"""
import sys, os, glob
from PIL import Image, ImageDraw, ImageFont
FR, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
fs = sorted(glob.glob(os.path.join(FR, 'f*.png')))
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
W, H = 180, 320
for k in range(0, len(fs), 30):
    o = Image.new('RGB', (6 * W, 5 * H), 'black'); d = ImageDraw.Draw(o)
    for i, f in enumerate(fs[k:k + 30]):
        n = int(os.path.basename(f)[1:5]); x, y = (i % 6) * W, (i // 6) * H
        o.paste(Image.open(f).convert('RGB').resize((W, H)), (x, y))
        d.text((x + 4, y + 4), f'{n} {(n - 1) / 30:.2f}s', font=font, fill='yellow', stroke_width=2, stroke_fill='black')
    o.save(os.path.join(OUT, f'sheet_{k // 30 + 1:02d}.jpg'), quality=80)
print(len(fs), 'frames')
