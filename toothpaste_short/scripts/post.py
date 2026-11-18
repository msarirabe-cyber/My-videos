"""Composite pop-ups, counter, noodle icon and word-by-word captions onto rendered frames.
usage: python3 post.py frames_dir out_dir words.json f0 f1 [scale_to_W scale_to_H]"""
import sys, os, json, math, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import POPUPS, COUNTER, NOODLE, FPS

FB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
FBL = '/usr/share/fonts/opentype/inter/Inter-Black.otf' if os.path.exists('/usr/share/fonts/opentype/inter/Inter-Black.otf') else FB
_fc = {}


def font(sz):
    sz = max(8, int(sz))
    if sz not in _fc:
        _fc[sz] = ImageFont.truetype(FBL, sz)
    return _fc[sz]


def ease_out_back(u):
    c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2


def text_img(txt, size, col, stroke):
    f = font(size)
    l, t, r, b = f.getbbox(txt, stroke_width=stroke)
    im = Image.new('RGBA', (r - l + 40, b - t + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # drop shadow
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((20 - l + size * 0.04, 20 - t + size * 0.05), txt, font=f, fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(max(1, size * 0.03)))
    im.alpha_composite(sh)
    d.text((20 - l, 20 - t), txt, font=f, fill=col + (255,), stroke_width=stroke, stroke_fill=(10, 10, 10, 255))
    return im


def place(base, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    w, h = im.size
    im2 = im.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
    if rot:
        im2 = im2.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        a = im2.getchannel('A').point(lambda v: int(v * alpha)); im2.putalpha(a)
    base.alpha_composite(im2, (int(cx - im2.width / 2), int(cy - im2.height / 2)))


YPOS = {'crash': 0.25, 'shake': 0.25, 'fade': 0.18, 'crash_low': 0.39, 'crash_mid': 0.29, 'crash_low2': 0.35}


def popups(base, t, W, H):
    k = W / 1080
    for t0, t1, txt, col, size, style in POPUPS:
        if not (t0 <= t < t1):
            continue
        y = YPOS.get(style, 0.25) * H
        if txt == '$20 FAN':
            y = 0.20 * H
        im = text_img(txt, size * k, col, int(size * k * 0.07) + 2)
        if im.width > W * 0.94:
            sc0 = W * 0.94 / im.width
        else:
            sc0 = 1.0
        age = t - t0; left = t1 - t
        if style == 'fade':
            a = min(1, age / 0.25, left / 0.25)
            place(base, im, W / 2, y + (1 - a) * 30 * k, sc0, 0, a)
            continue
        u = min(1.0, age / 0.18)
        sc = sc0 * (2.6 - 1.6 * ease_out_back(u)) if u < 1 else sc0
        rot = -4 if style.startswith('crash') else 0
        jx = jy = 0
        if style == 'shake' or (0.18 < age < 0.30):
            ph = t * 60
            jx, jy = 9 * k * math.sin(ph * 1.7), 7 * k * math.cos(ph * 2.3)
        if style == 'shake':
            sc *= 1 + 0.06 * math.sin(t * 25)
        a = 1.0
        if left < 0.12:
            a = left / 0.12; sc *= 0.8 + 0.2 * a
        place(base, im, W / 2 + jx, y + jy, sc, rot, a)


def counter(base, t, W, H):
    t0, t1, a, b = COUNTER
    if not (t0 <= t < t1 + 0.4):
        return
    k = W / 1080
    u = min(1, (t - t0) / (t1 - t0))
    u = 1 - (1 - u) ** 2
    v = int(a + (b - a) * u)
    v = (v // 1000) * 1000 if u < 1 else b
    txt = '${:,}'.format(v)
    im = text_img(txt, 130 * k, (80, 235, 100), int(9 * k) + 2)
    place(base, im, W / 2, 0.22 * H, min(1, W * 0.94 / im.width), -3)


def noodle(base, t, W, H, head_xy=None):
    t0, t1 = NOODLE
    if not (t0 <= t < t1):
        return
    k = W / 1080
    u = min(1, (t - t0) / 0.25)
    sc = ease_out_back(u)
    S = int(300 * k)
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    # thought bubble + squiggly noodle brain
    d.ellipse((10, 10, S - 10, S - 50), fill=(255, 255, 255, 240), outline=(20, 20, 20, 255), width=max(3, int(6 * k)))
    d.ellipse((S * 0.38, S - 55, S * 0.5, S - 30), fill=(255, 255, 255, 240), outline=(20, 20, 20, 255), width=max(2, int(4 * k)))
    pts = []
    for i in range(160):
        a = i / 159 * 6 * math.pi
        r = S * 0.08 + S * 0.25 * (i / 159)
        pts.append((S / 2 + r * math.cos(a) * 1.05, (S - 40) / 2 + r * math.sin(a) * 0.62 + 6 * math.sin(i * 0.9)))
    d.line(pts, fill=(255, 196, 60, 255), width=max(6, int(16 * k)), joint='curve')
    d.line(pts, fill=(240, 160, 30, 255), width=max(2, int(5 * k)), joint='curve')
    bob = 6 * k * math.sin(t * 6)
    cx, cy = (head_xy if head_xy else (W * 0.5, H * 0.13))
    place(base, im, cx, cy + bob, sc, 0, 1)


def chunks(words):
    out, cur = [], []
    for w, s, e in words:
        cur.append((w, s, e))
        if len(cur) >= 3 or re.search(r'[.,!?]$', w) or (len(cur) == 2 and len(w) > 8):
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def captions(base, t, W, H, CH):
    k = W / 1080
    for i, ch in enumerate(CH):
        start = ch[0][1]
        end = CH[i + 1][0][1] if i + 1 < len(CH) else ch[-1][2] + 1.0
        end = min(end, ch[-1][2] + 0.6)
        if not (start <= t < end):
            continue
        shown = [w for w, s, e in ch if s <= t + 0.02]
        txt = ' '.join(re.sub(r'[.,]$', '', w) for w in shown).upper()
        full = ' '.join(re.sub(r'[.,]$', '', w) for w, _, _ in ch).upper()
        size = 84 * k
        f = font(size)
        fw = f.getlength(full)
        if fw > W * 0.88:
            size *= W * 0.88 / fw; f = font(size)
            fw = f.getlength(full)
        x0 = (W - fw) / 2
        y = 0.70 * H
        d = ImageDraw.Draw(base)
        stroke = max(3, int(size * 0.09))
        # pop the newest word slightly
        x = x0
        for j, (w, s, e) in enumerate(ch):
            ww = re.sub(r'[.,]$', '', w).upper()
            if s <= t + 0.02:
                pop = 1.0 + 0.12 * max(0, 1 - (t - s) / 0.12)
                fz = font(size * pop)
                col = (255, 255, 255) if j < len(shown) - 1 else (255, 240, 120)
                d.text((x - (fz.getlength(ww) - f.getlength(ww)) / 2, y - (size * pop - size) / 2), ww, font=fz, fill=col,
                       stroke_width=stroke, stroke_fill=(0, 0, 0))
            x += f.getlength(ww + ' ')


def main():
    a = sys.argv[1:]
    src, dst, words_p, f0, f1 = a[0], a[1], a[2], int(a[3]), int(a[4])
    outW = int(a[5]) if len(a) > 5 else None
    outH = int(a[6]) if len(a) > 6 else None
    words = json.load(open(words_p))
    CH = chunks(words)
    os.makedirs(dst, exist_ok=True)
    for f in range(f0, f1 + 1):
        p = os.path.join(src, f'{f:04d}.png')
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert('RGB')
        if outW:
            im = im.resize((outW, outH), Image.LANCZOS)
            im = im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=60, threshold=2))
        base = im.convert('RGBA')
        W, H = base.size
        t = f / FPS
        popups(base, t, W, H)
        counter(base, t, W, H)
        noodle(base, t, W, H)
        captions(base, t, W, H, CH)
        base.convert('RGB').save(os.path.join(dst, f'{f:04d}.png'))
    print('post done', f0, f1)


if __name__ == '__main__':
    main()
