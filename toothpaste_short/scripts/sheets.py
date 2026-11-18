"""Contact sheets: 30 frames per sheet (6x5) with frame numbers. usage: sheets.py frames_dir out_dir [scale]"""
import sys, os, glob
from PIL import Image, ImageDraw, ImageFont
src, dst = sys.argv[1], sys.argv[2]
sc = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
os.makedirs(dst, exist_ok=True)
fs = sorted(glob.glob(os.path.join(src, '*.png')))
F = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 22)
for s in range(0, len(fs), 30):
    group = fs[s:s + 30]
    w0, h0 = Image.open(group[0]).size
    w, h = int(w0 * sc), int(h0 * sc)
    sheet = Image.new('RGB', (w * 6, h * 5), (0, 0, 0))
    for i, f in enumerate(group):
        im = Image.open(f).convert('RGB').resize((w, h))
        d = ImageDraw.Draw(im); d.rectangle((0, 0, 70, 28), fill=(0, 0, 0)); d.text((4, 2), os.path.basename(f)[:-4], font=F, fill=(255, 255, 0))
        sheet.paste(im, ((i % 6) * w, (i // 6) * h))
    sheet.save(os.path.join(dst, f'sheet_{s:04d}.jpg'), quality=85)
print('sheets', (len(fs) + 29) // 30)
