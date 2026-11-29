"""Recolour the MakeHuman CC0 outfit textures for friend_man (plain Python + PIL/numpy, run once).
casual : male_casualsuit06 -> solid deep-burgundy tee (MakeHuman logo removed), mid-blue jeans
shirt  : male_casualsuit03 -> plain light-blue button shirt (stripes removed), khaki chinos (denim wash removed)
jacket : male_casualsuit05 -> tan/olive canvas jacket, plain off-white shirt under it, dark indigo jeans
All 'www.makehuman.org' corner marks blanked.
    python3 recolor_friend.py <mpfb data dir> <out textures dir>"""
import sys, numpy as np
from PIL import Image, ImageFilter

D, OUT = sys.argv[1], sys.argv[2]


def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255.0


def lum(a):
    return a @ np.array([0.299, 0.587, 0.114], np.float32)


def blur(x, r):
    im = Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255


def save(a, p):
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(p)


def grid(a):
    H, W = a.shape[:2]
    return np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]


def shade(L, mask, r=5, lo=0.72, hi=1.22):
    """fold shading from blurred luminance, normalised over the mask"""
    Lb = blur(L, r)
    ref = Lb[mask].mean() + 1e-6
    return np.clip(Lb / ref, lo, hi)[..., None]


# ---------------- casual: male_casualsuit06 (tee top, jeans bottom)
a = load(f"{D}/clothes/male_casualsuit06/male_casualsuit06_diffuse.png")
yy, xx = grid(a)
L = lum(a)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
jeans = (b > r + 0.05) & (yy > 0.4)
tee = (yy < 0.43) & ~jeans
logo = tee & ((r - b) > 0.08)                     # orange logo
# fold shading of the tee without the logo: fill logo pixels with the local mean of non-logo pixels
Lf = L.copy()
m = (~logo).astype(np.float32)
num = blur(Lf * m, 12); den = blur(m, 12) + 1e-4
Lf[logo] = (num / den)[logo]
out = np.zeros_like(a)
# flat colour x faint fabric detail; the logo band (top of the atlas) gets no detail at all
fine_t = np.clip(Lf / (blur(Lf, 3) + 1e-3), 0.94, 1.06)[..., None]
fine_t[(yy < 0.25) & (xx > 0.05) & (xx < 0.95)] = 1.0
out[:] = fine_t * np.array([0.26, 0.045, 0.06])        # deep burgundy
jl = np.clip(L / (L[jeans].mean() + 1e-6), 0.6, 1.45)[..., None]
out[jeans] = (jl * np.array([0.16, 0.24, 0.40]))[jeans]                       # mid-blue denim
out[(yy > 0.95) & (xx > 0.8)] = out[(yy > 0.9) & (yy < 0.93) & (xx > 0.8)].mean((0))   # logo corner
save(out, f"{OUT}/fm_casual_diffuse.png")

# ---------------- shirt: male_casualsuit03 (striped shirt + jeans)
a = load(f"{D}/clothes/male_casualsuit03/male_casualsuit03_diffuse.png")
yy, xx = grid(a)
L = lum(a); r, g, b = a[..., 0], a[..., 1], a[..., 2]
bg = a.max(-1) < 0.035
jeans = (b > r + 0.05) & ~bg
jeans |= ~bg & (blur(jeans.astype(np.float32), 10) > 0.35)   # labels/stitching inside the trouser pieces
jeans |= ~bg & (yy < 0.09) & (xx < 0.82)                      # waistband labels
shirt = ~jeans & ~bg
out = np.zeros_like(a)
# stripes removed: heavy blur of the luminance -> only folds remain
out[:] = shade(L, shirt, 9, 0.85, 1.12) * np.array([0.47, 0.60, 0.78])        # light-blue oxford
# chinos: wash pattern removed (heavy blur), seams kept faintly from the fine detail
fine = np.clip(L / (blur(L, 3) + 1e-3), 0.8, 1.2)[..., None]
out[jeans] = (fine * np.array([0.50, 0.40, 0.26]))[jeans]   # khaki (flat + fine seams)
# small buttons: keep them light
btn = shirt & (L > 0.55) & (blur(L, 2) > 0.5)
out[btn] = np.array([0.85, 0.84, 0.80])
out[bg] = 0
out[(yy > 0.95) & (xx > 0.75)] = 0
save(out, f"{OUT}/fm_shirt_diffuse.png")

# ---------------- jacket: male_casualsuit05 (jacket + striped inner shirt + jeans)
a = load(f"{D}/clothes/male_casualsuit05/male_casualsuit05_diffuse.png")
yy, xx = grid(a)
L = lum(a); r, g, b = a[..., 0], a[..., 1], a[..., 2]
bg = a.max(-1) < 0.035
jeans = (b > r + 0.06) & (b > 0.2) & ~bg
stripes = (r > g + 0.08) & ~bg & ~jeans
# inner-shirt pieces = connected regions with stripes: dilate the stripe mask
inner = blur(stripes.astype(np.float32), 6) > 0.12
inner &= ~bg & ~jeans
jacket = ~bg & ~jeans & ~inner
out = np.zeros_like(a)
out[:] = shade(L, jacket, 3, 0.7, 1.25) * np.array([0.30, 0.25, 0.14])        # tan/olive canvas
out[inner] = (shade(L, inner, 10, 0.88, 1.08) * np.array([0.80, 0.79, 0.74]))[inner]   # off-white shirt
jl = np.clip(L / (L[jeans].mean() + 1e-6), 0.55, 1.5)[..., None]
out[jeans] = (jl * np.array([0.07, 0.09, 0.16]))[jeans]                       # dark indigo
out[bg] = 0
out[(yy < 0.05) & (xx > 0.8)] = 0
save(out, f"{OUT}/fm_jacket_diffuse.png")
print("ok")

# ---------------- casual tee NORMAL map: flatten the embossed MakeHuman logo (it showed as relief on the sleeve/chest)
nd = np.asarray(Image.open(f"{D}/clothes/male_casualsuit06/male_casualsuit06_normal.png").convert('RGB')).astype(np.float32) / 255
a = load(f"{D}/clothes/male_casualsuit06/male_casualsuit06_diffuse.png")
yy, xx = grid(a)
L = lum(a)
logo = ((a[..., 0] - a[..., 2] > 0.08) | (L < 0.55)) & (yy < 0.25)
m = np.asarray(Image.fromarray((logo * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(15))
               .filter(ImageFilter.GaussianBlur(4))).astype(np.float32) / 255
nd = nd * (1 - m[..., None]) + np.array([0.5, 0.5, 1.0]) * m[..., None]
save(nd, f"{OUT}/male_casualsuit06_normal.png")
print("normal ok")
