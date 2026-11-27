"""IDIOT pop-up with red arrows at both thieves (first ~1.2 s): python overlay.py <framesdir>"""
import sys, json, os, math
from PIL import Image, ImageDraw, ImageFont
d = sys.argv[1]
heads = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'work', 'heads_s01.json')))
FONT = None
for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
    if os.path.exists(p):
        FONT = p
        break
LAST = 36


def arrow(dr, x0, y0, x1, y1, w, col=(230, 20, 20)):
    ang = math.atan2(y1 - y0, x1 - x0)
    hl = w * 3.2
    xs, ys = x1 - math.cos(ang) * hl, y1 - math.sin(ang) * hl
    for k, c in ((w + 6, (0, 0, 0)), (w, col)):
        dr.line((x0, y0, xs, ys), fill=c, width=k)
    pts = [(x1, y1), (xs + math.cos(ang + 1.57) * hl * 0.6, ys + math.sin(ang + 1.57) * hl * 0.6),
           (xs - math.cos(ang + 1.57) * hl * 0.6, ys - math.sin(ang + 1.57) * hl * 0.6)]
    dr.polygon(pts, fill=col, outline=(0, 0, 0))


for f in range(1, LAST + 4):
    p = f'{d}/f{f:04d}.png'
    if not os.path.exists(p):
        continue
    im = Image.open(p).convert('RGB')
    W, H = im.size
    if f <= LAST:
        k = min(1.0, f / 4.0)
        sc = 0.6 + 0.55 * k - 0.15 * max(0, k - 0.75) * 4 if f <= 4 else 1.0
    else:
        sc = max(0.0, 1 - (f - LAST) / 3)
    if sc <= 0.01:
        continue
    dr = ImageDraw.Draw(im)
    fs = int(H * 0.085 * sc)
    font = ImageFont.truetype(FONT, fs)
    txt = 'IDIOT'
    tw = dr.textlength(txt, font=font)
    x, y = (W - tw) / 2, H * 0.12
    dr.text((x, y), txt, font=font, fill=(255, 255, 255), stroke_width=max(2, fs // 9), stroke_fill=(200, 0, 0))
    hd = heads.get(str(f)) or heads[str(min(int(k) for k in heads))]
    for k, sx in (('t1', -1), ('t2', 1)):
        hx, hy = hd[k][0] * W, hd[k][1] * H
        tx, ty = hx, hy - H * 0.05
        x0, y0 = W / 2 + sx * W * 0.10, y + fs * 1.15
        x1 = x0 + (tx - x0) * sc
        y1 = y0 + (ty - y0) * sc
        arrow(dr, x0, y0, x1, y1, max(4, int(W * 0.012)))
    im.save(p)
print('overlay done')
