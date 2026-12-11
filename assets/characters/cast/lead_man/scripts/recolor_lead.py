"""Recolour the CC0/CC-BY outfit textures for lead_man (plain Python + PIL/numpy; run once).
jacket: male_casualsuit05 -> beige padded jacket (Cool Man's parka colour), dark grey shirt bits, charcoal trousers
tee   : male_casualsuit04 -> plain heather-grey tee (logo, orange trims removed), blue jeans kept
hoodie: elvs_hooded_sweat_jacket1 -> charcoal grey zip hoodie
Logos (www.makehuman.org corner, tee emblem) removed.  python recolor_lead.py <mpfb data dir> <out textures dir>"""
import sys, numpy as np
from PIL import Image, ImageFilter
D, OUT = sys.argv[1], sys.argv[2]


def load(p, mode='RGB'):
    return np.asarray(Image.open(p).convert(mode)).astype(np.float32) / 255.0


def lum(a):
    return a[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)


def blur(L, r):
    return np.asarray(Image.fromarray((np.clip(L, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255


def save(a, p):
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(p)


# ---------------- jacket outfit
a = load(f"{D}/clothes/male_casualsuit05/male_casualsuit05_diffuse.png")
H, W, _ = a.shape
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
r, g, b = a[..., 0], a[..., 1], a[..., 2]
L = lum(a)
jeans = (b > r + 0.06) & (b > 0.2)
var = blur(L * L, 6) - blur(L, 6) ** 2
stripe = (blur(((r > g + 0.06) & ~jeans).astype(np.float32), 10) > 0.12) & (L > 0.01) & ~jeans
olive = (L > 0.02) & ~jeans & ~stripe
out = np.zeros_like(a)
Lb = blur(L, 3)
ref = Lb[olive].mean()
d = np.clip(Lb / ref, 0.7, 1.3)[..., None]
out[:] = d * np.array([0.62, 0.53, 0.40])                               # beige parka
# shirt bits: plain dark grey (blur removes the stripes)
Ls = blur(L, 10); rs = Ls[stripe].mean() + 1e-6
out[stripe] = (np.clip(Ls / rs, 0.8, 1.2)[..., None] * np.array([0.12, 0.12, 0.125]))[stripe]
jl = np.clip(L / L[jeans].mean(), 0.6, 1.4)[..., None]
out[jeans] = (jl * np.array([0.055, 0.055, 0.062]))[jeans]              # charcoal trousers
out[L < 0.015] = 0
out[(yy < 0.05) & (xx > 0.8)] = 0                                        # logo corner
save(out, f"{OUT}/lead_jacket_diffuse.png")

# ---------------- tee outfit
a = load(f"{D}/clothes/male_casualsuit04/male_casualsuit04_diffuse.png")
H, W, _ = a.shape
yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
r, g, b = a[..., 0], a[..., 1], a[..., 2]
L = lum(a)
bgc = np.median(a[(yy > 0.44) & (yy < 0.46)].reshape(-1, 3), axis=0)
bg = np.linalg.norm(a - bgc, axis=-1) < 0.06
top = (yy < 0.42) & ~bg
out = a.copy()
# heather grey tee with a faint knit noise, no logo / trims (luminance of the original is NOT used -> logo gone)
rng = np.random.default_rng(1)
noise = blur(rng.random((H, W)).astype(np.float32), 1.2)
tee = (0.93 + 0.14 * (noise - noise.mean()))[..., None] * np.array([0.30, 0.30, 0.31])
out[top] = tee[top]
out[(yy > 0.93) & (xx > 0.85)] = bgc                                    # logo corner
save(out, f"{OUT}/lead_tee_diffuse.png")
np.save(f"{OUT}/../scripts/_tee_bg.npy", bgc)

# ---------------- hoodie
a = load(f"{D}/clothes/elvs_hooded_sweat_jacket1/hoodietex1.png", 'RGBA')
L = lum(a)
base = np.array([0.105, 0.107, 0.115])
fab = L < 0.6
out = a.copy()
Lh = blur(L, 2)                     # soft, even fabric: no dark blotches (review: "wet stain" on the hem)
k = np.clip(Lh / (np.median(Lh[fab]) + 1e-6), 0.85, 1.25)[..., None]
out[..., :3][fab] = (k * base)[fab]
save(out, f"{OUT}/lead_hoodie_diffuse.png")
print("ok")
