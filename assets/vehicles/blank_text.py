"""Blank plates, badges and the bus destination sign (no text on screen). Fills each box with the median colour
of its surroundings. Output: <vehicle>/textures_blank/<same name>. The iq30 loaders (build34.py) use these."""
import os, numpy as np
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__)) + '/'
BOXES = {
    'ps1_bus/textures/Bus_0.jpeg': [(38, 136, 64, 143), (30, 145, 74, 157), (4, 167, 28, 176), (184, 153, 213, 162)],
    'lowpoly_cars/textures/coupe66.jpg': [(198, 190, 217, 225), (197, 117, 214, 152)],
    'lowpoly_cars/textures/4WagonDiff.jpg': [(183, 237, 199, 247)],
    'lowpoly_cars/textures/coupCar2hj.jpg': [],
    'white_van_ps1/textures/VanTex.png': [],
}
for f, boxes in BOXES.items():
    im = Image.open(D + f); mode = im.mode; a = np.array(im.convert('RGB')).astype(np.float32)
    for x0, y0, x1, y1 in boxes:
        ring = np.concatenate([a[max(0, y0 - 2):y0, x0:x1].reshape(-1, 3), a[y1:y1 + 2, x0:x1].reshape(-1, 3),
                               a[y0:y1, max(0, x0 - 2):x0].reshape(-1, 3), a[y0:y1, x1:x1 + 2].reshape(-1, 3)])
        a[y0:y1, x0:x1] = np.median(ring, 0)
    out = D + os.path.dirname(os.path.dirname(f)) + '/textures_blank/'; os.makedirs(out, exist_ok=True)
    Image.fromarray(a.astype(np.uint8)).save(out + os.path.basename(f), quality=95) if not f.endswith('png') else Image.fromarray(a.astype(np.uint8)).save(out + os.path.basename(f))
    print(f, len(boxes))
