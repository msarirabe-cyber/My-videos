"""montage: python sheet.py out.png cols img1 img2 ... (labels = file names)"""
import sys
from PIL import Image, ImageDraw
out, cols = sys.argv[1], int(sys.argv[2]); fs = sys.argv[3:]
ims = [Image.open(f).convert('RGB') for f in fs]
w = max(i.width for i in ims); h = max(i.height for i in ims)
rows = (len(ims) + cols - 1) // cols
S = Image.new('RGB', (w * cols, h * rows), (20, 20, 20))
d = ImageDraw.Draw(S)
for k, (im, f) in enumerate(zip(ims, fs)):
    x, y = (k % cols) * w, (k // cols) * h
    S.paste(im, (x, y)); d.text((x + 6, y + 6), f.split('/')[-1][:-4], fill=(255, 255, 0))
S.save(out)
