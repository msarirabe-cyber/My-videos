"""Paint every readable word/number out of the police-car body texture (no text on screen)."""
import sys, os
from PIL import Image
import numpy as np
src, dst = sys.argv[1], sys.argv[2]
a = np.array(Image.open(src).convert("RGB")).astype(np.int32)
lum = a.mean(2)
def fill(box, dark_text):
    x0, y0, x1, y1 = [v * 2 for v in box]
    sub = a[y0:y1, x0:x1]; l = lum[y0:y1, x0:x1]
    from scipy import ndimage as nd
    if dark_text:
        panel = nd.binary_closing(l > 200, structure=np.ones((61, 61)), border_value=1)
        sub[panel] = (250, 250, 250)
    else:
        txt = nd.binary_dilation(l > 22, iterations=5)
        sub[txt] = (6, 6, 7)
for b in [(190, 190, 560, 285), (600, 135, 785, 235), (280, 525, 495, 605), (535, 635, 675, 715)]: fill(b, True)
for b in [(850, 20, 960, 55), (760, 305, 900, 340), (350, 440, 420, 470), (750, 605, 810, 635), (8, 825, 275, 990)]: fill(b, False)
Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(dst)
