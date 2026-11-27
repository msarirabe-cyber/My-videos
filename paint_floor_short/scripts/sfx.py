"""synthesised sound effects for the paint short -> sfx.wav (48 kHz mono, 15.4 s)
python3 sfx.py anim.pkl out.wav   (roller squish follows the roller's real speed)"""
import numpy as np, wave, sys, pickle
SR = 48000; DUR = 15.4
out = np.zeros(int(SR * DUR))
rng = np.random.default_rng(7)


def env(n, a=0.005, r=0.1):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))


def lowpass(x, k):
    c = np.cumsum(np.concatenate([[0], x])); y = (c[k:] - c[:-k]) / k
    return np.concatenate([y, np.zeros(len(x) - len(y))])


def add(t, sig, g=1.0):
    i = int(t * SR); n = min(len(sig), len(out) - i)
    if n > 0: out[i:i + n] += sig[:n] * g


def noise(d): return rng.standard_normal(int(d * SR))


def tone(f, d, shape=None):
    t = np.arange(int(d * SR)) / SR; return np.sin(2 * np.pi * f * t) * (shape if shape is not None else 1)


d = pickle.load(open(sys.argv[1], 'rb'))
a = d['lay']['a']; hold = d['lay']['hold']
# quiet room tone (daylight flat)
out += lowpass(noise(DUR), 80)[:len(out)] * 0.012
# IDIOT pop
add(0.05, tone(900, 0.12, env(int(0.12 * SR), 0.002, 0.03)) * 0.25 + lowpass(noise(0.12), 8) * env(int(0.12 * SR), 0.001, 0.02) * 0.3)
# roller squish: wet sticky noise, loudness from the roller's speed on the floor / pants
spd = np.r_[0, np.linalg.norm(np.diff(a, axis=0), axis=1)] * 30          # m/s per frame
spd[[int(t * 30) for t in (1.70, 3.52, 5.87, 7.65, 9.16, 10.67, 12.77)]] = 0
spd = np.clip(spd, 0, 1.2)
spd_s = np.interp(np.arange(len(out)) / SR * 30, np.arange(len(spd)), spd)
wet = lowpass(noise(DUR), 6) - lowpass(noise(DUR), 40) * 0.6
crackle = (rng.random(len(out)) < 0.004) * rng.standard_normal(len(out)) * 0.6
squish = (wet[:len(out)] * 0.5 + lowpass(crackle, 3)) * np.minimum(spd_s / 0.5, 1.4)
roll_on = np.zeros(len(out))
for t0, t1 in ((1.75, 3.50), (3.55, 5.85), (11.25, 12.30)):
    roll_on[int(t0 * SR):int(t1 * SR)] = 1
out += lowpass(squish * roll_on, 2) * 0.22
# shot 7 squish on the pants is softer and fabric-y
# backward footsteps in shot 3 (soft, socks-shoes on wood)
step = lambda: lowpass(noise(0.07), 10) * env(int(0.07 * SR), 0.001, 0.02) * 0.5 + tone(80, 0.07, env(int(0.07 * SR), 0.001, 0.025)) * 0.35
for tt in (3.95, 4.45, 4.95, 5.45):
    add(tt, step(), 0.35)
# shot 4: realisation "gulp" + tiny sting at 6.55
add(6.52, tone(300, 0.18, env(int(0.18 * SR), 0.01, 0.06)) * 0.06); add(6.52, lowpass(noise(0.1), 30) * env(int(0.1 * SR), 0.002, 0.03) * 0.15)
# shot 5: shoe hovering over wet paint - creak of the floor + pull back
add(7.95, lowpass(noise(0.25), 18) * np.hanning(int(0.25 * SR)) * 0.08)
add(8.75, step(), 0.3)
# shot 6: big bored sigh (breath noise, falling)
dd = 0.75; n = noise(dd); sh = np.hanning(int(dd * SR)) ** 0.7
br = lowpass(n, 14) - lowpass(n, 90)
add(9.12, br * sh * 0.35)
# shot 7: fabric rub as the roller goes up and down
for tt in (11.25, 11.80):
    add(tt, (lowpass(noise(0.5), 5) - lowpass(noise(0.5), 25)) * np.hanning(int(0.5 * SR)) * 0.12)
# shot 8: turn swish + crane whoosh
add(12.95, lowpass(noise(0.35), 25) * np.hanning(int(0.35 * SR)) * 0.10)
add(14.05, lowpass(noise(0.9), 40) * np.hanning(int(0.9 * SR)) * 0.08)
out = np.clip(out, -1, 1)
with wave.open(sys.argv[2], 'w') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32000).astype('<i2').tobytes())
print('ok')
