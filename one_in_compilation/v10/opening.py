"""Opening pull-back (Solo, Dec 30: movement in the first second, backing up): over the first 1.1 s the picture starts
1.35x zoomed on the blue eye and eases out to 1.0 (fast start, soft landing), joining the Short's own pull-back that
follows. The caption band (y 1300-1660) is taken from the unzoomed frame so the subtitle stays its normal size and place
(feathered 40 px; it sits on smooth skin in these frames). usage: opening.py IN.mp4 OUT.mp4"""
import sys, subprocess, numpy as np
from PIL import Image
IN, OUT = sys.argv[1], sys.argv[2]; W, H = 1080, 1920; FPS = 30; T = 1.1; Z0 = 1.35; CX, CY = 0.58 * W, 0.40 * H
NZ = int(round(T * FPS))
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', IN, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
y = np.arange(H)[:, None, None].astype(np.float32)
m = np.clip(np.minimum(y - 1300, 1660 - y) / 40.0, 0, 1)      # 1 inside the caption band, feathered
j = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    a = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    if j < NZ:
        u = j / NZ; z = 1 + (Z0 - 1) * (1 - u) ** 2.2                # ease-out: fastest at frame 0, lands soft
        w, h = W / z, H / z; x0 = min(max(CX - w * (CX / W), 0), W - w); y0 = min(max(CY - h * (CY / H), 0), H - h)
        src = a.astype(np.float32).copy()            # the subtitle must not be magnified: fill its rows from the skin
        r0, r1 = 1380, 1570                          # just above and below it (smooth vertical blend), then zoom
        wgt = np.linspace(0, 1, r1 - r0)[:, None, None]
        def smooth(rows):                            # row average, blurred sideways so no lash or edge streaks
            r = rows.mean(0); k = np.ones(81) / 81
            return np.stack([np.convolve(np.pad(r[:, c], 40, mode='edge'), k, 'valid') for c in range(3)], -1)[None]
        top, bot = smooth(src[1300:1370]), smooth(src[1580:1650])
        src[r0:r1] = top * (1 - wgt) + bot * wgt
        zz = np.asarray(Image.fromarray(src.astype(np.uint8)).resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + w, y0 + h)), np.float32)
        a = (zz * (1 - m) + a.astype(np.float32) * m).astype(np.uint8)
    enc.stdin.write(np.ascontiguousarray(a).tobytes()); j += 1
enc.stdin.close(); enc.wait(); print('frames', j, 'zoomed', NZ)
