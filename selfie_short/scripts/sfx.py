"""all sound effects synthesised in code (no third-party audio). writes gen/sfx.wav (48 kHz mono)"""
import numpy as np, json, sys
from scipy.signal import butter, sosfilt
SR = 48000
DUR = 26.0
rng = np.random.default_rng(7)
out = np.zeros(int(SR * DUR))


def bp(x, lo, hi, order=4):
    return sosfilt(butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'), x)


def lp(x, f, order=4):
    return sosfilt(butter(order, f, 'lowpass', fs=SR, output='sos'), x)


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def put(t, x, g=1.0):
    i = int(t * SR); j = min(len(out), i + len(x))
    if i < len(out): out[i:j] += x[:j - i] * g


def key_tap(g=0.35):
    n = int(0.05 * SR)
    click = bp(rng.normal(0, 1, n), 1800, 6500) * env(n, 0.0005, 0.006)
    body = np.sin(2 * np.pi * rng.uniform(180, 260) * np.arange(n) / SR) * env(n, 0.001, 0.012) * 0.6
    return (click + body) * g


def typing(t0, t1, rate=9, g=0.3):
    t = t0
    while t < t1:
        put(t, key_tap(g * rng.uniform(0.6, 1.0)))
        t += rng.exponential(1 / rate) + 0.03


def tick(g=0.12):
    n = int(0.03 * SR)
    return bp(rng.normal(0, 1, n), 2500, 8000) * env(n, 0.0003, 0.004) * g


def scroll(t0, t1, every=0.13, g=0.12):
    t = t0
    while t < t1:
        put(t, tick(g)); t += every * rng.uniform(0.8, 1.2)


def whoosh(t, dur=0.45, lo=300, hi=3000, g=0.25, rise=True):
    n = int(dur * SR); x = rng.normal(0, 1, n)
    k = np.linspace(0, 1, n)
    # moving band: split into chunks
    y = np.zeros(n); seg = 12
    for i in range(seg):
        a, b = i * n // seg, (i + 1) * n // seg
        fc = lo + (hi - lo) * ((i / seg) if rise else 1 - i / seg)
        y[a:b] = bp(x, fc * 0.6, min(fc * 1.6, 20000))[a:b]
    e = np.sin(np.pi * k) ** 1.5
    put(t, y * e * g)


def pop(t, g=0.35):
    n = int(0.12 * SR); tt = np.arange(n) / SR
    f = 900 * np.exp(-tt * 18) + 250
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.04)
    put(t, x * g)


def ping(t, g=0.3):
    n = int(0.9 * SR); tt = np.arange(n) / SR
    x = (np.sin(2 * np.pi * 1318 * tt) + 0.5 * np.sin(2 * np.pi * 1976 * tt)) * env(n, 0.003, 0.25)
    n2 = int(0.6 * SR); x2 = (np.sin(2 * np.pi * 1760 * tt[:n2]) * env(n2, 0.003, 0.2))
    put(t, x * g); put(t + 0.12, x2 * g * 0.8)


def shutter(t, g=0.45):
    for dt, gg in ((0, 1.0), (0.07, 0.7)):
        n = int(0.04 * SR)
        x = bp(rng.normal(0, 1, n), 1500, 9000) * env(n, 0.0005, 0.008)
        x += np.sin(2 * np.pi * 420 * np.arange(n) / SR) * env(n, 0.001, 0.01) * 0.5
        put(t + dt, x * g * gg)


def gasp(t, g=0.22):
    n = int(0.45 * SR); k = np.linspace(0, 1, n)
    x = bp(rng.normal(0, 1, n), 600, 2600) + 0.4 * bp(rng.normal(0, 1, n), 2600, 5000)
    e = np.minimum(1, k / 0.15) * np.exp(-np.maximum(0, k - 0.15) * 6)
    put(t, x * e * g)


def siren(t, dur=1.2, g=0.22):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = 950 + 450 * np.sin(2 * np.pi * 1.6 * tt - np.pi / 2)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sign(np.sin(ph)) * 0.3 + np.sin(ph)
    x = lp(x, 4000) * np.minimum(1, tt / 0.08) * np.minimum(1, (dur - tt) / 0.15)
    put(t, x * g)


def door(t, g=0.5):
    n = int(0.35 * SR); tt = np.arange(n) / SR
    thump = lp(rng.normal(0, 1, n), 180) * env(n, 0.002, 0.07) * 3
    latch = bp(rng.normal(0, 1, n), 1500, 6000) * env(n, 0.0005, 0.01) * 0.6
    put(t, (thump + latch) * g)


def cuffs(t, g=0.4):
    for i in range(5):
        n = int(0.03 * SR); tt = np.arange(n) / SR
        x = bp(rng.normal(0, 1, n), 3000, 11000) * env(n, 0.0002, 0.004)
        x += np.sin(2 * np.pi * 3400 * tt) * env(n, 0.0005, 0.015) * 0.5
        put(t + i * 0.035, x * g * (1.0 if i < 4 else 1.4))


def engine(t0, t1, g=0.18):
    n = int((t1 - t0) * SR); tt = np.arange(n) / SR
    f = 38 + 30 * np.clip(tt / 1.2, 0, 1)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * lp(rng.normal(0, 1, n), 300)
    e = np.minimum(1, tt / 0.3) * np.minimum(1, (tt[-1] - tt) / 1.0 + 0.2)
    put(t0, lp(x, 900) * e * g)


def build(events):
    for name, args in events:
        globals()[name](*args)
    return out


EVENTS = [
    ('pop', (0.12,)),                      # IDIOT pop-up
    ('typing', (0.0, 1.45)),               # officer typing
    ('whoosh', (1.32, 0.35, 400, 2500, 0.12)),   # dissolve to Donald
    ('whoosh', (3.55, 0.45, 300, 1800, 0.10)),   # camera swing round the couch
    ('scroll', (3.7, 6.3, 0.16, 0.10)),    # slow scroll
    ('scroll', (6.3, 7.6, 0.11, 0.12)),    # scrolling past the red button
    ('scroll', (7.6, 8.25, 0.07, 0.13)),   # fast flick to the WANTED post
    ('tick', ()),
    ('gasp', (11.38,)),                    # offended gasp
    ('whoosh', (14.15, 0.35, 500, 2200, 0.08)),  # hand through the hair
    ('shutter', (15.5,)),                  # selfie
    ('tick', ()),
    ('whoosh', (16.15, 0.5, 400, 4000, 0.28)),   # message flies off
    ('ping', (16.62,)),                    # notification at the station
    ('typing', (16.9, 17.3, 7, 0.22)),
    ('siren', (17.9, 1.0, 0.2)),
    ('door', (18.15,)),
    ('cuffs', (18.5,)),
    ('door', (19.35, 0.4)),
    ('engine', (21.4, 26.0)),
]


if __name__ == '__main__':
    import soundfile as sf
    ev = [e for e in EVENTS if e[0] != 'tick']
    put(8.27, tick(0.25)); put(16.1, tick(0.3))       # stop on the post / tap send
    build(ev)
    out[:] = out / max(1e-6, np.abs(out).max()) * 0.6
    sf.write(sys.argv[-1], out.astype(np.float32), SR)
    print('sfx written', sys.argv[-1])
