"""side-by-side compare sheet: rows = (label, [image paths]); python3 montage.py out.png 'label:img1,img2,..' ..."""
import sys
from PIL import Image, ImageDraw, ImageFont
out = sys.argv[1]; rows = []
for r in sys.argv[2:]:
    lab, ims = r.split(':', 1); rows.append((lab, ims.split(',')))
ims = [[Image.open(p).convert('RGB') for p in r[1]] for r in rows]
w, h = ims[0][0].size; sc = float(__import__('os').environ.get('SCALE', '0.5'))
w, h = int(w * sc), int(h * sc)
ncol = max(len(r) for r in ims)
W = Image.new('RGB', (w * ncol, h * len(ims)), 'white'); d = ImageDraw.Draw(W)
try:
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26)
except Exception:
    f = ImageFont.load_default()
for i, (r, (lab, _)) in enumerate(zip(ims, rows)):
    for j, im in enumerate(r):
        W.paste(im.resize((w, h)), (j * w, i * h))
    d.text((10, i * h + 8), lab, fill='black', font=f)
W.save(out)
