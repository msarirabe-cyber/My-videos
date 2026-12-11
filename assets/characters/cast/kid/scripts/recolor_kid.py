"""Recolour the MakeHuman CC0 outfit textures for the kid (plain Python + PIL/numpy). No logos, no text, no stripes.
  tee_jeans    : male_casualsuit04   -> plain red tee (logo + trims removed), jeans a bit darker
  hoodie_jeans : male_casualsuit02   -> plain heather-green sweatshirt (logo + trims removed), jeans a bit darker
  school       : male_casualsuit03   -> plain light-blue school shirt (stripes removed), navy school trousers
python recolor_kid.py <mpfb data dir> <out textures dir>"""
import sys, numpy as np
from PIL import Image, ImageFilter
D, OUT = sys.argv[1], sys.argv[2]


def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255.0


def lum(a):
    return a @ np.array([0.299, 0.587, 0.114], np.float32)


def blur(x, r):
    return np.asarray(Image.fromarray(np.clip(x * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255


def save(a, p):
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(p)


def fabric(L, mask, rgb, fine=0.06, rad=18):
    """plain fabric: very soft fold shading + clipped fine weave, logos/trims already painted out of L"""
    ref = np.median(L[mask])
    Lm = np.where(mask, L, ref)
    low = blur(Lm, rad)
    hp = np.clip(Lm - blur(Lm, 2), -fine, fine)
    shade = np.clip(low / ref, 0.8, 1.15) + hp * 2.0
    return shade[..., None] * np.array(rgb, np.float32)


def mask(suit):
    """garment_masks.py output: True = bottoms (dilated 6 px so seams are covered)"""
    m = np.asarray(Image.open(f"{OUT}/{suit}_mask.png").convert('L')).astype(np.float32) / 255
    return blur(m, 4) > 0.2


def paint_out(a, bad, good):
    """replace bad pixels by the median colour of good pixels (before shading)"""
    a = a.copy()
    a[bad] = np.median(a[good], axis=0)
    return a


# ---------- tee + jeans (male_casualsuit04: logo tee + jeans) -> plain red tee, jeans a little darker
a = load(f"{D}/clothes/male_casualsuit04/male_casualsuit04_diffuse.png")
H, W, _ = a.shape
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
r, g, b = a[..., 0], a[..., 1], a[..., 2]
den = mask("male_casualsuit04")
top = ~den
plain = (b > r + 0.2) & (r < 0.35) & (b < 0.75)
a2 = paint_out(a, top & ~plain, top & plain)
L = lum(a2)
out = a.copy()
t = fabric(L, top, (0.56, 0.085, 0.07))
out[top] = t[top]
out[den] = out[den] * np.array([0.82, 0.85, 0.92])
out[(yy > 0.95) & (xx > 0.75)] = out[(yy > 0.9) & (yy < 0.94) & (xx > 0.75)].mean(0)
save(out, f"{OUT}/kid_tee_jeans_diffuse.png")

# ---------- sweatshirt + jeans
a = load(f"{D}/clothes/male_casualsuit02/male_casualsuit02_diffuse.png")
H, W, _ = a.shape
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
r, g, b = a[..., 0], a[..., 1], a[..., 2]
plain = (b > r + 0.2) & (r < 0.35) & (b < 0.75)
den = mask("male_casualsuit02")
top = ~den
trim = top & ~plain
a2 = paint_out(a, trim, top & plain)
L = lum(a2)
out = a.copy()
t = fabric(L, top, (0.12, 0.20, 0.13), fine=0.05)
out[top] = t[top]
jeans = den
out[jeans] = out[jeans] * np.array([0.82, 0.85, 0.92])
out[(yy > 0.95) & (xx > 0.75)] = out[(yy > 0.9) & (yy < 0.94) & (xx > 0.75)].mean(0)
save(out, f"{OUT}/kid_hoodie_jeans_diffuse.png")

# ---------- school shirt + trousers
a = load(f"{D}/clothes/male_casualsuit03/male_casualsuit03_diffuse.png")
H, W, _ = a.shape
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
r, g, b = a[..., 0], a[..., 1], a[..., 2]
L = lum(a)
bg = L < 0.03
jeans = blur(mask("male_casualsuit03").astype(np.float32), 8) > 0.08
shirt = ~jeans
# shirt: stripes -> one light blue; keep only very soft shading
Ls = np.where(shirt, 0.5, 0.5).astype(np.float32)
out = np.zeros_like(a)
sb = np.clip(blur(np.where(shirt, L, np.median(L[shirt])), 30) / np.median(L[shirt]), 0.92, 1.08)
out[shirt] = (sb[..., None] * np.array([0.55, 0.68, 0.86]))[shirt]
# trousers: navy, denim fades flattened
Lj = np.where(jeans, L, np.median(L[jeans]))
sj = np.clip(blur(Lj, 10) / np.median(L[jeans]), 0.85, 1.12) + np.clip(Lj - blur(Lj, 2), -0.04, 0.04)
out[jeans] = (sj[..., None] * np.array([0.07, 0.085, 0.16]))[jeans]
out[(yy > 0.95) & (xx > 0.75)] = 0
save(out, f"{OUT}/kid_school_diffuse.png")
print("ok")
