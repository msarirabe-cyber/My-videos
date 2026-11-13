"""contact sheets: 30 frames per sheet (6 x 5), frame number + time on each. usage: reeser_sheets.py SRCDIR(comp frames cNNNN.jpg) OUTDIR FIRST LAST"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
SRC, OUT, FIRST, LAST = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
os.makedirs(OUT, exist_ok=True)
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
TW, TH, COLS, ROWS = 240, 427, 6, 5
g = FIRST; k = 0
while g <= LAST:
    sheet = Image.new('RGB', (TW * COLS, TH * ROWS), (20, 20, 20)); d = ImageDraw.Draw(sheet)
    for i in range(COLS * ROWS):
        if g > LAST: break
        fn = os.path.join(SRC, f'c{g:04d}.jpg')
        if os.path.exists(fn):
            im = Image.open(fn).convert('RGB').resize((TW, TH))
            sheet.paste(im, ((i % COLS) * TW, (i // COLS) * TH))
        x, y = (i % COLS) * TW + 4, (i // COLS) * TH + 4
        d.rectangle((x - 2, y - 2, x + 120, y + 26), fill=(0, 0, 0))
        d.text((x, y), f'{g} {(g - 1) / 30:.2f}s', font=F, fill=(255, 230, 0))
        g += 1
    k += 1
    sheet.save(os.path.join(OUT, f'sheet_{k:02d}.jpg'), quality=88)
print('SHEETS', k)
