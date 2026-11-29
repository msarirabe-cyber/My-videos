"""Recolour the MakeHuman CC0 outfit textures for the New Fool (plain Python + PIL/numpy/scipy). Removes logos/stripes.
fool : male_casualsuit05 -> light denim-blue jacket, light-grey 'sherpa' collar + lapels (like The Fool's jacket),
       olive tee (stripes removed), dark grey jeans
tee  : male_casualsuit04 -> plain olive tee (logo + orange trims removed), dark grey jeans
guard: male_casualsuit01 -> grey-blue uniform shirt, charcoal trousers, black belt
    ~/bpyenv/bin/python recolor_fool.py <mpfb data dir> <textures out dir>"""
import sys, numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
D, OUT = sys.argv[1], sys.argv[2]


def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255.0


def lum(a):
    return a @ np.array([0.299, 0.587, 0.114], np.float32)


def blur(L, r):
    return np.asarray(Image.fromarray((np.clip(L, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255


def save(a, p):
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(p)


def srgb(c):
    return np.array(c, np.float32) / 255.0


# ---------- fool: male_casualsuit05 ----------
a = load(f"{D}/clothes/male_casualsuit05/male_casualsuit05_diffuse.png")
H, W, _ = a.shape
r, g, b = a[..., 0], a[..., 1], a[..., 2]
L = lum(a)
mask = ndimage.binary_closing(a.sum(-1) > 0.06, iterations=6)
lab, k = ndimage.label(mask)


def island(x512, y512):
    return lab == lab[int(y512 / 512 * H), int(x512 / 512 * W)]


jeans = (b > r + 0.06) & (b > 0.2)
jeans = ndimage.binary_dilation(jeans, iterations=3) & mask
red = r > g + 0.12
shirt = np.zeros_like(mask)
for i in np.unique(lab[red]):
    if i and (red & (lab == i)).sum() > 200:
        shirt |= lab == i
collar = island(177, 78) | island(388, 91)            # lapels (they run round the back of the neck as the collar)
Lb = blur(L, 5)
shade = np.clip(Lb / (Lb[mask & ~jeans].mean() + 1e-6), 0.72, 1.25)[..., None]
fine = np.clip(L / (Lb + 1e-3), 0.85, 1.15)[..., None]                      # keep stitching / weave detail
out = np.zeros_like(a)
jacket = mask & ~jeans & ~shirt & ~collar
out[jacket] = (shade * fine * srgb((40, 82, 168)))[jacket]                 # light denim blue (The Fool's jacket)
# woolly collar: light warm grey with a fine noise texture
rng = np.random.default_rng(3)
nz = ndimage.gaussian_filter(rng.random((H, W)).astype(np.float32), 1.2)
nz = (nz - nz.mean()) / (nz.std() + 1e-6)
wool = np.clip(1 + 0.07 * nz, 0.8, 1.2)[..., None] * srgb((176, 174, 168))
out[collar] = (shade * wool)[collar]
sshade = np.clip(blur(L, 30) / (blur(L, 30)[shirt].mean() + 1e-6), 0.85, 1.15)[..., None]
out[shirt] = (sshade * srgb((132, 136, 92)))[shirt]                          # olive tee, stripes removed (blurred shade only)
jl = np.clip(L / (L[jeans].mean() + 1e-6), 0.6, 1.4)[..., None]
out[jeans] = (np.sqrt(jl) * srgb((44, 45, 50)))[jeans]                               # dark grey jeans
save(out, f"{OUT}/fool_suit_diffuse.png")

# ---------- tee: male_casualsuit04 ----------
a = load(f"{D}/clothes/male_casualsuit04/male_casualsuit04_diffuse.png")
H, W, _ = a.shape
L = lum(a)
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
top = yy < 0.42
Lb = blur(L, 45)                     # wide blur: keeps the fold shading, wipes the logo and the trims
out = np.empty_like(a)
tshade = np.clip(Lb / (np.median(Lb[top]) + 1e-6), 0.88, 1.12)[..., None]
out[:] = tshade * srgb((132, 136, 92))
jl = np.clip(L / (np.median(L[~top]) + 1e-6), 0.6, 1.4)[..., None]
out[~top] = (jl * srgb((52, 56, 66)))[~top]
out[(yy > 0.95) & (xx > 0.8)] = out[(yy > 0.9) & (yy < 0.93) & (xx > 0.8)].mean((0))   # logo corner
save(out, f"{OUT}/tee_suit_diffuse.png")

# ---------- guard: male_casualsuit01 ----------
a = load(f"{D}/clothes/male_casualsuit01/male_casualsuit01_diffuse.png")
L = lum(a); H, W, _ = a.shape
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
pants = (xx > 0.36) & (xx < 0.72)
belt = pants & (L < 0.12) & ((yy < 0.11) | ((yy > 0.5) & (yy < 0.6)))
d = np.clip(L / np.median(L), 0.6, 1.5)[..., None]
out = d * srgb((92, 104, 120))                     # grey-blue shirt
dp = np.clip(blur(L, 6) / np.median(L[pants]), 0.8, 1.2)[..., None]
out[pants] = (dp * srgb((34, 35, 40)))[pants]      # charcoal trousers (denim fades removed)
out[belt] = srgb((18, 18, 18))
out[(yy < 0.05) & (xx < 0.15)] = srgb((92, 104, 120))
save(out, f"{OUT}/guard_suit_diffuse.png")
print("ok")
