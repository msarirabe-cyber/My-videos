"""contact sheets of the FINAL frames (360x640, 30 per sheet, frame numbers) from an assembled frame dir"""
import sys, os, glob
from PIL import Image, ImageDraw
d, out, f0, f1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
os.makedirs(out, exist_ok=True)
fr = list(range(f0, f1 + 1))
for k in range(0, len(fr), 30):
    chunk = fr[k:k + 30]; S = Image.new('RGB', (360 * 6, 640 * 5)); D = ImageDraw.Draw(S)
    for i, f in enumerate(chunk):
        p = f'{d}/f{f:04d}.png'
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert('RGB').resize((360, 640)); x, y = (i % 6) * 360, (i // 6) * 640
        S.paste(im, (x, y)); D.rectangle([x, y, x + 60, y + 20], fill=(0, 0, 0)); D.text((x + 4, y + 4), f'{f}  {(f-1)/30:.2f}s', fill=(255, 255, 0))
    S.save(f'{out}/sheet_{chunk[0]:04d}-{chunk[-1]:04d}.jpg', quality=82)
