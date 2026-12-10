"""Red hand-drawn circles (PS1 pixel style) around the bulb ("dimly lit"), the creepy reflection face
("strange faces") and the brain ("brain"). Screen positions come from anim.py -- proj (proj.json).
usage: python3 circles.py IN_DIR OUT_DIR PROJ_JSON"""
import sys, os, json, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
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
    lay = extras(lay, f, lw, lh)
    if lay is None: return im
    A = np.array(lay); A[..., 3] = np.where(A[..., 3] > 0, 255, 0)
    lay = Image.fromarray(A, 'RGBA').resize((lw * PXS, lh * PXS), Image.NEAREST)
    base = im.convert('RGBA'); base.alpha_composite(lay); return base.convert('RGB')
# small circles on the changed places of the reflection ("fills in the gaps"): offsets from the tracked
# reflection face centre, in units of its projected size (measured on frame 300)
GAPS = [(-0.19, -0.27), (0.36, -0.11), (0.07, 0.07), (0.07, 0.20)]     # brow/eye, other eye, nose, mouth
G0, G1 = fr(12.10), fr(13.05)
FONT = ImageFont.truetype('/home/user/My-videos/nyshark_short/assets/fonts/PixelifySans-Medium.ttf', 22)
U0, U1 = fr(9.82), fr(10.55)                                          # "UGLY" arrow at the guy
def extras(lay, f, lw, lh):
    if G0 <= f <= G1:
        lay = lay or Image.new('RGBA', (lw, lh), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        x, y, r, z = P[str(f)]['face']; k = r / 0.477
        for i, (dx, dy) in enumerate(GAPS):
            a = G0 + 3 * i
            if f < a: continue
            prog = min(1.0, (f - a + 1) / 4); R = 5.5 * k; n = max(3, int(40 * prog))
            cx, cy = (x + dx * r) * lw, (y + dy * r) * lh
            pts = [(cx + R * 1.1 * math.cos(-2 + 2 * math.pi * 1.1 * prog * j / n), cy + R * math.sin(-2 + 2 * math.pi * 1.1 * prog * j / n)) for j in range(n + 1)]
            d.line(pts, fill=(0, 0, 0, 255), width=3); d.line(pts, fill=(235, 25, 25, 255), width=1)
    if U0 <= f <= U1:
        lay = lay or Image.new('RGBA', (lw, lh), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); d.fontmode = '1'
        i = f - U0; s = min(1.0, (i + 1) / 4)
        tip = (0.37 * lw, 0.41 * lh); tail = (0.30 * lw, 0.56 * lh)
        tip_now = (tail[0] + (tip[0] - tail[0]) * s, tail[1] + (tip[1] - tail[1]) * s)
        for col, w in (((0, 0, 0, 255), 7), ((235, 25, 25, 255), 4)):
            d.line([tail, tip_now], fill=col, width=w)
            ang = math.atan2(tip_now[1] - tail[1], tip_now[0] - tail[0]); L = 11 if w == 7 else 9
            hd = [tip_now, (tip_now[0] - L * math.cos(ang - 0.55), tip_now[1] - L * math.sin(ang - 0.55)),
                  (tip_now[0] - L * math.cos(ang + 0.55), tip_now[1] - L * math.sin(ang + 0.55))]
            d.polygon(hd, fill=col)
        if i >= 2:
            tx, ty = 0.30 * lw, 0.62 * lh + (1 if i % 8 < 4 else 0)
            d.text((tx + 1, ty + 2), 'UGLY', font=FONT, fill=(20, 10, 30, 255), stroke_width=2, stroke_fill=(20, 10, 30, 255), anchor='mm')
            d.text((tx, ty), 'UGLY', font=FONT, fill=(255, 220, 40, 255), stroke_width=2, stroke_fill=(150, 0, 0, 255), anchor='mm')
    return lay
SUB3D = os.path.join(os.path.dirname(sys.argv[3]), 'btn')            # low-poly PS1 3D subscribe button (button3d.py)
for fn in sorted(os.listdir(SRC)):
    if not fn.endswith('.png'): continue
    im = circle(Image.open(os.path.join(SRC, fn)).convert('RGB'), int(fn[:4]))
    sp = os.path.join(SUB3D, fn)
    if os.path.exists(sp):
        lg = Image.open(sp).convert('RGBA'); im = im.convert('RGBA')
        im.alpha_composite(lg, (0, -int(lg.height * 0.33))); im = im.convert('RGB')   # upper part of the frame
    im.save(os.path.join(OUT, fn))
print('circled')
