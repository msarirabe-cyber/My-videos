"""contact sheets: ~30 frames per sheet with frame numbers (frame-by-frame check)"""
import sys, os, glob
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
sys.path.insert(0, os.path.dirname(__file__))
fr = sorted(set(int(os.path.basename(p)[1:5]) for p in glob.glob(f'{src}/f*.png')) | set(int(os.path.basename(p)[4:8]) for p in glob.glob(f'{src}/cctv*.png')))
W, H, C = 120, 213, 10
for s in range(0, len(fr), 30):
    chunk = fr[s:s + 30]; sheet = Image.new('RGB', (C * W, 3 * (H + 14)), 'white'); d = ImageDraw.Draw(sheet)
    for i, f in enumerate(chunk):
        p = f'{src}/f{f:04d}.png' if os.path.exists(f'{src}/f{f:04d}.png') else f'{src}/cctv{f:04d}.png'
        x, y = (i % C) * W, (i // C) * (H + 14)
        sheet.paste(Image.open(p).convert('RGB').resize((W, H)), (x, y + 14)); d.text((x + 2, y + 1), str(f), fill='black')
    sheet.save(f'{out}/sheet_{chunk[0]:04d}.jpg', quality=85)
print('sheets', len(range(0, len(fr), 30)))
