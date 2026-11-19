"""Contact sheets: 30 frames per sheet (6x5), frame number + shot on each.  python sheets.py FRAMES_ROOT OUT_DIR"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
root, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
SH = [('A1', 0, 44), ('A2', 45, 82), ('A3', 83, 110), ('B1', 111, 152), ('B2', 153, 180), ('B3', 181, 197), ('C1', 198, 250), ('C2', 251, 281), ('D', 282, 326)]
font = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 16)
def load(f):
    for k, a, b in SH:
        if a <= f <= b:
            if k == 'D':
                t = Image.open(f'{root}/D1/{f:04d}.png'); u = Image.open(f'{root}/D2/{f:04d}.png')
                im = Image.new('RGB', (t.width, t.height * 2)); im.paste(t, (0, 0)); im.paste(u, (0, t.height)); return im, k
            return Image.open(f'{root}/{k}/{f:04d}.png').convert('RGB'), k
cols, rows, w, h = 6, 5, 240, 427
for s0 in range(0, 327, 30):
    sheet = Image.new('RGB', (cols * w, rows * h), (30, 30, 30)); d = ImageDraw.Draw(sheet)
    for j, f in enumerate(range(s0, min(327, s0 + 30))):
        im, k = load(f); x, y = (j % cols) * w, (j // cols) * h
        sheet.paste(im.resize((w, h)), (x, y))
        d.text((x + 4, y + 3), f'{f} {k}', font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    sheet.save(f'{out}/sheet_{s0:03d}-{min(326, s0 + 29):03d}.png')
print('SHEETS_DONE')
