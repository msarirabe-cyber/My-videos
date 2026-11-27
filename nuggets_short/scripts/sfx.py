"""synthesised sound effects for the nuggets short -> sfx.wav (48 kHz mono, 23.4 s)"""
import numpy as np, wave, sys, os
SR = 48000; DUR = 23.4
out = np.zeros(int(SR * DUR))
rng = np.random.default_rng(5)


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


# room tone: quiet restaurant hum
bed = lowpass(noise(DUR), 60) * 0.05 + tone(120, DUR) * 0.004
out += bed[:len(out)]
# IDIOT pop (0.05 s)
add(0.05, tone(900, 0.12, env(int(0.12 * SR), 0.002, 0.03)) * 0.25 + lowpass(noise(0.12), 8) * env(int(0.12 * SR), 0.001, 0.02) * 0.3)
# cash sliding on the counter (paper rustle) 5.25-5.75
d = 0.55; n = noise(d) - lowpass(noise(d), 30); add(5.22, n * np.hanning(len(n)) * 0.12)
# register key click + beep 6.7, drawer slide + ding 6.8
add(6.70, lowpass(noise(0.03), 3) * env(int(0.03 * SR), 0.0005, 0.006) * 0.5)
add(6.72, tone(2000, 0.12, env(int(0.12 * SR), 0.003, 0.06)) * 0.12)
d = 0.3; add(6.80, lowpass(noise(d), 12) * np.hanning(int(d * SR)) * 0.25)
add(7.05, (tone(2637, 0.9) + 0.5 * tone(3951, 0.9)) * env(int(0.9 * SR), 0.002, 0.3) * 0.08)
add(7.08, lowpass(noise(0.05), 6) * env(int(0.05 * SR), 0.0005, 0.01) * 0.5)
# angry phone raise whoosh 12.0
d = 0.35; add(12.0, lowpass(noise(d), 20) * np.hanning(int(d * SR)) * 0.12)
# phone lowered 15.75, screen tap 16.75 + dial beep
add(15.75, lowpass(noise(0.3), 20) * np.hanning(int(0.3 * SR)) * 0.08)
add(16.75, lowpass(noise(0.02), 2) * env(int(0.02 * SR), 0.0003, 0.004) * 0.4)
add(16.80, (tone(941, 0.18) + tone(1336, 0.18)) * env(int(0.18 * SR), 0.003, 0.1) * 0.08)
# police car arriving 17.35-18.4: engine rumble, tyres, siren chirp
d = 1.1; t = np.arange(int(d * SR)) / SR
eng = np.sin(2 * np.pi * (55 + 25 * (1 - t / d)) * t) * 0.5 + lowpass(noise(d), 40) * 0.6
add(17.35, eng * np.hanning(len(eng)) ** 0.5 * 0.35)
fsw = 700 + 600 * np.abs(np.sin(np.pi * 3 * np.arange(int(0.55 * SR)) / SR / 0.55))
ph = np.cumsum(2 * np.pi * fsw / SR); add(17.55, np.sin(ph) * env(len(ph), 0.01, 0.5) * 0.10)
# door push 18.36 (whoosh + latch), footsteps 18.45-19.0 and 20.5-23
add(18.36, lowpass(noise(0.4), 25) * np.hanning(int(0.4 * SR)) * 0.15)
add(18.38, lowpass(noise(0.04), 4) * env(int(0.04 * SR), 0.0005, 0.01) * 0.4)
step = lambda: lowpass(noise(0.08), 10) * env(int(0.08 * SR), 0.001, 0.02) * 0.5 + tone(70, 0.08, env(int(0.08 * SR), 0.001, 0.03)) * 0.4
for tt in (18.5, 18.98, 20.6, 21.1, 21.6, 22.1, 22.6, 23.1):
    add(tt, step(), 0.6 if tt < 20 else 0.4)
# ticket SLAP 19.22
add(19.22, lowpass(noise(0.15), 2) * env(int(0.15 * SR), 0.0005, 0.02) * 0.9 + tone(90, 0.15, env(int(0.15 * SR), 0.001, 0.05)) * 0.6)
out = np.clip(out, -1, 1)
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'sfx.wav', 'w') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32000).astype('<i2').tobytes())
print('ok')
