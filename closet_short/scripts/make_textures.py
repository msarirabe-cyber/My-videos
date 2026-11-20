"""recolor the homeowner's outfit texture: dark suit jacket, white shirt, bare hands (gloves -> skin)"""
import numpy as np, sys
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
a = np.asarray(Image.open(src).convert('RGB')).astype(float) / 255
H, W, _ = a.shape
L = a.mean(2); det = L / max(np.median(L), 1e-3)
det = np.clip(0.75 + 0.25 * det, 0.5, 1.4)[..., None]
yy, xx = np.mgrid[0:H, 0:W] * (512 / H)
out = np.empty_like(a)
suit = np.array([0.075, 0.08, 0.10]); shirt = np.array([0.93, 0.93, 0.91]); skin = np.array([0.80, 0.62, 0.52])
out[:] = suit
shirt_m = (xx >= 440) & (yy >= 280)
glove_m = (xx >= 380) & (xx < 440) & (yy >= 290)
out[shirt_m] = shirt; out[glove_m] = skin
out = np.clip(out * det, 0, 1)
Image.fromarray((out * 255).astype(np.uint8)).save(dst)
