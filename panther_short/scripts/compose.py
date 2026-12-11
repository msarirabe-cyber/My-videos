"""Upscale the 720x1280 renders to 1080x1920 (Lanczos) and draw the yellow glow outline on the panthers on "panthers"
(frames GLOW0-GLOW1, masks from pt_render.py GLOW mode = filled projected triangles).
usage: compose.py FRAMES_DIR MASK_DIR OUT_DIR LAST"""
import sys, os
from PIL import Image, ImageFilter, ImageChops
FR, MK, OUT, LAST = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); os.makedirs(OUT, exist_ok=True)
G0, G1, FADE = 23, 48, 4
for f in range(1, LAST + 1):
    im = Image.open(f'{FR}/f{f:04d}.png').convert('RGB').resize((1080, 1920), Image.LANCZOS)
    mp = f'{MK}/m{f:04d}.png'
    if G0 <= f <= G1 and os.path.exists(mp):
        a = min(1.0, (f - G0 + 1) / FADE, (G1 - f + 1) / FADE)
        m = Image.open(mp).convert('L').resize((1080, 1920), Image.BILINEAR).point(lambda v: 255 if v > 127 else 0)
        ring = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(9)), m).filter(ImageFilter.GaussianBlur(2.5))
        ring = ring.point(lambda v: int(min(255, v * 1.6) * a))
        im = Image.composite(Image.new('RGB', im.size, (255, 236, 140)), im, ring)
    im.save(f'{OUT}/f_{f:04d}.png')
print('composed', LAST)
