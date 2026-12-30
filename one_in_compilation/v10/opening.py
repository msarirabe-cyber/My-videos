"""Opening pull-back (Solo, Dec 30: movement in the first second, backing up). Over the first 1.2 s the whole picture starts
1.4x zoomed on the blue eye and eases out to 1.0, running into the Short's own pull-back that follows. The Short's
burned-in subtitle is first filled over with smooth skin (it must not be magnified) and then drawn again at its normal
size and place, in the same style. The Short's repeated frames in this stretch are replaced by the average of their
neighbours so the move doesn't stutter. usage: opening.py IN.mp4 OUT.mp4"""
import sys, os, subprocess, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
IN, OUT = sys.argv[1], sys.argv[2]; W, H = 1080, 1920; FPS = 30; T = 1.2; Z0 = 1.40; EXP = 1.3; CX, CY = 0.58 * W, 0.40 * H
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
NFIX = NZ   # frames 0..NZ-1 are rebuilt; NZ onward are the original frames
def smooth(rows):
    r = rows.mean(0); k = np.ones(81) / 81
    return np.stack([np.convolve(np.pad(r[:, c], 40, mode='edge'), k, 'valid') for c in range(3)], -1)[None]
def paint(a, t):                                # remove the burned subtitle (only across its own width), feathered
    a = a.astype(np.float32).copy(); r0, r1 = 1365, 1595; wgt = np.linspace(0, 1, r1 - r0)[:, None, None]
    fill = smooth(a[1320:1362]) * (1 - wgt) + smooth(a[1598:1640]) * wgt
    al0 = L[tuple(cap_at(t))][..., 3]; xs = np.where(al0.max(0) > 10)[0]
    xa, xb = xs.min() - 35, xs.max() + 35; cx = np.arange(W)[None, :, None]
    m = np.clip(np.minimum(cx - xa, xb - cx) / 20.0, 0, 1)
    ry = np.arange(r1 - r0)[:, None, None]; m = m * np.clip(np.minimum(ry, r1 - r0 - 1 - ry) / 24.0, 0, 1)
    a[r0:r1] = fill * m + a[r0:r1] * (1 - m); return a.astype(np.uint8)
# the Short's distinct frames in this stretch, spread evenly over the output frames (its repeats made the move stutter);
# an output frame that falls between two distinct frames is the later one warped part of the way back (zoom + shift)
dup = [j > 0 and np.abs(head[j].astype(np.int16) - head[j - 1]).mean() < 0.3 for j in range(len(head))]
uniq = [j for j in range(NZ + 1) if not dup[j]]           # includes frame NZ (the first original frame after the edit)
P = {j: paint(head[j], j / FPS) for j in uniq}
fits = {}
out_src = []
for j in range(NZ):
    x = j * (len(uniq) - 1) / NZ; k = int(np.floor(x)); f = x - k
    if f < 0.04: out_src.append(P[uniq[k]]); continue
    if k not in fits: fits[k] = fit(P[uniq[k]], P[uniq[k + 1]]); print('fit', uniq[k], uniq[k + 1], [round(float(v), 4) for v in fits[k]], flush=True)
    e, sc, dx, dy = fits[k]; g = 1 - f
    out_src.append(warp(P[uniq[k + 1]], sc ** g, dx * g, dy * g))
for j in range(NZ):
    a = out_src[j]; u = j / NZ; z = 1 + (Z0 - 1) * (1 - u) ** EXP
    w, h = W / z, H / z; x0 = min(max(CX - w * (CX / W), 0), W - w); y0 = min(max(CY - h * (CY / H), 0), H - h)
    zz = np.asarray(Image.fromarray(a).resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + w, y0 + h)), np.float32)
    lo = L[tuple(cap_at(j / FPS))]; al = lo[..., 3:4] / 255.0
    enc.stdin.write(np.ascontiguousarray((zz * (1 - al) + lo[..., :3] * al).astype(np.uint8)).tobytes())
for f in head[NFIX:]:
    enc.stdin.write(np.ascontiguousarray(f).tobytes())
n = len(head)
while True:
    f = rd()
    if f is None: break
    enc.stdin.write(np.ascontiguousarray(f).tobytes()); n += 1
enc.stdin.close(); enc.wait(); print('frames', n, 'opening frames', NZ)
