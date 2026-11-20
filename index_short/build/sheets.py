"""contact sheets: ~30 frames per sheet with frame numbers (CLAUDE.md 8)
    python3 sheets.py <frame dir> <out dir> [first] [last]"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
fr = sorted(int(f[1:5]) for f in os.listdir(src) if f.startswith('f') and f.endswith('.png'))
a = int(sys.argv[3]) if len(sys.argv) > 3 else fr[0]
b = int(sys.argv[4]) if len(sys.argv) > 4 else fr[-1]
fr = [f for f in fr if a <= f <= b]
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 16)
W, H, cols = 180, 320, 10
for k in range(0, len(fr), 30):
    chunk = fr[k:k + 30]
    sh = Image.new('RGB', (W * cols, H * 3), (0, 0, 0)); d = ImageDraw.Draw(sh)
    for i, f in enumerate(chunk):
        im = Image.open(os.path.join(src, f'f{f:04d}.png')).convert('RGB').resize((W, H))
        sh.paste(im, (W * (i % cols), H * (i // cols)))
        d.text((W * (i % cols) + 4, H * (i // cols) + 3), f'{f} {(f - 1) / 30:.2f}s', font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    sh.save(os.path.join(out, f'sheet_{chunk[0]:04d}.jpg'), quality=82)
print(len(range(0, len(fr), 30)), 'sheets')
