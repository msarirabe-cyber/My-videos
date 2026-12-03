"""Second pass after blank_signs.py: removes window posters with flags, lettering strips and graffiti
(no text, no flags on screen). Problem shop fronts get the clean window area of another shop; every
window area then gets a stronger blur. Run once: python3 clean_windows.py  (edits blank_signs/ in place)."""
import os, numpy as np
from PIL import Image, ImageFilter
D = os.path.dirname(os.path.abspath(__file__)) + '/blank_signs/'
BAND = {'Shops_11': 0.5, 'Shops_12': 0.46, 'Shops': 0.42, 'Shops_04': 0.42}
SWAP = {'10': '13', '26': '17', '29': '12', '21': '27', '24': '09', '06': '02', '30': '05', '31': '01',
        '28': '03', '25': '15', '19': '18', '20': '11', '22': '14', '23': '17', '16': '13', '08': '09', '07': '05'}
def name(k): return f'Shops_{k}' if k else 'Shops'
def load(k):
    im = Image.open(D + name(k) + '_baseColor.jpg').convert('RGB'); a = np.array(im)
    y0 = int(a.shape[0] * (1 - BAND.get(name(k), 0.37))); return a, y0
for dst, src in SWAP.items():
    a, y0 = load(dst); b, z0 = load(src)
    top = Image.fromarray(b[:z0]).resize((a.shape[1], y0), Image.BILINEAR)
    a[:y0] = np.array(top); Image.fromarray(a).save(D + name(dst) + '_baseColor.jpg', quality=92)
for f in sorted(os.listdir(D)):
    k = f.replace('_baseColor.jpg', '')
    a = np.array(Image.open(D + f).convert('RGB')); y0 = int(a.shape[0] * (1 - BAND.get(k, 0.37)))
    top = Image.fromarray(a[:y0]).filter(ImageFilter.GaussianBlur(radius=a.shape[1] / 70))
    a[:y0] = np.array(top); Image.fromarray(a).save(D + f, quality=92); print(f)
