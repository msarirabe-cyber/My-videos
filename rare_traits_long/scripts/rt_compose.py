"""rare_traits_long - put the long video together (1920x1080, 24 fps):
  the 19 shots in order (12 new from rt_shot.py, 7 reused Short clips re-rendered wide), joined by 0.25 s cross-fades,
  Lanczos upscale from the 960x540 renders, the comment card on "like this subscriber" and the red X + hearts at the
  elbow (as in the Shorts), word-timed captions (white chunky capitals, black outline, red drop shadow, as in the Shorts),
  the grade, the mix (rt_audio.py) and the loudness chain of the Shorts.
usage: python3 rt_compose.py FRAMES_ROOT MIX.wav OUT.mp4 [STRIP_DIR]
  FRAMES_ROOT/<key>/<key>_0001.png (new shots), FRAMES_ROOT/star_om/f0001.png, FRAMES_ROOT/star_be/f0001.png (Short frame
  numbers), FRAMES_ROOT/star_om/xpos.json + hpos.json (red X / hearts, wide camera)
  STRIP_DIR (optional): also writes every 6th output frame there, for the contact sheets"""
import sys, os, json, re, math, random, subprocess
from PIL import Image, ImageDraw, ImageFont
REPO = '/home/user/My-videos/'
ROOT, MIX, OUTMP4 = sys.argv[1], sys.argv[2], sys.argv[3]
STRIP = sys.argv[4] if len(sys.argv) > 4 else None
if STRIP: os.makedirs(STRIP, exist_ok=True)
FPS = 24; W, H = 1920, 1080
S = json.load(open(REPO + 'rare_traits_long/timeline.json'))
TOTAL = S[-1]['t1']; NG = int(round(TOTAL * FPS))
XF = 0.25
WORDS = {'om': json.load(open(REPO + 'one_in_a_million_short/om_words.json')),
         'be': json.load(open(REPO + 'blue_eyes_short/be_words.json'))}


def src_frame(s, lt):
    """the rendered frame of segment s at local time lt"""
    if s['kind'] == 'new':
        nf = int(round((s['t1'] - s['t0']) * FPS))
        k = min(nf, max(1, int(round(lt * FPS)) + 1))
        return os.path.join(ROOT, s['key'], f"{s['key']}_{k:04d}.png"), k
    k = int(round((s['src_in'] + lt) * FPS)) + 1
    return os.path.join(ROOT, 'star_' + s['kind'], f'f{k:04d}.png'), k


# ---------------------------------------------------------------- overlays from the Shorts
CARD = Image.open(REPO + 'blue_eyes_short/overlay/comment_card_thick.png').convert('RGBA')
CW = 1100; CH = int(CARD.height * CW / CARD.width); CARD = CARD.resize((CW, CH), Image.LANCZOS)
POP = [0.0, 0.55, 0.95, 1.06, 1.02, 1.0]


def be_word(w, n=1):
    k = 0
    for a, b, x in WORDS['be']:
        if re.sub(r'[^a-z]', '', x.lower()) == w:
            k += 1
            if k == n: return a, b
    raise KeyError(w)


CARD_T = (be_word('like')[0] - 0.05, be_word('subscriber')[1] + 0.25)      # be voice time


def card(im, vt):
    a = int(round((vt - CARD_T[0]) * FPS)); s = POP[min(len(POP) - 1, max(0, a))]
    fade = min(1.0, (CARD_T[1] - vt) * FPS / 4 + 0.25)
    if s <= 0 or fade <= 0: return im
    w, h = max(2, int(CW * s)), max(2, int(CH * s)); c = CARD.resize((w, h), Image.LANCZOS)
    if fade < 1: c.putalpha(c.getchannel('A').point(lambda v: int(v * fade)))
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); lay.alpha_composite(c, ((W - w) // 2, int(H * 0.60) - h // 2))
    return Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB')


XP = os.path.join(ROOT, 'star_om', 'xpos.json'); HP = os.path.join(ROOT, 'star_om', 'hpos.json')
XPOS = {int(k): v for k, v in json.load(open(XP)).items()} if os.path.exists(XP) else {}
HPOS = {int(k): v for k, v in json.load(open(HP)).items()} if os.path.exists(HP) else {}
OT = lambda t: int(round(t * FPS)) + 1
X0 = OT(18.8); XPOP = [0.0, 0.55, 1.05, 1.22, 1.12, 1.0]


def red_x(im, f):
    (ax, ay), (bx, by) = XPOS[f]
    cx, cy = (ax + bx) / 2 * W, (1 - (ay + by) / 2) * H
    size = abs(ay - by) * H * 1.15
    s = XPOP[min(len(XPOP) - 1, f - X0)]
    if s <= 0: return im
    L = size * s / 2; w = max(8, int(size * s * 0.16))
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    segs = ((cx - L, cy - L, cx + L, cy + L), (cx - L, cy + L, cx + L, cy - L))
    for sg in segs: d.line(sg, fill=(0, 0, 0, 255), width=w + 12)
    for sg in segs: d.line(sg, fill=(230, 20, 25, 255), width=w)
    for (px, py) in ((cx - L, cy - L), (cx + L, cy + L), (cx - L, cy + L), (cx + L, cy - L)):
        d.ellipse((px - w / 2, py - w / 2, px + w / 2, py + w / 2), fill=(230, 20, 25, 255))
    return Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB')


H0, H1 = OT(16.65), X0 - 8; LIFE = 26; _r = random.Random(5); HEARTS = []; _b = H0
while _b < H1:
    HEARTS.append((_b, _r.uniform(-1.1, -0.25), _r.uniform(0.9, 1.3), _r.uniform(0.8, 1.15), _r.uniform(0, 6.3))); _b += _r.choice((7, 8, 9))
_HS = [(16 * math.sin(t) ** 3, -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)))
       for t in [i / 60 * 2 * math.pi for i in range(60)]]


def hearts(im, f):
    lay = None
    for b, dx, rise, sz, ph in HEARTS:
        a = f - b
        if a < 0 or a >= LIFE or f not in HPOS: continue
        (lx, ly, ld), _, _ = HPOS[f]
        head = 326.0 / max(0.3, ld) * H / 1920 * (1920 / 1080) * 0.5625
        cx = lx * W - head * 0.28 + dx * head * 0.9 * (a / LIFE) + math.sin(ph + a * 0.35) * head * 0.06
        cy = (1 - ly) * H - rise * head * 1.8 * (a / LIFE) - head * 0.2
        pop = [0.0, 0.6, 1.1, 1.2, 1.08, 1.0][min(5, a)]; fade = min(1.0, (LIFE - a) / 6, (X0 + 2 - f) / 5)
        if fade <= 0: continue
        r = head * 0.015 * sz * pop * (0.85 + 0.15 * fade)
        if r <= 0: continue
        if lay is None: lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
        hl = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(hl); pts = [(cx + x * r, cy + y * r) for x, y in _HS]
        d.polygon(pts, fill=(0, 0, 0, 255)); d.line(pts + pts[:1], fill=(0, 0, 0, 255), width=max(4, int(r * 3.2)))
        d.polygon(pts, fill=(230, 20, 25, 255))
        if fade < 1: hl.putalpha(hl.getchannel('A').point(lambda v: int(v * fade)))
        lay = Image.alpha_composite(lay, hl)
    return im if lay is None else Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB')


# ---------------------------------------------------------------- captions (global time)
def clean(w): return re.sub(r"[^A-Za-z0-9',]", '', w).replace(',', '').upper()


GW = []                                     # (start, end, word) in video time
for s in S:
    if s['kind'] == 'new': GW += [(a, b, w) for a, b, w in s['words']]
    else:
        for a, b, w in WORDS[s['kind']]:
            if s['src_in'] - 0.02 <= a < s['src_out'] - 0.05: GW.append((s['t0'] + a - s['src_in'], s['t0'] + b - s['src_in'], w))
NOEND = {'A', 'THE', 'ITS', 'AND', 'YOUR', 'TO', 'OF', 'AN', 'IS'}; NOSTART = {'AND', 'IN'}
chunks = []; i = 0
while i < len(GW):
    c = [GW[i]]
    if i + 1 < len(GW) and clean(GW[i][2]) not in NOSTART and clean(GW[i + 1][2]) not in NOEND and not re.search(r'[.,!?]$', GW[i][2]) \
            and len(clean(GW[i][2])) + len(clean(GW[i + 1][2])) <= 12 and GW[i + 1][0] - GW[i][1] < 0.25:
        c.append(GW[i + 1])
    chunks.append(c); i += len(c)
SPANS = []
for k, c in enumerate(chunks):
    a = c[0][0]; b = c[-1][1] + 0.2
    if k + 1 < len(chunks): b = min(max(b, chunks[k + 1][0][0] if chunks[k + 1][0][0] - c[-1][1] < 0.4 else b), chunks[k + 1][0][0])
    SPANS.append((a, b, ' '.join(clean(w[2]) for w in c)))
FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 74)


def caption(im, text):
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    w = d.textlength(text, font=FONT); x = int(W / 2 - w / 2); y = int(H * 0.79)
    d.text((x + 5, y + 5), text, font=FONT, fill=(200, 20, 20, 255))
    for dx in range(-4, 5, 2):
        for dy in range(-4, 5, 2):
            if dx or dy: d.text((x + dx, y + dy), text, font=FONT, fill=(0, 0, 0, 255))
    d.text((x, y), text, font=FONT, fill=(255, 255, 255, 255))
    return Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB')


def segment_image(s, lt):
    p, k = src_frame(s, lt)
    im = Image.open(p).convert('RGB')
    if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
    if s['key'] == 'blonde':
        vt = s['src_in'] + lt
        if CARD_T[0] <= vt <= CARD_T[1]: im = card(im, vt)
    if s['key'] == 'elbow':
        if H0 <= k <= X0 + 2 and HPOS: im = hearts(im, k)
        if k >= X0 and k in XPOS: im = red_x(im, k)
    return im


if __name__ == '__main__':
    G0 = int(os.environ.get('G0', 1)); G1 = int(os.environ.get('G1', NG))
    GRADE = os.environ.get('GRADE', 'eq=contrast=1.07:saturation=1.13')
    LUFS = os.environ.get('LUFS', '-8')
    if os.environ.get('NOAUDIO'):       # video-only part, for joining several parts made side by side (rt_join.sh)
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                               '-r', str(FPS), '-i', '-', '-vf', f'{GRADE},format=yuv420p', '-c:v', 'libx264', '-preset', 'slow',
                               '-crf', '17', '-an', OUTMP4], stdin=subprocess.PIPE)
    else: ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                           '-r', str(FPS), '-i', '-', '-ss', f'{(G0 - 1) / FPS:.3f}', '-i', MIX, '-vf', f'{GRADE},format=yuv420p', '-c:v', 'libx264',
                           '-preset', 'slow', '-crf', '17',
                           '-af', f'acompressor=threshold=-20dB:ratio=4:attack=5:release=80:makeup=2,alimiter=limit=0.9,loudnorm=I={LUFS}:TP=-0.5:LRA=9',
                           '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-t', f'{(G1 - G0 + 1) / FPS:.3f}', OUTMP4], stdin=subprocess.PIPE)
    missing = 0
    for g in range(G0, G1 + 1):
        t = (g - 1) / FPS
        cur = [s for s in S if s['t0'] - 1e-6 <= t < s['t1']]
        ims = []
        for s in cur:
            try: ims.append((s, segment_image(s, t - s['t0'])))
            except FileNotFoundError: missing += 1
        if not ims: im = Image.new('RGB', (W, H))
        elif len(ims) == 1: im = ims[0][1]
        else:
            (sa, ia), (sb, ib) = ims[0], ims[-1]
            u = min(1.0, max(0.0, (t - sb['t0']) / XF)); u = u * u * (3 - 2 * u)
            im = Image.blend(ia, ib, u)
        sp = [x for x in SPANS if x[0] <= t < x[1]]
        if sp: im = caption(im, sp[-1][2])
        if STRIP and g % 6 == 1: im.save(os.path.join(STRIP, f'c{g:05d}.jpg'), quality=85)
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); ff.wait()
    print('wrote', OUTMP4, G1 - G0 + 1, 'frames', 'missing source frames:', missing)
