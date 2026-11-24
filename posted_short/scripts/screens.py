"""per-frame monitor images for shots 9-11: the posted clip playing, a cursor that clicks the heart then the red button"""
import sys, math
from PIL import Image, ImageDraw
sys.path.insert(0, '.')
from ui import heart
GEN = '/home/user/My-videos/posted_short/work/gen'
W, H = 1280, 720
vid = Image.open(GEN + '/pov_still.png').convert('RGB')
def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def cursor(d, x, y, s=1.0):
    pts = [(0, 0), (0, 34), (9, 26), (15, 40), (21, 37), (15, 24), (26, 24)]
    P = [(x + px * s, y + py * s) for px, py in pts]
    d.polygon(P, fill=(255, 255, 255), outline=(0, 0, 0)); d.line(P + [P[0]], fill=(0, 0, 0), width=2)
LIKE, SUB = 410, 439          # click frames (13.64 s, 14.60 s)
import os
os.makedirs(GEN + '/scr', exist_ok=True)
vx, vy, vw, vh = 40, 40, int((H - 220) * 16 / 9), H - 220
by = vy + vh + 30
heart_c = (vx + vw - 330, by + 35); sub_c = (vx + vw - 230 + 105, by + 8 + 29)
for f in range(370, 485):
    im = Image.new('RGB', (W, H), (18, 18, 20)); d = ImageDraw.Draw(im)
    # the video: slow push on his posing frame (it is playing)
    z = 1.0 + 0.0015 * (f - 370)
    cw, ch = int(vid.width / z), int(vid.height / z)
    vv = vid.crop(((vid.width - cw) // 2, (vid.height - ch) // 3, (vid.width - cw) // 2 + cw, (vid.height - ch) // 3 + ch))
    # fit portrait clip in a 16:9 player with dark sides
    t = vv.resize((int(vh * vv.width / vv.height), vh)); im.paste((8, 8, 8), (vx, vy, vx + vw, vy + vh)); im.paste(t, (vx + (vw - t.width) // 2, vy))
    prog = 0.1 + 0.004 * (f - 370)
    d.rectangle([vx, vy + vh - 8, vx + vw, vy + vh], fill=(90, 90, 95)); d.rectangle([vx, vy + vh - 8, vx + int(vw * prog), vy + vh], fill=(220, 40, 40))
    d.ellipse([vx, by, vx + 70, by + 70], fill=(120, 130, 150))
    d.rounded_rectangle([vx + 90, by + 8, vx + 390, by + 28], 10, fill=(150, 150, 155)); d.rounded_rectangle([vx + 90, by + 42, vx + 270, by + 58], 8, fill=(95, 95, 100))
    liked = f >= LIKE + 1; pop = 1.0 + (0.35 * math.sin(min(1, (f - LIKE) / 6) * math.pi) if LIKE <= f <= LIKE + 6 else 0)
    hx, hy = heart_c
    d.ellipse([hx - 42, hy - 42, hx + 42, hy + 42], fill=(45, 45, 50)); heart(d, hx, hy + 2, 26 * pop, (235, 50, 70) if liked else (200, 200, 205))
    subbed = f >= SUB + 1; sx, sy = vx + vw - 230, by + 8
    press = 3 if SUB <= f <= SUB + 3 else 0
    d.rounded_rectangle([sx + press, sy + press, sx + 210 - press, sy + 58 - press], 29, fill=(70, 70, 75) if subbed else (215, 30, 35))
    for k in range(4):
        yy = 40 + k * 150; xx = vx + vw + 30; d.rounded_rectangle([xx, yy, W - 40, yy + 120], 10, fill=(50 + 8 * k, 55 + 5 * k, 62))
    # cursor path: rest -> heart (click) -> button (click)
    p0 = (vx + vw * 0.55, vy + vh * 0.6)
    if f < LIKE: k = ease((f - 392) / (LIKE - 392)); cx, cy = p0[0] + (hx - p0[0]) * k, p0[1] + (hy - p0[1]) * k
    elif f < LIKE + 12: cx, cy = hx, hy
    elif f < SUB: k = ease((f - LIKE - 12) / (SUB - LIKE - 12)); cx, cy = hx + (sub_c[0] - hx) * k, hy + (sub_c[1] - hy) * k
    else: cx, cy = sub_c
    cursor(d, cx - 4, cy - 2, 1.4)
    im.save(f'{GEN}/scr/scr_{f:04d}.png')
print('ok')
