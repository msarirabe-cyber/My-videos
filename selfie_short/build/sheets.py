"""contact sheets: 30 frames per sheet (6x5), frame numbers on each. python3 sheets.py <frames_dir> <out_dir> [first last]"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
f0, f1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (1, 870)
os.makedirs(out, exist_ok=True)
F = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 22)
w, h = 180, 320
k = 0
for s in range(f0, f1 + 1, 30):
    W = Image.new('RGB', (6 * w, 5 * (h + 28)), 'white'); d = ImageDraw.Draw(W)
    for i, f in enumerate(range(s, min(s + 30, f1 + 1))):
        p = f'{src}/{f:04d}.png'
        if not os.path.exists(p): continue
        x, y = (i % 6) * w, (i // 6) * (h + 28)
        W.paste(Image.open(p).convert('RGB').resize((w, h)), (x, y + 28)); d.text((x + 4, y + 2), str(f), font=F, fill='black')
    k += 1
    W.save(f'{out}/sheet_{k:02d}_{s:04d}.jpg', quality=82)
print('sheets', k)
