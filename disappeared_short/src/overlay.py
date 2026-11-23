"""2D layers copied from the reference: discretion card, countdown timer, on-screen lines.
All sizes are relative to the frame width so it works at 540x960 (preview) and 1080x1920 (final)."""
import os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts')

def font(name, size, weight=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    if weight is not None:
        try:
            axes = f.get_variation_axes(); vals = []
            for a in axes:
                n = a.get('name', b'')
                n = n.decode() if isinstance(n, bytes) else n
                vals.append(weight if n.lower().startswith('weight') else a['default'])
            f.set_variation_by_axes(vals)
        except Exception:
            pass
    return f

def _fade(t, t0, t1, fin=0.6, fout=0.5):
    if t < t0 or t > t1: return 0.0
    a = min(1.0, (t - t0) / fin) if fin > 0 else 1.0
    b = min(1.0, (t1 - t) / fout) if fout > 0 else 1.0
    return max(0.0, min(a, b))

def card(W, H, t):
    """VIEWER DISCRETION ADVISED card, 0-4 s (fade in 0-0.6, out 3.4-3.95)"""
    im = Image.new('RGB', (W, H), (0, 0, 0))
    a = _fade(t, 0.0, 3.95, 0.6, 0.55)
    if a <= 0: return im
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    s = W / 540
    ft = font('Merriweather-VF.ttf', int(40 * s), 900); fb = font('Merriweather-VF.ttf', int(19 * s), 800)
    red = (224, 27, 39, int(255 * a)); white = (238, 238, 238, int(255 * a))
    y = H * 0.36
    for line in ('VIEWER DISCRETION', 'ADVISED'):
        w = d.textlength(line, font=ft); d.text(((W - w) / 2, y), line, font=ft, fill=red); y += 52 * s
    y += 14 * s; d.line([(W * 0.3, y), (W * 0.7, y)], fill=red, width=max(1, int(2 * s))); y += 26 * s
    for line in ('This video contains mature themes,', 'including depression and unhealthy habits.'):
        w = d.textlength(line, font=fb); d.text(((W - w) / 2, y), line, font=fb, fill=white); y += 28 * s
    y += 16 * s
    line = "If you're struggling, you're not alone."
    w = d.textlength(line, font=fb); d.text(((W - w) / 2, y), line, font=fb, fill=white)
    im.paste(lay, (0, 0), lay)
    return im

TIMER_END = 61.0     # timer reads 0:00 at 61 s (the I DISAPPEARED card); appears at 4.0 s
def timer(im, t):
    if t < 4.0 or t >= 61.2: return im
    W, H = im.size; s = W / 540
    a = min(1.0, (t - 4.0) / 0.4)
    left = max(0, math.floor(TIMER_END - t))
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    pw, ph = 112 * s, 44 * s; x0 = (W - pw) / 2; y0 = 22 * s
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=11 * s, fill=(18, 18, 22, int(200 * a)), outline=(120, 120, 130, int(160 * a)), width=max(1, int(s)))
    f1 = font('Inter-VF.ttf', int(8.5 * s), 600); f2 = font('Inter-VF.ttf', int(19 * s), 700)
    cap = 'TRANSFORMATION IN'; w = d.textlength(cap, font=f1); d.text(((W - w) / 2, y0 + 5 * s), cap, font=f1, fill=(225, 225, 230, int(255 * a)))
    red = left <= 5
    val = f'0:{left:02d}' if left < 60 else f'1:{left - 60:02d}'
    w = d.textlength(val, font=f2); d.text(((W - w) / 2, y0 + 16 * s), val, font=f2, fill=((235, 40, 40) if red else (255, 255, 255)) + (int(255 * a),))
    im = im.convert('RGBA'); im.alpha_composite(lay); return im.convert('RGB')

# on-screen lines: (text, t_in, t_out, x_frac, y_frac, align, size, big)
LINES = [
    ('Thursday night —', 5.3, 9.3, 0.07, 0.38, 'left', 27, False),
]
def lines(im, t, table=LINES):
    W, H = im.size; s = W / 540
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay); ds = ImageDraw.Draw(sh)
    for text, t0, t1, xf, yf, al, size, big in table:
        a = _fade(t, t0, t1, 0.7, 0.6)
        if a <= 0: continue
        a = a * a * (3 - 2 * a)
        f = font('Merriweather-VF.ttf', int(size * s), 800) if big else font('Lora-VF.ttf', int(size * s), 400)
        w = d.textlength(text, font=f)
        x = xf * W if al == 'left' else ((W - w) / 2 if al == 'center' else W - xf * W - w)
        y = yf * H
        ds.text((x + 1.5 * s, y + 2 * s), text, font=f, fill=(0, 0, 0, int(170 * a)))
        d.text((x, y), text, font=f, fill=(232, 232, 232, int(255 * a)) if not big else (255, 255, 255, int(255 * a)))
    sh = sh.filter(ImageFilter.GaussianBlur(3 * s))
    im = im.convert('RGBA'); im.alpha_composite(sh); im.alpha_composite(lay); return im.convert('RGB')
