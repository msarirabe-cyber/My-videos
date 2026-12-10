"""Per-frame face textures for the REFLECTION (the real man keeps his normal face switch).
Built from his own owner-approved face sheet (assets/characters/psx/psx_walk_cycle_man/faces):
  shot 4 (3.5-5.0 s)  creepy: eyes drift apart, eyes go wide (from 'scream'), the grin stretches too wide (from 'big grin')
  shot 5 (5.0-6.1 s)  holds the creepy wide-eyed too-wide grin
  shots 6-8           back to a normal (neutral) reflection
  shot 9 (10.6-12.0)  eyebrow, nose, one eye DISSOLVE (pixel blocks crumble into blank skin)
  shot 10 (12.0-13.3) wrong features fill the gaps (eye too high, nose off-centre, mouth stretched) -> a strange face
  shot 11             holds the strange face + grin
Writes OUT/refl_0001.png ... (1024 px; identical frames are symlinks).  usage: python3 reflection_faces.py OUT NFRAMES"""
import sys, os, numpy as np
from PIL import Image, ImageFilter
OUT, N = sys.argv[1], int(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets/characters/psx/psx_walk_cycle_man/faces/')
FPS = 24
def ld(n): return np.array(Image.open(D + 'face_%s.png' % n).convert('RGB')).astype(np.float32)
NEU, GRIN, SCR = ld('neutral'), ld('big_grin'), ld('scream')
OX, OY = 440, 180                                                 # face crop origin in the 2048 texture
# feature boxes in crop coordinates (x0, y0, x1, y1)
BROW_L, EYE_L, EYE_R, BROW_R = (15, 60, 140, 112), (45, 108, 140, 148), (205, 108, 300, 148), (195, 60, 330, 112)
NOSE, MOUTH = (115, 150, 225, 235), (60, 235, 280, 320)
def box(b, dx=0, dy=0): return (OY + b[1] + dy, OY + b[3] + dy, OX + b[0] + dx, OX + b[2] + dx)
def _skin_fill():
    """featureless skin: each feature box filled with the median skin colour of the ring around it, plus the
    neutral texture's own fine grain (so the fill doesn't look like a flat patch); everything else = neutral"""
    out = NEU.copy(); grain = NEU - np.array(Image.fromarray(NEU.astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))).astype(np.float32)
    for b in (BROW_L, EYE_L, EYE_R, BROW_R, NOSE, MOUTH):
        y0, y1, x0, x1 = box(b); r = 14
        ring = np.concatenate([NEU[y0 - r:y0, x0:x1].reshape(-1, 3), NEU[y1:y1 + r, x0:x1].reshape(-1, 3),
                               NEU[y0:y1, x0 - r:x0].reshape(-1, 3), NEU[y0:y1, x1:x1 + r].reshape(-1, 3)])
        top = np.median(NEU[y0 - r:y0, x0:x1].reshape(-1, 3), 0); bot = np.median(NEU[y1:y1 + r, x0:x1].reshape(-1, 3), 0)
        g = np.linspace(0, 1, y1 - y0)[:, None, None]
        out[y0:y1, x0:x1] = top * (1 - g) + bot * g + grain[y0:y1, x0:x1] * 0.35
    return out
BLANK = _skin_fill()
def paste(dst, src, b, dx=0, dy=0, alpha=1.0, feather=12):
    y0, y1, x0, x1 = box(b); h, w = y1 - y0, x1 - x0
    m = np.ones((h, w), np.float32)
    for k in range(feather):
        a = (k + 1) / (feather + 1); m[k, :] = np.minimum(m[k, :], a); m[-1 - k, :] = np.minimum(m[-1 - k, :], a)
        m[:, k] = np.minimum(m[:, k], a); m[:, -1 - k] = np.minimum(m[:, -1 - k], a)
    m = (m * alpha)[..., None]
    dst[y0 + dy:y1 + dy, x0 + dx:x1 + dx] = dst[y0 + dy:y1 + dy, x0 + dx:x1 + dx] * (1 - m) + src[y0:y1, x0:x1] * m
def erase(dst, b, alpha=1.0): paste(dst, BLANK, b, alpha=alpha, feather=14)
def stretch(src, b, sx, sy):
    """feature region scaled about its centre (returns a full-size image with only that region changed)"""
    y0, y1, x0, x1 = box(b); reg = Image.fromarray(src[y0:y1, x0:x1].astype(np.uint8))
    w, h = reg.size; W, H = int(w * sx), int(h * sy); reg = np.array(reg.resize((W, H), Image.NEAREST)).astype(np.float32)
    out = src.copy(); cy, cx = (y0 + y1) // 2, (x0 + x1) // 2
    ys, xs = cy - H // 2, cx - W // 2; out[ys:ys + H, xs:xs + W] = reg
    return out, (xs - OX, ys - OY, xs - OX + W, ys - OY + H)
def crumble(dst, b, frac, seed, blk=8):
    """dissolve: random pixel blocks of the feature turn into blank skin (frac 0..1)"""
    y0, y1, x0, x1 = box(b); rng = np.random.default_rng(seed)
    ny, nx = (y1 - y0) // blk + 1, (x1 - x0) // blk + 1; order = rng.random((ny, nx))
    src = dst.copy(); erase(src, b, 1.0)                        # the finished (feathered) blank
    for j in range(ny):
        for i in range(nx):
            if order[j, i] < frac:
                ya, xa = y0 + j * blk, x0 + i * blk; dst[ya:ya + blk, xa:xa + blk] = src[ya:ya + blk, xa:xa + blk]
def appear(dst, src, b_src, dx, dy, frac, seed, blk=8):
    """wrong feature appears block by block at an offset (frac 0..1)"""
    y0, y1, x0, x1 = box(b_src); rng = np.random.default_rng(seed)
    ny, nx = (y1 - y0) // blk + 1, (x1 - x0) // blk + 1; order = rng.random((ny, nx))
    for j in range(ny):
        for i in range(nx):
            if order[j, i] < frac:
                ya, xa = y0 + j * blk, x0 + i * blk; yb, xb = min(ya + blk, y1), min(xa + blk, x1)
                dst[ya + dy:yb + dy, xa + dx:xb + dx] = src[ya:yb, xa:xb]
def ss(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)

def creepy(u):
    """u 0..1: eyes drift apart + go wide, grin stretches too wide"""
    t = NEU.copy()
    e = ss(u * 1.6)                                               # wide eyes come first
    paste(t, SCR, EYE_L, alpha=e); paste(t, SCR, EYE_R, alpha=e); paste(t, SCR, BROW_L, alpha=e); paste(t, SCR, BROW_R, alpha=e)
    drift = int(26 * ss(u))
    eyes = t.copy()
    erase(t, EYE_L, ss(u)); erase(t, EYE_R, ss(u))
    paste(t, eyes, EYE_L, dx=-drift, dy=-drift // 3); paste(t, eyes, EYE_R, dx=drift, dy=drift // 4)
    g = ss((u - 0.25) / 0.6)
    if g > 0:
        wide, nb = stretch(GRIN, MOUTH, 1.0 + 0.45 * g, 1.0 + 0.25 * g)
        erase(t, MOUTH, g); paste(t, wide, nb, alpha=g, feather=8)
    return t
CREEPY = creepy(1.0)
def strange(u, base):
    """u 0..1 wrong features fill the gaps: an eye too high on the forehead, a nose off to one side, a tall stretched mouth"""
    t = base.copy()
    appear(t, NEU, EYE_R, 10, -62, ss(u * 1.3), 21)
    appear(t, NEU, NOSE, 34, 12, ss(u * 1.3 - 0.15), 22)
    tall, nb = stretch(GRIN, MOUTH, 1.25, 1.6)
    if u > 0.3: erase(t, MOUTH, ss((u - 0.3) / 0.4)); paste(t, tall, nb, alpha=ss((u - 0.35) / 0.65), feather=16)
    return t

def face_at(t):
    if t < 3.5: return 'neu', NEU
    if t < 5.0: u = (t - 3.5) / 1.5; return 'cr%03d' % int(u * 100), creepy(u)
    if t < 6.1: return 'creepy', CREEPY
    if t < 10.6: return 'neu', NEU
    if t < 12.0:                                                  # dissolve: eyebrow, nose, then one eye
        u = (t - 10.6) / 1.4; f = NEU.copy()
        crumble(f, BROW_L, ss(u / 0.4), 1); crumble(f, NOSE, ss((u - 0.3) / 0.4), 2); crumble(f, EYE_R, ss((u - 0.6) / 0.4), 3)
        return 'ds%03d' % int(u * 100), f
    gone = NEU.copy(); crumble(gone, BROW_L, 1, 1); crumble(gone, NOSE, 1, 2); crumble(gone, EYE_R, 1, 3)
    if t < 13.3: u = (t - 12.0) / 1.3; return 'st%03d' % int(u * 100), strange(u, gone)
    return 'strange', strange(1.0, gone)
cache = {}
for f in range(1, N + 1):
    key, img = face_at((f - 1) / FPS); p = os.path.join(OUT, 'refl_%04d.png' % f)
    if os.path.lexists(p): os.remove(p)
    if key in cache: os.symlink(cache[key], p); continue
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((1024, 1024), Image.NEAREST).save(p); cache[key] = p
print('reflection faces', N, 'unique', len(cache))
