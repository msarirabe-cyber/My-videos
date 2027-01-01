"""paint over the red 'cut flesh' patches in the alligator textures (no gore) -> croc_short/tex/"""
import numpy as np, sys
from PIL import Image, ImageFilter
SRC = "assets/animals/alligator/textures/"
for f in ["EAL1_body.jpeg", "EAL1_leg.jpeg", "EAL1_head.jpeg"]:
    im = Image.open(SRC + f).convert("RGB"); a = np.asarray(im).astype(float) / 255
    hsv = np.asarray(im.convert("HSV")).astype(float) / 255
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    red = ((h < 0.06) | (h > 0.92)) & (s > 0.35) & (v > 0.25)
    if f == "EAL1_head.jpeg":       # keep the pink mouth inside; only strong saturated reds
        red &= s > 0.55
    m = Image.fromarray((red * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3))
    m = np.asarray(m).astype(float)[..., None] / 255
    # fill colour: heavy blur of the image with red pixels removed (normalized convolution)
    keep = (1 - (m[..., 0] > 0.05)).astype(float)
    num = np.asarray(Image.fromarray((a * keep[..., None] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(25))).astype(float) / 255
    den = np.asarray(Image.fromarray((keep * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(25))).astype(float)[..., None] / 255
    fill = num / np.maximum(den, 1e-3)
    # add the scale texture's detail back (luminance from a non-red tile shifted)
    detail = a.mean(-1, keepdims=True); detail = detail - detail.mean()
    fill = np.clip(fill * 0.85 + 0.0 * detail, 0, 1)
    out = a * (1 - m) + fill * m
    Image.fromarray((out * 255).astype(np.uint8)).save("croc_short/tex/" + f, quality=92)
    print(f, "red px", int(red.sum()))
