"""Recolour the MakeHuman community garment/hair textures for the old woman (plain Python + PIL/numpy).
Keeps the fabric/strand detail (local luminance), replaces the colour, removes logos, embroidery and the
purple streaks of the hair texture. Run once:
    ~/bpyenv/bin/python recolor_old_woman.py <mpfb data dir> <out textures dir>"""
import sys, os, numpy as np
from PIL import Image, ImageFilter

D, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)


def load(p):
    im = Image.open(p).convert('RGBA')
    a = np.asarray(im).astype(np.float32) / 255.0
    return a[..., :3], a[..., 3]


def lum(a):
    return a @ np.array([0.299, 0.587, 0.114], np.float32)


def blur(x, r):
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(x.astype(np.float32), r)


def save(rgb, alpha, name, size=None):
    a = np.concatenate([np.clip(rgb, 0, 1), alpha[..., None]], -1)
    im = Image.fromarray((a * 255).astype(np.uint8), 'RGBA')
    if size:
        im = im.resize((size, size), Image.LANCZOS)
    im.save(os.path.join(OUT, name), optimize=True)
    print("saved", name)


def detail(L, mask, big=24, lo=0.6, hi=1.4, gamma=1.0):
    """local luminance detail around 1.0 (weave, knit, folds), normalised inside mask"""
    m = mask.astype(np.float32)
    num = blur(L * m, big); den = blur(m, big) + 1e-4
    d = L / (num / den + 1e-4)
    return np.clip(d, lo, hi) ** gamma


def sat(a):
    mx, mn = a.max(-1), a.min(-1)
    return (mx - mn) / (mx + 1e-4)


C = os.path.join(D, "clothes")
# 1 cardigan-style knit: rust -> dusty rose / mauve
a, al = load(f"{C}/mindfront_knitted_sweater_02/Knitted_Sweater_02.png")
bg = (a[..., 0] > 0.8) & (a[..., 1] > 0.3) & (a[..., 2] < 0.15)          # orange UV background
L = lum(a); m = ~bg
rgb = detail(L, m, 20, 0.55, 1.5)[..., None] * np.array([0.42, 0.25, 0.27])
rgb[bg] = (0.42, 0.25, 0.27)
save(rgb, al, "ow_sweater_diffuse.png", 2048)

# 2 midi skirt: grey -> soft charcoal-blue wool
a, al = load(f"{C}/elvs_gored_midi_skirt/goredskirttex1.png")
L = lum(a); m = L > 0.03
rgb = detail(L, m, 16, 0.7, 1.3)[..., None] * np.array([0.13, 0.15, 0.20])
save(rgb, al, "ow_skirt_diffuse.png", 2048)

# 3 flats: leopard -> plain dark brown leather (heavy blur removes the print, a little grain stays)
a, al = load(f"{C}/toigo_flats/Shoe.png")
L = blur(lum(a), 10)
rgb = detail(L, L > 0.0, 30, 0.85, 1.15)[..., None] * np.array([0.09, 0.055, 0.035])
save(rgb, al, "ow_flats_diffuse.png", 1024)

# 4 high-neck knit (cream) -> soft lavender
a, al = load(f"{C}/mindfront_knitted_sweater_01/Knitted_Sweater_01.png")
bg = (a[..., 0] > 0.8) & (a[..., 1] > 0.3) & (a[..., 2] < 0.15)
L = lum(a); m = ~bg
rgb = detail(L, m, 20, 0.6, 1.4)[..., None] * np.array([0.50, 0.45, 0.56])
rgb[bg] = (0.50, 0.45, 0.56)
save(rgb, al, "ow_knit_diffuse.png", 2048)

# 5 slacks: denim with embroidered flowers -> plain beige/taupe slacks (flowers in-painted)
a, al = load(f"{C}/mindfront_female_trousers_1/F_Trousers_01.png")
bg = (a[..., 0] > 0.8) & (a[..., 1] > 0.3) & (a[..., 2] < 0.15)
L = lum(a)
flower = (sat(a) > 0.45) & ~bg & ~((a[..., 2] > a[..., 0]) & (a[..., 2] > a[..., 1]))
flower = np.asarray(Image.fromarray((flower * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9))) > 0
good = (~flower & ~bg).astype(np.float32)
Lfill = blur(L * good, 12) / (blur(good, 12) + 1e-4)
L = np.where(flower, Lfill, L)
L = blur(L, 3.0)
rgb = detail(L, ~bg, 30, 0.9, 1.1)[..., None] * np.array([0.42, 0.37, 0.30])
rgb[bg] = (0.42, 0.37, 0.30)
save(rgb, al, "ow_slacks_diffuse.png", 2048)

# 6 oxford shoes: keep black leather, socks -> light beige knee-high hosiery look
a, al = load(f"{C}/mindfront_shoes_oxford_female/Shoes_Oxford.png")
L = lum(a)
sock = L > 0.6
rgb = a.copy()
rgb[sock] = (L[sock][:, None] * np.array([0.80, 0.70, 0.62]))
rgb[~sock] = (np.clip(L[~sock], 0, 1)[:, None] * np.array([1.0, 0.92, 0.85]))
save(rgb, al, "ow_oxford_diffuse.png", 2048)

# 7 suit -> camel wool coat + dark brown skirt (jacket pieces lighter in the texture than the skirt)
a, al = load(f"{C}/toigo_female_suit/MHSuitsFem-diff.png")
L = lum(a)
h, w = L.shape
yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
cloth = (L > 0.08) & (L < 0.45) & (sat(a) < 0.25)
coat = detail(L, cloth, 24, 0.75, 1.3)[..., None] * np.array([0.46, 0.33, 0.20])
rgb = a.copy()
rgb[cloth] = coat[cloth]
# skirt pieces (lower-middle column of the atlas) a darker brown-grey
skirt = cloth & (xx > 0.4) & (xx < 0.62) & (yy > 0.42)
rgb[skirt] = (detail(L, cloth, 24, 0.75, 1.3)[..., None] * np.array([0.16, 0.13, 0.11]))[skirt]
save(rgb, al, "ow_coat_diffuse.png", 2048)

# 8 ankle boots: grey -> dark brown suede
a, al = load(f"{C}/toigo_ankle_boots_female/BootsAnkle.png")
L = lum(a)
rgb = detail(L, L > 0.05, 20, 0.8, 1.2)[..., None] * np.array([0.12, 0.075, 0.045])
save(rgb, al, "ow_boots_diffuse.png", 1024)

# 9 hair: elvs_50s_updo (brown) -> silver-grey with white/dark strand variation (alpha kept)
a, al = load(f"{D}/hair/elvs_50s_updo/patsytex1_fixed.png")   # original PNG has a chunk PIL rejects: re-saved with Blender
L = lum(a)
n = L / (np.percentile(L[al > 0.5], 85) + 1e-4)
grey = np.clip(0.15 + 0.95 * n ** 1.4, 0, 1.2)[..., None] * np.array([0.60, 0.59, 0.58])
save(grey, al, "ow_hair_diffuse.png", 1024)
