"""blue_eyes_short: upscale the 540x960 renders to 1080x1920 (Lanczos), draw the warm glow outline on whoever is the
"one in ..." (masks from be_render.py GLOW mode), and show Solo's comment card (cut from their YouTube Studio
screenshot) stretched across the frame just below the middle (under her face, above the subtitles) on "like this subscriber" (Solo's own exception to the no-text
rule). Times come from be_words.json (same anchors as be_scene.py).
usage: compose.py FRAMES_DIR MASK_DIR OUT_DIR LAST"""
import sys, os, json, re, time
from PIL import Image, ImageFilter, ImageChops
FR, MK, OUT, LAST = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
WORDS = json.load(open(os.path.join(HERE, '..', 'be_words.json')))
FPS = 24; T = lambda t: int(round(t * FPS)) + 1


def word(w, n=1):
    k = 0
    for a, b, x in WORDS:
        if re.sub(r'[^a-z]', '', x.lower()) == w:
            k += 1
            if k == n: return a, b
    raise KeyError(w)


GLOWS = [(T(word('one', 1)[0]), T(word('ten')[1] + 0.15)), (T(word('one', 2)[0]), T(word('fifty')[1] + 0.15)),
         (T(word('one', 3)[0]), T(word('hundred')[1] + 0.15))]
FADE = 4
C0, C1 = T(word('like')[0] - 0.05), T(word('subscriber')[1] + 0.25)
CARD = Image.open(os.path.join(HERE, '..', 'overlay', 'comment_card_thick.png')).convert('RGBA')
CW = 1060; CH = int(CARD.height * CW / CARD.width); CARD = CARD.resize((CW, CH), Image.LANCZOS)
POP = [0.0, 0.55, 0.95, 1.06, 1.02, 1.0]                 # quick pop in with a small overshoot, 4-frame fade out
INCR = bool(os.environ.get('INCR'))


def card(im, f):
    a = f - C0; s = POP[min(len(POP) - 1, a)]; fade = min(1.0, (C1 - f + 1) / 4)
    if s <= 0 or fade <= 0: return im
    w, h = max(2, int(CW * s)), max(2, int(CH * s))
    c = CARD.resize((w, h), Image.LANCZOS)
    if fade < 1: c.putalpha(c.getchannel('A').point(lambda v: int(v * fade)))
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); lay.alpha_composite(c, ((im.width - w) // 2, int(im.height * 0.64) - h // 2))
    return Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB')


for f in range(1, LAST + 1):
    src = f'{FR}/f{f:04d}.png'
    if INCR and (os.path.exists(f'{OUT}/f_{f:04d}.png') or not os.path.exists(src) or time.time() - os.path.getmtime(src) < 8): continue
    im = Image.open(src).convert('RGB').resize((1080, 1920), Image.LANCZOS)
    mp = f'{MK}/m{f:04d}.png'
    for g0, g1 in GLOWS:
        if g0 <= f <= g1 and os.path.exists(mp):
            a = min(1.0, (f - g0 + 1) / FADE, (g1 - f + 1) / FADE)
            m = Image.open(mp).convert('L').resize((1080, 1920), Image.BILINEAR).point(lambda v: 255 if v > 127 else 0)
            ring = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(11)), m).filter(ImageFilter.GaussianBlur(3))
            halo = m.filter(ImageFilter.MaxFilter(21)).filter(ImageFilter.GaussianBlur(12))
            halo = ImageChops.subtract(halo, m).point(lambda v: int(v * 0.55 * a))
            ring = ring.point(lambda v: int(min(255, v * 1.7) * a))
            gold = Image.new('RGB', im.size, (255, 236, 140))
            im = Image.composite(gold, im, halo); im = Image.composite(gold, im, ring)
    if C0 <= f <= C1: im = card(im, f)
    im.save(f'{OUT}/f_{f:04d}.png')
print('composed', LAST, 'glows', GLOWS, 'card', (C0, C1))
