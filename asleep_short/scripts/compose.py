"""Overlay captions (2-3 words, word-timed) and the opening IDIOT pop-up + arrow, then encode with audio.
python compose.py <frames_dir> <first_frame> <last_frame> <audio.wav> <out.mp4> [scale WxH]"""
import sys, os, json, subprocess, math
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
WORDS = json.load(open(os.path.join(HERE, '..', 'work', 'words.json')))
HEAD = json.load(open(os.path.join(HERE, '..', 'work', 'idiot_head.json'))) if os.path.exists(os.path.join(HERE, '..', 'work', 'idiot_head.json')) else {}


def chunks():
    """2-3 words per caption: break after punctuation; else pairs (a 3rd word joins if it ends the phrase)"""
    out, cur = [], []
    W = WORDS
    for i, w in enumerate(W):
        cur.append(w)
        end_punct = w['w'][-1] in ',.!?'
        nxt = W[i + 1] if i + 1 < len(W) else None
        if end_punct or len(cur) == 3:
            out.append(cur); cur = []
        elif len(cur) == 2 and not (nxt and nxt['w'][-1] in ',.!?'):
            out.append(cur); cur = []
    if cur: out.append(cur)
    res = []
    for i, c in enumerate(out):
        t0 = c[0]['s']
        t1 = out[i + 1][0]['s'] if i + 1 < len(out) else c[-1]['e'] + 0.6
        t1 = min(t1, c[-1]['e'] + 0.6)
        txt = ' '.join(w['w'] for w in c).upper()
        res.append((t0, t1, txt))
    return res


CAPS = chunks()


def draw_text(img, text, cx, cy, size, fill=(255, 255, 255), stroke=None, scale=1.0):
    W = img.width
    f = ImageFont.truetype(FONT, max(8, int(size * scale)))
    d = ImageDraw.Draw(img)
    sw = stroke if stroke is not None else max(2, int(size * scale * 0.12))
    bb = d.textbbox((0, 0), text, font=f, stroke_width=sw)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    d.text((cx - w / 2 - bb[0], cy - h / 2 - bb[1]), text, font=f, fill=fill, stroke_width=sw, stroke_fill=(0, 0, 0))
    return w, h


def arrow(img, x0, y0, x1, y1, width, color=(235, 30, 30)):
    d = ImageDraw.Draw(img)
    ang = math.atan2(y1 - y0, x1 - x0)
    hl = width * 2.6
    bx, by = x1 - math.cos(ang) * hl, y1 - math.sin(ang) * hl
    px, py = -math.sin(ang), math.cos(ang)
    ow = width + 6
    for col, ww, extra in (((0, 0, 0), ow, 4), (color, width, 0)):
        d.line([(x0, y0), (bx, by)], fill=col, width=int(ww))
        hw = ww * 1.6
        tip = (x1 + math.cos(ang) * extra, y1 + math.sin(ang) * extra)
        d.polygon([tip, (bx + px * hw, by + py * hw), (bx - px * hw, by - py * hw)], fill=col)


TRACK_F = os.path.join(HERE, '..', 'work', 'head_track.json')
TRACK = json.load(open(TRACK_F)) if os.path.exists(TRACK_F) else {}


def anchor(key, f):
    d = TRACK.get(key, {})
    v = d.get(str(f))
    if v is None:
        ks = sorted(int(k) for k in d)
        if not ks: return None
        v = d[str(min(ks, key=lambda k: abs(k - f)))]
    x, y = v[2], v[3]
    if v[4] <= 0: return None
    return min(0.82, max(0.18, x)), min(0.85, max(0.15, y))


def heart(img, cx, cy, size, color=(235, 35, 70), alpha=255):
    """cartoon heart shape (two circles + a point) with a dark outline and a small shine"""
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    def shape(r, col):
        rr = r * 0.52
        d.ellipse([cx - r * 0.98, cy - r * 0.75, cx - r * 0.98 + 2 * rr, cy - r * 0.75 + 2 * rr], fill=col)
        d.ellipse([cx + r * 0.98 - 2 * rr, cy - r * 0.75, cx + r * 0.98, cy - r * 0.75 + 2 * rr], fill=col)
        d.polygon([(cx - r * 0.97, cy - r * 0.15), (cx + r * 0.97, cy - r * 0.15), (cx, cy + r * 0.95)], fill=col)
    shape(size * 1.12, (60, 0, 10, alpha))
    shape(size, color + (alpha,))
    d.ellipse([cx - size * 0.62, cy - size * 0.55, cx - size * 0.32, cy - size * 0.28], fill=(255, 210, 220, int(alpha * 0.8)))
    img.paste(layer, (0, 0), layer)


def zee(img, cx, cy, size, alpha=255):
    """one cartoon Z (sleep symbol), white with a dark outline, slightly tilted"""
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    f = ImageFont.truetype(FONT, max(8, int(size)))
    d = ImageDraw.Draw(layer)
    sw = max(2, int(size * 0.1))
    bb = d.textbbox((0, 0), 'Z', font=f, stroke_width=sw)
    d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], cy - (bb[3] - bb[1]) / 2 - bb[1]), 'Z', font=f,
           fill=(255, 255, 255, alpha), stroke_width=sw, stroke_fill=(20, 30, 70, alpha))
    layer = layer.rotate(12, center=(cx, cy), resample=Image.BICUBIC)
    img.paste(layer, (0, 0), layer)


def zzz(img, key, t, t0, t1, f):
    """Z's rise from his face one after another, growing and drifting up-left, fading out"""
    a = anchor(key, f)
    if a is None or not (t0 <= t < t1): return
    W, H = img.size; s = W / 1080.0
    hx, hy = a[0] * W, (1 - a[1]) * H
    period, life = 0.55, 1.6
    k0 = int((t - t0 - life) // period)
    for k in range(max(0, k0), int((t - t0) // period) + 1):
        age = t - t0 - k * period
        if age < 0 or age > life: continue
        u = age / life
        fade = min(1.0, age / 0.15) * min(1.0, (t1 - t) / 0.25) * (1 - max(0.0, (u - 0.7) / 0.3))
        x = hx - 60 * s - u * 220 * s + 25 * s * math.sin(u * 6 + k)
        y = hy - 90 * s - u * 420 * s
        zee(img, x, y, (80 + 110 * u) * s, int(255 * max(0.0, fade)))


def hearts(img, key, t, t0, t1, f):
    """hearts pop out around his head and float up, gently pulsing"""
    a = anchor(key, f)
    if a is None or not (t0 <= t < t1): return
    W, H = img.size; s = W / 1080.0
    hx, hy = a[0] * W, (1 - a[1]) * H
    spots = [(-340, -120, 0.00), (330, -180, 0.08), (-250, -470, 0.16), (260, -520, 0.24), (0, -640, 0.32), (-380, -330, 0.40), (390, -380, 0.48)]
    for i, (dx, dy, start) in enumerate(spots):
        age = t - t0 - start
        if age < 0: continue
        pop = min(1.0, age / 0.14)
        pop = pop * (1.25 - 0.25 * pop)                      # little overshoot
        beat = 1 + 0.08 * math.sin(age * 12 + i)
        fade = min(1.0, (t1 - t) / 0.25)
        x = hx + dx * s; y = hy + dy * s - age * 70 * s
        heart(img, x, y, (95 + 15 * (i % 3)) * s * pop * beat, alpha=int(255 * max(0.0, fade)))


def overlay(img, t):
    W, H = img.size
    s = W / 1080.0
    f = int(round(t * FPS)) + 1
    zzz(img, 'zzz1', t, 2.10, 3.85, f)          # "fell ASLEEP, on the couch"
    hearts(img, 'hearts', t, 7.60, 8.12, f)     # "he fell in love"
    zzz(img, 'zzz2', t, 11.04, 13.14, f)        # "falling into a deep sleep"
    # captions: centred, lower-middle
    for t0, t1, txt in CAPS:
        if t0 <= t < t1:
            pop = min(1.0, (t - t0) / 0.08)
            sc = 0.85 + 0.15 * pop
            draw_text(img, txt, W / 2, H * 0.70, 78 * s, scale=sc)
            break
    # IDIOT pop-up + arrow at the person, only at the very beginning ("This IDIOT")
    if 0.28 <= t < 0.95:
        k = min(1.0, (t - 0.28) / 0.1)
        sc = 0.6 + 0.4 * k + 0.08 * math.sin(min(1, (t - 0.28) / 0.2) * math.pi)
        ty = H * 0.13
        draw_text(img, 'IDIOT', W * 0.30, ty, 150 * s, fill=(255, 225, 40), scale=sc)
        f = str(int(round(t * FPS)) + 1)
        hx, hy = HEAD.get(f, (0.5, 0.45))
        tx, tyh = hx * W, (1 - hy) * H
        sx, sy = W * 0.30, ty + 90 * s
        dx, dy = tx - sx, tyh - sy
        L = math.hypot(dx, dy) or 1
        ex, ey = tx - dx / L * 150 * s, tyh - dy / L * 150 * s
        if k > 0.5:
            arrow(img, sx, sy, ex, ey, 22 * s)
    return img


if __name__ == '__main__':
    fdir, a, b, audio, out = sys.argv[1:6]
    size = sys.argv[6] if len(sys.argv) > 6 else None
    a, b = int(a), int(b)
    tmp = out + '_frames'
    os.makedirs(tmp, exist_ok=True)
    for f in range(a, b + 1):
        img = Image.open(os.path.join(fdir, f'{f:04d}.png')).convert('RGB')
        if size:
            w, h = map(int, size.split('x')); img = img.resize((w, h), Image.LANCZOS)
        overlay(img, (f - 1) / FPS).save(os.path.join(tmp, f'{f - a:04d}.png'))
    t0 = (a - 1) / FPS
    cmd = ['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(tmp, '%04d.png'),
           '-ss', f'{t0:.3f}', '-t', f'{(b - a + 1) / FPS:.3f}', '-i', audio,
           '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium',
           '-c:a', 'aac', '-b:a', '192k', '-shortest', out]
    subprocess.run(cmd, check=True)
    print('WROTE', out)
