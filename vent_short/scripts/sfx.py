"""synthesized sound effects (numpy only) + mixing helpers. All SFX are generated here - no samples."""
import numpy as np, wave, subprocess, os
SR = 48000
rng = np.random.default_rng(7)


def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))


def env(n, a=0.002, d=0.1):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d)
    return e


def norm(x, peak=1.0):
    m = np.abs(x).max() or 1; return x / m * peak


def footstep(soft=False):
    n = int(0.16 * SR)
    thump = band(rng.standard_normal(n), 40, 220) * env(n, 0.003, 0.03)
    grit = band(rng.standard_normal(n), 1200, 6000) * env(n, 0.002, 0.018) * (0.25 if soft else 0.45)
    return norm(thump + grit, 0.5 if soft else 0.8)


def clank(base=520.0, hard=1.0):
    n = int(0.6 * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for k, (m, d) in enumerate(((1.0, 0.22), (2.41, 0.14), (3.93, 0.09), (5.37, 0.06), (7.1, 0.04))):
        s += np.sin(2 * np.pi * base * m * (1 + 0.002 * rng.standard_normal()) * t + rng.uniform(0, 6)) * np.exp(-t / d) / (k + 1)
    click = band(rng.standard_normal(n), 2000, 9000) * env(n, 0.0005, 0.006)
    thud = band(rng.standard_normal(n), 60, 300) * env(n, 0.002, 0.03)
    return norm(s * 0.6 + click * 0.5 + thud * 0.6, 0.8 * hard)


def whoosh(dur=0.35, up=True):
    n = int(dur * SR); x = rng.standard_normal(n)
    out = np.zeros(n); seg = 1024
    for i in range(0, n, seg):
        u = i / n; c = 400 + 3600 * (u if up else 1 - u)
        out[i:i + seg] = band(x[i:i + seg], c * 0.6, c * 1.6)[:len(out[i:i + seg])]
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    return norm(out * e, 0.7)


def pop():
    n = int(0.12 * SR); t = np.arange(n) / SR
    f = 900 * np.exp(-t / 0.03) + 180
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.035)
    return norm(s, 0.8)


def rub(dur=1.6):
    """palms rubbing together: band noise with a ~3.5 Hz back-and-forth swell"""
    n = int(dur * SR); t = np.arange(n) / SR
    x = band(rng.standard_normal(n), 900, 5000)
    am = (0.5 + 0.5 * np.sin(2 * np.pi * 3.4 * t)) ** 2
    fade = np.minimum(1, np.minimum(t / 0.1, (dur - t) / 0.15))
    return norm(x * am * fade, 0.35)


def night_ambience(dur):
    """distant city hum + sparse crickets"""
    n = int(dur * SR); t = np.arange(n) / SR
    hum = band(rng.standard_normal(n), 50, 400) * 0.25
    cr = np.zeros(n)
    k = 0.0
    while k < dur:
        k += rng.uniform(0.25, 0.7)
        i = int(k * SR); m = int(0.06 * SR)
        if i + m >= n: break
        tt = np.arange(m) / SR
        chirp = np.sin(2 * np.pi * 4300 * tt) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 60 * tt))) * np.sin(np.pi * tt / 0.06)
        cr[i:i + m] += chirp * rng.uniform(0.2, 0.5)
    fade = np.minimum(1, np.minimum(t / 0.3, (dur - t) / 0.3))
    return (hum + cr * 0.12) * fade


class Track:
    def __init__(self, dur):
        self.x = np.zeros(int(dur * SR) + SR)
    def add(self, sig, t, gain_db=0.0):
        i = int(t * SR)
        if i < 0: sig = sig[-i:]; i = 0
        j = min(len(self.x), i + len(sig))
        self.x[i:j] += sig[:j - i] * 10 ** (gain_db / 20)
    def save(self, path, dur):
        y = self.x[:int(dur * SR)]
        y = np.clip(y, -1, 1)
        st = np.stack([y, y], 1)
        with wave.open(path, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((st * 32767).astype('<i2').tobytes())
