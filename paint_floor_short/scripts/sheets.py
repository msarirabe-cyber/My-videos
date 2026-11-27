"""contact sheets: python3 sheets.py FRAMES_DIR OUT_DIR [per_sheet=30] - frame numbers on each tile"""
import sys, os, glob
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]; per = int(sys.argv[3]) if len(sys.argv) > 3 else 30
os.makedirs(out, exist_ok=True)
fs = sorted(glob.glob(f'{src}/f_*.png'))
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
tw, th = 180, 320; cols = 10
for s in range(0, len(fs), per):
    chunk = fs[s:s + per]; rows = (len(chunk) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * tw, rows * th), (20, 20, 20))
    for k, p in enumerate(chunk):
        im = Image.open(p).convert('RGB').resize((tw, th))
        d = ImageDraw.Draw(im); n = int(os.path.basename(p)[2:6])
        d.text((5, 3), f'{n} {(n - 1) / 30:.2f}s', font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        sheet.paste(im, ((k % cols) * tw, (k // cols) * th))
    sheet.save(f'{out}/sheet_{s // per + 1:02d}.jpg', quality=85)
print('sheets', (len(fs) + per - 1) // per)
