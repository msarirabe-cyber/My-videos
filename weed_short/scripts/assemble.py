"""Join the rendered parts into one frame sequence (1..585):
room 1-210, soft dissolve room->street 211-216 (7.0 s), street 217-420 (officers out of the car: soft dissolve 308-314), soft dissolve porch->back seat 421-427 (14.0 s,
time jump: frames rendered from street_pre.blend fade into street.blend), street 428-585.
python3 assemble.py <room_dir> <street_dir> <street_pre_dir> <out_dir>"""
import sys, os
from PIL import Image
room, street, pre, out = sys.argv[1:5]; os.makedirs(out, exist_ok=True)
def ld(d, f): return Image.open(os.path.join(d, f'{f:04d}.png')).convert('RGB')
for f in range(1, 586):
    if f <= 210: im = ld(room, f)
    elif f <= 216: u = (f - 210) / 7; im = Image.blend(ld(room, f), ld(street, f), u)
    elif 308 <= f <= 314: u = (f - 307) / 8; im = Image.blend(ld(pre, f), ld(street, f), u)
    elif 421 <= f <= 427: u = (f - 420) / 8; im = Image.blend(ld(pre, f), ld(street, f), u)
    else: im = ld(street, f)
    im.save(os.path.join(out, f'{f:04d}.png'))
print('assembled 585 frames ->', out)
