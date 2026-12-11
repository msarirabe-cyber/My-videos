"""contact sheets of every frame: python3 contact.py FRAMES_DIR OUT_DIR [LAST]  (30 per sheet, 360x640 cells scaled to 180x320, frame numbers)"""
import sys, os
from PIL import Image, ImageDraw
IN, OUT = sys.argv[1], sys.argv[2]; LAST = int(sys.argv[3]) if len(sys.argv) > 3 else 318
os.makedirs(OUT, exist_ok=True)
for s0 in range(1, LAST + 1, 30):
    sh = Image.new('RGB', (180 * 6, 320 * 5), (0, 0, 0))
    for k, f in enumerate(range(s0, min(s0 + 30, LAST + 1))):
        p = f'{IN}/f{f:04d}.png'
        if not os.path.exists(p): continue
        im = Image.open(p).convert('RGB').resize((180, 320)); ImageDraw.Draw(im).text((4, 4), str(f), fill=(255, 255, 0))
        sh.paste(im, ((k % 6) * 180, (k // 6) * 320))
    sh.save(f'{OUT}/sheet_{s0:04d}.png')
