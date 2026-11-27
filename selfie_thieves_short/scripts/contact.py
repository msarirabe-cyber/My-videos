"""contact sheets: python contact.py <framesdir> <outprefix> [per_sheet=30] [cols=6]"""
import sys, os, glob
from PIL import Image, ImageDraw, ImageFont
d, pre = sys.argv[1], sys.argv[2]
per = int(sys.argv[3]) if len(sys.argv) > 3 else 30
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 6
fs = sorted(glob.glob(d + '/f*.png'))
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
for k in range(0, len(fs), per):
    chunk = fs[k:k + per]
    ims = [Image.open(f).convert('RGB') for f in chunk]
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    S = Image.new('RGB', (w * cols, h * rows), (0, 0, 0))
    dr = ImageDraw.Draw(S)
    for i, (im, f) in enumerate(zip(ims, chunk)):
        x, y = (i % cols) * w, (i // cols) * h
        S.paste(im, (x, y))
        dr.text((x + 6, y + 4), os.path.basename(f)[1:5], font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    S.save(f'{pre}_{k // per + 1:02d}.jpg', quality=85)
    print('sheet', f'{pre}_{k // per + 1:02d}.jpg')
