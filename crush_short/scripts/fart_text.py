#!/usr/bin/env python3
"""PS1-style 'FART' label that follows the green puff (positions from outputs/puff_track.json, made by track.py).
Hidden while it climbs into the mouth (frames 259-312). usage: fart_text.py IN_FRAMES OUT_FRAMES"""
import sys, os, json, random, math
from PIL import Image, ImageDraw, ImageFont
IN, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__)); T = json.load(open(f'{HERE}/../outputs/puff_track.json'))
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; HIDE = (259, 312)
n = 0
for f in range(1, 493):
    src = f'{IN}/f_{min(f, 479):04d}.png'; im = Image.open(src).convert('RGB'); t = T.get(str(f)); show = bool(t) and not (HIDE[0] <= f <= HIDE[1]) and t[3] > 0 and -0.1 < t[0] < 1.1 and -0.1 < t[1] < 1.1
    if show:
        lo = im.resize((270, 480), Image.NEAREST); d = ImageDraw.Draw(lo); d.fontmode = '1'
        t0 = T.get(str(f - 2)) or t; t1 = T.get(str(f + 2)) or t; sp = ((t1[0] - t0[0]) ** 2 + ((t1[1] - t0[1]) * 1.8) ** 2) ** 0.5 * 270 / 4      # screen speed, px/frame at 270 wide
        amp = min(4.0, 0.6 + sp * 1.3); sz = 9; ft = ImageFont.truetype(FONT, sz); rnd = random.Random(f // 2)
        cx, cy = t[0] * 270 + rnd.choice((-1, 0, 1)), t[1] * 480 - 1
        adv = [d.textlength(c, font=ft) + 1.5 for c in 'FART']; x0 = cx - sum(adv) / 2
        for i, c in enumerate('FART'):
            y = int(cy - sz / 2 + round(amp * math.sin(f * 0.9 + i * 1.7))); x = int(x0 + sum(adv[:i]))
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)): d.text((x + dx, y + dy), c, font=ft, fill=(0, 0, 0))
            d.text((x, y), c, font=ft, fill=(255, 235, 40))
        im = lo.resize((540, 960), Image.NEAREST); n += 1
    im.save(f'{OUT}/f_{f:04d}.png')
print('labelled', n, 'frames')
