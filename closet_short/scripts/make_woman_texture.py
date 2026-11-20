"""OPTION (needs owner OK): recolor 'Catherine (Fun)' atlas as the woman - graying hair, plain worn clothes, no panda print"""
import numpy as np, sys
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB'); a = np.asarray(im).astype(float) / 255
H, W, _ = a.shape; k = W / 768.0
yy, xx = np.mgrid[0:H, 0:W] / k
r, g, b = a[..., 0], a[..., 1], a[..., 2]
L = a.mean(2); mx = a.max(2); mn = a.min(2); sat = (mx - mn) / np.maximum(mx, 1e-3)
def boxm(x0, y0, x1, y1): return (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
shade = np.clip(L / max(np.median(L[L > 0.05]), 1e-3), 0.4, 1.5)[..., None]
out = a.copy()
blue = (b > r + 0.08) & (b > 0.3)
top = (boxm(195, 335, 340, 560) | boxm(0, 530, 205, 768)) & (sat < 0.25) & (L > 0.12)
jeans = (boxm(0, 190, 170, 535) | boxm(325, 215, 420, 565) | boxm(415, 415, 510, 768)) & (sat < 0.3) & (L > 0.12)
shoes = (boxm(180, 170, 335, 350) | boxm(415, 255, 565, 435) | boxm(165, 350, 200, 520) | boxm(495, 425, 560, 470)) & ~blue
hair = (L < 0.33) & (r > b + 0.04) & (sat > 0.25) & ~shoes
# graying hair: desaturate and lift, keep strand shading
gl = np.clip(0.30 + 0.9 * L, 0, 1)
out[hair] = np.stack([gl, gl * 0.98, gl * 0.95], -1)[hair]
out[blue] = (np.array([0.42, 0.40, 0.38]) * shade)[blue]                # knit cap -> grey hair colour
top_col = np.array([0.46, 0.42, 0.33]) * np.clip(0.85 + 0.15 * shade, 0.7, 1.2)
top_col[boxm(0, 530, 205, 768)] = np.array([0.46, 0.42, 0.33])      # panda print removed (flat fill)
out[top] = top_col[top]
out[jeans] = (np.array([0.22, 0.2, 0.19]) * shade)[jeans]                # long dark skirt colour
out[shoes] = (np.array([0.16, 0.15, 0.14]) * shade)[shoes]
Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst)
