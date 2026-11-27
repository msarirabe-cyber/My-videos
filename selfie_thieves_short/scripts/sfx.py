"""synthesised sound effects (numpy), timed to the shots, mixed under the voice.
python sfx.py <out.wav>   -> 20.2 s stereo 48 kHz SFX bed (no music)"""
import sys, wave
import numpy as np

SR = 48000
DUR = 20.2
rng = np.random.default_rng(7)


def env(n, a=0.002, r=0.05, shape=2.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / r)
    return e ** (shape / 2)


def lp(x, cut):
    # one-pole low-pass, cut in Hz
    a = np.exp(-2 * np.pi * cut / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def bp(x, lo, hi):
    return lp(x, hi) - lp(x, lo)


def noise(n):
    return rng.standard_normal(n)


def place(track, t, sig, gain=1.0, pan=0.0):
    i = int(t * SR)
    j = min(len(track), i + len(sig))
    if i >= len(track):
        return
    L = np.sqrt(0.5 * (1 - pan))
    R = np.sqrt(0.5 * (1 + pan))
    track[i:j, 0] += sig[:j - i] * gain * L
    track[i:j, 1] += sig[:j - i] * gain * R


def footstep(soft=True):
    n = int(0.12 * SR)
    s = bp(noise(n), 80, 900 if soft else 1600) * env(n, 0.003, 0.03)
    return s * 0.9


def latch():
    n = int(0.08 * SR)
    c = bp(noise(n), 1500, 6000) * env(n, 0.0005, 0.008)
    t = np.arange(n) / SR
    thunk = np.sin(2 * np.pi * 140 * t) * env(n, 0.001, 0.03)
    return c * 0.8 + thunk * 0.6


def creak(dur=0.45):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 380 + 90 * np.sin(2 * np.pi * 2.2 * t) + 40 * t / dur
    ph = np.cumsum(f) / SR * 2 * np.pi
    s = np.sign(np.sin(ph)) * 0.25 + np.sin(ph * 2) * 0.2
    s = bp(s + noise(n) * 0.15, 200, 2500)
    e = np.minimum(1, t / 0.05) * np.minimum(1, (dur - t) / 0.12)
    return s * e * 0.35


def slide(dur=0.35):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = bp(noise(n), 300, 3000)
    e = np.sin(np.pi * t / dur) ** 2
    return s * e * 0.25


def shutter():
    a = latch() * 0.0
    n = int(0.16 * SR)
    s = np.zeros(n)
    c1 = bp(noise(int(0.02 * SR)), 2000, 9000) * env(int(0.02 * SR), 0.0003, 0.004)
    s[:len(c1)] += c1
    s[int(0.07 * SR):int(0.07 * SR) + len(c1)] += c1 * 0.8
    return s * 1.2


def whoosh(dur=0.6, rise=True):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = noise(n)
    # sweeping band: build with two low-passes of moving cut (approximate by blocks)
    out = np.zeros(n)
    blk = 2400
    for i in range(0, n, blk):
        k = i / n
        cut = 400 + 3500 * (k if rise else 1 - k)
        seg = x[i:i + blk]
        out[i:i + blk] = lp(seg, cut) - lp(seg, cut * 0.25)
    e = np.sin(np.pi * t / dur) ** 1.5
    return out * e * 0.6


def tap():
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    return (bp(noise(n), 1000, 5000) * 0.5 + np.sin(2 * np.pi * 900 * t) * 0.3) * env(n, 0.0005, 0.006)


def ping(f=1320):
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2 * t)
    return s * env(n, 0.002, 0.09) * 0.25


def siren_whoop(dur=0.9):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 650 + 700 * np.sin(np.pi * t / dur * 0.9)
    ph = np.cumsum(f) / SR * 2 * np.pi
    s = np.sin(ph) * 0.6 + np.sign(np.sin(ph)) * 0.15
    e = np.minimum(1, t / 0.04) * np.minimum(1, (dur - t) / 0.15)
    return lp(s, 3000) * e * 0.35


def brake(dur=0.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = bp(noise(n), 100, 700) * np.minimum(1, (dur - t) / 0.2)
    sq = np.sin(2 * np.pi * (1800 - 300 * t / dur) * t) * 0.08 * np.minimum(1, (dur - t) / 0.2)
    return s * 0.35 + sq


def ambience_night(n):
    x = lp(noise(n), 500) * 0.05
    # crickets: short chirp trains
    out = x.copy()
    t = 0.0
    while t < n / SR:
        m = int(0.05 * SR)
        tt = np.arange(m) / SR
        ch = np.sin(2 * np.pi * 4300 * tt) * (np.sin(2 * np.pi * 30 * tt) > 0) * env(m, 0.005, 0.03) * 0.02
        i = int(t * SR)
        out[i:i + m] += ch[:max(0, min(m, n - i))]
        t += 0.35 + rng.random() * 0.4
    return out


def room_tone(n):
    return lp(noise(n), 300) * 0.03


def build():
    N = int(DUR * SR)
    tr = np.zeros((N, 2))
    # ambience: night 0-7.7 s and 16.52-20.2 s, room 7.7-16.52
    a = ambience_night(N)
    r = room_tone(N)
    m_night = np.zeros(N)
    m_night[:int(7.70 * SR)] = 1
    m_night[int(16.52 * SR):] = 1
    tr[:, 0] += a * m_night + r * (1 - m_night)
    tr[:, 1] += a * m_night + r * (1 - m_night)
    # shot 1: sneaking footsteps, latch + door creak
    for k, t in enumerate([0.05, 0.27, 0.48, 0.66, 0.12, 0.36, 0.58]):
        place(tr, t, footstep(), 0.5, -0.2 if k < 4 else 0.25)
    place(tr, 0.80, latch(), 0.9, -0.1)
    place(tr, 0.86, creak(0.55), 0.8, -0.1)
    # shot 2: iPad slides off the seat
    place(tr, 2.42, slide(0.4), 0.9)
    place(tr, 1.95, footstep(), 0.3)
    # shot 3: shutter + flash at "camera"
    place(tr, 5.30, shutter(), 1.0)
    # shot 4->5: zoom whoosh into the screen, out of the phone
    place(tr, 6.9, whoosh(0.8, True), 0.7)
    place(tr, 7.70, whoosh(0.7, False), 0.6)
    # shot 6: soft gasp substitute (short breath noise) at "sees"
    n = int(0.25 * SR)
    place(tr, 10.36, bp(noise(n), 400, 2500) * env(n, 0.03, 0.08) * 0.25, 0.8)
    # shot 7: tap + notification pings as the grid spreads
    place(tr, (358 - 1) / 30, tap(), 1.0)
    for k in range(6):
        place(tr, (358 + 6) / 30 + k * 0.13, ping(1250 + 90 * (k % 3)), 0.55, (k % 2) * 0.4 - 0.2)
    # shot 8/9: incoming ping on the teen's phone, then recognition sting (tap)
    place(tr, 13.70, ping(1480), 0.6)
    place(tr, 15.30, tap(), 0.6)
    # shot 10/11: police whoop + tyres stopping, then siren tail
    place(tr, 16.52, siren_whoop(0.9), 0.75)
    place(tr, 16.55, brake(0.55), 0.7)
    place(tr, 18.40, siren_whoop(1.2), 0.55)
    return tr


def write(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    tr = build()
    tr *= 0.5 / max(1e-6, np.abs(tr).max())
    write(sys.argv[1], tr)
    print('sfx written', sys.argv[1])
