"""Downsample a CMU/cgspeed 120 fps BVH to 30 fps (keeps the frame-0 T-pose).
Usage: python3 tools_downsample.py SRC.bvh DST.bvh [step=4] [max_seconds=40]"""
import sys
src, dst = sys.argv[1], sys.argv[2]
step = int(sys.argv[3]) if len(sys.argv) > 3 else 4
max_s = float(sys.argv[4]) if len(sys.argv) > 4 else 40.0
lines = open(src).read().splitlines()
i = next(k for k, l in enumerate(lines) if l.startswith('Frame Time'))
ft = float(lines[i].split()[-1])
frames = [l for l in lines[i + 1:] if l.strip()]
keep = [frames[0]] + frames[1::step]
keep = keep[:1 + int(max_s / (ft * step))]
# trim numbers to 4 decimals to keep files small
keep = [' '.join(f'{float(v):.4f}'.rstrip('0').rstrip('.') for v in l.split()) for l in keep]
hdr = [l for l in lines[:i] if not l.startswith('Frames')]
with open(dst, 'w') as f:
    f.write('\n'.join(hdr + [f'Frames: {len(keep)}', f'Frame Time: {ft * step:.7f}'] + keep) + '\n')
