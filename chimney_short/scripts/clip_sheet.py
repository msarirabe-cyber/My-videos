"""Stick-figure contact sheet of a BVH clip (side + front view) to pick sections."""
import sys, os
sys.path.insert(0, "/home/user/My-videos/mocap")
import numpy as np, mocap
from PIL import Image, ImageDraw, ImageFont
name, step = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
b = mocap.load_clip(name); W, P = b.fk(b.local, b.root_pos)
F = len(P); dt = b.frame_time
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
times = np.arange(0, F * dt, step)
cols = 12; tw, th = 130, 150; rows = (len(times) + cols - 1) // cols
sheet = Image.new("RGB", (cols * tw, rows * th), (250, 250, 250)); d = ImageDraw.Draw(sheet)
P = P / 100.0 if np.abs(P).max() > 50 else P
lo = P.reshape(-1, 3).min(0); hi = P.reshape(-1, 3).max(0)
for k, t in enumerate(times):
    f = min(int(t / dt), F - 1); ox, oy = (k % cols) * tw, (k // cols) * th
    p = P[f]; c = p[0]
    s = 140 / max(2.2, hi[2] - lo[2] + 0.2)
    for view, dx in ((0, 0), (1, 65)):
        for j, par in enumerate(b.parents):
            if par < 0: continue
            a, bb = p[par], p[j]
            ax = (a[1] - c[1]) if view == 0 else (a[0] - c[0]); bx = (bb[1] - c[1]) if view == 0 else (bb[0] - c[0])
            col = (200, 40, 40) if "Left" in b.names[j] else ((40, 40, 200) if "Right" in b.names[j] else (30, 30, 30))
            d.line([(ox + dx + 32 + ax * s * 0.5, oy + 135 - (a[2] - lo[2]) * s * 0.9), (ox + dx + 32 + bx * s * 0.5, oy + 135 - (bb[2] - lo[2]) * s * 0.9)], fill=col, width=2)
    d.text((ox + 3, oy + 2), f"{t:.1f}s", font=font, fill=(0, 0, 0))
out = f"/tmp/claude-0/-home-user-My-videos/fdfdd27b-5886-53c1-b1cb-46387ab8728b/scratchpad/clip_{os.path.basename(name)}.png"
sheet.save(out); print(out, F * dt)
