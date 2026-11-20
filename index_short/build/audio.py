"""Procedural sound design + mix for the index-fund Short (no downloaded SFX).
    python3 audio.py <out.wav> [seconds]
"""
import sys, os, json, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SR = 48000
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 28.8
N = int(SR * DUR)
rng = np.random.default_rng(7)
from overlays import POPUPS          # same timing as the visuals

def t_(n):
    return np.arange(n) / SR


def env(n, a=0.005, r=0.2):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na) if na else 1
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e


def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):          # small signals only
        acc = (1 - a) * x[i] + a * acc; y[i] = acc
    return y


def lp_fast(x, fc):
    # FFT brick-ish lowpass with soft knee (fast for long signals)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / fc) ** 4)
    return np.fft.irfft(X, len(x))


def bp_fast(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= (1 / (1 + (lo / np.maximum(f, 1)) ** 4)) * (1 / (1 + (f / hi) ** 4))
    return np.fft.irfft(X, len(x))


def put(buf, sig, at, gain=1.0):
    i = int(at * SR)
    if i < 0:
        sig, i = sig[-i:], 0
    if i >= len(buf):
        return
    sig = sig[:len(buf) - i]
    buf[i:i + len(sig)] += sig * gain


def db(x):
    return 10 ** (x / 20)


# ------------------------------------------------------------- voice
def load_voice():
    p = os.path.join(ROOT, 'index_voice.mp3')
    raw = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True).stdout
    v = np.frombuffer(raw, np.float32).astype(float)
    return v / (np.abs(v).max() + 1e-9)


# ------------------------------------------------------------- music bed (upbeat, confident)
def music():
    bpm = 118; beat = 60 / bpm
    out = np.zeros(N)
    chords = [[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]]     # C G Am F
    mid = lambda m: 440 * 2 ** ((m - 69) / 12)
    nbeats = int(DUR / beat) + 1
    for b in range(nbeats):
        t0 = b * beat
        ch = chords[(b // 4) % 4]
        # pluck chord on every off-beat
        for k, m in enumerate(ch):
            n = int(0.28 * SR); tt = t_(n)
            s = (np.sin(2 * np.pi * mid(m + 12) * tt) * 0.6 + np.sin(2 * np.pi * mid(m + 24) * tt) * 0.2) * np.exp(-tt * 9)
            put(out, s, t0 + beat / 2, 0.10)
        # bass on the beat
        n = int(beat * SR * 0.9); tt = t_(n)
        f = mid(ch[0] - 24)
        s = np.sign(np.sin(2 * np.pi * f * tt)) * 0.5 + np.sin(2 * np.pi * f * tt)
        put(out, lowpass(s * env(n, 0.005, 0.1), 500), t0, 0.12)
        # kick + hat
        n = int(0.18 * SR); tt = t_(n)
        kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 18)
        put(out, kick, t0, 0.35 if b % 2 == 0 else 0.22)
        n = int(0.05 * SR)
        hat = rng.normal(0, 1, n) * np.exp(-t_(n) * 80)
        put(out, np.diff(np.concatenate([[0], hat])), t0 + beat / 2, 0.08)
    return out


# ------------------------------------------------------------- sound effects
def bugle():
    """short race "call" - brass-like synth"""
    notes = [(67, 0.16), (72, 0.16), (76, 0.16), (79, 0.34), (76, 0.14), (79, 0.5)]
    out = []; mid = lambda m: 440 * 2 ** ((m - 69) / 12)
    for m, d in notes:
        n = int(d * SR); tt = t_(n); f = mid(m)
        s = sum(np.sin(2 * np.pi * f * h * tt) / h ** 0.9 for h in range(1, 9))
        out.append(s * env(n, 0.02, 0.05) * (1 + 0.04 * np.sin(2 * np.pi * 5.5 * tt)))
    return np.concatenate(out) * 0.25


def hooves(seconds, density=40, close=1.0):
    """galloping pack: many 4-beat hoof thumps on dirt"""
    n = int(seconds * SR); out = np.zeros(n)
    stride = 1 / 2.2
    for horse in range(density):
        ph = rng.uniform(0, stride)
        g = (1.0 if horse < 3 else 0.35) * close
        t = ph
        while t < seconds:
            for beat in (0.0, 0.11, 0.24, 0.33):
                m = int(0.07 * SR); tt = t_(m)
                thump = np.sin(2 * np.pi * (70 + rng.uniform(-10, 10)) * tt) * np.exp(-tt * 45)
                dirt = rng.normal(0, 1, m) * np.exp(-tt * 70) * 0.35
                put(out, thump + dirt, t + beat + rng.uniform(-0.01, 0.01), g * rng.uniform(0.6, 1.0))
            t += stride
    return lp_fast(out, 1800) * 0.2


def crowd(seconds, swell=1.0):
    n = int(seconds * SR)
    x = rng.normal(0, 1, n)
    x = bp_fast(x, 300, 2500)
    tt = t_(n)
    am = 0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * tt + rng.uniform(0, 6)) * np.sin(2 * np.pi * 1.9 * tt)
    e = env(n, 0.3, 0.6)
    # "voices": a few formant-ish tones
    v = sum(np.sin(2 * np.pi * rng.uniform(250, 600) * tt + 3 * np.sin(2 * np.pi * rng.uniform(3, 6) * tt)) * 0.03 for _ in range(12))
    y = (x / (np.abs(x).max() + 1e-9) + v) * am * e * swell
    return y * 0.25


def paper_tear():
    n = int(0.45 * SR); tt = t_(n)
    x = rng.normal(0, 1, n)
    crackle = (rng.random(n) < 0.02) * rng.normal(0, 3, n)
    y = bp_fast(x + crackle, 1500, 9000) * env(n, 0.01, 0.15) * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * tt) ** 2)
    return y * 0.5


def cha_ching():
    out = []
    n = int(0.12 * SR); tt = t_(n)
    out.append(sum(np.sin(2 * np.pi * f * tt) for f in (1200, 1800, 2400)) * np.exp(-tt * 30) * 0.3)
    n = int(0.9 * SR); tt = t_(n)
    bell = sum(np.sin(2 * np.pi * f * tt) * a for f, a in ((2093, 1), (3136, 0.6), (4186, 0.4), (5274, 0.25))) * np.exp(-tt * 4)
    coins = rng.normal(0, 1, n) * np.exp(-tt * 12) * 0.15
    out.append(bell * 0.35 + bp_fast(coins, 4000, 12000))
    return np.concatenate(out)


def whoosh(d=0.6):
    n = int(d * SR); tt = t_(n)
    x = rng.normal(0, 1, n)
    X = np.fft.rfft(x)
    y = np.zeros(n)
    for k in range(8):              # sweep a band upwards
        seg = slice(k * n // 8, (k + 1) * n // 8)
        f0 = 300 * 2 ** (k * 0.5)
        y[seg] = bp_fast(x, f0, f0 * 2.5)[seg]
    return y * np.sin(np.pi * tt / d) ** 2 * 0.6


def ding():
    n = int(0.6 * SR); tt = t_(n)
    return (np.sin(2 * np.pi * 1568 * tt) + 0.4 * np.sin(2 * np.pi * 3136 * tt)) * np.exp(-tt * 7) * 0.22


def echo(v):
    """voice echo: a few fading, slightly darker repeats"""
    out = v.copy()
    for d, g in ((0.11, 0.42), (0.22, 0.26), (0.33, 0.15), (0.44, 0.08)):
        i = int(d * SR)
        out[i:] += lp_fast(v, 3500)[:-i] * g
    return out / (np.abs(out).max() + 1e-9)


# ------------------------------------------------------------- timeline
def build():
    mix = np.zeros(N)
    voice = load_voice()
    v = np.zeros(N); v[:min(N, len(voice))] = voice[:N]
    v = echo(v)
    mix += v * db(-1)
    mix += music() * db(-10)
    # (no bugle / race sounds at the start - owner wants only voice + music there)
    # race sounds: (start, end, closeness, crowd)
    for a, b, close, cr in ((4.4, 5.35, 1.3, 1.0), (5.35, 8.4, 0.25, 0.6),
                            (12.7, 14.4, 1.0, 1.0), (19.2, 21.6, 0.9, 0.5), (25.9, 28.8, 0.8, 1.0)):
        if a >= DUR:
            continue
        b = min(b, DUR)
        h = hooves(b - a, 30, close) * env(int((b - a) * SR), 0.08, 0.15)
        put(mix, h, a, db(-9))
        put(mix, crowd(b - a, cr), a, db(-14))
    mix = v * db(-1) + (mix - v * db(-1)) * db(-3)        # everything except the voice a bit quieter
    for at in (6.75, 6.85, 7.05):
        put(mix, paper_tear(), at, db(-8))
    for at in (10.5, 16.3, 18.8):
        put(mix, cha_ching(), at, db(-9))
    put(mix, whoosh(0.7), 15.65, db(-8))
    for p in POPUPS:
        if p['t0'] >= 4.4:
            put(mix, ding(), p['t0'], db(-12))
    # keep the voice on top: duck everything else under it
    venv = np.convolve(np.abs(v), np.ones(int(0.05 * SR)) / int(0.05 * SR), 'same')
    duck = 1 - 0.5 * np.clip(venv / (venv.max() * 0.25), 0, 1)
    mix = v * db(-1) + (mix - v * db(-1)) * duck
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    return mix


if __name__ == '__main__':
    out = sys.argv[1]
    m = build()
    st = np.stack([m, m], 1)
    subprocess.run(['ffmpeg', '-y', '-v', 'quiet', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-',
                    '-af', 'acompressor=threshold=-18dB:ratio=3:attack=5:release=80,loudnorm=I=-13:TP=-1.0:LRA=7',
                    '-ar', str(SR), out],
                   input=st.astype(np.float32).tobytes())
    print('wrote', out, len(m) / SR, 's')
