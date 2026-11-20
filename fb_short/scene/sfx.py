"""Synthesize every sound effect + the music bed, mix under the voice.
Usage: python3 sfx.py voice.mp3 out.wav [duration]"""
import sys, subprocess, math
import numpy as np

SR = 44100
rng = np.random.default_rng(3)


def t_(d):
    return np.arange(int(d * SR)) / SR


def env(n, a=0.005, r=0.1, shape=1.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))
    return e ** shape


def lowpass(x, fc):
    a = math.exp(-2 * math.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def lp_fast(x, fc, order=2):
    """FFT brick-ish lowpass (fast)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / fc) ** (2 * order))
    return np.fft.irfft(X, len(x))


def bp_fast(x, lo, hi, order=2):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    X *= 1 / (1 + (f / hi) ** (2 * order)) * (1 / (1 + (lo / f) ** (2 * order)))
    return np.fft.irfft(X, len(x))


def add(buf, x, at, gain=1.0):
    i = int(at * SR)
    if i >= len(buf):
        return
    n = min(len(x), len(buf) - i)
    buf[i:i + n] += x[:n] * gain


# --------------------------------------------------------------------------- effects
def cricket_bed(d):
    out = np.zeros(int(d * SR))
    for voice, (f0, gap) in enumerate(((4300, 0.9), (4700, 1.1), (3900, 1.3))):
        t = 0.1 * voice
        while t < d:
            n = int(0.12 * SR)
            tt = np.arange(n) / SR
            pulses = (np.sin(2 * math.pi * 28 * tt) > 0.2).astype(float)
            chirp = np.sin(2 * math.pi * f0 * tt) * pulses * env(n, 0.004, 0.08)
            add(out, chirp, t, 0.5)
            t += gap + rng.uniform(-0.15, 0.15)
    return out


def whoosh(d=0.9, up=True):
    n = int(d * SR)
    x = rng.standard_normal(n)
    # sweep by blending a low and a high band
    lo = bp_fast(x, 150, 900)
    hi = bp_fast(x, 900, 5000)
    u = np.linspace(0, 1, n)
    k = u if up else 1 - u
    y = lo * (1 - k) + hi * k
    e = np.sin(np.pi * u) ** 1.5
    return y * e / (np.abs(y).max() + 1e-9)


def step(soft=True):
    n = int(0.09 * SR)
    x = rng.standard_normal(n) * env(n, 0.002, 0.018)
    x = bp_fast(x, 120, 1800 if soft else 4000)
    thump = np.sin(2 * math.pi * 90 * t_(0.09)) * env(n, 0.002, 0.03)
    y = x + thump * 0.6
    return y / (np.abs(y).max() + 1e-9)


def creak(d=0.8):
    t = t_(d)
    f = 260 + 140 * np.sin(2 * math.pi * 1.3 * t) + 40 * rng.standard_normal(len(t)).cumsum() / SR * 30
    ph = 2 * math.pi * np.cumsum(f) / SR
    saw = (ph / (2 * math.pi)) % 1.0 * 2 - 1
    gate = (np.sin(2 * math.pi * 38 * t) > 0).astype(float) * 0.6 + 0.4
    y = bp_fast(saw * gate, 200, 2500) * np.sin(np.pi * t / d) ** 0.7
    return y / (np.abs(y).max() + 1e-9)


def jingle(d=0.9):
    out = np.zeros(int(d * SR))
    for k in range(22):
        f = rng.uniform(2500, 7500)
        n = int(0.35 * SR)
        x = np.sin(2 * math.pi * f * t_(0.35)) * env(n, 0.001, 0.08)
        x += 0.4 * np.sin(2 * math.pi * f * 2.7 * t_(0.35)) * env(n, 0.001, 0.04)
        add(out, x, rng.uniform(0, d - 0.35), rng.uniform(0.3, 1))
    return out / (np.abs(out).max() + 1e-9)


def brass_hit(f, d=0.5):
    t = t_(d)
    ph = 2 * math.pi * f * t
    saw = sum(np.sin(k * ph) / k for k in range(1, 14))
    y = lp_fast(saw, 900) * env(len(t), 0.01, 0.35)
    sub = np.sin(ph / 2) * env(len(t), 0.01, 0.4)
    y = y + 0.6 * sub
    return y / (np.abs(y).max() + 1e-9)


def dun_dun():
    out = np.zeros(int(1.5 * SR))
    add(out, brass_hit(110, 0.4), 0.0, 0.8)
    add(out, brass_hit(104, 0.4), 0.35, 0.8)
    add(out, brass_hit(98, 1.0), 0.7, 1.0)
    return out


def key_click():
    n = int(0.03 * SR)
    x = rng.standard_normal(n) * env(n, 0.0005, 0.006)
    x = bp_fast(x, 1500, 7000)
    return x / (np.abs(x).max() + 1e-9)


def typing(d=1.3):
    out = np.zeros(int(d * SR))
    t = 0.0
    while t < d - 0.05:
        add(out, key_click(), t, rng.uniform(0.5, 1.0))
        t += rng.uniform(0.06, 0.13)
    return out


def wheel(d=0.7):
    out = np.zeros(int(d * SR))
    for t in np.arange(0, d - 0.02, 0.045):
        n = int(0.012 * SR)
        x = rng.standard_normal(n) * env(n, 0.0003, 0.002)
        add(out, bp_fast(x, 2500, 9000), t, 0.8)
    return out / (np.abs(out).max() + 1e-9)


def door_open():
    out = np.zeros(int(1.4 * SR))
    # latch click + creak
    n = int(0.05 * SR)
    add(out, bp_fast(rng.standard_normal(n) * env(n, 0.001, 0.01), 800, 5000), 0.0, 0.9)
    add(out, creak(1.1), 0.12, 0.7)
    return out


def gasp(f0=1.0, d=0.45):
    n = int(d * SR)
    x = rng.standard_normal(n)
    y = bp_fast(x, 500 * f0, 2600 * f0)
    u = np.linspace(0, 1, n)
    e = np.minimum(1, u / 0.25) * (1 - u) ** 0.6
    return y * e / (np.abs(y).max() + 1e-9)


def doorbell():
    out = np.zeros(int(1.6 * SR))
    for at, f in ((0.0, 659.25), (0.45, 523.25)):
        t = t_(1.1)
        x = (np.sin(2 * math.pi * f * t) + 0.3 * np.sin(2 * math.pi * f * 2.0 * t)) * env(len(t), 0.003, 0.45)
        add(out, x, at, 0.7)
    return out / (np.abs(out).max() + 1e-9)


def radio(d=1.6):
    out = np.zeros(int(d * SR))
    # squelch, mumbly band-limited "voice" bursts, squelch
    n = int(0.06 * SR)
    sq = bp_fast(rng.standard_normal(n), 1000, 6000) * env(n, 0.001, 0.03)
    add(out, sq, 0.0, 0.8)
    t = 0.08
    while t < d - 0.25:
        L = rng.uniform(0.12, 0.3)
        m = int(L * SR)
        x = rng.standard_normal(m)
        syl = (np.sin(2 * math.pi * rng.uniform(4, 7) * t_(L)) * 0.5 + 0.5) ** 2
        add(out, bp_fast(x, 400, 2600) * syl * np.sin(np.pi * np.linspace(0, 1, m)), t, 0.7)
        t += L + rng.uniform(0.02, 0.08)
    add(out, sq, d - 0.08, 0.8)
    return out / (np.abs(out).max() + 1e-9)


def trombone_wah():
    """Sad 'wah wah wah waaah'."""
    out = np.zeros(int(2.4 * SR))
    notes = [(0.0, 0.42, 233.1), (0.45, 0.42, 220.0), (0.9, 0.42, 207.7), (1.35, 1.0, 196.0)]
    for at, d, f in notes:
        t = t_(d)
        vib = 1 + 0.012 * np.sin(2 * math.pi * 5.5 * t) * (t / d)
        ph = 2 * math.pi * np.cumsum(f * vib * (1 - (0.06 * t / d if d > 0.6 else 0))) / SR
        saw = sum(np.sin(k * ph) / k for k in range(1, 18))
        # wah: open/close lowpass over the note
        wah = 400 + 1600 * np.sin(np.pi * np.minimum(1, t / (d * 0.8))) ** 2
        y = np.zeros_like(saw)
        seg = int(0.02 * SR)
        for i in range(0, len(saw), seg):
            y[i:i + seg] = lp_fast(saw[max(0, i - seg):i + seg], float(wah[i]))[(i - max(0, i - seg)):(i - max(0, i - seg)) + len(saw[i:i + seg])]
        y *= env(len(t), 0.03, d * 0.9, 0.5)
        add(out, y, at, 0.9)
    return out / (np.abs(out).max() + 1e-9)


def music_bed(d):
    """Sneaky goofy pizzicato: walking minor bass + plucky melody + soft tick."""
    out = np.zeros(int(d * SR))
    bpm = 112
    beat = 60 / bpm
    bass = [55.0, 65.41, 73.42, 77.78, 82.41, 77.78, 73.42, 65.41]   # A minor-ish chromatic sneak
    mel = [440, 0, 523.25, 0, 493.88, 466.16, 440, 0, 659.25, 0, 622.25, 0, 587.33, 0, 523.25, 0]

    def pluck(f, L=0.22, bright=2500):
        t = t_(L)
        x = sum(np.sin(2 * math.pi * f * k * t) / k ** 1.4 for k in range(1, 8))
        return lp_fast(x, bright) * env(len(t), 0.003, 0.07)
    i = 0
    t = 0.0
    while t < d:
        add(out, pluck(bass[i % 8] * 2, 0.3, 1200), t, 0.55)
        if mel[i % 16]:
            add(out, pluck(mel[i % 16], 0.18, 3000), t + beat / 2, 0.25)
        n = int(0.02 * SR)
        add(out, bp_fast(rng.standard_normal(n), 5000, 12000) * env(n, 0.001, 0.008), t + beat / 2, 0.15)
        t += beat
        i += 1
    return out / (np.abs(out).max() + 1e-9)


# --------------------------------------------------------------------------- the cue sheet
def build(voice_path, out_path, dur=38.3):
    n = int(dur * SR)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', voice_path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True).stdout
    voice = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    voice = voice / (np.abs(voice).max() + 1e-9) * 0.92
    fx = np.zeros(n)
    add(fx, cricket_bed(22.4), 0.0, 0.05)               # A-K night
    add(fx, whoosh(1.0), 0.0, 0.45)                       # A opening dive
    add(fx, whoosh(0.7, up=False), 1.1, 0.25)             # A2 swing
    for k in range(5):                                    # C tiptoe steps
        add(fx, step(), 5.3 + k * 0.62, 0.22)
    add(fx, creak(0.8), 10.3, 0.3)                        # E window creak
    add(fx, jingle(0.9), 11.65, 0.3)                      # F jewelry
    for k in range(2):
        add(fx, step(), 12.75 + k * 0.4, 0.2)             # F tiptoe
    add(fx, dun_dun(), 13.95, 0.42)                       # G dun dun
    add(fx, typing(1.3), 18.15, 0.3)                      # I typing
    add(fx, wheel(0.7), 19.85, 0.35)                      # J wheel
    for k in range(4):
        add(fx, step(soft=False), 20.95 + k * 0.22, 0.25)  # K runs off
    add(fx, door_open(), 25.6, 0.35)                      # M door
    add(fx, gasp(1.0), 27.35, 0.3)
    add(fx, gasp(1.25), 27.45, 0.25)
    add(fx, gasp(0.85), 27.55, 0.25)
    add(fx, doorbell(), 33.35, 0.32)                      # P doorbell
    add(fx, radio(1.5), 33.9, 0.16)                       # P radio
    add(fx, trombone_wah(), 36.05, 0.4)                   # Q wah-wah
    mus = music_bed(dur) * 0.09
    # duck music under the voice a bit
    venv = lp_fast(np.abs(np.pad(voice, (0, max(0, n - len(voice))))[:n]), 4)
    duck = 1 - 0.45 * np.clip(venv / (venv.max() + 1e-9) * 3, 0, 1)
    mus = mus * duck
    mix = mus + fx * 0.45     # sound effects sit well under the voice
    v = np.zeros(n)
    v[:min(n, len(voice))] = voice[:n]
    mix = mix + v
    # fade out the tail
    tail = int(0.4 * SR)
    mix[-tail:] *= np.linspace(1, 0, tail)
    mix = mix / max(1.0, np.abs(mix).max() / 0.97)
    pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    import wave
    with wave.open(out_path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 38.3)
