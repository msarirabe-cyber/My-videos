"""stick-figure strips of mocap clips (to choose sections):  python clipview.py out.jpg clip:t0:t1:step ..."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'mocap'))
import numpy as np, mocap
from PIL import Image, ImageDraw
specs = sys.argv[2:]; CW, CH = 110, 150; rows = []
for sp in specs:
    name, t0, t1, st = sp.split(':'); t0, t1, st = float(t0), float(t1), float(st)
    b = mocap.load_clip(name); W, P = b.fk(b.local, b.root_pos); P = P[1:]
    u = P[:, b.idx['Head'], 2].max()
    ts = np.arange(t0, min(t1, len(P) / 30 - 0.04), st)
    im = Image.new('RGB', (CW * len(ts) + 150, CH * 2), (255, 255, 255)); d = ImageDraw.Draw(im)
    d.text((2, 2), f'{name} (top: side view, facing right = forward at t0; bottom: from above)', fill=(0, 0, 0))
    f0 = int(ts[0] * 30); hy = mocap.yaw_of(b.local[f0 + 1, b.idx['Hips']])
    c, s = np.cos(-hy), np.sin(-hy)
    for k, t in enumerate(ts):
        f = int(t * 30); p = P[f] - [P[f0, 0, 0], P[f0, 0, 1], 0]
        q = np.stack([p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c, p[:, 2]], 1) / u     # facing -Y after unrotation
        ox = 150 + k * CW + CW / 2 - (q[b.idx['Hips'], 1] * -1 - 0) * 0
        for view in (0, 1):
            for j, par in enumerate(b.parents):
                if par < 0: continue
                n = b.names[j]; col = (220, 30, 30) if n.startswith('Left') else ((30, 60, 220) if n.startswith('Right') else (0, 0, 0))
                if view == 0:   # side: forward (-y) to the right, z up
                    a = (ox - (q[par, 1] - q[b.idx['Hips'], 1]) * 62, CH - 12 - q[par, 2] * 115); e = (ox - (q[j, 1] - q[b.idx['Hips'], 1]) * 62, CH - 12 - q[j, 2] * 115)
                else:           # top: x to the right, forward up
                    a = (ox + (q[par, 0] - q[b.idx['Hips'], 0]) * 62, CH + CH / 2 + (q[par, 1] - q[b.idx['Hips'], 1]) * 62); e = (ox + (q[j, 0] - q[b.idx['Hips'], 0]) * 62, CH + CH / 2 + (q[j, 1] - q[b.idx['Hips'], 1]) * 62)
                d.line((a, e), fill=col, width=2)
        d.text((150 + k * CW + 2, CH - 11), f'{t:.1f}  x{q[b.idx["Hips"],0]:+.1f} f{-q[b.idx["Hips"],1]:+.1f}', fill=(0, 120, 0))
    rows.append(im)
Wd = max(r.width for r in rows); S = Image.new('RGB', (Wd, sum(r.height for r in rows)), (255, 255, 255)); y = 0
for r in rows: S.paste(r, (0, y)); y += r.height
S.save(sys.argv[1], quality=80); print(S.size)
