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
head = [rd() for _ in range(NZ + 2)]
# de-duplicate repeated frames in the opening stretch
fixed = list(head)
for j in range(1, NZ + 1):
    if np.abs(head[j].astype(np.int16) - head[j - 1]).mean() < 0.3:
        fixed[j] = ((head[j - 1].astype(np.uint16) + head[j + 1]) // 2).astype(np.uint8)
def smooth(rows):
    r = rows.mean(0); k = np.ones(81) / 81
    return np.stack([np.convolve(np.pad(r[:, c], 40, mode='edge'), k, 'valid') for c in range(3)], -1)[None]
for j in range(NZ):
    a = fixed[j].astype(np.float32).copy(); u = j / NZ; z = 1 + (Z0 - 1) * (1 - u) ** EXP
    r0, r1 = 1385, 1575; wgt = np.linspace(0, 1, r1 - r0)[:, None, None]
    fill = smooth(a[1330:1380]) * (1 - wgt) + smooth(a[1580:1630]) * wgt     # remove the burned subtitle,
    al0 = L[tuple(cap_at(j / FPS))][..., 3]; xs = np.where(al0.max(0) > 10)[0]  # only across its own width
    xa, xb = xs.min() - 25, xs.max() + 25; cx = np.arange(W)[None, :, None]
    m = np.clip(np.minimum(cx - xa, xb - cx) / 20.0, 0, 1)
    a[r0:r1] = fill * m + a[r0:r1] * (1 - m)
    w, h = W / z, H / z; x0 = min(max(CX - w * (CX / W), 0), W - w); y0 = min(max(CY - h * (CY / H), 0), H - h)
    zz = np.asarray(Image.fromarray(a.astype(np.uint8)).resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + w, y0 + h)), np.float32)
    lo = L[tuple(cap_at(j / FPS))]; al = lo[..., 3:4] / 255.0
    out = (zz * (1 - al) + lo[..., :3] * al).astype(np.uint8)
    enc.stdin.write(np.ascontiguousarray(out).tobytes())
for f in head[NZ:]:
    enc.stdin.write(np.ascontiguousarray(f).tobytes())
n = NZ + 2
while True:
    f = rd()
    if f is None: break
    enc.stdin.write(np.ascontiguousarray(f).tobytes()); n += 1
enc.stdin.close(); enc.wait(); print('frames', n, 'opening frames', NZ)
