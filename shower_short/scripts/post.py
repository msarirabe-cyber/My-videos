"""Compositing + sound: dissolves between shots, the opening IDIOT pop-up with an arrow, word-timed subtitles,
synthesised sound effects, voice mix.   usage: post.py preview"""
import sys, os, json, math, wave, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
S = "/home/user/My-videos/shower_short/"
FPS = 30
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
if not os.path.exists(FONT): FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


# ------------------------------------------------------------------ subtitles
def caption_groups(words):
    """2-3 words at a time; break at punctuation and pauses"""
    groups = []; cur = []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        end = w['w'][-1] in '.,?!' or nxt is None or nxt['s'] - w['e'] > 0.28
        chars = sum(len(x['w']) for x in cur)
        if end or len(cur) == 3 or (len(cur) == 2 and (chars > 11 or (nxt and len(nxt['w']) > 7))):
            groups.append(cur); cur = []
    out = []
    for g in groups:
        out.append(dict(text=" ".join(x['w'] for x in g).strip(".,").upper(), s=g[0]['s'], e=g[-1]['e']))
    for a, b in zip(out, out[1:]):
        a['e'] = min(max(a['e'], b['s'] - 0.02), a['e'] + 0.35) if b['s'] - a['e'] < 0.35 else a['e'] + 0.15
    out[-1]['e'] += 0.3
    return out


def outlined(draw, xy, text, font, fill=(255, 255, 255), stroke=6, anchor="mm"):
    draw.text(xy, text, font=font, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0), anchor=anchor)


def draw_caption(im, groups, t):
    W, H = im.size
    for g in groups:
        if g['s'] - 0.03 <= t < g['e']:
            size = int(W * 0.098)
            font = ImageFont.truetype(FONT, size)
            d = ImageDraw.Draw(im)
            while d.textlength(g['text'], font=font) > W * 0.90:
                size -= 2; font = ImageFont.truetype(FONT, size)
            outlined(d, (W / 2, H * 0.685), g['text'], font, stroke=max(3, int(W * 0.011)))
            break
    return im


def draw_idiot(im, t, head, t0=0.30, t1=1.75):
    """'IDIOT' + arrow pointing at the person's head (opening only - allowed by CLAUDE.md 7)"""
    if not (t0 <= t < t1): return im
    W, H = im.size
    k = min(1.0, (t - t0) / 0.13); k = 1 - (1 - k) ** 3                 # pop in
    k *= 1 + 0.10 * math.sin(min((t - t0) / 0.3, 1) * math.pi)          # small overshoot
    if t > t1 - 0.12: k *= (t1 - t) / 0.12
    hx, hy = head[0] * W, (1 - head[1]) * H
    tx, ty = W * 0.30, max(H * 0.115, hy - H * 0.33)
    layer = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    font = ImageFont.truetype(FONT, max(8, int(W * 0.17 * k)))
    d.text((tx, ty), "IDIOT", font=font, fill=(255, 225, 40, 255), stroke_width=max(2, int(W * 0.014 * k)), stroke_fill=(0, 0, 0, 255), anchor="mm")
    # arrow from under the word to just above/left of the head
    ax0, ay0 = tx + W * 0.02, ty + W * 0.11 * k
    ax1, ay1 = hx - W * 0.10, hy - H * 0.075
    ax1 = ax0 + (ax1 - ax0) * k; ay1 = ay0 + (ay1 - ay0) * k
    ang = math.atan2(ay1 - ay0, ax1 - ax0); L = math.hypot(ax1 - ax0, ay1 - ay0)
    if L > 10:
        wd = W * 0.022; hd = W * 0.075
        bx, by = ax1 - hd * math.cos(ang), ay1 - hd * math.sin(ang)
        nx, ny = -math.sin(ang), math.cos(ang)
        shaft = [(ax0 + nx * wd, ay0 + ny * wd), (bx + nx * wd, by + ny * wd), (bx - nx * wd, by - ny * wd), (ax0 - nx * wd, ay0 - ny * wd)]
        headp = [(bx + nx * wd * 2.6, by + ny * wd * 2.6), (ax1, ay1), (bx - nx * wd * 2.6, by - ny * wd * 2.6)]
        o = int(W * 0.010)
        for poly in (shaft, headp):
            d.line(poly + [poly[0]], fill=(0, 0, 0, 255), width=o * 2, joint="curve")
        d.polygon(shaft, fill=(255, 225, 40, 255)); d.polygon(headp, fill=(255, 225, 40, 255))
        d.line(shaft + [shaft[0]], fill=(0, 0, 0, 255), width=max(2, o // 2)); d.line(headp + [headp[0]], fill=(0, 0, 0, 255), width=max(2, o // 2))
        d.polygon([(p[0] * 0.96 + (ax0 + ax1) / 2 * 0.04, p[1] * 0.96 + (ay0 + ay1) / 2 * 0.04) for p in shaft], fill=(255, 225, 40, 255))
    return Image.alpha_composite(im.convert('RGBA'), layer).convert('RGB')


# ------------------------------------------------------------------ sound effects (synthesised)
SR = 44100


def _env(n, a, r):
    e = np.ones(n); na, nr = int(a * SR), int(r * SR)
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e


def _noise(n, rng): return rng.standard_normal(n)


def _lp(x, fc):
    a = math.exp(-2 * math.pi * fc / SR); y = np.empty_like(x); acc = 0.0
    # one-pole low-pass, vectorised with cumulative trick is unstable -> use FFT brickwall-ish
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= 1 / np.sqrt(1 + (f / fc) ** 4)
    return np.fft.irfft(X, len(x))


def _hp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= (f / fc) ** 2 / np.sqrt(1 + (f / fc) ** 4)
    return np.fft.irfft(X, len(x))


def _bp(x, f0, bw):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= np.exp(-0.5 * ((f - f0) / bw) ** 2)
    return np.fft.irfft(X, len(x))


class Mix:
    def __init__(self, dur): self.n = int(dur * SR); self.b = np.zeros((self.n, 2)); self.rng = np.random.RandomState(7)

    def add(self, t, x, gain=1.0, pan=0.0):
        i = int(t * SR)
        if i >= self.n: return
        x = x[:self.n - i] * gain
        self.b[i:i + len(x), 0] += x * (1 - max(pan, 0)); self.b[i:i + len(x), 1] += x * (1 + min(pan, 0))

    # --- individual sounds
    def whoosh(self, t, dur=0.6, gain=0.5):
        n = int(dur * SR); x = _noise(n, self.rng); tt = np.linspace(0, 1, n)
        sweep = 300 + 2500 * np.sin(np.pi * tt) ** 2
        ph = np.cumsum(sweep) / SR
        y = _bp(x, 900, 700) * np.sin(np.pi * tt) ** 2 + 0.25 * np.sin(2 * np.pi * ph * 0.2) * np.sin(np.pi * tt) ** 2 * 0
        self.add(t, y / (np.abs(y).max() + 1e-9), gain)

    def room_tone(self, t, dur, gain=0.05):
        n = int(dur * SR); x = _lp(_noise(n, self.rng), 220); x += 0.4 * np.sin(2 * np.pi * 120 * np.arange(n) / SR) * 0.3
        self.add(t, x / np.abs(x).max() * _env(n, 0.2, 0.3), gain)

    def drip(self, t, gain=0.25):
        n = int(0.09 * SR); tt = np.arange(n) / SR
        f = 1400 + 2600 * np.exp(-tt * 60); y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 55)
        self.add(t, y, gain, pan=self.rng.uniform(-0.4, 0.4))

    def shower(self, t, dur, gain=0.2):
        n = int(dur * SR); x = _hp(_noise(n, self.rng), 2500) + 0.5 * _bp(_noise(n, self.rng), 900, 500)
        self.add(t, x / np.abs(x).max() * _env(n, 0.4, 0.5), gain)

    def pant(self, t, dur, rate=4.6, gain=0.16, pan=0.3):
        n = int(dur * SR); tt = np.arange(n) / SR
        br = np.abs(np.sin(np.pi * rate * tt)) ** 1.5 * (0.7 + 0.3 * np.sign(np.sin(2 * np.pi * rate * tt / 2)))
        x = _bp(_noise(n, self.rng), 1700, 900) * br
        self.add(t, x / np.abs(x).max() * _env(n, 0.15, 0.2), gain, pan)

    def bark(self, t, gain=0.5, pitch=1.0, pan=0.2, far=False):
        n = int(0.24 * SR); tt = np.arange(n) / SR
        f0 = (330 * pitch) * (1 + 0.5 * np.exp(-tt * 25)) * (1 - 0.25 * tt / 0.24)
        ph = 2 * np.pi * np.cumsum(f0) / SR
        src = sum(np.sin(ph * k) / k for k in range(1, 12)) + 0.7 * _noise(n, self.rng)
        y = _bp(src, 750 * pitch, 380) * 1.0 + 0.5 * _bp(src, 1700 * pitch, 500)
        y *= np.minimum(tt / 0.012, 1) * np.exp(-tt * 13)
        y = np.tanh(y / (np.abs(y).max() + 1e-9) * 2.5)
        if far:
            y = _lp(y, 1400); tail = np.zeros(n + int(0.5 * SR)); tail[:n] = y
            for d_, g_ in ((0.11, 0.4), (0.23, 0.22), (0.37, 0.1)): tail[int(d_ * SR):int(d_ * SR) + n] += y * g_
            y = tail
        self.add(t, y, gain, pan)

    def birds(self, t, dur, gain=0.10):
        n = int(dur * SR); out = np.zeros(n)
        k = 0.0
        while k < dur - 0.3:
            base = self.rng.uniform(2600, 4600); m = int(self.rng.uniform(0.06, 0.14) * SR); tt = np.arange(m) / SR
            for r in range(self.rng.randint(2, 5)):
                f = base * (1 + 0.18 * np.sin(2 * np.pi * self.rng.uniform(9, 22) * tt)) * (1 - 0.1 * tt / tt[-1])
                y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / tt[-1]) ** 2
                i = int((k + r * 0.13) * SR)
                if i + m < n: out[i:i + m] += y * self.rng.uniform(0.4, 1)
            k += self.rng.uniform(0.5, 1.3)
        cr = np.sin(2 * np.pi * 4300 * np.arange(n) / SR) * (np.sin(2 * np.pi * 38 * np.arange(n) / SR) > 0.3) * (np.sin(2 * np.pi * 1.6 * np.arange(n) / SR) > 0)
        out = out + 0.12 * cr + 0.25 * _lp(_noise(n, self.rng), 400) / 3
        self.add(t, out / np.abs(out).max() * _env(n, 0.3, 0.4), gain)

    def murmur(self, t, dur, gain=0.06, pan=0.0):
        """tinny voice from a phone earpiece"""
        n = int(dur * SR); tt = np.arange(n) / SR
        syl = np.abs(np.sin(2 * np.pi * 3.3 * tt + np.sin(tt * 2.1) * 2)) ** 2
        f0 = 190 + 40 * np.sin(2 * np.pi * 0.9 * tt); src = np.sign(np.sin(2 * np.pi * np.cumsum(f0) / SR))
        y = _bp(src, 1600, 500) * syl
        self.add(t, y / np.abs(y).max() * _env(n, 0.1, 0.2), gain, pan)

    def write(self, path):
        b = self.b / max(1.0, np.abs(self.b).max() / 0.95)
        with wave.open(path, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((b * 32767).astype('<i2').tobytes())


def sfx_preview(dur):
    m = Mix(dur)
    # A (bathroom / hallway)
    m.room_tone(0, 4.9, 0.05)
    for t in (0.35, 1.1, 1.75, 2.6, 3.05): m.drip(t, 0.16)
    m.murmur(1.5, 1.7, 0.05, pan=-0.3)                 # the 911 operator in his ear
    m.whoosh(1.42, 0.5, 0.22); m.whoosh(3.15, 0.75, 0.42)
    m.pant(3.55, 1.3, gain=0.17, pan=0.35); m.bark(3.72, 0.42, 1.0, 0.35); m.bark(4.02, 0.36, 0.92, 0.25)
    m.murmur(3.7, 1.0, 0.035, pan=0.4)
    # B (outside, dusk)
    m.whoosh(4.65, 0.55, 0.30)
    m.birds(4.75, dur - 4.75, 0.11); m.bark(5.45, 0.10, 0.85, -0.4, far=True); m.bark(5.75, 0.08, 0.85, -0.4, far=True)
    return m


# ------------------------------------------------------------------ assemble
def preview():
    D = S + "render/preview/"; out = S + "outputs/"; os.makedirs(out, exist_ok=True); os.makedirs(D + "comp", exist_ok=True)
    words = json.load(open(S + "audio/words.json")); groups = caption_groups(words)
    head = {int(k): v for k, v in json.load(open(D + "head_s1.json")).items()}
    n = 180; X0, X1 = 143, 147          # dissolve frames (flashback to "You see, in 2011...")
    for f in range(1, n + 1):
        t = (f - 1) / FPS
        a = D + f"s1_{f:04d}.png"; b = D + f"s2_{f:04d}.png"
        if f < X0: im = Image.open(a).convert('RGB')
        elif f > X1: im = Image.open(b).convert('RGB')
        else:
            k = (f - X0 + 1) / (X1 - X0 + 2); im = Image.blend(Image.open(a).convert('RGB'), Image.open(b).convert('RGB'), k)
        if f in head: im = draw_idiot(im, t, head[f])
        im = draw_caption(im, groups, t)
        im.save(D + f"comp/c_{f:04d}.png")
    dur = n / FPS
    m = sfx_preview(dur); m.write(D + "sfx.wav")
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", D + "comp/c_%04d.png", "-i", S + "shower_voice.mp3", "-i", D + "sfx.wav",
           "-filter_complex", "[1:a]volume=1.0[v];[2:a]volume=0.75[s];[v][s]amix=inputs=2:normalize=0:duration=longest[a]",
           "-map", "0:v", "-map", "[a]", "-t", f"{dur}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "192k", out + "shower_preview_6s.mp4"]
    subprocess.check_call(cmd)
    print("wrote", out + "shower_preview_6s.mp4", [(g['text'], round(g['s'], 2), round(g['e'], 2)) for g in groups[:8]])


if __name__ == "__main__":
    if sys.argv[1] == 'preview': preview()
    elif sys.argv[1] == 'captions':
        for g in caption_groups(json.load(open(S + "audio/words.json"))): print(f"{g['s']:6.2f} {g['e']:6.2f} {g['text']}")


# ================================================================== full video
OFF = 30                                        # 1 s intro (he looks into the lens) before the voice: everything after shot 1 starts 30 frames later
VOFF = OFF / 30.0
TAKE_ORDER = [('T1', 1, 147 + OFF)] + [(t, a + OFF, b + OFF) for t, a, b in [('T2', 141, 345), ('T3', 336, 389), ('T4', 380, 459), ('T5', 450, 602), ('T5b', 594, 681),
              ('T6', 672, 933), ('T7', 924, 1167), ('T8', 1158, 1215), ('T9', 1206, 1281), ('T10', 1272, 1470)]]
N_FRAMES = 1479                                 # 49.3 s: the voice ends ~2 s before the end
XFADE = 4                                       # dissolve length at each set change (frames)


def fr(t): return int(round(t * FPS)) + 1


SPLIT = (fr(35.15) + OFF, fr(36.40) + OFF)


def take_frame(take, f, D):
    if take == 'T1': return S + f"render/preview/s1_{f:04d}.png"
    return D + f"{take}_{f - OFF:04d}.png"


BRIDGES = [('T7', 944 + OFF, 949 + OFF)]          # camera passes through a wall here: dissolve across those frames instead


def frame_image(f, D, size):
    """the take that shows global frame f; at a set change the two takes overlap and dissolve over the last XFADE frames"""
    for t, b0, b1 in BRIDGES:
        if b0 < f < b1:
            A = Image.open(take_frame(t, b0, D)).convert('RGB').resize(size); B = Image.open(take_frame(t, b1, D)).convert('RGB').resize(size)
            return Image.blend(A, B, (f - b0) / (b1 - b0))
    inside = [(t, a, b) for (t, a, b) in TAKE_ORDER if a <= f <= b]
    load = lambda t: Image.open(take_frame(t, f, D)).convert('RGB').resize(size)
    if len(inside) == 1: return load(inside[0][0])
    (ta, aa, ba), (tb, ab, bb) = inside[0], inside[1]
    start = ba - XFADE + 1
    if f < start: return load(ta)
    return Image.blend(load(ta), load(tb), (f - start + 1) / (XFADE + 1))


def split_screen(f, D, size):
    """left half: Timothy (2nd camera), right half: the homeowner; a thin dark seam = the door between them.
    The seam slides in from the left edge and back out (5 frames each)."""
    W, H = size
    L = Image.open(D + f"T7split_{f - OFF:04d}.png").convert('RGB').resize(size); R = Image.open(D + f"T7_{f - OFF:04d}.png").convert('RGB').resize(size)
    k = max(0.0, min(1.0, (f - SPLIT[0]) / 5.0, (SPLIT[1] - f) / 5.0)); k = k * k * (3 - 2 * k)
    half = int(round(W / 2 * k))
    if half < 2: return R
    out = Image.new('RGB', size)
    out.paste(L.crop((W // 2 - half // 2 - W // 4 + W // 4 - half // 2 + half // 2, 0, W // 2 - half // 2 + half // 2 + half // 2, H)).resize((half, H)) if False else L.crop(((W - half) // 2, 0, (W - half) // 2 + half, H)), (0, 0))
    rw = W - half
    out.paste(R.crop(((W - rw) // 2, 0, (W - rw) // 2 + rw, H)), (half, 0))
    ImageDraw.Draw(out).rectangle((half - 2, 0, half + 1, H), fill=(12, 12, 14))
    return out


# ------------------------------------------------------------------ more sounds
def _tone(f, dur, amp=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; return amp * np.sin(2 * np.pi * f * t)


def sfx_full(dur):
    m = Mix(dur); R = m.rng
    def steps(t0, t1, rate, gain, pan=0.0, soft=False, bare=False):
        t = t0
        while t < t1:
            n = int(0.09 * SR); x = _lp(_noise(n, R), 900 if not bare else 600) * _env(n, 0.003, 0.08)
            if not soft: x += 0.6 * _tone(R.uniform(70, 95), 0.09) * np.exp(-np.arange(n) / SR * 40)
            m.add(t, x / (np.abs(x).max() + 1e-9), gain * R.uniform(0.8, 1.0), pan); t += 1.0 / rate * R.uniform(0.93, 1.07)
    def paws(t0, t1, rate, gain, pan=0.0):
        t = t0
        while t < t1:
            n = int(0.03 * SR); x = _hp(_noise(n, R), 2500) * np.exp(-np.arange(n) / SR * 160)
            m.add(t, x / (np.abs(x).max() + 1e-9), gain * R.uniform(0.6, 1.0), pan); t += 1.0 / rate * R.uniform(0.85, 1.15)
    def click(t, gain=0.5, f=3200):
        n = int(0.025 * SR); x = (_bp(_noise(n, R), f, 900) + 0.5 * _tone(f * 0.7, 0.025)) * np.exp(-np.arange(n) / SR * 260); m.add(t, x / np.abs(x).max(), gain)
    def thump(t, gain=0.8, f=60, dur=0.35):
        n = int(dur * SR); tt = np.arange(n) / SR; x = np.sin(2 * np.pi * f * tt * (1 - 0.3 * tt / dur)) * np.exp(-tt * 14) + 0.5 * _lp(_noise(n, R), 500) * np.exp(-tt * 25)
        m.add(t, x / np.abs(x).max(), gain)
    def beep(t, f1, f2, gain=0.25, dur=0.12):
        x = (_tone(f1, dur) + _tone(f2, dur)) * _env(int(dur * SR), 0.004, 0.01); m.add(t, x / 2, gain)
    def jingle(t, dur=0.5, gain=0.25):
        n = int(dur * SR); out = np.zeros(n)
        for k in range(14):
            i = int(R.uniform(0, dur - 0.08) * SR); mm = int(0.08 * SR); tt = np.arange(mm) / SR
            y = sum(np.sin(2 * np.pi * R.uniform(3000, 7500) * h * tt) / h for h in (1, 2.7)) * np.exp(-tt * 45)
            out[i:i + mm] += y * R.uniform(0.3, 1)
        m.add(t, out / np.abs(out).max(), gain)
    def creak(t, dur=0.7, gain=0.22):
        n = int(dur * SR); tt = np.arange(n) / SR; f = 180 + 120 * np.sin(np.pi * tt / dur) + 30 * np.sin(2 * np.pi * 7 * tt)
        x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * tt)); x = _bp(x, 900, 500) * _env(n, 0.05, 0.15)
        m.add(t, x / np.abs(x).max(), gain)
    def slide(t, dur=0.55, gain=0.25):
        n = int(dur * SR); tt = np.arange(n) / SR; x = _bp(_noise(n, R), 700, 400) * _env(n, 0.05, 0.1) + 0.15 * np.sin(2 * np.pi * np.cumsum(900 + 300 * tt / dur) / SR) * (np.sin(2 * np.pi * 11 * tt) > 0.6)
        m.add(t, x / np.abs(x).max(), gain); thump(t + dur - 0.03, gain * 0.6, 120, 0.12)
    def swipe(t, gain=0.08):
        n = int(0.16 * SR); x = _bp(_noise(n, R), 3000, 1500) * np.sin(np.pi * np.arange(n) / n) ** 2; m.add(t, x / np.abs(x).max(), gain)
    def pop(t, gain=0.3):
        n = int(0.12 * SR); tt = np.arange(n) / SR; x = np.sin(2 * np.pi * np.cumsum(400 + 900 * tt / 0.12) / SR) * np.exp(-tt * 30); m.add(t, x, gain)
    def hum(t0, dur, gain=0.07):
        notes = [196, 220, 247, 220, 196, 165, 196, 220]; n = int(dur * SR); out = np.zeros(n); tt = np.arange(n) / SR
        seg = dur / len(notes); f = np.array([notes[min(int(x / seg), len(notes) - 1)] for x in tt]); f = np.convolve(f, np.ones(2000) / 2000, 'same')
        ph = 2 * np.pi * np.cumsum(f * (1 + 0.01 * np.sin(2 * np.pi * 5.5 * tt))) / SR
        out = sum(np.sin(ph * k) / k ** 1.3 for k in range(1, 7)); out = _lp(out, 1200) * _env(n, 0.2, 0.3) * (0.7 + 0.3 * np.sin(np.pi * tt / seg) ** 2)
        m.add(t0, out / np.abs(out).max(), gain, -0.1)
    def siren(t0, dur, gain=0.18):
        n = int(dur * SR); tt = np.arange(n) / SR; f = 750 + 450 * np.sin(2 * np.pi * 0.45 * tt - 1.2)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR); x += 0.3 * np.sin(2 * np.pi * np.cumsum(f * 2) / SR)
        m.add(t0, x / np.abs(x).max() * _env(n, 0.4, 0.8) * np.linspace(0.55, 1.0, n), gain, 0.3)
    def engine(t0, dur, gain=0.12):
        n = int(dur * SR); tt = np.arange(n) / SR; f = 45 - 15 * tt / dur
        x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + _lp(_noise(n, R), 300); x = _lp(x, 400) * _env(n, 0.3, 0.4)
        m.add(t0, x / np.abs(x).max(), gain, 0.3)
    # ---- A (0 - 4.7): bathroom, shower running behind, drips, operator murmur; whoosh at the pull-back; dogs panting
    m.add(0.30, _tone(880, 0.08) * _env(int(0.08 * SR), 0.002, 0.04), 0.0)
    pop(0.30, 0.22)
    m.room_tone(0, 4.9, 0.05); m.shower(0, 4.9, 0.05)
    for t in (0.35, 1.1, 1.75, 2.6, 3.05): m.drip(t, 0.16)
    m.murmur(1.5, 1.7, 0.05, pan=-0.3); m.whoosh(1.42, 0.5, 0.22); m.whoosh(3.15, 0.75, 0.42)
    m.pant(3.55, 1.3, gain=0.17, pan=0.35); m.bark(3.72, 0.42, 1.0, 0.35); m.bark(4.02, 0.36, 0.92, 0.25); m.murmur(3.7, 1.0, 0.035, pan=0.4)
    # ---- B (4.7 - 11.3): evening birds, distant dog; sneaking steps; phone swipes; window sliding up
    m.whoosh(4.65, 0.55, 0.30); m.birds(4.75, 6.6, 0.11); m.bark(5.45, 0.10, 0.85, -0.4, far=True); m.bark(5.75, 0.08, 0.85, -0.4, far=True)
    m.whoosh(6.75, 0.6, 0.25); steps(7.0, 8.3, 1.9, 0.10, 0.1, soft=True)
    swipe(8.95); swipe(9.55); m.whoosh(10.1, 0.5, 0.2); slide(10.25, 0.45, 0.28); thump(10.75, 0.2, 90, 0.2)
    # ---- C (11.3 - 15.0): footsteps through the living room; shower turns on, runs; humming
    steps(11.3, 12.8, 2.0, 0.12, -0.1); m.whoosh(12.7, 0.5, 0.2)
    click(12.95, 0.25, 1800); m.shower(12.95, 2.3, 0.22); hum(13.3, 1.7, 0.08)
    # ---- D (15.0 - 20.0): keys + front door; dogs trot in panting, paws on the floor
    m.whoosh(14.95, 0.5, 0.25); jingle(15.25, 0.45, 0.22); click(15.5, 0.3, 2600); creak(15.55, 0.7, 0.2)
    steps(16.3, 18.0, 1.9, 0.12, 0.2); paws(16.6, 19.9, 7.5, 0.08, -0.1); m.pant(16.6, 3.3, gain=0.15, pan=-0.2); m.pant(17.0, 3.0, rate=5.2, gain=0.12, pan=0.3)
    m.bark(17.4, 0.0, 1.0)
    # ---- E (19.8 - 22.7): muffled shower behind the door, steps; door opens a crack
    m.shower(19.8, 3.0, 0.07); steps(19.85, 21.0, 1.9, 0.12, 0.1); paws(19.9, 21.3, 6.0, 0.06); creak(20.75, 0.4, 0.15)
    # ---- F (22.4 - 26.2): slam, lock click, phone beeps
    m.whoosh(22.45, 0.45, 0.25); thump(23.6, 0.95, 55, 0.45); click(24.50, 0.55, 3500); click(24.56, 0.35, 2200)
    for t, (f1, f2) in zip((25.15, 25.33, 25.50), ((852, 1477), (697, 1209), (697, 1209))): beep(t, f1, f2, 0.22)
    m.shower(22.4, 8.7, 0.05)
    # ---- G (26.5 - 30.8): whispering call (tinny operator), drips, thought bubble pop
    m.murmur(26.6, 1.8, 0.04, pan=-0.2); m.murmur(29.0, 1.4, 0.04, pan=-0.2)
    for t in (26.9, 27.6, 28.2, 29.5, 30.1): m.drip(t, 0.12)
    pop(28.45, 0.28)
    # ---- H (31.0 - 35.0): dogs panting by the door, homeowner dials
    m.whoosh(31.1, 0.6, 0.25); m.pant(31.2, 4.0, gain=0.14, pan=0.25); m.pant(31.4, 3.8, rate=5.0, gain=0.11, pan=-0.25)
    for k, t in enumerate((33.05, 33.22, 33.40)): beep(t, (941, 852, 852)[k], (1336, 1477, 1477)[k], 0.18)
    m.murmur(34.3, 0.8, 0.035, pan=0.3)
    # ---- I (35.2 - 38.4): both on the phone; pull up
    m.murmur(35.3, 1.0, 0.035, pan=-0.4); m.murmur(35.4, 1.0, 0.035, pan=0.4); m.whoosh(36.45, 0.9, 0.3)
    # ---- J (38.6 - 42.4): siren, engine, car doors, officers' steps, police dog, handcuffs
    siren(37.6, 2.6, 0.17); engine(38.4, 1.2, 0.10); thump(39.45, 0.35, 80, 0.25); thump(39.62, 0.32, 85, 0.25)
    steps(39.4, 40.5, 2.0, 0.12, 0.2); paws(39.4, 40.5, 6.5, 0.07); m.pant(39.4, 1.2, gain=0.1, pan=0.2)
    m.whoosh(40.2, 0.4, 0.2)
    for k in range(5): click(40.55 + k * 0.035, 0.45 - k * 0.05, 4200)
    # ---- K (42.4 - 49.0): walk out, siren lights humming, birds; rise to the sky
    m.whoosh(42.4, 0.5, 0.2); steps(42.6, 45.8, 2.0, 0.11, 0.1); steps(42.75, 45.8, 2.0, 0.08, -0.1, bare=True)
    m.birds(43.0, 6.0, 0.06); m.bark(45.2, 0.07, 0.85, -0.5, far=True); m.whoosh(45.6, 1.4, 0.18)
    return m


def contact_sheets(D, outdir, size=(180, 320), per=30):
    os.makedirs(outdir, exist_ok=True)
    font = ImageFont.truetype(FONT, 22)
    for s0 in range(1, N_FRAMES + 1, per):
        cols = 6; rows = (per + cols - 1) // cols
        W = Image.new('RGB', (cols * size[0], rows * size[1]), (20, 20, 20))
        for k in range(per):
            f = s0 + k
            if f > N_FRAMES: break
            im = Image.open(D + f"comp/c_{f:04d}.png").resize(size); d = ImageDraw.Draw(im)
            d.text((6, 4), str(f), font=font, fill=(255, 40, 40), stroke_width=2, stroke_fill=(0, 0, 0))
            W.paste(im, ((k % cols) * size[0], (k // cols) * size[1]))
        W.save(outdir + f"sheet_{s0:04d}.jpg", quality=85)


def full(D=None, size=(340, 604), name="shower_check_low"):
    D = D or S + "render/low/"; os.makedirs(D + "comp", exist_ok=True); out = S + "outputs/"
    words = [dict(w, s=w['s'] + VOFF, e=w['e'] + VOFF) for w in json.load(open(S + "audio/words.json"))]; groups = caption_groups(words)
    head = {int(k): v for k, v in json.load(open(S + "render/preview/head_s1.json")).items()}
    for f in range(1, N_FRAMES + 1):
        t = (f - 1) / FPS
        im = split_screen(f, D, size) if SPLIT[0] <= f <= SPLIT[1] else frame_image(f, D, size)
        if f in head: im = draw_idiot(im, t, head[f], t0=0.30 + VOFF, t1=1.75 + VOFF)
        im = draw_caption(im, groups, t)
        im.save(D + f"comp/c_{f:04d}.png")
    dur = N_FRAMES / FPS
    m0 = sfx_full(dur - VOFF); m = Mix(dur); i = int(VOFF * SR)
    m.b[i:i + len(m0.b)] += m0.b[:m.n - i]
    m.room_tone(0, VOFF + 0.4, 0.05); m.shower(0, VOFF + 0.4, 0.05); m.drip(0.25, 0.16); m.drip(0.7, 0.14)
    m.write(out + "shower_sfx.wav")
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", D + "comp/c_%04d.png", "-i", S + "shower_voice.mp3", "-i", out + "shower_sfx.wav",
                           "-filter_complex", "[1:a]adelay=1000|1000,volume=1.0,apad[v];[2:a]volume=0.75[s];[v][s]amix=inputs=2:normalize=0:duration=longest[a]",
                           "-map", "0:v", "-map", "[a]", "-t", f"{dur}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "192k", out + name + ".mp4"])
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", D + "comp/c_%04d.png", "-i", S + "shower_voice.mp3",
                           "-map", "0:v", "-map", "1:a", "-af", "adelay=1000|1000,apad", "-t", f"{dur}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "192k", out + name.replace('check_low', 'voice_only_low') + ".mp4"])
    print("wrote", out + name + ".mp4")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == 'full':
    full()
    contact_sheets(S + "render/low/", S + "render/low/sheets/")
