"""contact sheets from test_six_clips.py output (needs Pillow)
    python3 make_sheets.py <render dir> <out dir>"""
import sys, os, glob, re
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
tests = sorted({re.match(r'(.+?)_(mr_man|cool_man)_\d+\.png', os.path.basename(p)).group(1) for p in glob.glob(src + '/*_???.png')})
for t in tests:
    rows = []
    for ch in ('mr_man', 'cool_man'):
        fs = sorted(glob.glob(f'{src}/{t}_{ch}_???.png'))
        rows.append((ch, [Image.open(f).convert('RGB') for f in fs], [int(f[-7:-4]) for f in fs]))
    w, h = rows[0][1][0].size
    sheet = Image.new('RGB', (w * 4, h * 2 + 40), (20, 20, 24))
    d = ImageDraw.Draw(sheet)
    d.text((10, 8), f'{t}  -  top: Mr Man Walking   bottom: Cool Man', font=font, fill=(255, 255, 255))
    for r, (ch, ims, frs) in enumerate(rows):
        for c, (im, fr) in enumerate(zip(ims, frs)):
            sheet.paste(im, (c * w, 40 + r * h))
            d.text((c * w + 6, 40 + r * h + 4), f'f{fr + 1}  {fr / 30:.1f}s', font=small, fill=(255, 255, 0))
    sheet.save(f'{out}/{t}.jpg', quality=85)
    print(f'{out}/{t}.jpg')
