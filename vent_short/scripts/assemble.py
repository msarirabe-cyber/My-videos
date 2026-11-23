"""join the section renders into one frame sequence with soft 6-frame dissolves at the scene changes.
python3 assemble.py <render_root> <out_dir>   (render_root holds night/ night_alt/ duct/ lapse/ morn/ day/)"""
import sys, os
from PIL import Image
R, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
CUTS = [(241, 'night', 'duct'), (450, 'duct', 'lapse'), (527, 'lapse', 'morn'), (783, 'morn', 'day')]
INNER = {'night': 157, 'morn': 619}           # dissolve inside the night section (climb time jump) uses night_alt
def src(f):
    s = 'night'
    for c, a, b in CUTS:
        if f >= c: s = b
    return s
def load(sec, f):
    return Image.open(f'{R}/{sec}/f{f:04d}.jpg').convert('RGB')
def frame(f):
    for c, a, b in CUTS:
        if c - 3 <= f <= c + 2:
            w = (f - (c - 3) + 0.5) / 6.0
            return Image.blend(load(a, f), load(b, f), w)
    s = src(f)
    if s in INNER:
        c = INNER[s]
        if c - 3 <= f <= c + 2 and os.path.exists(f'{R}/{s}_alt/f{f:04d}.jpg'):
            w = (f - (c - 3) + 0.5) / 6.0
            main, alt = load(s, f), load(s + '_alt', f)
            return Image.blend(main, alt, w) if f < c else Image.blend(alt, main, w)
    return load(s, f)
N = int(sys.argv[3]) if len(sys.argv) > 3 else 1065
for f in range(1, N + 1):
    frame(f).save(f'{OUT}/f{f:04d}.jpg', quality=92)
print('assembled', N)
