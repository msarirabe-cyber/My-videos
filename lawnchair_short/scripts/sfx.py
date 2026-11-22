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
def tone(d, f0, f1=None, harm=(1,), dec=0.0):
    n = int(d * SR); t = np.arange(n) / SR; f = np.linspace(f0, f1 if f1 else f0, n); ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(ph * h) / h for h in harm); return norm(x) * (np.exp(-dec * t) if dec else 1) * env(n, .005, min(.1, d / 3))
def click(d=.05, lo=1500, hi=7000): n = int(d * SR); return norm(band(rng.standard_normal(n), lo, hi)) * np.exp(-np.arange(n) / SR * 90)
def thump(d=.25, f=90):
    n = int(d * SR); t = np.arange(n) / SR; return norm(np.sin(2 * np.pi * f * t * np.exp(-t * 6)) * np.exp(-t * 18) + .5 * band(rng.standard_normal(n), 200, 1500) * np.exp(-t * 40))
def chime(d=1.6): return norm(sum(tone(d, f, harm=(1, 2.76, 5.4), dec=3.0 + i) * (i * .04 < 1) for i, f in enumerate((1318, 1568, 1976, 2637)))) 
def hiss(d): n = int(d * SR); return norm(band(rng.standard_normal(n), 2500, 9000)) * env(n, .08, .25)
def stretch(d): n = int(d * SR); t = np.arange(n) / SR; return tone(d, 180, 420, harm=(1, 2, 3, 5)) * (.5 + .5 * np.sin(2 * np.pi * 23 * t)) * env(n, .1, .2)
def creak(d): n = int(d * SR); t = np.arange(n) / SR; return tone(d, 240, 300, harm=(1, 3, 5, 7)) * (np.sin(2 * np.pi * 37 * t) > .2) * env(n, .05, .1)
def zipper(d=.45): n = int(d * SR); t = np.arange(n) / SR; return norm(band(rng.standard_normal(n), 1800, 6000) * (np.sin(2 * np.pi * np.linspace(60, 140, n) * t) > 0)) * env(n, .02, .05)
def can(d=.5): return np.concatenate([click(.04, 2500, 9000), hiss(d - .04) * .7])
def snap(d=.3): return norm(click(d, 400, 5000) + .8 * thump(d, 160)[:int(d * SR)])
def pop(d=.35): n = int(d * SR); return norm(np.concatenate([click(.03, 800, 6000), np.zeros(n - int(.03 * SR))]) + .9 * np.roll(norm(band(rng.standard_normal(n), 300, 4000)) * np.exp(-np.arange(n) / SR * 30), int(.06 * SR)))
def jet(d): n = int(d * SR); t = np.arange(n) / n; return norm(band(rng.standard_normal(n), 150, 2500) + .25 * tone(d, 2300, 1700)) * np.sin(np.pi * t) ** 2
def radio(d):
    n = int(d * SR); t = np.arange(n) / SR; x = band(rng.standard_normal(n), 500, 2800) * (.5 + .5 * np.sin(2 * np.pi * 5.3 * t) * np.sin(2 * np.pi * 2.1 * t + 1)) ** 2
    x += .6 * tone(d, 150, 190, harm=(2, 3, 4, 5, 7)) * (np.sin(2 * np.pi * 3.7 * t) > -.2); x = norm(band(x, 400, 3000)); return np.concatenate([click(.03), x[int(.03 * SR):]]) * env(n, .02, .1)
def _teeth(d):
    n = int(d * SR); x = np.zeros(n); c = click(.02, 2000, 6000); i = 0
    while i < n - len(c): x[i:i + len(c)] += c * rng.uniform(.6, 1); i += int(SR * rng.uniform(.045, .075))
    return x * env(n, .1, .2)
teeth = _teeth
def zap(d=.5): n = int(d * SR); t = np.arange(n) / SR; return norm(band(rng.standard_normal(n), 800, 9000) * (rng.random(n) > .6) + .6 * np.sign(np.sin(2 * np.pi * 120 * t))) * np.exp(-t * 6)
def powerdown(d): return tone(d, 220, 35, harm=(1, 2, 3, 4)) * env(int(d * SR), .05, d * .6)
def siren(d): n = int(d * SR); t = np.arange(n) / SR; f = 700 + 500 * np.abs(np.sin(np.pi * t / .9)); return norm(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * .5 + np.sin(2 * np.pi * np.cumsum(f) / SR)) * env(n, .05, .3)
def driveoff(d): n = int(d * SR); return engine(d, 70) * np.linspace(1, .12, n) ** 1.5
def F(f): return (f - 1) / 30.0
# (start s, generator, args, gain) - frames are absolute video frames (30 fps), cue frames from the scene files
EVENTS = [
    (0.00, wind, (3.9,), .50), (3.35, whoosh, (1.15,), .55), (4.30, wind, (1.8, 120, 600), .16),         # 1-2 sky, dive, suburb
    (F(165), engine, (F(253) - F(165),), .42),                                                              # 3 truck
    (F(254), chime, (1.6,), .35), (F(279), whoosh, (.5,), .3), (F(284), wind, (1.0,), .3),                  # 5-6 dream
    (F(378), thump, (.3, 110), .5), (F(330), thump, (.12, 200), .15), (F(345), thump, (.12, 200), .15),     # 7 boxes
    (F(398), hiss, (F(427) - F(398),), .35), (F(404), stretch, (F(426) - F(404),), .3),                     # 8 helium
    (F(441), creak, (.5,), .3), (F(462), creak, (.4,), .25),                                                # 9 rope
    (F(500), zipper, (.45,), .35), (F(521), can, (.5,), .4), (F(536), zipper, (.3,), .3),                   # 10 cooler
    (F(560), click, (.06, 600, 3000), .3),                                                                  # 11 gun laid down
    (F(655), creak, (.6,), .3), (F(690), creak, (.5,), .3), (F(649), wind, (3.2, 150, 800), .2),            # 12 rising
    (F(752), creak, (1.0,), .25), (F(787), snap, (.3,), .7), (F(790), whoosh, (1.7,), .7),                  # 13-14 cut, launch
    (F(840), wind, (F(1293) - F(840),), .42),                                                               # 15-19 wind high up
    (F(940), jet, (2.4,), .25), (F(1015), jet, (2.2,), .6), (F(1038), radio, (F(1076) - F(1038),), .4),     # 16-17 jets, radio
    (F(1130), teeth, (F(1174) - F(1130),), .35),                                                            # 18 teeth
    (F(1207), pop, (.35,), .7), (F(1216), pop, (.35,), .7), (F(1226), pop, (.35,), .7), (F(1235), pop, (.35,), .7),   # 19 pops
    (F(1294), wind, (1.6, 120, 600), .2), (F(1313), zap, (.25,), .4), (F(1344), zap, (.6,), .7), (F(1347), powerdown, (F(1426) - F(1347),), .4),   # 20
    (F(1431), siren, (1.0,), .3), (F(1452), click, (.05, 2500, 8000), .6), (F(1458), click, (.05, 2500, 8000), .6), (F(1494), thump, (.2, 140), .4),  # 21
    (F(1504), driveoff, (F(1725) - F(1504),), .5), (F(1648), tone, (.25, 520, 380), .2), (F(1651), wind, (2.4, 120, 600), .18),                   # 22
]
if __name__ == '__main__':
    out, dur = sys.argv[1], float(sys.argv[2]); mix = np.zeros(int(dur * SR))
    for s, g, a, gain in EVENTS:
        if s >= dur: continue
        x = g(*a) * gain; i = int(s * SR); x = x[:len(mix) - i]; mix[i:i + len(x)] += x
    k = int(.25 * SR); mix[-k:] *= np.linspace(1, 0, k)
    w = wave.open(out, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767 * .9).astype('<i2').tobytes()); w.close(); print('wrote', out)
