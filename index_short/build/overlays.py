"""Captions (word-timed from Whisper) + pop-up graphics, drawn onto rendered frames.
    python3 overlays.py <raw frame dir> <out dir> [first] [last]
"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FPS = 30
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
REG = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
GOLD = (255, 196, 40)
YELLOW = (255, 221, 0)
WHITE = (255, 255, 255)

# pop-ups: text, start, end, color, size (fraction of width), y (fraction of height), extra
POPUPS = [
    dict(text='500 HORSES', t0=0.05, t1=1.45, color=YELLOW, size=0.13, y=0.20),
    dict(text='WRONG HORSE', t0=5.85, t1=6.6, color=YELLOW, size=0.115, y=0.20, x_mark=True),
    dict(text='FRUSTRATED', t0=7.25, t1=8.2, color=WHITE, size=0.12, y=0.20),
    dict(text='ONE GUY', t0=8.76, t1=10.25, color=YELLOW, size=0.13, y=0.20, arrow=True),
    dict(text='1 PIECE OF\nEVERY HORSE', t0=10.9, t1=12.4, color=GOLD, size=0.10, y=0.18),
    dict(text='HE WINS TOO', t0=14.46, t1=15.4, color=GOLD, size=0.12, y=0.20),
    dict(text='INDEX FUND', t0=16.25, t1=17.35, color=GOLD, size=0.16, y=0.30, big=True),
    dict(text='1 COMPANY', t0=18.3, t1=19.15, color=WHITE, size=0.12, y=0.20, x_mark=True),
    dict(text='HUNDREDS', t0=20.74, t1=21.7, color=YELLOW, size=0.14, y=0.20),
    dict(text='500 BIGGEST\nUS COMPANIES', t0=22.06, t1=23.9, color=GOLD, size=0.10, y=0.17),
    dict(text="CAN'T PICK?", t0=24.9, t1=25.85, color=YELLOW, size=0.13, y=0.20),
    dict(text='BUY THE\nWHOLE RACE', t0=26.1, t1=28.8, color=GOLD, size=0.13, y=0.20, big=True),
]
GOLD_WORDS = {'500', 'betting', 'win', 'wins', 'buy', 'piece', 'index', 'fund', 'fund.', 'company', 'companies',
              'hundreds', 'race', 'winner', 'small', 'every', 'tiny'}


def caption_groups(words):
    """2-3 words per caption; a caption always ends at punctuation, and a
    phrase is split evenly (4 -> 2+2, 5 -> 3+2, 6 -> 3+3 ...)"""
    phrases, cur = [], []
    for w in words:
        cur.append(w)
        if w[0][-1] in ',.!?':
            phrases.append(cur); cur = []
    if cur:
        phrases.append(cur)
    groups = []
    for ph in phrases:
        n = len(ph)
        k = max(1, -(-n // 3))                 # number of captions for this phrase
        sizes = [n // k + (1 if i < n % k else 0) for i in range(k)]
        i = 0
        for sz in sizes:
            groups.append(ph[i:i + sz]); i += sz
    out = []
    for i, g in enumerate(groups):
        t0 = g[0][1]
        t1 = groups[i + 1][0][1] if i + 1 < len(groups) else g[-1][2] + 0.4
        t1 = min(t1, g[-1][2] + 0.6)
        out.append((t0, t1, g))
    return out


def draw(im, t, words_caps):
    from PIL import Image, ImageDraw, ImageFont
    W, H = im.size
    d = ImageDraw.Draw(im)
    # ---- captions (lower middle)
    for t0, t1, g in words_caps:
        if t0 <= t < t1:
            fs = int(W * 0.078)
            f = ImageFont.truetype(BOLD, fs)
            parts = [(w.upper().strip(), (GOLD if w.lower().strip(',.!?') in GOLD_WORDS else WHITE), a) for w, a, b in g]
            sp = d.textlength(' ', font=f)
            total = sum(d.textlength(p[0], font=f) for p in parts) + sp * (len(parts) - 1)
            if total > W * 0.92:
                fs = int(fs * W * 0.92 / total); f = ImageFont.truetype(BOLD, fs)
                total = sum(d.textlength(p[0], font=f) for p in parts) + sp * (len(parts) - 1)
            x = (W - total) / 2; y = H * 0.70
            for txt, col, a in parts:
                # words appear as they are spoken (the current group is shown in full,
                # the word being said is slightly larger)
                d.text((x, y), txt, font=f, fill=col if t >= a - 0.05 else (*col, ), stroke_width=max(2, fs // 11), stroke_fill=(0, 0, 0))
                x += d.textlength(txt, font=f) + sp
            break
    # ---- pop-ups
    for p in POPUPS:
        if p['t0'] <= t < p['t1']:
            age = t - p['t0']
            k = min(1.0, age / 0.18)
            scale = 0.6 + 0.5 * math.sin(k * math.pi * 0.75) / math.sin(math.pi * 0.75) if k < 1 else 1.0
            scale = min(scale, 1.12) if k < 1 else 1.0
            fade = min(1.0, (p['t1'] - t) / 0.12)
            fs = max(8, int(W * p['size'] * scale))
            f = ImageFont.truetype(BOLD, fs)
            lines = p['text'].split('\n')
            probe = ImageDraw.Draw(im)
            widest = max(probe.textlength(ln, font=f) for ln in lines) + (fs * 1.2 if p.get('x_mark') else 0)
            if widest > W * 0.9:
                fs = int(fs * W * 0.9 / widest); f = ImageFont.truetype(BOLD, fs)
            y = H * p['y'] - (len(lines) - 1) * fs * 0.55
            layer = Image.new('RGBA', im.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(layer)
            for ln in lines:
                tw = dl.textlength(ln, font=f)
                x = (W - tw - (fs * 1.2 if p.get('x_mark') and ln == lines[-1] else 0)) / 2
                dl.text((x, y), ln, font=f, fill=(*p['color'], int(255 * fade)),
                        stroke_width=max(3, fs // 9), stroke_fill=(0, 0, 0, int(255 * fade)))
                if p.get('x_mark') and ln == lines[-1]:
                    cx, cy, r = x + tw + fs * 0.75, y + fs * 0.55, fs * 0.36
                    for sgn in (1, -1):
                        dl.line([(cx - r, cy - sgn * r), (cx + r, cy + sgn * r)], fill=(0, 0, 0, int(255 * fade)), width=int(fs * 0.24))
                        dl.line([(cx - r, cy - sgn * r), (cx + r, cy + sgn * r)], fill=(230, 30, 30, int(255 * fade)), width=int(fs * 0.15))
                y += fs * 1.1
            if p.get('arrow'):
                ax, ay = W / 2, y + fs * 0.2
                pts = [(ax - fs * 0.25, ay), (ax + fs * 0.25, ay), (ax + fs * 0.25, ay + fs * 0.6), (ax + fs * 0.5, ay + fs * 0.6),
                       (ax, ay + fs * 1.1), (ax - fs * 0.5, ay + fs * 0.6), (ax - fs * 0.25, ay + fs * 0.6)]
                dl.polygon(pts, fill=(*p['color'], int(255 * fade)), outline=(0, 0, 0, int(255 * fade)), width=max(3, fs // 12))
            im.alpha_composite(layer)
    # ---- disclaimer, last 2 seconds
    if t >= 26.8:
        f = ImageFont.truetype(REG, int(W * 0.03))
        d.text((W * 0.04, H * 0.955), 'Not financial advice', font=f, fill=(255, 255, 255, 230), stroke_width=2, stroke_fill=(0, 0, 0))
    return im


if __name__ == '__main__':
    from PIL import Image
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    words = json.load(open(os.path.join(ROOT, 'words.json')))
    caps = caption_groups(words)
    frames = sorted(int(f[1:5]) for f in os.listdir(src) if f.startswith('f') and f.endswith('.png'))
    a = int(sys.argv[3]) if len(sys.argv) > 3 else frames[0]
    b = int(sys.argv[4]) if len(sys.argv) > 4 else frames[-1]
    for fr in frames:
        if not a <= fr <= b:
            continue
        im = Image.open(os.path.join(src, f'f{fr:04d}.png')).convert('RGBA')
        draw(im, (fr - 1) / FPS, caps).convert('RGB').save(os.path.join(dst, f'f{fr:04d}.png'))
    print('overlays done', a, b)
