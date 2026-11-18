"""contact sheets: 30 frames per sheet (6 x 5), frame number + time on each. usage: python sued_sheets.py FRAMEDIR OUTDIR FIRST LAST"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
D, O = sys.argv[1], sys.argv[2]; a, b = int(sys.argv[3]), int(sys.argv[4]); os.makedirs(O, exist_ok=True)
f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', 22)
tw, th = 240, 427
for s in range(a, b + 1, 30):
    sheet = Image.new('RGB', (tw * 6, th * 5), (20, 20, 20)); d = ImageDraw.Draw(sheet)
    for k in range(30):
        g = s + k
        if g > b: break
        p = os.path.join(D, f'c{g:04d}.jpg')
        if not os.path.exists(p): continue
        im = Image.open(p).resize((tw, th)); x, y = (k % 6) * tw, (k // 6) * th
        sheet.paste(im, (x, y)); d.rectangle((x, y, x + 120, y + 28), fill=(0, 0, 0)); d.text((x + 4, y + 2), f'{g} {(g - 1) / 30:.2f}s', font=f, fill=(255, 230, 0))
    sheet.save(os.path.join(O, f'sheet_{s:04d}.jpg'), quality=85)
print('sheets', O)
