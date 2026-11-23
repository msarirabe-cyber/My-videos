"""Generate the procedural textures for props (run with plain python + PIL).
Coin stamp: a generic crown (no real currency). Banknote: generic made-up note -
no words, no numbers, no faces, no real currency design."""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = '/home/user/My-videos/inflation_short/tex/'

def coin_stamp(N=1024):
    im = Image.new('L', (N, N), 0); d = ImageDraw.Draw(im)
    c = N / 2
    d.ellipse([c - 0.49 * N, c - 0.49 * N, c + 0.49 * N, c + 0.49 * N], fill=255)           # rim
    d.ellipse([c - 0.43 * N, c - 0.43 * N, c + 0.43 * N, c + 0.43 * N], fill=60)            # field
    for k in range(48):                                                                          # bead ring
        a = 2 * math.pi * k / 48; r = 0.385 * N
        d.ellipse([c + r * math.cos(a) - 9, c + r * math.sin(a) - 9, c + r * math.cos(a) + 9, c + r * math.sin(a) + 9], fill=200)
    # crown: band + 5 points with balls
    w = 0.42 * N; y0 = c + 0.12 * N; y1 = c + 0.02 * N
    d.rectangle([c - w / 2, y1, c + w / 2, y0], fill=230)
    pts = [(c - w / 2, y1)]
    for k in range(5):
        x = c - w / 2 + w * (k + 0.5) / 5
        pts += [(x - w / 10 + 6, y1), (x, c - 0.16 * N - (0.04 * N if k == 2 else 0)), (x + w / 10 - 6, y1)]
    pts += [(c + w / 2, y1)]
    d.polygon(pts, fill=230)
    for k in range(5):
        x = c - w / 2 + w * (k + 0.5) / 5; y = c - 0.16 * N - (0.04 * N if k == 2 else 0)
        d.ellipse([x - 16, y - 30, x + 16, y + 2], fill=240)
    for k in range(3):                                                                           # jewels on band
        x = c - w / 4 + w / 4 * k
        d.ellipse([x - 14, (y0 + y1) / 2 - 14, x + 14, (y0 + y1) / 2 + 14], fill=140)
    # laurel sprigs under the crown
    for s in (-1, 1):
        for k in range(6):
            x = c + s * (0.05 * N + k * 0.035 * N); y = c + 0.2 * N - k * 0.006 * N
            d.ellipse([x - 22, y - 9, x + 22, y + 9], fill=190)
    im = im.filter(ImageFilter.GaussianBlur(2.5))
    im.save(OUT + 'coin_stamp.png')


def banknote(W=1560, H=660, hue=(0.25, 0.45, 0.4), name='note_a.png'):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.array(hue, np.float32)
    paper = np.ones((H, W, 3), np.float32) * (0.75 + 0.25 * base)
    # fine guilloche lines across the whole note
    g = 0.5 + 0.5 * np.sin(x * 0.09 + 6 * np.sin(y * 0.021)) * np.sin(y * 0.07 + 5 * np.sin(x * 0.013))
    paper *= (0.88 + 0.12 * g)[..., None]
    # border band
    bw = 46
    border = (x < bw) | (x > W - bw) | (y < bw) | (y > H - bw)
    paper[border] = paper[border] * (0.55 + 0.45 * base) * 0.75
    # two rosettes
    for (cx, cy, R) in [(W * 0.26, H * 0.5, 210), (W * 0.78, H * 0.5, 150)]:
        dx, dy = x - cx, y - cy; r = np.hypot(dx, dy); a = np.arctan2(dy, dx)
        ros = (np.abs(np.sin(a * 12 + r * 0.06)) > 0.85) | (np.abs(np.sin(a * 7 - r * 0.045)) > 0.9)
        m = (r < R) & ros
        paper[m] = paper[m] * (0.35 + 0.4 * base)
        ring = (np.abs(r - R) < 5) | (np.abs(r - R * 0.6) < 3)
        paper[ring] = paper[ring] * 0.5
    # an abstract oak-tree emblem (no faces, no words, no numbers)
    im = Image.fromarray((paper.clip(0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    cx, cy = W * 0.26, H * 0.5; col = tuple(int(255 * v * 0.35) for v in base)
    d.rectangle([cx - 10, cy + 10, cx + 10, cy + 110], fill=col)
    for k in range(7):
        a = math.pi * (0.15 + 0.7 * k / 6)
        d.ellipse([cx + 85 * math.cos(a) - 48, cy - 85 * math.sin(a) + 10 - 40, cx + 85 * math.cos(a) + 48, cy - 85 * math.sin(a) + 10 + 40], fill=col)
    d.ellipse([cx - 60, cy - 90, cx + 60, cy + 20], fill=col)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    im.save(OUT + name)


def note_edge(W=64, H=512):
    """side of a stack of notes: many thin paper layers"""
    y = np.arange(H)[:, None].repeat(W, 1).astype(np.float32)
    v = 0.78 + 0.12 * np.sin(y * 2.2) + 0.05 * np.random.RandomState(1).rand(H, W)
    rgb = np.stack([v * 0.82, v * 0.9, v * 0.82], -1)
    Image.fromarray((rgb.clip(0, 1) * 255).astype(np.uint8)).save(OUT + 'note_edge.png')

coin_stamp(); banknote(); banknote(hue=(0.55, 0.35, 0.25), name='note_b.png'); note_edge()
print('ok')
