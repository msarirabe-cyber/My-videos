"""montage PNGs into a labelled grid: python3 sheet.py out.png cols label1=path1 label2=path2 ..."""
import sys
from PIL import Image, ImageDraw, ImageFont
out, cols = sys.argv[1], int(sys.argv[2])
items = [a.split("=", 1) for a in sys.argv[3:]]
ims = [(l, Image.open(p).convert("RGB")) for l, p in items]
w, h = ims[0][1].size
lab = 34
rows = (len(ims) + cols - 1) // cols
S = Image.new("RGB", (w * cols, (h + lab) * rows), (20, 20, 22))
try:
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
except Exception:
    f = ImageFont.load_default()
d = ImageDraw.Draw(S)
for i, (l, im) in enumerate(ims):
    x, y = (i % cols) * w, (i // cols) * (h + lab)
    S.paste(im.resize((w, h)), (x, y))
    d.text((x + 10, y + h + 5), l, fill=(235, 235, 235), font=f)
S.save(out)
