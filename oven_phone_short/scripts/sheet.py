import sys, glob, os
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]; cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6
fs = sorted(glob.glob(d + '/f*.png'))
ims = [Image.open(f).convert('RGB') for f in fs]
w, h = ims[0].size; rows = (len(ims) + cols - 1) // cols
S = Image.new('RGB', (w * cols, h * rows), (0, 0, 0)); D = ImageDraw.Draw(S)
for i, (f, im) in enumerate(zip(fs, ims)):
    x, y = (i % cols) * w, (i // cols) * h; S.paste(im, (x, y))
    D.rectangle([x, y, x + 46, y + 16], fill=(0, 0, 0)); D.text((x + 3, y + 2), os.path.basename(f)[1:-4], fill=(255, 255, 0))
S.save(out, quality=85)
