import sys, glob, os
from PIL import Image, ImageDraw
d = sys.argv[1]; out = sys.argv[2]; cols = int(sys.argv[3]) if len(sys.argv) > 3 else 10
fs = sorted(glob.glob(d + '/f*.png')); ims = [Image.open(f) for f in fs]; w, h = ims[0].size
rows = (len(ims) + cols - 1) // cols; S = Image.new('RGB', (cols * w, rows * h))
for i, (f, im) in enumerate(zip(fs, ims)):
    S.paste(im, ((i % cols) * w, (i // cols) * h)); ImageDraw.Draw(S).text(((i % cols) * w + 4, (i // cols) * h + 4), os.path.basename(f)[1:5], fill=(255, 255, 0))
S.save(out, quality=88)
