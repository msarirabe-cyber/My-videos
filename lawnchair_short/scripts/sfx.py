"""Sound effects, synthesised (no downloads, no music). usage: python sfx.py <out.wav> <seconds>
EVENTS is timed to the Whisper word times in ../words.json."""
import sys, wave, numpy as np
SR = 44100; rng = np.random.default_rng(3)
def env(n, a=.05, r=.2):
    e = np.ones(n); na, nr = min(n // 2, int(a * SR)), min(n // 2, int(r * SR))
    e[:na] = np.linspace(0, 1, na) ** 2; e[n - nr:] = np.linspace(1, 0, nr) ** 2; return e
def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4); return np.fft.irfft(X * g, len(x))
def norm(x): return x / (np.abs(x).max() + 1e-9)
def wind(d, lo=180, hi=1100):
    n = int(d * SR); t = np.arange(n) / SR
    x = band(rng.standard_normal(n), lo, hi) * (.6 + .4 * np.sin(2 * np.pi * .31 * t + 1) * np.sin(2 * np.pi * .13 * t))
    x += .5 * band(rng.standard_normal(n), hi, hi * 3) * (.5 + .5 * np.sin(2 * np.pi * .47 * t)) ** 2
    return norm(x) * env(n, .15, .5)
def whoosh(d):
    n = int(d * SR); t = np.arange(n) / n; x = rng.standard_normal(n); out = np.zeros(n); k = 2048
    for i in range(0, n - k, k // 2):          # band centre sweeps up then down
        c = 300 + 2600 * np.sin(np.pi * t[i]) ** 2; out[i:i + k] += band(x[i:i + k], c * .6, c * 1.5) * np.hanning(k)
    return norm(out) * np.sin(np.pi * t) ** 1.5
def engine(d, f0=46):
    n = int(d * SR); t = np.arange(n) / SR; f = f0 * (1 + .03 * np.sin(2 * np.pi * .6 * t)); ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(ph * h + h) / h ** .8 for h in (1, 2, 3, 4, 6, 8)) * (.8 + .2 * np.sign(np.sin(ph * .5)))
    x += 2.5 * band(rng.standard_normal(n), 60, 500) * (.6 + .4 * np.sin(ph)); return norm(band(x, 35, 1800)) * env(n, .5, .4)
# (start s, generator, args, gain)
EVENTS = [
    (0.00, wind, (3.9,), .50),            # A: wind high up
    (3.35, whoosh, (1.15,), .55),         # 2: dive through the clouds
    (4.30, wind, (1.8, 120, 600), .16),   #    light air over the suburb
    (5.35, engine, (5.0,), .42),          # 3: truck engine ("a truck driver" 5.78 s)
]
if __name__ == '__main__':
    out, dur = sys.argv[1], float(sys.argv[2]); mix = np.zeros(int(dur * SR))
    for s, g, a, gain in EVENTS:
        if s >= dur: continue
        x = g(*a) * gain; i = int(s * SR); x = x[:len(mix) - i]; mix[i:i + len(x)] += x
    k = int(.25 * SR); mix[-k:] *= np.linspace(1, 0, k)
    w = wave.open(out, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767 * .9).astype('<i2').tobytes()); w.close(); print('wrote', out)
