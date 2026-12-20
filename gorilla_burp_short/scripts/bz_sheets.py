"""contact sheets for the frame-by-frame check: 30 frames per sheet (6x5), 180x320 each, frame number + time on each."""
import sys, os
from PIL import Image, ImageDraw, ImageFont
FR = os.environ.get('FR', '/mnt/project-files/gorilla_burp_short/frames')
OUT = '/tmp/work/burp/post/sheets'
a, b = int(sys.argv[1]), int(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 16)
for s in range(a, b + 1, 30):
    sh = Image.new('RGB', (6 * 180, 5 * 320)); d = ImageDraw.Draw(sh)
    for i, f in enumerate(range(s, min(s + 30, b + 1))):
        p = f'{FR}/f{f:04d}.png'
        if not os.path.exists(p): continue
        im = Image.open(p).resize((180, 320)); x, y = (i % 6) * 180, (i // 6) * 320
        sh.paste(im, (x, y)); d.rectangle((x, y, x + 92, y + 20), fill=(0, 0, 0)); d.text((x + 3, y + 1), f'{f} {(f-1)/24:.2f}s', font=F, fill=(255, 255, 0))
    sh.save(f'{OUT}/sheet_{s:04d}.png')
