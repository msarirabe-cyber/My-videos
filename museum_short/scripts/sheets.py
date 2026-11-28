"""contact sheets: python3 sheets.py FRAMES_DIR OUT_DIR  (30 frames per sheet, 6x5, frame numbers)
also flags mostly-black / mostly-uniform (floor or wall only) frames -> sheets/pixel_checks.txt"""
import sys, os, glob
from PIL import Image, ImageDraw
import numpy as np
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
fs = sorted(glob.glob(os.path.join(src, 'f_*.png')))
flags = []
for k in range(0, len(fs), 30):
    chunk = fs[k:k + 30]; W, H = 180, 320
    sheet = Image.new('RGB', (W * 6, H * 5), 'black'); d = ImageDraw.Draw(sheet)
    for i, p in enumerate(chunk):
        im = Image.open(p).convert('RGB')
        a = np.asarray(im.resize((90, 160))).astype(float)
        fr = int(os.path.basename(p)[2:6])
        if a.mean() < 18: flags.append(f'{fr} mostly black')
        if a.std() < 9: flags.append(f'{fr} nearly uniform (empty floor/wall?)')
        sheet.paste(im.resize((W, H)), ((i % 6) * W, (i // 6) * H))
        d.rectangle(((i % 6) * W, (i // 6) * H, (i % 6) * W + 44, (i // 6) * H + 16), fill=(0, 0, 0))
        d.text(((i % 6) * W + 3, (i // 6) * H + 2), str(fr), fill=(255, 255, 0))
    sheet.save(os.path.join(out, f'sheet_{k // 30 + 1:02d}.jpg'), quality=85)
open(os.path.join(out, 'pixel_checks.txt'), 'w').write('\n'.join(flags) + '\n')
print('sheets', (len(fs) + 29) // 30, 'pixel flags', len(flags))
