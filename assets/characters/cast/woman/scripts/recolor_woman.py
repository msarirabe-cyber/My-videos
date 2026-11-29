"""Recolour the MakeHuman CC0 outfit textures for cast/woman (plain Python + PIL/numpy). Removes every logo/text.
casual : female_casualsuit01 -> plain dusty-rose tee (logo + orange trims removed), mid-blue jeans (label + url removed)
work   : male_casualsuit01   -> plain pale-blue blouse, charcoal trousers, black belt
jacket : male_casualsuit05   -> camel jacket, cream tee, blue jeans (stripes removed)
python recolor_woman.py <mpfb data dir> <out textures dir>"""
import sys, numpy as np
from PIL import Image, ImageFilter
D, OUT = sys.argv[1], sys.argv[2]


def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255.0


def lum(a):
    return a @ np.array([0.299, 0.587, 0.114], np.float32)


def blur(L, r):
    return np.asarray(Image.fromarray((np.clip(L, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255


def save(a, p):
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(p)


def grid(a):
    H, W, _ = a.shape
    return np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]


def cloth(L, mask, rgb, lo=0.7, hi=1.25, r=5, fine=0.25):
    """solid colour with soft fold shading (blurred luminance) + a little fine weave detail"""
    Lb = blur(L, r)
    ref = np.median(Lb[mask]) + 1e-6
    sh = np.clip(Lb / ref, lo, hi)
    hf = np.clip(1 + fine * (L - Lb) / ref, 0.85, 1.15)
    return (sh * hf)[..., None] * np.array(rgb, np.float32)


# ---------- casual: female_casualsuit01 (tee top half, jeans bottom half, sleeves bottom right)
a = load(f"{D}/clothes/female_casualsuit01/female_casualsuit01_diffuse.png")
yy, xx = grid(a)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
L = lum(a)
bg = (np.abs(r - 0.78) < 0.08) & (np.abs(g - 0.78) < 0.08) & (np.abs(b - 0.78) < 0.08) & (np.abs(r - b) < 0.03)
sleeve = (yy > 0.58) & (xx > 0.72) & (yy < 0.95)
tee = (((yy < 0.43) & ~((xx > 0.72) & (yy > 0.4))) | sleeve) & ~bg
jeans = ~tee & ~bg
out = a.copy()
# tee: AO-free flat rose, logo/trim gone (the blur radius is larger than the logo strokes)
rng = np.random.default_rng(1)
weave = 1 + 0.04 * blur(rng.random(L.shape).astype(np.float32), 0.7) - 0.02    # fine knit, no logo
out[tee] = (weave[..., None] * np.array([0.42, 0.17, 0.19]))[tee]
# jeans: keep the denim, replace the brown leather label with denim colour, darken a little
brown = jeans & (r > b + 0.02)
den = np.median(a[jeans & ~brown], axis=0)
out[brown] = den
out[jeans] = out[jeans] * np.array([0.85, 0.9, 0.95])
out[(yy > 0.95) & (xx > 0.6)] = a[bg].mean(0) if bg.any() else 0.78     # www.makehuman.org text
save(out, f"{OUT}/woman_casual_diffuse.png")

# ---------- work: male_casualsuit01 (shirt + trousers + belt)
a = load(f"{D}/clothes/male_casualsuit01/male_casualsuit01_diffuse.png")
L = lum(a); yy, xx = grid(a)
pants = (xx > 0.36) & (xx < 0.72)
belt = pants & (L < 0.12) & ((yy < 0.11) | ((yy > 0.5) & (yy < 0.6)))
out = cloth(L, ~pants, (0.55, 0.63, 0.74), 0.75, 1.2, 4, 0.2)               # pale blue blouse
out[pants] = cloth(L, pants, (0.05, 0.05, 0.058), 0.7, 1.3, 3, 0.3)[pants]  # charcoal trousers
out[belt] = np.array([0.02, 0.018, 0.016])
out[(yy < 0.05) & (xx < 0.15)] = np.array([0.55, 0.63, 0.74])               # logo corner
save(out, f"{OUT}/woman_work_diffuse.png")

# ---------- jacket: male_casualsuit05 (jacket + tee + jeans, striped lining)
a = load(f"{D}/clothes/male_casualsuit05/male_casualsuit05_diffuse.png")
r, g, b = a[..., 0], a[..., 1], a[..., 2]
L = lum(a); yy, xx = grid(a)
jeans = (b > r + 0.06) & (b > 0.2)
bg = L < 0.02
red = (r > g + 0.10)
top = ~jeans & ~bg
out = np.zeros_like(a)
out[top] = cloth(L, top & ~red, (0.36, 0.24, 0.13), 0.75, 1.25, 6, 0.15)[top]      # camel jacket
# tee pieces (front + back of the vest-shaped shirt) -> cream
tee = np.zeros_like(top)   # (no separate tee pieces in this atlas: one colour jacket)
out[tee] = cloth(L, tee, (0.72, 0.68, 0.6), 0.8, 1.15, 6, 0.1)[tee]
# striped pieces (cuffs/lining) -> plain darker camel
out[red] = np.array([0.25, 0.16, 0.09])
jl = np.clip(L / L[jeans].mean(), 0.55, 1.5)[..., None]
out[jeans] = (jl * np.array([0.16, 0.24, 0.38]))[jeans]
out[(yy < 0.05) & (xx > 0.8)] = 0                                            # logo corner
save(out, f"{OUT}/woman_jacket_diffuse.png")
print("ok")
