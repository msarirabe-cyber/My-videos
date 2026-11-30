"""Assemble the final frames from the segment renders + IDIOT pop-up, then encode with sound.
   python3 assemble.py <out_dir> [last_frame] [scale_w scale_h]
Segments: A parts/segA (1-96), B parts/segB (90-196), C parts/segC (195-291), D parts/segD (291-516).
6-frame dissolve A->B over 90-95. B->C and C->D are continuous camera hand-offs (C/D own their first frame)."""
import sys, os, json, math
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); VID = os.path.dirname(HERE)
out = sys.argv[1]; last = int(sys.argv[2]) if len(sys.argv) > 2 else 516
os.makedirs(out, exist_ok=True)
P = lambda seg, f: f'{VID}/parts/{seg}/f{f:04d}.png'
head = json.load(open(VID + '/build/head_track.json'))
FONT = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf', 150)
POP = 16          # IDIOT pop-up frames 1..POP (while his face is in frame)


def src(f):
    if f <= 89:
        return Image.open(P('segA', f)).convert('RGB')
    if f <= 95:
        a = Image.open(P('segA', f)).convert('RGB'); b = Image.open(P('segB', f)).convert('RGB')
        return Image.blend(a, b, (f - 89) / 7)
    if f <= 194:
        return Image.open(P('segB', f)).convert('RGB')
    if f <= 286:
        return Image.open(P('segC', f)).convert('RGB')
    if f <= 290:   # soft hand-off C -> D (the two segments' man/camera differ slightly at 291)
        a = Image.open(P('segC', f)).convert('RGB'); b = Image.open(P('segD', 291)).convert('RGB')
        return Image.blend(a, b, (f - 286) / 5)
    return Image.open(P('segD', f)).convert('RGB')


def idiot(im, f):
    W, H = im.size; d = ImageDraw.Draw(im)
    hx, hy = head[str(f)]
    hx = min(max(hx, 0.08), 0.92) * W; hy = min(max(hy, 0.05), 0.95) * H
    # pop: scale 0.5 -> 1.15 -> 1.0 over the first 6 frames, fade out over the last 4
    k = min(1.0, (f - 1) / 4); s = 0.5 + 0.65 * k if f <= 5 else (1.15 - 0.15 * min(1, (f - 5) / 3))
    fnt = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf', int(140 * s * W / 1080))
    tx, ty = W * 0.50, H * 0.50
    tw = d.textlength('IDIOT', font=fnt)
    d.text((tx - tw / 2, ty), 'IDIOT', font=fnt, fill=(255, 40, 30), stroke_width=int(10 * W / 1080), stroke_fill=(0, 0, 0))
    # arrow from under the word to the head (stops short of the face)
    x0, y0 = tx, ty - fnt.size * 0.05
    dx, dy = hx - x0, hy - y0; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    x1, y1 = hx - ux * 0.07 * H, hy - uy * 0.07 * H
    lw = int(16 * W / 1080)
    for col, wd in (((0, 0, 0), lw + 10), ((255, 40, 30), lw)):
        d.line([(x0, y0), (x1, y1)], fill=col, width=wd)
        ah = 0.045 * H; px, py = -uy, ux
        tri = [(x1 + ux * ah * 0.6, y1 + uy * ah * 0.6), (x1 - ux * ah * 0.5 + px * ah * 0.55, y1 - uy * ah * 0.5 + py * ah * 0.55),
               (x1 - ux * ah * 0.5 - px * ah * 0.55, y1 - uy * ah * 0.5 - py * ah * 0.55)]
        d.polygon(tri, fill=col)
    return im


def seg_of(f):
    return 'segA' if f <= 92 else 'segB' if f <= 194 else 'segC' if f <= 290 else 'segD'


def sticker(im, f):
    """in-scene subscribe stickers (decal_pass.py renders, occlusion included), shaded to the room light"""
    import numpy as np
    p = f'{VID}/parts/decal_{seg_of(f)}/f{f:04d}.png'
    if not os.path.exists(p):
        return im
    d = np.asarray(Image.open(p).convert('RGBA')).copy()
    d[..., 3] = np.where(d[..., 3] < 40, 0, d[..., 3])          # drop faint holdout noise
    d = Image.fromarray(d)
    a = np.asarray(d)[..., 3] > 8
    if not a.any():
        return im
    ys, xs = np.where(a)
    x0, x1, y0, y1 = max(xs.min() - 30, 0), xs.max() + 30, max(ys.min() - 30, 0), ys.max() + 30
    reg = np.asarray(im.crop((x0, y0, x1, y1)).convert('L'), float) / 255
    k = float(np.clip(np.median(reg) / 0.62, 0.35, 1.0))
    arr = np.asarray(d).astype(float); arr[..., :3] *= k
    return Image.alpha_composite(im.convert('RGBA'), Image.fromarray(arr.astype('uint8'))).convert('RGB')


for f in range(1, last + 1):
    im = src(f)
    if 419 <= f <= 470:          # the 10-16 spp fire/blast frames carry render grain: light median clean-up
        from PIL import ImageFilter
        im = im.filter(ImageFilter.MedianFilter(3))
    im = sticker(im, f)
    # match exposure between scenes (review: desk too bright/pale, kitchen close-up washed out) - same grade for a whole span
    from PIL import ImageEnhance
    if 93 <= f <= 194:
        im = ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(0.92)).enhance(1.06)
    elif 241 <= f <= 290:
        im = ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(0.95)).enhance(1.06)
    im.save(f'{out}/f{f:04d}.png')
print('frames', last)
