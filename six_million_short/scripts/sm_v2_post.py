"""six_million v2 post: merge frames (v2 re-renders over the v1 frames), Lanczos to 1080x1920, and draw the red X over
the new hero from "not" to the end (same look and pop as one_in_a_million_short/scripts/compose.py red_x).
usage: python sm_v2_post.py V1DIR V2DIR XPOS.json OUTDIR      (frames 0001.png..0405.png; V1DIR may hold symlinks)"""
import sys, os, json
from multiprocessing import Pool
from PIL import Image, ImageDraw
V1, V2, XP, OUT = sys.argv[1:5]; LAST = 405; SIZE = (1080, 1920); os.makedirs(OUT, exist_ok=True)
J = json.load(open(XP)); X0 = int(J['X0']); XPOS = {int(k): v for k, v in J['pos'].items()}
POP = [0.0, 0.55, 1.05, 1.22, 1.12, 1.0]

def red_x(im, f):
    (ax, ay), (bx, by) = XPOS[f]
    cx, cy = (ax + bx) / 2 * im.width, (1 - (ay + by) / 2) * im.height
    size = abs(ay - by) * im.height * 1.15
    s = POP[min(len(POP) - 1, f - X0)]
    if s <= 0: return im
    L = size * s / 2; w = max(8, int(size * s * 0.16))
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for (x0, y0, x1, y1) in ((cx - L, cy - L, cx + L, cy + L), (cx - L, cy + L, cx + L, cy - L)):
        d.line((x0, y0, x1, y1), fill=(0, 0, 0, 255), width=w + 12)
    for (x0, y0, x1, y1) in ((cx - L, cy - L, cx + L, cy + L), (cx - L, cy + L, cx + L, cy - L)):
        d.line((x0, y0, x1, y1), fill=(230, 20, 25, 255), width=w)
    for (px, py) in ((cx - L, cy - L), (cx + L, cy + L), (cx - L, cy + L), (cx + L, cy - L)):
        d.ellipse((px - w / 2, py - w / 2, px + w / 2, py + w / 2), fill=(230, 20, 25, 255))
    return Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB')

def job(f):
    n = f'{f:04d}.png'; src = os.path.join(V2, n) if os.path.exists(os.path.join(V2, n)) else os.path.join(V1, n)
    im = Image.open(src).convert('RGB')
    if im.size != SIZE: im = im.resize(SIZE, Image.LANCZOS)
    if f >= X0 and f in XPOS: im = red_x(im, f)
    im.save(os.path.join(OUT, n), compress_level=1)
    return 'v2' if src.startswith(V2) else 'v1'

if __name__ == '__main__':
    with Pool(4) as p: r = p.map(job, range(1, LAST + 1), chunksize=8)
    print('frames from v2:', r.count('v2'), 'from v1:', r.count('v1'), 'X from', X0)
