"""Contact sheets of every rendered frame (stage 3 frame-by-frame check).
usage: python sheets.py FRAMES_DIR OUT_DIR [--cols 8 --rows 5 --w 120]"""
import sys, os, glob, argparse
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shots_timing import SHOTS

ap = argparse.ArgumentParser(); ap.add_argument('frames'); ap.add_argument('out')
ap.add_argument('--cols', type=int, default=8); ap.add_argument('--rows', type=int, default=5); ap.add_argument('--w', type=int, default=120)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
files = sorted(glob.glob(os.path.join(a.frames, '*.png')))
font = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 13)
def shot_of(f):
    for k, (x, y) in SHOTS.items():
        if x <= f <= y: return k
    return '?'
per = a.cols * a.rows
for si in range(0, len(files), per):
    chunk = files[si:si + per]
    im0 = Image.open(chunk[0]); h = int(im0.height * a.w / im0.width)
    sheet = Image.new('RGB', (a.cols * a.w, a.rows * h), (0, 0, 0))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(chunk):
        f = int(os.path.basename(p)[:4])
        t = Image.open(p).convert('RGB').resize((a.w, h))
        x, y = (i % a.cols) * a.w, (i // a.cols) * h
        sheet.paste(t, (x, y))
        d.text((x + 3, y + 2), f'{f} {shot_of(f)}', font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    first = int(os.path.basename(chunk[0])[:4]); last = int(os.path.basename(chunk[-1])[:4])
    sheet.save(os.path.join(a.out, f'sheet_{first:04d}-{last:04d}.png'))
print('sheets:', len(range(0, len(files), per)))
