"""Sound effects for every action, synthesized in code (no third-party audio). Writes a
stereo 48 kHz WAV of the SFX-only track."""
import numpy as np, sys, wave
SR = 48000
END = 47.3
rng = np.random.default_rng(1)


def env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(d, 1e-4))
    return e


def noise(dur):
    return rng.standard_normal(int(dur * SR))


def lp(x, k):
    """simple one-pole low-pass, k in (0,1): smaller = darker"""
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc += k * (x[i] - acc); y[i] = acc
    return y


def bp(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))


def tone(freqs, dur, amp=1.0):
    t = np.arange(int(dur * SR)) / SR
    if callable(freqs):
        ph = 2 * np.pi * np.cumsum(freqs(t)) / SR
        return amp * np.sin(ph)
    return amp * sum(np.sin(2 * np.pi * f * t) for f in freqs)


def step(vol=0.35, bright=1.0):
    x = bp(noise(0.12), 60, 900 * bright) * env(int(0.12 * SR), 0.002, 0.03)
    x += bp(noise(0.12), 1500, 4000) * env(int(0.12 * SR), 0.001, 0.008) * 0.3
    return x / (np.abs(x).max() + 1e-9) * vol


def sip():
    d = 0.45
    x = bp(noise(d), 800, 3500)
    t = np.arange(len(x)) / SR
    x *= (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t)) * env(len(x), 0.05, 0.25)
    return x / np.abs(x).max() * 0.25


def swish(d=0.3, vol=0.35):
    x = noise(d); n = len(x)
    out = np.zeros(n)
    for k in range(6):
        seg = slice(k * n // 6, (k + 1) * n // 6)
        out[seg] = bp(x[seg], 400 + 500 * k, 1200 + 900 * k)
    out *= np.sin(np.pi * np.arange(n) / n) ** 2
    return out / np.abs(out).max() * vol


def scrape(d=0.6):
    x = bp(noise(d), 200, 2500) * (0.6 + 0.4 * np.abs(np.sin(np.arange(int(d * SR)) / SR * 2 * np.pi * 23)))
    x += tone([70, 140], d, 0.3)
    x *= np.sin(np.pi * np.arange(len(x)) / len(x))
    return x / np.abs(x).max() * 0.4


def clunk(vol=0.5):
    x = tone([110, 240, 397], 0.4) * env(int(0.4 * SR), 0.001, 0.08) + bp(noise(0.4), 80, 600) * env(int(0.4 * SR), 0.001, 0.03)
    return x / np.abs(x).max() * vol


def whistle(d=0.9):
    x = tone(lambda t: 2200 - 1500 * t / d, d) * np.minimum(1, np.arange(int(d * SR)) / (0.05 * SR)) * np.linspace(1, 0.6, int(d * SR))
    return x * 0.25


def splash(d=1.0, vol=0.55):
    x = bp(noise(d), 300, 6000) * env(int(d * SR), 0.005, d * 0.3)
    for k in range(10):
        s = int(rng.uniform(0.05, d * 0.7) * SR)
        b = tone(lambda t: 600 + 1800 * t / 0.05 + rng.uniform(0, 300), 0.05) * env(int(0.05 * SR), 0.001, 0.015)
        x[s:s + len(b)] += b * 0.4
    return x / np.abs(x).max() * vol


def engine(d=2.0):
    t = np.arange(int(d * SR)) / SR
    f = 45 + 40 * t / d
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sign(np.sin(ph)) * 0.5 + np.sin(2 * ph) * 0.3 + bp(noise(d), 50, 400) * 0.4
    x = bp(x, 30, 1200) * np.minimum(1, t / 0.2) * np.linspace(1, 0.2, len(t))
    return x / np.abs(x).max() * 0.4


def flap(d=0.8):
    t = np.arange(int(d * SR)) / SR
    x = bp(noise(d), 300, 3000) * np.abs(np.sin(2 * np.pi * 7 * t)) ** 3 * np.sin(np.pi * t / d)
    return x / np.abs(x).max() * 0.3


def bark(pitch=1.0):
    d = 0.18
    t = np.arange(int(d * SR)) / SR
    f0 = (500 - 900 * t) * pitch
    ph = 2 * np.pi * np.cumsum(np.maximum(f0, 150)) / SR
    x = np.sign(np.sin(ph)) * 0.6 + bp(noise(d), 500, 2500) * 0.3
    x = bp(x, 300 * pitch, 2500 * pitch) * env(len(t), 0.01, 0.07)
    return x / np.abs(x).max() * 0.35


def jingle(d=0.5):
    x = np.zeros(int(d * SR))
    for k in range(8):
        s = int(rng.uniform(0, d * 0.7) * SR)
        b = tone([rng.uniform(3000, 5200), rng.uniform(6000, 8000)], 0.12) * env(int(0.12 * SR), 0.001, 0.04)
        x[s:s + len(b)] += b[:len(x) - s]
    return x / np.abs(x).max() * 0.18


def crash(d=0.8):
    x = bp(noise(d), 60, 3000) * env(int(d * SR), 0.002, 0.18) + tone([65, 90], d) * env(int(d * SR), 0.002, 0.1)
    return x / np.abs(x).max() * 0.6


def clang(d=1.0):
    x = tone([523, 1187, 1753, 2541, 3320], d) * env(int(d * SR), 0.001, 0.25) + bp(noise(d), 1000, 6000) * env(int(d * SR), 0.001, 0.03)
    return x / np.abs(x).max() * 0.45


def creak(d=0.7):
    t = np.arange(int(d * SR)) / SR
    f = 180 + 60 * np.sin(2 * np.pi * 3 * t)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (0.5 + 0.5 * np.sin(2 * np.pi * 37 * t))
    x = bp(x, 150, 2000) * np.sin(np.pi * t / d)
    return x / np.abs(x).max() * 0.25


def boing(d=0.8):
    t = np.arange(int(d * SR)) / SR
    x = tone(lambda tt: 220 + 120 * np.exp(-tt * 4) * np.sin(2 * np.pi * 14 * tt) + 80 * np.exp(-tt * 3), d) * env(len(t), 0.002, 0.35)
    return x * 0.45


def pop():
    x = bp(noise(0.15), 200, 8000) * env(int(0.15 * SR), 0.0005, 0.02) + tone([180], 0.15) * env(int(0.15 * SR), 0.0005, 0.03)
    x = x / np.abs(x).max() * 0.6
    hiss = bp(noise(0.5), 2000, 8000) * np.linspace(0.2, 0, int(0.5 * SR))
    return np.concatenate([x, hiss])


def clatter(d=1.3):
    x = np.zeros(int(d * SR))
    for k in range(70):
        s = int(rng.uniform(0, d * 0.95) * SR)
        b = bp(noise(0.03), 1200, 5000) * env(int(0.03 * SR), 0.0005, 0.008)
        x[s:s + len(b)] += b[:len(x) - s] * rng.uniform(0.3, 1)
    return x / np.abs(x).max() * 0.4


def click():
    x = bp(noise(0.06), 2000, 9000) * env(int(0.06 * SR), 0.0005, 0.006) + tone([2600], 0.06) * env(int(0.06 * SR), 0.0005, 0.01)
    return x / np.abs(x).max() * 0.3


def murmur(d):
    t = np.arange(int(d * SR)) / SR
    x = bp(noise(d), 250, 1200) * (0.6 + 0.4 * np.sin(2 * np.pi * 1.3 * t) * np.sin(2 * np.pi * 0.7 * t + 1))
    return x / np.abs(x).max() * 0.12


def thud(vol=0.4):
    x = tone([60, 95], 0.3) * env(int(0.3 * SR), 0.002, 0.06) + bp(noise(0.3), 50, 500) * env(int(0.3 * SR), 0.001, 0.04)
    return x / np.abs(x).max() * vol


def ambience(d, night=False):
    x = lp(noise(d) * 0.5, 0.02) if False else bp(noise(d), 60, 700)
    return x / np.abs(x).max() * (0.05 if not night else 0.035)


def steps(t0, t1, rate=2.0, vol=0.25, bright=1.0):
    out = []
    t = t0
    while t < t1:
        out.append((t, step(vol, bright)))
        t += 1.0 / rate
    return out


def events():
    E = []
    # 1 manhole (0.0) + subscribe button pop / tap
    E += [(0.45, boing(0.35) * 0.35), (1.6, click() * 1.6), (1.62, tone([1320, 1760], 0.3) * env(int(0.3 * SR), 0.005, 0.1) * 0.15)]
    E += steps(0.05, 4.0, 2.0, 0.22)
    E += steps(0.3, 2.95, 2.0, 0.12, 1.4)
    E += [(1.15, swish()), (1.2, scrape(0.6)), (1.75, clunk(0.35)), (2.95, whistle(0.9)), (3.85, thud(0.15)),
          (3.45, swish(0.25, 0.2)), (4.03, click())]
    # 2 fountain (4.1)
    b = 4.1
    E += [(b, splash(4.0, 0.08))]
    E += steps(b + 0.05, b + 4.0, 2.0, 0.22)
    E += [(b + 0.25, sip()), (b + 1.3, swish()), (b + 1.45, click()), (b + 1.95, splash(1.2, 0.6))]
    # 3 taxi (8.1)
    b = 8.1
    E += steps(b + 0.05, b + 3.3, 1.7, 0.22)
    E += steps(b + 0.0, b + 0.95, 2.8, 0.16, 1.2)
    E += [(b + 0.0, engine(3.3)), (b + 0.7, swish()), (b + 0.95, click()), (b + 1.7, thud(0.45)), (b + 1.75, tone([1800, 2400], 0.6) * env(int(0.6 * SR), 0.01, 0.2) * 0.08)]
    # 4 tourists (11.4)
    b = 11.4
    E += [(b + 0.15, sip()), (b + 0.6, swish(0.35, 0.25)), (b + 0.4, flap(0.5) * 0.6), (b + 1.9, flap(0.6) * 0.5)]
    E += steps(b + 1.9, b + 3.15, 2.9, 0.18, 1.2)
    E += [(b + 3.15, thud(0.5)), (b + 3.18, flap(0.4)), (b + 2.4, sip())]
    # 5 sheet (15.0)
    b = 15.0
    E += [(b + 0.3, swish()), (b + 0.95, click()), (b + 1.0, flap(0.95)), (b + 1.95, flap(0.5)), (b + 2.0, tone([180, 240], 0.9) * env(int(0.9 * SR), 0.05, 0.4) * 0.12)]
    E += steps(b + 0.0, b + 3.0, 1.8, 0.15)
    # 6 dog walker (18.0)
    b = 18.0
    E += steps(b + 0.05, b + 4.0, 1.7, 0.22)
    E += [(b + 0.7, swish()), (b + 0.95, jingle(0.6)), (b + 2.4, sip())]
    for k, tt in enumerate([1.0, 1.2, 1.5, 1.8, 2.1, 2.4, 2.8, 3.1, 3.5]):
        E.append((b + tt, bark(0.7 + 0.15 * (k % 4))))
    E += [(b + 1.2, jingle(0.8)), (b + 2.2, jingle(0.8)), (b + 3.0, jingle(0.8))]
    E += steps(b + 1.15, b + 4.0, 8.0, 0.06, 1.6)
    # 7 night window (22.0)
    b = 22.0
    E += steps(b + 0.6, b + 2.05, 3.0, 0.3, 0.8)
    E += [(b + 0.2, sip()), (b + 1.0, swish()), (b + 1.25, click()), (b + 2.05, crash()), (b + 2.2, thud(0.4)), (b + 2.5, swish(0.25, 0.15)), (b + 2.6, sip())]
    # 8 breakdancer (26.0)
    b = 26.0
    E += steps(b + 0.05, b + 2.4, 2.0, 0.25)
    E += [(b + 0.0, bp(noise(0.85), 200, 1500) * 0.06), (b + 0.6, swish()), (b + 0.85, click()), (b + 1.4, clang()), (b + 1.55, clang(0.6) * 0.4)]
    # 9 stilts (28.4)
    b = 28.4
    E += [(b + 0.3, swish()), (b + 0.8, click()), (b + 0.85, creak(0.8)), (b + 1.5, whistle(0.55)), (b + 2.05, boing()), (b + 2.85, boing(0.5) * 0.5)]
    # 10 pizza (31.5)
    b = 31.5
    E += steps(b + 0.05, b + 2.9, 1.9, 0.3, 0.8)
    E += [(b + 0.7, swish(0.3, 0.25)), (b + 1.05, click()), (b + 1.35, thud(0.25))]
    # 11 basketball (34.4)
    b = 34.4
    E += [(b + 0.1, thud(0.25)), (b + 0.3, thud(0.2)), (b + 0.8, swish()), (b + 1.2, pop()), (b + 2.0, sip()),
          (b + 0.0, murmur(1.3)), (b + 1.8, thud(0.12))]
    E += steps(b + 0.05, b + 4.0, 1.5, 0.18)
    # 12 heavy man (38.4)
    b = 38.4
    E += steps(b + 0.05, b + 4.2, 1.8, 0.22)
    E += [(b + 0.8, swish()), (b + 1.15, scrape(0.4)), (b + 1.4, thud(0.5)), (b + 1.75, creak(0.3) * 0.5), (b + 2.05, clatter(1.3)),
          (b + 2.6, clatter(0.8)), (b + 3.2, sip())]
    # 13 red carpet (42.6)
    b = 42.6
    E += [(b, murmur(4.7))]
    E += steps(b + 0.05, b + 1.5, 1.9, 0.2)
    E += steps(b + 0.6, b + 3.05, 2.4, 0.1, 1.5)
    E += [(b + 2.0, click()), (b + 2.15, tone([90], 0.8) * env(int(0.8 * SR), 0.05, 0.3) * 0.15),
          (b + 2.95, step(0.2)), (b + 3.25, step(0.2)), (b + 3.55, whistle(0.7)), (b + 3.75, swish(0.25, 0.2)), (b + 4.15, thud(0.2))]
    return E


def build(path):
    n = int(END * SR)
    mix = np.zeros((n, 2))
    # city ambience bed per scene (night is quieter)
    amb = ambience(END)
    mix[:, 0] += amb; mix[:, 1] += np.roll(amb, 2400)
    for t, x in events():
        s = int(t * SR)
        x = x[:max(0, n - s)]
        pan = 0.5
        mix[s:s + len(x), 0] += x * (1 - pan * 0.4)
        mix[s:s + len(x), 1] += x * (0.6 + pan * 0.4)
    mix /= max(1.0, np.abs(mix).max() / 0.9)
    pcm = (mix * 32767).astype(np.int16)
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes()); w.close()


if __name__ == '__main__':
    build(sys.argv[1])
