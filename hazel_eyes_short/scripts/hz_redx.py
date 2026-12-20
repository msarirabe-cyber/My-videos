"""draw the red X over the teen (one_in_a_million_short compose.red_x look): XPOS gives his crown and chin on screen
(normalised, y up). usage: python hz_redx.py IN.png OUT.png XPOS.json FRAME [SCALE]"""
import sys, json
from PIL import Image, ImageDraw


def red_x(im, pos, s=1.0):
    (ax, ay), (bx, by) = pos
    cx, cy = (ax + bx) / 2 * im.width, (1 - (ay + by) / 2) * im.height
    size = abs(ay - by) * im.height * 1.15
    if s <= 0: return im
    L = size * s / 2; w = max(8, int(size * s * 0.16))
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    segs = ((cx - L, cy - L, cx + L, cy + L), (cx - L, cy + L, cx + L, cy - L))
    for sg in segs: d.line(sg, fill=(0, 0, 0, 255), width=w + 12)
    for sg in segs: d.line(sg, fill=(230, 20, 25, 255), width=w)
    for (px, py) in ((cx - L, cy - L), (cx + L, cy + L), (cx - L, cy + L), (cx + L, cy - L)):
        d.ellipse((px - w / 2, py - w / 2, px + w / 2, py + w / 2), fill=(230, 20, 25, 255))
    return Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB')


if __name__ == '__main__':
    a = sys.argv[1:]; xp = json.load(open(a[2]))
    red_x(Image.open(a[0]), xp[str(a[3])], float(a[4]) if len(a) > 4 else 1.0).save(a[1])
