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
