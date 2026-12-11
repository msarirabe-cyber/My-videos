"""Outfit textures for the cast officer (plain Python + PIL/numpy, run once):
  police: textures/police_suit_diffuse.png = mh_cast officer_suit_diffuse.png (navy uniform, owner-approved in copcar)
  fire  : male_casualsuit01 -> tan turnout cloth (coat + trousers), belt/labels removed
  casual: male_casualsuit06 -> plain heather-grey tee (MakeHuman logos removed), darker indigo jeans (label blurred)
  shoes06 -> dark grey sneakers
python recolor_officer.py <mpfb data dir> <textures dir>"""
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


# ---------- fire: tan turnout cloth, soft fold shading kept, no belt / labels / logo
a = load(f"{D}/clothes/male_casualsuit01/male_casualsuit01_diffuse.png")
L = lum(a); H, W, _ = a.shape
Lb = blur(L, 5)
d = np.clip(Lb / np.median(Lb), 0.85, 1.15)[..., None]
fine = np.clip((L - Lb) * 0.5, -0.025, 0.025)[..., None]         # a little weave/seam detail
dark = Lb < 0.12                                                   # belt / dark labels -> plain cloth
d[dark] = 1.0
out = d * np.array([0.42, 0.33, 0.19]) + fine
out[(yy0 := np.mgrid[0:H, 0:W][0] / H) < 0.05] = np.array([0.42, 0.33, 0.19])      # logo strip
save(out, f"{OUT}/fire_suit_diffuse.png")

# ---------- casual: heather-grey tee, darker jeans
a = load(f"{D}/clothes/male_casualsuit06/male_casualsuit06_diffuse.png")
L = lum(a); H, W, _ = a.shape
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
r, g, b = a[..., 0], a[..., 1], a[..., 2]
jeans = (b > r + 0.08) & (yy > 0.4)
jeans = np.asarray(Image.fromarray((jeans * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))).astype(bool)
Lb = blur(L, 10)
tee = np.ones_like(a) * np.array([0.20, 0.22, 0.21])           # plain (logos gone), folds come from the normal map
noise = (np.random.RandomState(1).rand(H, W) - 0.5)[..., None] * 0.025         # heather speckle
out = tee + noise
jl = np.clip(L / np.median(L[jeans]), 0.55, 1.5)[..., None]
out[jeans] = (jl * np.array([0.11, 0.14, 0.23]))[jeans]
# blur the brown leather label on the back of the jeans (no brand marks)
lab = jeans & (r > b + 0.02)
lab = np.asarray(Image.fromarray((lab * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9))).astype(bool)
out[lab] = np.array([0.11, 0.14, 0.23]) * 0.9
out[(yy > 0.95) & (xx > 0.8)] = out[(yy > 0.95) & (xx > 0.8)].mean(0) * 0 + np.array([0.2, 0.22, 0.21])   # logo corner
save(out, f"{OUT}/casual_suit_diffuse.png")

print("ok")
