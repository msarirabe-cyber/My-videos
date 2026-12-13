"""Join the beach (1-177) and jungle (172-302) renders with a 6-frame dissolve (172-177), upscale 720x1280 -> 1080x1920 (Lanczos).
usage: compose.py PARTS_DIR OUT_DIR"""
import sys, os
from PIL import Image
P, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
D0, D1, LAST = 172, 177, 302
for f in range(1, LAST + 1):
    if f < D0: im = Image.open(f'{P}/beach/f{f:04d}.png').convert('RGB')
    elif f > D1: im = Image.open(f'{P}/jungle/f{f:04d}.png').convert('RGB')
    else:
        a = (f - D0 + 1) / (D1 - D0 + 2)
        im = Image.blend(Image.open(f'{P}/beach/f{f:04d}.png').convert('RGB'), Image.open(f'{P}/jungle/f{f:04d}.png').convert('RGB'), a)
    im.resize((1080, 1920), Image.LANCZOS).save(f'{OUT}/f_{f:04d}.png')
print('composed', LAST)
