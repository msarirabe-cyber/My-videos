"""Synthesised sound effects (no third-party samples -> no licence issues) + mix.
python sfx.py  -> bag_short/audio/sfx.wav, voice.wav, mix.wav (no music)"""
import numpy as np, json, subprocess, os, wave

SR = 48000
DUR = 24.3
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'audio'); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def t_(d):
    return np.arange(int(d * SR)) / SR


def env(n, a=0.005, r=0.1):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))
    return e


def bandpass(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.exp(-0.5 * (np.maximum(0, lo - f) / (lo * 0.25 + 1)) ** 2) * np.exp(-0.5 * (np.maximum(0, f - hi) / (hi * 0.25 + 1)) ** 2)
    return np.fft.irfft(X * m, len(x))


def crinkle(d=0.5, dens=180, amp=0.35):
    """thin plastic bag crinkle: many tiny bright crackles"""
    n = int(d * SR); x = np.zeros(n)
    for _ in range(int(dens * d)):
        p = rng.integers(0, n - 800); L = rng.integers(60, 700)
        x[p:p + L] += rng.normal(0, 1, L) * np.exp(-np.arange(L) / (L / 4)) * rng.uniform(0.2, 1)
    x = bandpass(x, 2500, 11000)
    shape = np.sin(np.linspace(0, np.pi, n)) ** 0.5
    return amp * x / (np.abs(x).max() + 1e-9) * shape


def bell(f0=1320, d=1.6, amp=0.35):
    t = t_(d); x = np.zeros_like(t)
    for k, (r, a, dec) in enumerate(((1, 1, 0.9), (2.76, 0.5, 0.5), (5.4, 0.25, 0.3), (8.9, 0.12, 0.2))):
        x += a * np.sin(2 * np.pi * f0 * r * t) * np.exp(-t / dec)
    x2 = np.zeros_like(x); s = int(0.11 * SR); x2[s:] = 0.7 * x[:-s]       # second ding (door bell swing)
    return amp * (x + x2) / 2.2


def drawer(d=0.6, amp=0.4):
    t = t_(d)
    slide = bandpass(rng.normal(0, 1, len(t)), 300, 3000) * np.clip(1 - t / 0.35, 0, 1) * 0.4
    click = np.zeros_like(t); c = int(0.36 * SR); L = 900
    click[c:c + L] = rng.normal(0, 1, L) * np.exp(-np.arange(L) / 120)
    ding = 0.5 * np.sin(2 * np.pi * 2093 * t) * np.exp(-np.maximum(0, t - 0.36) / 0.4) * (t > 0.36)
    return amp * (slide + click * 0.9 + ding)


def clink(amp=0.25):
    d = 0.5; t = t_(d); x = np.zeros_like(t)
    for k in range(3):
        o = int(rng.uniform(0, 0.25) * SR); f = rng.uniform(2200, 3600)
        tt = t[:len(t) - o]
        x[o:] += np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.12) + 0.4 * np.sin(2 * np.pi * f * 2.3 * tt) * np.exp(-tt / 0.06)
    return amp * x / 3


def step(amp=0.5, hard=True):
    d = 0.18; n = int(d * SR)
    x = rng.normal(0, 1, n) * env(n, 0.002, 0.025)
    thump = np.sin(2 * np.pi * 85 * t_(d)) * env(n, 0.002, 0.04)
    return amp * (bandpass(x, 200, 4000) * (0.6 if hard else 0.3) + thump * 0.6)


def radio(d=1.2, amp=0.3):
    t = t_(d)
    chirp = 0.4 * np.sin(2 * np.pi * (1400 + 800 * (t < 0.08)) * t) * (t < 0.15)
    hiss = bandpass(rng.normal(0, 1, len(t)), 800, 3200) * 0.25
    # garbled "voice": noise amplitude-modulated at syllable rate
    syl = (0.5 + 0.5 * np.sin(2 * np.pi * 5.5 * t + 3 * np.sin(2 * np.pi * 1.3 * t))) * (t > 0.2) * (t < d - 0.15)
    v = bandpass(rng.normal(0, 1, len(t)), 500, 2500) * syl * 0.8
    tail = 0.4 * np.sin(2 * np.pi * 1200 * t) * (t > d - 0.1)
    return amp * (chirp + hiss + v + tail) * np.minimum(1, (d - t) / 0.05)


def clang(amp=0.6):
    d = 2.0; t = t_(d); x = np.zeros_like(t)
    for f, a, dec in ((110, 1, 0.9), (247, 0.7, 0.7), (389, 0.6, 0.5), (613, 0.45, 0.4), (1021, 0.3, 0.25), (1733, 0.2, 0.15)):
        x += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / dec)
    hit = rng.normal(0, 1, len(t)) * np.exp(-t / 0.02)
    return amp * (x / 3 + hit * 0.5)


def boing(amp=0.45):
    d = 0.7; t = t_(d)
    f = 180 + 260 * np.exp(-t / 0.12) + 25 * np.sin(2 * np.pi * 14 * t) * np.exp(-t / 0.4)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return amp * np.sin(ph) * np.exp(-t / 0.35) * np.minimum(1, t / 0.005)


def place(track, x, at):
    i = int(at * SR)
    if i >= len(track):
        return
    L = min(len(x), len(track) - i); track[i:i + L] += x[:L]


def build(events):
    sfx = np.zeros(int(DUR * SR))
    for name, at, kw in events:
        place(sfx, globals()[name](**kw), at)
    return sfx


def write(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def load_voice():
    raw = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', os.path.join(ROOT, 'bag_voice.mp3'), '-ac', '1', '-ar', str(SR),
                          '-f', 's16le', '-'], capture_output=True).stdout
    v = np.frombuffer(raw, np.int16).astype(float) / 32767
    out = np.zeros(int(DUR * SR)); out[:min(len(v), len(out))] = v[:len(out)]
    return out


if __name__ == '__main__':
    ev = json.load(open(os.path.join(ROOT, 'sfx_events.json')))
    sfx = build([(e[0], e[1], e[2] if len(e) > 2 else {}) for e in ev])
    voice = load_voice()
    pv = np.abs(voice).max(); ps = np.abs(sfx).max() + 1e-9
    voice = voice / pv * 0.89
    sfx = sfx / ps * 0.32                   # voice always loudest
    write(os.path.join(OUT, 'voice.wav'), voice)
    write(os.path.join(OUT, 'sfx.wav'), sfx)
    write(os.path.join(OUT, 'mix.wav'), voice + sfx)
    print('ok')
