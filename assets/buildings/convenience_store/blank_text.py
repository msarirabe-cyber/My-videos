"""No-text rule: repaint every text area on the store's atlas textures plain (fill with the
surrounding package colour). Writes blank_text/<name>.png; scenes load those instead of textures/.
Boxes are (x0, y0, x1, y1) in 1024-px atlas pixels."""
import os, numpy as np
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__))
F = 1.028  # boxes were measured on a 996-px preview
BOXES = [  # display coords
    (125, 22, 170, 85),    # YUM BAR
    (262, 35, 310, 80),    # Silly + smiley
    (425, 25, 465, 85),    # BIG
    (75, 258, 150, 295),   # word on the cyan bag
    (75, 362, 135, 400),   # word on the red bag
    (158, 355, 240, 395),  # Snack (green)
    (598, 362, 702, 388), (712, 362, 826, 388), (836, 362, 948, 388),  # HOT / chicken / HOT
    (670, 258, 760, 302),  # warning sign letters
    (283, 462, 402, 500),  # Snack small packs
    (380, 580, 455, 604),  # hotdog
    (460, 598, 577, 632),  # NEW EAT FOOD
    (845, 598, 900, 618), (920, 588, 975, 610),  # ice cream, CANDY
    (210, 660, 285, 705), (395, 660, 470, 705),  # Snack big packs
    (55, 660, 98, 720), (155, 658, 198, 715), (625, 658, 668, 715),  # fine print on stick boxes
    (752, 678, 815, 773, (232, 232, 230)), (907, 678, 970, 773, (232, 232, 230)),  # nutrition print on bag backs
    (90, 135, 135, 212, (236, 230, 226)),  # print on the chip bag back
    (222, 790, 408, 824), (420, 790, 608, 824),  # shrimp / chicken
    (50, 880, 95, 900), (55, 920, 112, 940),     # register keypad print + digit display
]

def blank(name):
    im = Image.open(os.path.join(D, 'textures', name)).convert('RGBA'); a = np.array(im).astype(np.float32)
    for b in BOXES:
        x0, y0, x1, y1 = [int(round(v * F)) for v in b[:4]]
        ring = np.concatenate([a[y0 - 2:y0, x0:x1].reshape(-1, 4), a[y1:y1 + 2, x0:x1].reshape(-1, 4),
                               a[y0:y1, x0 - 2:x0].reshape(-1, 4), a[y0:y1, x1:x1 + 2].reshape(-1, 4)])
        ring = ring[ring[:, 3] > 128] if (ring[:, 3] > 128).any() else ring
        inner = a[y0:y1, x0:x1]; opaque = inner[..., 3:4] > 128
        col = np.median(ring, 0) if len(b) == 4 else np.array([*b[4], 255], np.float32)
        # plain fill, keep a gentle vertical shade so it doesn't look pasted
        shade = np.linspace(1.04, 0.96, y1 - y0)[:, None, None]
        fill = np.concatenate([np.clip(col[:3] * shade * np.ones((1, x1 - x0, 1)), 0, 255), inner[..., 3:4]], 2)
        a[y0:y1, x0:x1] = np.where(opaque, fill, inner)
    os.makedirs(os.path.join(D, 'blank_text'), exist_ok=True)
    Image.fromarray(a.astype(np.uint8)).save(os.path.join(D, 'blank_text', name))

if __name__ == '__main__':
    for n in ('big_colour.png', 'big_transparent.png'): blank(n); print('ok', n)
