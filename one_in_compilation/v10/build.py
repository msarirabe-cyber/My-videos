import sys, os, json, re, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from beats import *
MATCH = os.environ.get('MATCH', '/tmp/comp2/match'); SRC = os.environ.get('SRCJ', '/tmp/comp2/src')
OUT = sys.argv[1]; FPS = 30; X = 5 / 30; W_, H_ = 1080, 1920
NUC = json.load(open(os.environ.get('NUC', '/tmp/comp2/nuclei.json')))
# ---------- word times for the new captions (syllables spread over each phrase, syllable peaks when they agree)
def word_times(b):
    out = []
    for a0, a1, text in b.get('parts', []):
        ws = text.split(); sy = [SYL[w.lower()] for w in ws]; tot = sum(sy)
        pk = [p for p in sum(NUC.values(), []) if a0 - 0.02 <= p <= a1 + 0.02]
        if len(pk) == tot:
            idx = np.cumsum([0] + sy[:-1]); st = [a0 if i == 0 else (pk[i - 1] + pk[i]) / 2 for i in idx]
        else:
            c = np.cumsum([0] + sy[:-1]) / tot; st = [a0 + (a1 - a0) * x for x in c]
        out += list(zip(st, ws))
    out += [(t, w) for t, w in b.get('fixed', [])]
    return sorted(out)
def clean(w): return re.sub(r"[^A-Za-z']", '', w).upper()
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; F = ImageFont.truetype(SANS, 52)
def layer(lines):                       # the Shorts' own subtitle look (hazel/ring subtitles.py)
    k = 2; lo = Image.new('RGBA', (270 * k, 480 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(lo)
    for ln in lines: assert d.textlength(ln, font=F) <= 250 * k, ('subtitle line too wide', ln)
    y = (352 - 15 * (len(lines) - 1)) * k
    for ln in lines:
        w = d.textlength(ln, font=F); x = int(135 * k - w / 2)
        d.text((x + 3 * k, y + 3 * k), ln, font=F, fill=(200, 20, 20, 255))
        for dx in range(-k, k + 1):
            for dy in range(-k, k + 1):
                if dx or dy: d.text((x + dx, y + dy), ln, font=F, fill=(0, 0, 0, 255))
        d.text((x, y), ln, font=F, fill=(255, 255, 255, 255)); y += 30 * k
    return np.asarray(lo.resize((W_, H_), Image.LANCZOS), np.float32)
def cap_spans(b):
    wt = word_times(b); spans = []; i = 0
    for g in b['caps']:
        n = len(g.replace('/', ' ').split()); c = wt[i:i + n]
        assert [clean(w) for _, w in c] == g.replace('/', ' ').split(), (g, c); i += n
        spans.append([c[0][0], None, [s.strip() for s in g.split('/')]])
    assert i == len(wt), (b['name'], i, len(wt))
    for k in range(len(spans)):
        spans[k][1] = spans[k + 1][0] if k + 1 < len(spans) else b['a_new'][-1] + 0.25
    return spans, wt
# ---------- red X (hz_redx look, quick pop with a small overshoot)
POP = [0.0, 0.45, 0.85, 1.12, 1.22, 1.12, 1.0]
def red_x(img, pos, s):
    (ax, ay), (bx, by) = pos; cx, cy = (ax + bx) / 2 * W_, (1 - (ay + by) / 2) * H_; size = abs(ay - by) * H_ * 1.15
    if s <= 0: return img
    L = size * s / 2; w = max(8, int(size * s * 0.16))
    im = Image.fromarray(img); lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    segs = ((cx - L, cy - L, cx + L, cy + L), (cx - L, cy + L, cx + L, cy - L))
    for sg in segs: d.line(sg, fill=(0, 0, 0, 255), width=w + 12)
    for sg in segs: d.line(sg, fill=(230, 20, 25, 255), width=w)
    for (px, py) in ((cx - L, cy - L), (cx + L, cy + L), (cx - L, cy + L), (cx + L, cy - L)):
        d.ellipse((px - w / 2, py - w / 2, px + w / 2, py + w / 2), fill=(230, 20, 25, 255))
    return np.asarray(Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB'))
# ---------- grade the clean renders like the Shorts' assemble step (eq contrast 1.07, saturation 1.13)
def grade(a):
    a = a.astype(np.float32); y = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    u = (a[..., 2] - y) * 0.564; v = (a[..., 0] - y) * 0.713
    y = (y - 128) * 1.07 + 128; u *= 1.13; v *= 1.13
    r = y + 1.403 * v; g_ = y - 0.344 * u - 0.714 * v; bl = y + 1.773 * u
    return np.clip(np.stack([r, g_, bl], -1), 0, 255).astype(np.uint8)
def decode(path, t0, t1):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t0:.3f}', '-to', f'{t1 + 0.1:.3f}', '-i', P + path,
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H_, W_, 3)
def pmap(t, xs, ys):                     # piecewise linear, slope-extended outside
    if t <= xs[0]: return ys[0] + (t - xs[0]) * (ys[1] - ys[0]) / (xs[1] - xs[0])
    if t >= xs[-1]: return ys[-1] + (t - xs[-1]) * (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])
    return float(np.interp(t, xs, ys))
# ---------- per-beat windows
END = VOICE_END + TAIL
win = []
for k in range(len(BEATS)):
    a = 0.0 if k == 0 else CUTS[k - 1] - X / 2; b = END if k == len(BEATS) - 1 else CUTS[k] + X / 2
    win.append((a, b))
NF = int(round(END * FPS))
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W_}x{H_}', '-r', str(FPS),
                       '-i', '-', '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
log = {'beats': []}; prev_tail = {}
for k, b in enumerate(BEATS):
    a, e = win[k]; j0, j1 = int(round(a * FPS)), int(round(e * FPS))
    xs, ys = list(b['a_new']), list(b['a_src'])
    if b['kind'] == 'clean':
        M = json.load(open(f"{MATCH}/{b['match']}")); files = [m[1] for m in M]
        if b.get('redx'):
            wt0 = word_times(b); tw = next(t for t, w in wt0 if clean(w) == clean(b['redx'][1]))
            fnum = np.array([int(re.findall(r'(\d+)\.\w+$', f)[0]) for f in files])
            kk = int(np.argmax(fnum >= b['redx'][2])); s_x = b['mt0'] + kk / b['fps']   # source time where X can start
            if xs[1] is None: xs[1], ys[1] = tw, s_x
            XT = tw
            XP = {int(q): v for q, v in json.load(open(f"{SRC}/{b['redx'][0]}")).items()}
        spans, wt = cap_spans(b); L = {}
    else:
        D = decode(b['src'], b['lim'][0], b['lim'][1])
    rec = dict(name=b['name'], src=b['src'], window=[round(a, 3), round(e, 3)], src_used=[], kind=b['kind'])
    cache = {}
    for j in range(j0, j1):
        t = j / FPS; s = min(max(pmap(t, xs, ys), b['lim'][0]), b['lim'][1])
        if b['kind'] == 'final':
            i = min(len(D) - 1, max(0, int(round((s - b['lim'][0]) * b['fps'])))); img = D[i]
        else:
            i = min(len(files) - 1, max(0, int(round((s - b['mt0']) * b['fps'])))); f = files[i]
            if f not in cache: cache.clear(); cache[f] = grade(np.asarray(Image.open(P + f).convert('RGB')))
            img = cache[f]
            if b.get('redx') and t >= XT - 1e-6:
                n = int(round((t - XT) * FPS)); fn = int(re.findall(r'(\d+)\.\w+$', f)[0])
                if fn in XP: img = red_x(img, XP[fn], POP[min(n, len(POP) - 1)])
                else: rec.setdefault('x_missing', []).append(round(t, 2))
            cur = [sp for sp in spans if sp[0] <= t < sp[1]]
            if cur:
                key = tuple(cur[-1][2])
                if key not in L: L[key] = layer(cur[-1][2])
                lo = L[key]; al = lo[..., 3:4] / 255.0
                img = (img * (1 - al) + lo[..., :3] * al).astype(np.uint8)
        rec['src_used'].append(round(s, 3))
        # dissolve with the previous beat's overlapping frames
        if j in prev_tail:
            w = (j - j0 + 1) / (len(prev_tail) + 1)
            img = (prev_tail[j].astype(np.float32) * (1 - w) + img.astype(np.float32) * w).astype(np.uint8)
        nxt_start = int(round(win[k + 1][0] * FPS)) if k + 1 < len(BEATS) else 10 ** 9
        if j >= nxt_start: prev_tail_new = locals().setdefault('ptn', {}); ptn[j] = img; continue
        ff.stdin.write(np.ascontiguousarray(img).tobytes())
    prev_tail = locals().get('ptn', {}); ptn = {}
    rec['src_range'] = [min(rec['src_used']), max(rec['src_used'])]; del rec['src_used']
    if b['kind'] == 'clean': rec['captions'] = [[round(s0, 2), round(s1, 2), ' / '.join(l)] for s0, s1, l in spans]
    log['beats'].append(rec); print(k, rec['name'], rec['window'], rec['src_range'], rec.get('x_missing', ''), flush=True)
    if b['kind'] == 'final': del D
ff.stdin.close(); ff.wait()
log['end'] = END; json.dump(log, open(os.path.splitext(OUT)[0] + '_log.json', 'w'), indent=1)
