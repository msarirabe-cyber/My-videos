"""1951-style front page texture (fictional paper, fictional article). usage: python reeser_paper.py OUT.png"""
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
mf = font('DejaVuSerifCondensed-Bold.ttf', 132)
t = 'THE GULF COAST GAZETTE'; w = d.textlength(t, font=mf); d.text(((W - w) / 2, 140), t, font=mf, fill=ink)
d.line((90, 330, W - 90, 330), fill=ink, width=3); d.line((90, 340, W - 90, 340), fill=ink, width=1)
sf = font('DejaVuSerif.ttf', 34)
d.text((100, 352), 'VOL. LXVI  No. 183', font=sf, fill=ink)
t = 'TUESDAY, JULY 3, 1951'; w = d.textlength(t, font=sf); d.text(((W - w) / 2, 352), t, font=sf, fill=ink)
t = 'FIVE CENTS'; w = d.textlength(t, font=sf); d.text((W - 100 - w, 352), t, font=sf, fill=ink)
d.line((90, 405, W - 90, 405), fill=ink, width=3)
# headline
hf = font('DejaVuSerifCondensed-Bold.ttf', 214)
t = 'SPONTANEOUS'; w = d.textlength(t, font=hf); d.text(((W - w) / 2, 430), t, font=hf, fill=ink)
t = 'HUMAN COMBUSTION?'; hf2 = font('DejaVuSerifCondensed-Bold.ttf', 150); w = d.textlength(t, font=hf2); d.text(((W - w) / 2, 710), t, font=hf2, fill=ink)
kf = font('DejaVuSerifCondensed-Bold.ttf', 56)
t = 'Widow Found Burned in Chair; Room Around Her Barely Touched'; w = d.textlength(t, font=kf); d.text(((W - w) / 2, 975), t, font=kf, fill=ink)
d.line((90, 1075, W - 90, 1075), fill=ink, width=2)
# photo (halftone of a four-storey apartment block)
px, py, pw, ph = 100, 1110, 1110, 760
img = np.zeros((ph, pw)); yv = np.arange(ph)[:, None] / ph; xv = np.arange(pw)[None, :] / pw
img += 0.85 - 0.2 * yv
bx0, bx1, by0, by1 = 0.12, 0.88, 0.12, 0.86
blk = (xv > bx0) & (xv < bx1) & (yv > by0) & (yv < by1)
img = np.where(blk, 0.45 + 0.08 * np.sin(yv * 300), img)
for r in range(4):
    for c in range(6):
        wx0 = bx0 + 0.04 + c * 0.125; wy0 = by0 + 0.05 + r * 0.18
        win = (xv > wx0) & (xv < wx0 + 0.05) & (yv > wy0) & (yv < wy0 + 0.1)
        img = np.where(win, 0.1, img)
img = np.where(yv > by1, 0.62, img)
img = np.clip(img + rng.normal(0, 0.04, img.shape), 0, 1)
ht = Image.new('L', (pw, ph), 255); hd = ImageDraw.Draw(ht); step = 9
for j in range(0, ph, step):
    for i in range(0, pw, step):
        r = (1 - img[j, i]) * step * 0.62
        if r > 0.4: hd.ellipse((i + step / 2 - r, j + step / 2 - r, i + step / 2 + r, j + step / 2 + r), fill=0)
paper.paste(Image.merge('RGB', [ht.point(lambda v: 28 + v * 198 / 255)] * 3), (px, py), ht.point(lambda v: 255 - v))
d.rectangle((px, py, px + pw, py + ph), outline=ink, width=3)
cf = font('DejaVuSerifCondensed-Italic.ttf', 34) if False else font('DejaVuSerif.ttf', 32)
d.text((px, py + ph + 14), 'The apartment building where the woman lived alone.', font=cf, fill=ink)
# body copy (fictional article)
bf = font('DejaVuSerifCondensed.ttf', 33)
story = ('A widow who lived alone in a small apartment was found dead on Monday morning after her landlady came to her door with a telegram and '
         'found the metal doorknob too hot to touch. Inside, the woman\'s armchair had burned down to its springs, and almost nothing of her remained '
         'except one foot, still in a black satin slipper. Yet the room around the chair was barely touched: the curtains, the pictures and the sofa '
         'were clean, though a plastic tumbler on a shelf had softened and bent in the heat. Firemen said they had never seen anything like it. '
         'Investigators are studying the remains, and some have already asked whether the fire could have started inside the body itself. '
         'Officials say the cause of the fire has not yet been determined. ') * 3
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
