"""contact.py FRAMES_DIR OUTPREFIX - sheets of 30 frames (6x5) with frame numbers"""
import sys, glob, os
from PIL import Image, ImageDraw, ImageFont
fs = sorted(glob.glob(os.path.join(sys.argv[1], 'f*.png')))
font = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf', 22)
for k in range(0, len(fs), 30):
    ims = fs[k:k + 30]
    w, h = 240, 427
    S = Image.new('RGB', (w * 6, h * 5), 'black')
    for i, f in enumerate(ims):
        im = Image.open(f).convert('RGB').resize((w, h))
        d = ImageDraw.Draw(im); n = int(os.path.basename(f)[1:5])
        d.text((6, 4), f'{n}  {(n - 1) / 30:.2f}s', font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        S.paste(im, ((i % 6) * w, (i // 6) * h))
    S.save(f'{sys.argv[2]}_{k // 30 + 1:02d}.jpg', quality=85)
print('sheets', (len(fs) + 29) // 30)
