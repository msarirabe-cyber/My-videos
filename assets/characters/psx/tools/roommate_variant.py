"""psx_male_02 'iq30' look (owner 2026-12-02: roommate must look clearly different from the main guy):
olive-green jacket, mustard T-shirt, dark grey jeans, bushier eyebrows. Applied to every face texture."""
import os, sys, numpy as np
from PIL import Image
from scipy import ndimage
D = os.path.dirname(os.path.abspath(__file__)) + '/../psx_male_02/'
def recolor(a, box, target, keep_luma=True):
    x0, y0, x1, y1 = box; r = a[y0:y1, x0:x1].astype(np.float32)
    lum = r.mean(2, keepdims=True); bgmask = (r.min(2) > 235)[..., None]     # leave the white atlas background
    t = np.array(target, np.float32)
    new = np.clip(lum / max(1, lum[~bgmask[..., 0]].mean()) * t, 0, 255)
    a[y0:y1, x0:x1] = np.where(bgmask, r, new).astype(np.uint8)
def brows(a):
    x0, y0, x1, y1 = 0, 55, 56, 85          # eyebrow band of the face (512 atlas)
    r = a[y0:y1, x0:x1].astype(np.float32); lum = r.mean(2)
    skin = np.median(lum)
    m = lum < skin - 28                       # brow pixels
    m = ndimage.binary_opening(m, np.ones((1, 2)))
    lab, n = ndimage.label(m); keep = np.zeros_like(m)
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(xs) >= 6 and np.ptp(xs) >= 6: keep |= lab == i
    grown = ndimage.binary_dilation(keep, np.array([[0, 1, 0], [0, 1, 0], [0, 1, 0], [0, 0, 0]], bool), iterations=2)
    col = r[keep].mean(0) * 0.8 if keep.any() else np.array([60, 40, 30])
    r[grown & ~keep] = r[grown & ~keep] * 0.25 + col * 0.75
    r[keep] = r[keep] * 0.7
    a[y0:y1, x0:x1] = r.astype(np.uint8)
for f in sorted(os.listdir(D + 'faces')):
    if not f.startswith('face_'): continue
    a = np.array(Image.open(D + 'faces/' + f).convert('RGB'))
    recolor(a, (300, 185, 512, 512), (58, 66, 44))     # jacket -> dark olive green
    recolor(a, (175, 275, 265, 505), (200, 160, 72))   # T-shirt -> mustard
    recolor(a, (0, 180, 175, 505), (70, 72, 78))       # jeans -> dark grey
    brows(a)
    Image.fromarray(a).save(D + 'faces_iq30/' + f)
print('ok')
