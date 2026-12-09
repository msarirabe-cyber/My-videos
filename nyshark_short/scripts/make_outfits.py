"""Outfit textures (variants) for nyshark:
 - psx_male_02/faces_newyorker/: brown jacket -> white shirt with a red heart + little skyline (generic look-alike, no letters)
 - psx_soviet_schoolgirl/faces_suit/: dark dress -> dark charcoal suit (blond man)
Applied identically to every face texture so the face switch keeps the outfit."""
import os, sys, numpy as np
from PIL import Image, ImageDraw
P = '/home/user/My-videos/assets/characters/psx/'

def heart_skyline(size=256):
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    s = size; red = (200, 22, 38, 255)
    # heart: two circles + triangle
    r = s * 0.26
    d.ellipse([s*0.5-2*r+s*0.02, s*0.12, s*0.5+s*0.02, s*0.12+2*r], fill=red)
    d.ellipse([s*0.5-s*0.02, s*0.12, s*0.5+2*r-s*0.02, s*0.12+2*r], fill=red)
    d.polygon([(s*0.5-2*r+s*0.03, s*0.12+r*1.25), (s*0.5+2*r-s*0.03, s*0.12+r*1.25), (s*0.5, s*0.93)], fill=red)
    # skyline (white) inside the heart
    w = (250, 250, 250, 255); base = s * 0.62
    blds = [(0.26,0.50),(0.31,0.44),(0.37,0.40),(0.43,0.47),(0.555,0.43),(0.61,0.38),(0.67,0.46),(0.72,0.50)]
    for i,(x,top) in enumerate(blds):
        d.rectangle([s*x, s*top, s*x+s*0.05, base], fill=w)
    # tall spire tower in the middle
    d.rectangle([s*0.48, s*0.30, s*0.535, base], fill=w); d.rectangle([s*0.495, s*0.24, s*0.52, s*0.30], fill=w)
    d.line([s*0.5075, s*0.16, s*0.5075, s*0.24], fill=w, width=max(1, int(s*0.012)))
    d.rectangle([s*0.25, base, s*0.77, base + s*0.025], fill=w)
    return im

def i_heart_ny(W=576, H=384):
    """owner 2026-12-09: the tee says I (heart) NEW YORK - plain bold sans font + a red heart (not the official logo artwork)."""
    from PIL import ImageFont
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 190)
    f2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 104)
    blk = (20, 20, 22, 255); red = (205, 20, 36, 255)
    d.text((70, 0), 'I', font=f1, fill=blk)
    hx, hy, r = 250, 40, 62      # heart
    d.ellipse([hx, hy, hx + 2 * r, hy + 2 * r], fill=red); d.ellipse([hx + 2 * r - 20, hy, hx + 4 * r - 20, hy + 2 * r], fill=red)
    d.polygon([(hx + 4, hy + r + 22), (hx + 4 * r - 24, hy + r + 22), (hx + 2 * r - 10, hy + 2 * r + 95)], fill=red)
    tw = d.textlength('NEW YORK', font=f2); d.text(((W - tw) / 2, 250), 'NEW YORK', font=f2, fill=blk)
    return im

def newyorker(src, dst):
    """keep his own brown jacket (open front); the white tee under it gets the I (heart) NEW YORK print on the chest."""
    out = Image.open(src).convert('RGB')
    pr = i_heart_ny().resize((72, 48), Image.LANCZOS)
    out.paste(pr, (220 - 36, 318), pr)
    out.save(dst)

def suit(src, dst):
    a = np.array(Image.open(src).convert('RGB')).astype(np.float32)
    lum = a.mean(2); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    dark = (lum < 95) & (r > b * 0.9) & (r - g > 4)          # maroon/brown dress
    teal = (lum < 110) & (b > r + 8)                         # dark teal parts
    m = dark | teal
    sh = np.clip(lum / max(1.0, np.median(lum[m])), 0.6, 1.4)
    col = np.stack([40 * sh, 44 * sh, 56 * sh], 2)           # charcoal navy suit
    a[m] = col[m]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(dst)

if __name__ == '__main__':
    for char, var, fn in (('psx_male_02', 'newyorker', newyorker), ('psx_soviet_schoolgirl', 'suit', suit)):
        sd = P + char + '/faces/'; dd = P + char + '/faces_' + var + '/'; os.makedirs(dd, exist_ok=True)
        for f in sorted(os.listdir(sd)):
            if f.startswith('face_') and f.endswith('.png'): fn(sd + f, dd + f)
        print(char, var, len(os.listdir(dd)))
    i_heart_ny().save('/tmp/claude-0/x/r/ihny.png')
