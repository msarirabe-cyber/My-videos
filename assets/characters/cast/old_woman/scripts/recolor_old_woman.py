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

# 2 pencil skirt: vintage cloth -> soft charcoal-blue wool
a, al = load(f"{C}/elvs_pencil_skirt/clothtexturevintagelv.png")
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
L = blur(L, 10.0)          # plain wool look: only the big folds survive, no denim/camo pattern
rgb = detail(L, ~bg, 40, 0.93, 1.07)[..., None] * np.array([0.30, 0.27, 0.24])
rgb[bg] = (0.30, 0.27, 0.24)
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
cloth = (al > 0.5) & (L < 0.45) & (sat(a) < 0.25)          # every fabric piece incl. the dark lining / under-skirt
coat = detail(L, cloth, 24, 0.75, 1.3)[..., None] * np.array([0.46, 0.33, 0.20])
rgb = a.copy()
rgb[cloth] = coat[cloth]
# (one colour for every cloth piece: reads as a camel coat dress, no odd panels)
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

# 10 skin: the CC0 old_lightskinned_female texture has an orange/brown "eyeshadow" patch around the eyes. Pull every
# over-saturated orange-brown pixel back to the local skin colour (luminance kept): natural skin, no make-up look.
import colorsys
from scipy.ndimage import median_filter as _mf
a, al = load(f"{D}/skins/old_caucasian_female/old_lightskinned_female_diffuse.png")
mx, mn = a.max(-1), a.min(-1)
S = (mx - mn) / (mx + 1e-4)
r_, g_, b_ = a[..., 0], a[..., 1], a[..., 2]
hue = (np.degrees(np.arctan2(np.sqrt(3) * (g_ - b_), 2 * r_ - g_ - b_)) + 360) % 360
ref = np.stack([gaussian for gaussian in [blur(a[..., k], 40) for k in range(3)]], -1)
Sref = (ref.max(-1) - ref.min(-1)) / (ref.max(-1) + 1e-4)
skin_sat = np.median(S[(S > 0.05) & (S < 0.6)])
mask = (hue > 12) & (hue < 50) & (S > skin_sat * 1.25)
w = np.clip((S - skin_sat * 1.25) / (skin_sat * 0.6), 0, 1) * mask
w = blur(w, 4)
Lc = lum(a)[..., None]; Lr = lum(ref)[..., None]
target = ref * (Lc / (Lr + 1e-4)) * np.array([1.0, 1.0, 1.0])
base_skin = np.median(a[(S > 0.05) & (S < skin_sat * 1.1)], axis=0)
target = np.clip(base_skin * (Lc / (lum(base_skin[None, None, :]) + 1e-4)), 0, 1)
out = a * (1 - w[..., None]) + target * w[..., None]
save(out, al, "ow_skin_diffuse.png", 4096 if a.shape[0] >= 4096 else a.shape[0])

# 11 holiday cardigan (long, open front): grey-blue knit -> deep forest green (UV background + maker text painted over)
a, al = load(f"{C}/mindfront_cardigan_long_open_front/F_Cardigan_Long_Open_Front.png")
bg = (a[..., 0] > 0.6) & (a[..., 2] < 0.3)
L = lum(a); m = ~bg
rgb = detail(L, m, 20, 0.6, 1.4)[..., None] * np.array([0.085, 0.17, 0.11])
rgb[bg] = (0.085, 0.17, 0.11)
save(rgb, np.ones_like(al), "ow_cardigan_diffuse.png", 2048)

# 12 holiday long full skirt: floral print -> plain deep burgundy wool (print blurred away, big folds kept)
a, al = load(f"{C}/toigo_long_full_skirt/skirtFullLong.png")
L = blur(lum(a), 12)
rgb = detail(L, al > 0.5, 40, 0.92, 1.08)[..., None] * np.array([0.24, 0.055, 0.075])
save(rgb, al, "ow_longskirt_diffuse.png", 2048)
