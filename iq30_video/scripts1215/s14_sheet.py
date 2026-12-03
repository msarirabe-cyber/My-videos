"""contact sheets: python3 s14_sheet.py OUT_PREFIX DIR [DIR...] -> OUT_PREFIX_NN.jpg (30 frames/sheet, 320x180 cells, frame numbers)."""
import sys, glob, os
from PIL import Image, ImageDraw
pre = sys.argv[1]; fs = []
for d in sys.argv[2:]: fs += sorted(glob.glob(d + '/frames/*.png'))
for s in range(0, len(fs), 30):
    ch = fs[s:s + 30]; W = Image.new('RGB', (320 * 6, 180 * 5)); dr = ImageDraw.Draw(W)
    for i, f in enumerate(ch):
        x, y = (i % 6) * 320, (i // 6) * 180; W.paste(Image.open(f).convert('RGB').resize((320, 180)), (x, y))
        lab = f.split('/')[-3] + ':' + os.path.basename(f)[:4]; dr.rectangle((x, y, x + 78, y + 14), fill=(0, 0, 0)); dr.text((x + 2, y + 1), lab, fill=(255, 255, 0))
    W.save('%s_%02d.jpg' % (pre, s // 30 + 1), quality=82)
print(len(fs))
