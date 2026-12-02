"""Frame-by-frame contact sheets: EVERY frame at 640x360 (16:9 version of the 360x640 rule), 30 per sheet,
frame number + scene time on each. usage: contact.py <frames_dir> <out_dir> [voice_words.txt]"""
import sys, os, glob
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
fs = sorted(glob.glob(os.path.join(src, 'f_*.png')))
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
cw, ch, cols = 640, 360, 5
for s in range(0, len(fs), 30):
    chunk = fs[s:s + 30]
    rows = (len(chunk) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cw, rows * ch), (0, 0, 0))
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(chunk):
        n = int(os.path.basename(f)[2:6])
        im = Image.open(f).convert('RGB').resize((cw, ch))
        x, y = (i % cols) * cw, (i // cols) * ch
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + 150, y + 24], fill=(0, 0, 0))
        d.text((x + 4, y + 2), 'f%d  %.2fs' % (n, (n - 1) / 30), fill=(255, 255, 0), font=F)
    sheet.save(os.path.join(out, 'sheet_%03d.jpg' % (s // 30 + 1)), quality=80)
print('SHEETS', (len(fs) + 29) // 30)
