"""Opening pull-back (Solo, Dec 30: movement in the first second, backing up). Over the first 1.2 s the whole picture starts
1.4x zoomed on the blue eye and eases out to 1.0, running into the Short's own pull-back that follows. The Short's
burned-in subtitle is first filled over with smooth skin (it must not be magnified) and then drawn again at its normal
size and place, in the same style. The Short's repeated frames in this stretch are replaced by the average of their
neighbours so the move doesn't stutter. usage: opening.py IN.mp4 OUT.mp4"""
import sys, os, subprocess, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
IN, OUT = sys.argv[1], sys.argv[2]; W, H = 1080, 1920; FPS = 30; T = 1.2; Z0 = 1.40; EXP = 1.6; CX, CY = 0.58 * W, 0.40 * H
NZ = int(round(T * FPS))
CAPS = [(0.0, ['IF YOU HAVE']), (0.60, ['BLUE EYES'])]          # the Short's own captions in this stretch (seen frame by frame)
from build_layer import layer
L = {tuple(c): layer(c) for _, c in CAPS}
def cap_at(t): return [c for t0, c in CAPS if t0 <= t + 1e-6][-1]
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', IN, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
def rd():
    b = dec.stdout.read(W * H * 3)
    return None if len(b) < W * H * 3 else np.frombuffer(b, np.uint8).reshape(H, W, 3)
head = [rd() for _ in range(NZ + 3)]
# repeated source frames: make a real in-between frame by warping the NEXT frame half way back toward the previous one
# (zoom about a centre + shift, found by a search on the picture above the subtitles)
def small(a): return np.asarray(Image.fromarray(a[:1300]).resize((270, 325), Image.BILINEAR).convert('L'), np.float32)
def warp(a, s, dx, dy, size=(W, H)):           # crop-in by s (>1) about (CX+dx, CY+dy), back to full size
    w, h = W / s, H / s; x0 = CX + dx - w * (CX / W); y0 = CY + dy - h * (CY / H)
    return np.asarray(Image.fromarray(a).resize(size, Image.LANCZOS, box=(x0, y0, x0 + w, y0 + h)))
def fit(prev, nxt):
    P = small(prev); best = None
    for s in np.arange(1.0, 1.15, 0.0025):
        for dx in range(-40, 41, 8):
            for dy in range(-40, 41, 8):
                w, h = W / s, H / s; x0 = CX + dx - w * (CX / W); y0 = CY + dy - h * (CY / H)
                if x0 < 0 or y0 < 0 or x0 + w > W or y0 + h > H: continue
                Q = np.asarray(Image.fromarray(nxt[:int(y0 + h * 1300 / H) + 1] if False else nxt).resize((W // 4, H // 4), Image.BILINEAR,
                     box=(x0, y0, x0 + w, y0 + h)).convert('L'), np.float32)[:325]
                e = np.abs(Q - P).mean()
                if best is None or e < best[0]: best = (e, s, dx, dy)
    return best
fixed = list(head); NFIX = NZ + 2
dup = [j > 0 and np.abs(head[j].astype(np.int16) - head[j - 1]).mean() < 0.3 for j in range(len(head))]
for j in range(1, NFIX):
    if not dup[j]: continue
    p = j - 1
    while dup[p]: p -= 1
    q = j + 1
    while q < len(head) and dup[q]: q += 1
    if q >= len(head): continue
    e, s, dx, dy = fit(head[p], head[q])
    if e > 10: print('skip', j, 'fit error', round(e, 1)); continue
    g = 1 - (j - p) / (q - p)                 # how far back from the next distinct frame
    fixed[j] = (warp(head[q], s ** g, dx * g, dy * g), True); print('in-between', j, p, q, round(s, 4), dx, dy, round(e, 2), flush=True)
for j in range(len(fixed)):
    if not isinstance(fixed[j], tuple): fixed[j] = (fixed[j], False)
def smooth(rows):
    r = rows.mean(0); k = np.ones(81) / 81
    return np.stack([np.convolve(np.pad(r[:, c], 40, mode='edge'), k, 'valid') for c in range(3)], -1)[None]
for j in range(NFIX):
    if j >= NZ and not fixed[j][1]: enc.stdin.write(np.ascontiguousarray(fixed[j][0]).tobytes()); continue
    a = fixed[j][0].astype(np.float32).copy(); u = min(1, j / NZ); z = 1 + (Z0 - 1) * (1 - u) ** EXP
    r0, r1 = 1365, 1595; wgt = np.linspace(0, 1, r1 - r0)[:, None, None]
    fill = smooth(a[1320:1362]) * (1 - wgt) + smooth(a[1598:1640]) * wgt     # remove the burned subtitle,
    al0 = L[tuple(cap_at(j / FPS))][..., 3]; xs = np.where(al0.max(0) > 10)[0]  # only across its own width
    xa, xb = xs.min() - 25, xs.max() + 25; cx = np.arange(W)[None, :, None]
    m = np.clip(np.minimum(cx - xa, xb - cx) / 20.0, 0, 1)
    ry = np.arange(r1 - r0)[:, None, None]; mv = np.clip(np.minimum(ry, r1 - r0 - 1 - ry) / 24.0, 0, 1)
    m = m * mv
    a[r0:r1] = fill * m + a[r0:r1] * (1 - m)
    w, h = W / z, H / z; x0 = min(max(CX - w * (CX / W), 0), W - w); y0 = min(max(CY - h * (CY / H), 0), H - h)
    zz = np.asarray(Image.fromarray(a.astype(np.uint8)).resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + w, y0 + h)), np.float32)
    lo = L[tuple(cap_at(j / FPS))]; al = lo[..., 3:4] / 255.0
    out = (zz * (1 - al) + lo[..., :3] * al).astype(np.uint8)
    enc.stdin.write(np.ascontiguousarray(out).tobytes())
for f in head[NFIX:]:
    enc.stdin.write(np.ascontiguousarray(f).tobytes())
n = len(head)
while True:
    f = rd()
    if f is None: break
    enc.stdin.write(np.ascontiguousarray(f).tobytes()); n += 1
enc.stdin.close(); enc.wait(); print('frames', n, 'opening frames', NZ)
