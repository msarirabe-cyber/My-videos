"""Red hand-drawn circles (PS1 pixel style) around the bulb ("dimly lit"), the creepy reflection face
("strange faces") and the brain ("brain"). Screen positions come from anim.py -- proj (proj.json).
usage: python3 circles.py IN_DIR OUT_DIR PROJ_JSON"""
import sys, os, json, math, numpy as np
from PIL import Image, ImageDraw
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
P = json.load(open(sys.argv[3]))
def fr(t): return 1 + int(round(t * 24))
WIN = [('bulb', fr(1.26), fr(2.30)), ('face', fr(4.18), fr(5.80)), ('brain', fr(7.06), fr(8.40))]
PXS = 4; DRAW = 6                                   # draw-on frames
def circle(im, f):
    W, H = im.size; lw, lh = W // PXS, H // PXS; lay = None
    for name, a, b in WIN:
        if not (a <= f <= b): continue
        # smooth the tracked position a little (no jitter)
        ks = [P[str(k)][name] for k in range(max(a, f - 3), min(b, f + 3) + 1)]
        x, y, r, z = [sum(k[i] for k in ks) / len(ks) for i in range(4)]
        if z <= 0: continue
        if name == 'brain': y += 0.05
        cx, cy = x * lw, y * lh; R = max(7.0, min(lw * 0.38, r * lw)) * 1.1
        prog = min(1.0, (f - a + 1) / DRAW)
        if f > b - 3: pass
        lay = lay or Image.new('RGBA', (lw, lh), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        a0 = -2.2; span = 2 * math.pi * 1.08 * prog; n = max(3, int(80 * prog))
        pts = []
        for i in range(n + 1):
            ang = a0 + span * i / n
            rr = R * (1 + 0.05 * math.sin(3 * ang + 1.3)) * (1 + 0.04 * i / max(1, n))
            pts.append((cx + rr * math.cos(ang) * 1.05, cy + rr * math.sin(ang) * 0.95))
        d.line(pts, fill=(0, 0, 0, 255), width=4)
        d.line(pts, fill=(235, 25, 25, 255), width=2)
    if lay is None: return im
    A = np.array(lay); A[..., 3] = np.where(A[..., 3] > 0, 255, 0)
    lay = Image.fromarray(A, 'RGBA').resize((lw * PXS, lh * PXS), Image.NEAREST)
    base = im.convert('RGBA'); base.alpha_composite(lay); return base.convert('RGB')
for fn in sorted(os.listdir(SRC)):
    if fn.endswith('.png'): circle(Image.open(os.path.join(SRC, fn)).convert('RGB'), int(fn[:4])).save(os.path.join(OUT, fn))
print('circled')
