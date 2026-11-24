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


def hollow_thump(base=140.0):
    """knee/hand on sheet-metal duct: low boom + metallic ring"""
    n = int(0.5 * SR); t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * base * t * (1 - 0.15 * t)) * np.exp(-t / 0.09)
    ring = sum(np.sin(2 * np.pi * base * m * t + rng.uniform(0, 6)) * np.exp(-t / d) for m, d in ((3.7, 0.12), (6.1, 0.08), (9.3, 0.05))) * 0.25
    hit = band(rng.standard_normal(n), 300, 3000) * env(n, 0.001, 0.01) * 0.4
    return norm(boom + ring + hit, 0.8)


def creak(dur=0.7):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 180 + 90 * np.sin(2 * np.pi * 1.3 * t) + rng.uniform(-20, 20)
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * t))
    s = band(s, 200, 2500) * np.sin(np.pi * t / dur) ** 2
    return norm(s, 0.5)


def squeak(dur=0.45):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 950 + 650 * (t / dur) + 60 * np.sin(2 * np.pi * 31 * t)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return norm(s * np.sin(np.pi * t / dur) ** 0.7, 0.7)


def bell():
    n = int(1.6 * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for start, f0 in ((0.0, 1318.0), (0.22, 1046.0)):
        i = int(start * SR); tt = t[:n - i]
        tone = sum(np.sin(2 * np.pi * f0 * m * tt) * np.exp(-tt / d) / (k + 1) for k, (m, d) in enumerate(((1, 0.9), (2.76, 0.35), (5.4, 0.15))))
        s[i:] += tone
    return norm(s, 0.7)


def birds(dur):
    n = int(dur * SR); out = np.zeros(n); k = 0.2
    while k < dur - 0.5:
        i = int(k * SR); m = int(rng.uniform(0.08, 0.2) * SR); tt = np.arange(m) / SR
        f = rng.uniform(2800, 4200) + rng.uniform(-900, 900) * np.sin(2 * np.pi * rng.uniform(8, 20) * tt)
        out[i:i + m] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / tt[-1]) * rng.uniform(0.3, 1.0)
        k += rng.uniform(0.12, 0.6)
    fade = np.minimum(1, np.minimum(np.arange(n) / SR / 0.6, (dur - np.arange(n) / SR) / 0.6))
    return out * fade * 0.3


def muffled_help():
    """'HEEELP!' heard through a metal duct: a voiced formant vowel, low-passed (a yell, synthesized)"""
    out = []
    for dur, f0s, f0e in ((0.55, 230, 300), (0.6, 250, 320)):
        n = int(dur * SR); t = np.arange(n) / SR
        f0 = f0s + (f0e - f0s) * np.sin(np.pi * t / dur)
        src = sum(np.sin(2 * np.pi * k * np.cumsum(f0) / SR) / k for k in range(1, 25))
        voiced = band(src, 200, 700) * 1.0 + band(src, 1900, 2600) * 0.35        # 'eh' formants
        e = np.minimum(1, t / 0.05) * np.exp(-np.maximum(0, t - dur + 0.12) / 0.04)
        pop = np.zeros(n); pop[-int(0.04 * SR):] = band(rng.standard_normal(int(0.04 * SR)), 300, 1500) * 0.3   # 'p'
        seg = band(voiced * e, 120, 1100) + pop
        out.append(seg); out.append(np.zeros(int(0.18 * SR)))
    x = np.concatenate(out)
    # duct reverb: a few short metallic echoes
    y = x.copy()
    for d, g in ((0.031, 0.5), (0.057, 0.35), (0.083, 0.22)):
        i = int(d * SR); y[i:] += x[:-i] * g
    return norm(y, 0.7)


def siren(dur=1.4):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 700 + 500 * (0.5 - 0.5 * np.cos(2 * np.pi * t / dur))
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + np.sin(2 * np.pi * np.cumsum(f) / SR)
    s = band(s, 300, 2500) * np.minimum(1, np.minimum(t / 0.1, (dur - t) / 0.3))
    return norm(s, 0.6)


def saw_cut(dur=1.2):
    n = int(dur * SR); t = np.arange(n) / SR
    eng = np.sign(np.sin(2 * np.pi * 95 * t)) * 0.4 + np.sin(2 * np.pi * 190 * t) * 0.3
    grind = band(rng.standard_normal(n), 2500, 9000) * (0.7 + 0.3 * np.sin(2 * np.pi * 7 * t))
    whine = np.sin(2 * np.pi * (3200 + 200 * np.sin(2 * np.pi * 3 * t)) * t) * 0.25
    e = np.minimum(1, np.minimum(t / 0.08, (dur - t) / 0.15))
    return norm((band(eng, 60, 1200) + grind + whine) * e, 0.8)


def radio(dur=0.9):
    n = int(dur * SR); t = np.arange(n) / SR
    beep = np.zeros(n); m = int(0.12 * SR); beep[:m] = np.sin(2 * np.pi * 1400 * t[:m]) * 0.5
    chatter = band(rng.standard_normal(n), 400, 2800) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 5.5 * t))) * (t > 0.15)
    return norm(beep + chatter * 0.6, 0.6)


def cuff_click():
    n = int(0.35 * SR); s = np.zeros(n)
    for k, d in enumerate((0.0, 0.05, 0.09, 0.13)):
        i = int(d * SR); m = int(0.02 * SR)
        s[i:i + m] += band(rng.standard_normal(m), 2500, 10000) * np.exp(-np.arange(m) / SR / 0.004) * (1.0 if k == 0 else 0.6)
    return norm(s + clank(2200, 0.4)[:n] * 0.3, 0.8)


def door_slam():
    n = int(0.6 * SR); t = np.arange(n) / SR
    thud = band(rng.standard_normal(n), 40, 250) * np.exp(-t / 0.06)
    latch = band(rng.standard_normal(n), 1500, 6000) * np.exp(-t / 0.01) * 0.5
    return norm(thud + latch + clank(380, 0.3) * 0.2, 0.8)


def engine_drive(dur=3.0):
    n = int(dur * SR); t = np.arange(n) / SR
    rpm = 32 + 28 * np.clip(t / 1.5, 0, 1)
    s = sum(np.sin(2 * np.pi * k * np.cumsum(rpm) / SR) / k for k in range(1, 8))
    tire = band(rng.standard_normal(n), 200, 1500) * np.clip(t / 1.5, 0, 1) * 0.3
    e = np.minimum(1, t / 0.2) * np.clip((dur - t) / 1.4, 0, 1)
    return norm((band(s, 30, 600) + tire) * e, 0.7)


def room_tone(dur):
    n = int(dur * SR)
    return band(rng.standard_normal(n), 60, 300) * 0.08 + np.sin(2 * np.pi * 120 * np.arange(n) / SR) * 0.01
