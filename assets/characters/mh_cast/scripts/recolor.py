"""Recolour the MakeHuman CC0 outfit textures for the copcar cast (run once, plain Python + PIL/numpy).
idiot  : male_casualsuit05 -> near-black jacket, dark grey tee (stripes removed), dark washed jeans (Cool Man look)
officer: male_casualsuit01 -> dark navy uniform shirt + navy trousers, black belt
Also blanks the www.makehuman.org logo corner."""
import sys, numpy as np
from PIL import Image
D = sys.argv[1]; OUT = sys.argv[2]

def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255.0

def lum(a):
    return a @ np.array([0.299, 0.587, 0.114], np.float32)

def save(a, p):
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(p)

# ---------- idiot ----------
a = load(f"{D}/clothes/male_casualsuit05/male_casualsuit05_diffuse.png")
H, W, _ = a.shape
r, g, b = a[..., 0], a[..., 1], a[..., 2]
L = lum(a)
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
jeans = (b > r + 0.06) & (b > 0.2)
red = (r > g + 0.12)
out = np.empty_like(a)
# jacket/tee: charcoal from luminance detail (keeps seams/folds)
detail = (L / (L[~jeans & ~red & (L > 0.05)].mean() + 1e-6))
char = np.clip(detail, 0.6, 1.5)[..., None] * np.array([0.075, 0.075, 0.08])
out[:] = char
# stripes/patterns removed: the whole top is one dark charcoal with blurred fold shading
from PIL import ImageFilter
Lb = np.asarray(Image.fromarray((L * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))).astype(np.float32) / 255
ref = Lb[~jeans & (Lb > 0.05)].mean()
out[:] = np.clip(Lb / ref, 0.75, 1.25)[..., None] * np.array([0.085, 0.085, 0.092])
# jeans: darker indigo wash, keep texture
jl = np.clip(L / L[jeans].mean(), 0.5, 1.6)[..., None]
out[jeans] = (jl * np.array([0.10, 0.13, 0.21]))[jeans]
bg = L < 0.02
out[bg] = 0
out[(yy < 0.05) & (xx > 0.8)] = 0          # logo corner
save(out, f"{OUT}/idiot_suit_diffuse.png")

# ---------- officer ----------
a = load(f"{D}/clothes/male_casualsuit01/male_casualsuit01_diffuse.png")
L = lum(a); H, W, _ = a.shape
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
pants = (xx > 0.36) & (xx < 0.72)                    # the two jeans pieces sit in the middle column
belt = pants & (L < 0.12) & ((yy < 0.11) | ((yy > 0.5) & (yy < 0.6)))
d = np.clip(L / np.median(L), 0.55, 1.6)[..., None]
out = d * np.array([0.06, 0.085, 0.17])                # navy shirt
out[pants] = (d * np.array([0.045, 0.06, 0.12]))[pants]   # darker navy trousers
out[belt] = np.array([0.02, 0.02, 0.02])
out[(yy < 0.05) & (xx < 0.15)] = np.array([0.06, 0.085, 0.17])   # logo corner
save(out, f"{OUT}/officer_suit_diffuse.png")
print("ok")

# ---------- idiot at home (oven_phone_short): male_casualsuit06 -> plain grey t-shirt (logo removed), dark sweatpants
a = load(f"{D}/clothes/male_casualsuit06/male_casualsuit06_diffuse.png")
L = lum(a); H, W, _ = a.shape
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
r, g, b = a[..., 0], a[..., 1], a[..., 2]
sat = a.max(-1) - a.min(-1)
bgnd = (sat < 0.06) & (L > 0.72)
jeans = (yy > 0.42) & ~bgnd
jm = np.asarray(Image.fromarray((jeans * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9))) > 0
jeans = jm & (yy > 0.42) & ~(bgnd & ~np.asarray(Image.fromarray((jeans * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))).astype(bool))
Lb = np.asarray(Image.fromarray((L * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(30))).astype(np.float32) / 255
shirt = ~jeans
out = np.clip(Lb / np.median(Lb[shirt & (yy < 0.42)]), 0.93, 1.05)[..., None] * np.array([0.30, 0.30, 0.31])
out[jeans] = (np.clip(Lb / np.median(Lb[jeans]), 0.8, 1.15)[..., None] * np.array([0.050, 0.050, 0.056]))[jeans]
out[(yy > 0.93) & (xx > 0.8)] = np.array([0.30, 0.30, 0.31])     # logo corner
save(out, f"{OUT}/idiot_home_suit_diffuse.png")
print("ok home")
