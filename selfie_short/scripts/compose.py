"""compose.py <render_dir> <out_dir> <f_first> <f_last> <scale>  - builds final frames:
scene picks + dissolves, the opening 'IDIOT' pop-up with an arrow at the mugshot, word-timed captions."""
import sys, os, json, math
sys.path.insert(0, '/home/user/My-videos/selfie_short/scripts')
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from timeline import WORDS, fr, FPS, N_FRAMES

RD, OUT, F0, F1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
os.makedirs(OUT, exist_ok=True)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
G = '/home/user/My-videos/selfie_short/gen/'

# ------------- which scene renders make each output frame (later shots get appended here)
CUTS = [  # (scene, first frame, last frame, dissolve frames into this scene)
    ('station', 1, fr(1.62), 0),
    ('home', fr(1.42), fr(16.45), 6),
    ('station', fr(16.3), fr(18.15), 6),
    ('house_a', fr(18.0), fr(19.6), 6),
    ('house_b', fr(19.35), N_FRAMES, 6),
]


def src(f):
    """list of (scene, weight)"""
    cur = None
    for i, (sc, a, b, dz) in enumerate(CUTS):
        if a <= f <= b:
            cur = i
    if cur is None:
        return []
    sc, a, b, dz = CUTS[cur]
    if cur > 0 and dz and f < a + dz:
        prev = CUTS[cur - 1][0]
        w = (f - a + 1) / (dz + 1)
        return [(prev, 1 - w), (sc, w)]
    return [(sc, 1.0)]


def load(sc, f, size):
    p = f'{RD}/{sc}_{f:04d}.png'
    if not os.path.exists(p):
        return None
    return Image.open(p).convert('RGB').resize(size, Image.LANCZOS)


# ------------- captions: 2-3 words, break after punctuation
def chunks():
    out = []; cur = []
    for w, s, e in WORDS:
        if w.lower() == 'and' and cur:
            out.append(cur); cur = []
        cur.append((w, s, e))
        if len(cur) == 3 or w[-1] in ',.!?' or (len(cur) == 2 and len(''.join(x[0] for x in cur)) > 14):
            out.append(cur); cur = []
    if cur: out.append(cur)
    res = []
    for i, c in enumerate(out):
        t0 = c[0][1]; t1 = out[i + 1][0][1] if i + 1 < len(out) else c[-1][2] + 0.4
        t1 = min(t1, c[-1][2] + 0.6)
        txt = ' '.join(x[0].rstrip(',.') for x in c).upper()
        res.append((t0, t1, txt))
    return res
CAP = chunks()


def outlined(d, xy, txt, font, fill, stroke, sw):
    d.text(xy, txt, font=font, fill=fill, stroke_width=sw, stroke_fill=stroke, anchor='mm')


def caption(img, t):
    W, H = img.size
    for t0, t1, txt in CAP:
        if t0 <= t < t1:
            fs = int(W * 0.085)
            font = ImageFont.truetype(FONT, fs)
            while font.getlength(txt) > W * 0.86 and fs > 20:
                fs -= 2; font = ImageFont.truetype(FONT, fs)
            # tiny pop-in over the first 3 frames
            k = min(1.0, (t - t0) * FPS / 3)
            if k < 1:
                font = ImageFont.truetype(FONT, max(10, int(fs * (0.85 + 0.15 * k))))
            d = ImageDraw.Draw(img)
            outlined(d, (W / 2, H * 0.70), txt, font, (255, 255, 255), (0, 0, 0), max(3, int(fs * 0.12)))


PROJ = json.load(open(G + 'mug_proj.json'))


def idiot_popup(img, f):
    """the word IDIOT with an arrow at the mugshot (allowed exception for idiot videos), 0.1-1.35 s"""
    t = (f - 1) / FPS
    if not (0.1 <= t <= 1.38) or str(f) not in PROJ:
        return
    W, H = img.size
    mx, my = PROJ[str(f)]; mx *= W; my *= H
    k = min(1.0, (t - 0.1) / 0.12); s = 1.0 + 0.18 * math.sin(min(1, k) * math.pi) if k < 1 else 1.0
    s *= k ** 0.5
    fs = max(8, int(W * 0.17 * s))
    font = ImageFont.truetype(FONT, fs)
    tx, ty = W * 0.5, H * 0.16
    d = ImageDraw.Draw(img)
    outlined(d, (tx, ty), 'IDIOT', font, (255, 214, 0), (0, 0, 0), max(2, int(fs * 0.09)))
    if k >= 1:
        # arrow from under the word to just above/left of the mugshot centre
        sx, sy = tx, ty + fs * 0.62
        ex, ey = mx, my - H * 0.075
        L = math.hypot(ex - sx, ey - sy); ux, uy = (ex - sx) / L, (ey - sy) / L
        shaft_end = (ex - ux * W * 0.05, ey - uy * W * 0.05)
        for wdt, col in ((int(W * 0.03), (0, 0, 0)), (int(W * 0.018), (255, 214, 0))):
            d.line([(sx, sy), shaft_end], fill=col, width=wdt)
        hw = W * 0.045
        pts = [(ex, ey), (ex - ux * hw * 1.4 - uy * hw, ey - uy * hw * 1.4 + ux * hw), (ex - ux * hw * 1.4 + uy * hw, ey - uy * hw * 1.4 - ux * hw)]
        d.polygon(pts, fill=(0, 0, 0))
        c = ((pts[0][0] + pts[1][0] + pts[2][0]) / 3, (pts[0][1] + pts[1][1] + pts[2][1]) / 3)
        d.polygon([(c[0] + (p[0] - c[0]) * 0.62, c[1] + (p[1] - c[1]) * 0.62) for p in pts], fill=(255, 214, 0))


if __name__ == '__main__':
    size = None
    for f in range(F0, F1 + 1):
        srcs = src(f)
        ims = []
        for sc, w in srcs:
            if size is None:
                p0 = Image.open(f'{RD}/{sc}_{f:04d}.png'); size = p0.size
            im = load(sc, f, size)
            if im is None:
                print('missing', sc, f); continue
            ims.append((np.asarray(im, float), w))
        if not ims:
            continue
        tw = sum(w for _, w in ims)
        a = sum(i * w for i, w in ims) / tw
        img = Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
        idiot_popup(img, f)
        caption(img, (f - 1) / FPS)
        img.save(f'{OUT}/f_{f:04d}.png')
    print('composed', F0, F1)
