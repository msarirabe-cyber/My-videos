"""contact sheets: every frame at 360x640 small tiles (30 per sheet, frame numbers) -> outputs/contact_NN.jpg"""
import sys, os, glob
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
fs = sorted(glob.glob(f'{src}/f*.png')); TW, TH = 180, 320
for k in range(0, len(fs), 30):
    s = Image.new('RGB', (TW * 10, TH * 3), (0, 0, 0)); d = ImageDraw.Draw(s)
    for i, f in enumerate(fs[k:k + 30]):
        im = Image.open(f).convert('RGB').resize((TW, TH)); x, y = (i % 10) * TW, (i // 10) * TH; s.paste(im, (x, y))
        d.rectangle((x, y, x + 44, y + 14), fill=(0, 0, 0)); d.text((x + 2, y + 1), os.path.basename(f)[1:5], fill=(255, 255, 0))
    s.save(f'{out}/contact_{k // 30 + 1:02d}.jpg', quality=82)
print('sheets', (len(fs) + 29) // 30)
