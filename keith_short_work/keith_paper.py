"""1952-style front page texture (fictional paper). usage: python keith_paper.py OUT.png"""
import sys, random, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

OUT = sys.argv[1]
W, H = 2048, 2800
F = '/usr/share/fonts/truetype/dejavu/'
paper = Image.new('RGB', (W, H), (226, 216, 190))
# aged paper: blotches + fibre noise
rng = np.random.default_rng(4)
n = rng.normal(0, 1, (H // 8, W // 8)); n = np.array(Image.fromarray(((n - n.min()) / (n.max() - n.min()) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) / 255.0
base = np.array(paper).astype(np.float32) * (0.93 + 0.1 * n[..., None]) + rng.normal(0, 3.5, (H, W, 1))
yy, xx = np.mgrid[0:H, 0:W]; edge = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)) / 260.0
base *= (0.86 + 0.14 * np.clip(edge, 0, 1))[..., None]
paper = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
d = ImageDraw.Draw(paper)
ink = (28, 24, 20)
def font(name, size): return ImageFont.truetype(F + name, size)
# masthead
d.line((90, 120, W - 90, 120), fill=ink, width=4)
mf = font('DejaVuSerifCondensed-Bold.ttf', 150)
t = 'THE VALLEY COURIER'; w = d.textlength(t, font=mf); d.text(((W - w) / 2, 140), t, font=mf, fill=ink)
d.line((90, 330, W - 90, 330), fill=ink, width=3); d.line((90, 340, W - 90, 340), fill=ink, width=1)
sf = font('DejaVuSerif.ttf', 34)
d.text((100, 352), 'VOL. LXI  No. 288', font=sf, fill=ink)
t = 'WEDNESDAY, DECEMBER 17, 1952'; w = d.textlength(t, font=sf); d.text(((W - w) / 2, 352), t, font=sf, fill=ink)
t = 'FIVE CENTS'; w = d.textlength(t, font=sf); d.text((W - 100 - w, 352), t, font=sf, fill=ink)
d.line((90, 405, W - 90, 405), fill=ink, width=3)
# headline
hf = font('DejaVuSerifCondensed-Bold.ttf', 214)
t = 'BOY, 2, WALKED'; w = d.textlength(t, font=hf); d.text(((W - w) / 2, 430), t, font=hf, fill=ink)
t = '12 MILES'; w = d.textlength(t, font=hf); d.text(((W - w) / 2, 700), t, font=hf, fill=ink)
kf = font('DejaVuSerifCondensed-Bold.ttf', 70)
t = 'Found Alive in Snow After Night-Long Search'; w = d.textlength(t, font=kf); d.text(((W - w) / 2, 975), t, font=kf, fill=ink)
d.line((90, 1075, W - 90, 1075), fill=ink, width=2)
# photo (halftone of a snowy hillside with a tree line)
px, py, pw, ph = 100, 1110, 1110, 760
img = np.zeros((ph, pw)); yv = np.arange(ph)[:, None] / ph; xv = np.arange(pw)[None, :] / pw
img += 0.82 - 0.25 * yv
hill = 0.42 + 0.06 * np.sin(xv * 7) + 0.03 * np.sin(xv * 23)
img = np.where(yv < hill, 0.55 + 0.25 * yv, img)
for k in range(40):
    cx = rng.uniform(0, 1); top = hill[0, min(pw - 1, int(cx * pw))] - rng.uniform(0.12, 0.25)
    for j in range(ph):
        y_ = j / ph
        if top < y_ < hill[0, min(pw - 1, int(cx * pw))]:
            half = (y_ - top) * 0.12
            x0 = max(0, int((cx - half) * pw)); x1 = min(pw, int((cx + half) * pw)); img[j, x0:x1] = 0.12
img = np.clip(img + rng.normal(0, 0.04, img.shape), 0, 1)
ht = Image.new('L', (pw, ph), 255); hd = ImageDraw.Draw(ht); step = 9
for j in range(0, ph, step):
    for i in range(0, pw, step):
        r = (1 - img[j, i]) * step * 0.62
        if r > 0.4: hd.ellipse((i + step / 2 - r, j + step / 2 - r, i + step / 2 + r, j + step / 2 + r), fill=0)
paper.paste(Image.merge('RGB', [ht.point(lambda v: 28 + v * 198 / 255)] * 3), (px, py), ht.point(lambda v: 255 - v))
d.rectangle((px, py, px + pw, py + ph), outline=ink, width=3)
cf = font('DejaVuSerifCondensed-Italic.ttf', 34) if False else font('DejaVuSerif.ttf', 32)
d.text((px, py + ph + 14), 'The snowy hillside where searchers found the boy at dawn.', font=cf, fill=ink)
# body copy (fictional article)
bf = font('DejaVuSerifCondensed.ttf', 33)
story = ('A two-year-old boy who wandered away from his family\'s ranch on Monday afternoon was found alive at dawn on Tuesday, '
         'lying face down in the snow some twelve miles from home. Dozens of neighbours, ranch hands and volunteers searched the '
         'hills and timber through the night with lanterns and flashlights while the temperature fell well below freezing. '
         'Tiny footprints were discovered in the woods a few hours after dark, three miles from the barn where the child was last seen. '
         'At first light his father\'s party sighted a small shape on the slope above the creek. "He was cold as ice, but he opened '
         'his eyes," one searcher said. The boy was wrapped in coats and carried down to a waiting truck. Doctors at the county '
         'hospital said he was suffering from exposure but was expected to recover. How a child so young covered such a distance '
         'in one night, alone, in deep snow, remains a mystery to everyone who took part in the search. ') * 3
cols = [(1240, 1110, W - 100, 1880), (100, 1960, 680, H - 110), (735, 1960, 1315, H - 110), (1370, 1960, W - 100, H - 110)]
words = story.split(); wi = 0
for x0, y0, x1, y1 in cols:
    y = y0
    while y < y1 - 40 and wi < len(words):
        line = ''
        while wi < len(words) and d.textlength(line + words[wi] + ' ', font=bf) < (x1 - x0):
            line += words[wi] + ' '; wi += 1
        d.text((x0, y), line, font=bf, fill=ink); y += 44
for x0, y0, x1, y1 in cols[1:]:
    d.line((x1 + 27, y0, x1 + 27, y1), fill=ink, width=1)
d.line((90, 1935, W - 90, 1935), fill=ink, width=2)
# slight ink spread + print softness
paper = paper.filter(ImageFilter.GaussianBlur(0.7))
paper.save(OUT)
print('PAPER', OUT)
