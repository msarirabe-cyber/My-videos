"""synthesised sound effects for the museum short -> build/sfx.wav (48 kHz mono, 19.7 s). No music.
Gallery echo on footsteps/door. python3 sfx.py"""
import numpy as np, wave, os
SR = 48000; DUR = 19.7
out = np.zeros(int(SR * DUR)); rng = np.random.default_rng(11)
def env(n, a=0.005, r=0.1):
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))
def lp(x, k):
    c = np.cumsum(np.concatenate([[0], x])); y = (c[k:] - c[:-k]) / k
    return np.concatenate([y, np.zeros(len(x) - len(y))])
def noise(d): return rng.standard_normal(int(d * SR))
def tone(f, d, sh=None):
    t = np.arange(int(d * SR)) / SR; return np.sin(2 * np.pi * f * t) * (sh if sh is not None else 1)
def add(t, sig, g=1.0, echo=0.0):
    for k, (dl, eg) in enumerate([(0, 1.0)] + ([(0.11, 0.35), (0.23, 0.18), (0.37, 0.09)] if echo else [])):
        i = int((t + dl) * SR); n = min(len(sig), len(out) - i)
        if n > 0: out[i:i + n] += lp(sig, 1 + 6 * k)[:n] * g * eg * (echo if k else 1)
# quiet gallery room tone
out += lp(noise(DUR), 120)[:len(out)] * 0.010
# IDIOT pop
add(0.05, tone(900, 0.12, env(int(0.12 * SR), 0.002, 0.03)) * 0.25 + lp(noise(0.12), 8) * env(int(0.12 * SR), 0.001, 0.02) * 0.3)
# shot 2: proud inhale through the nose
n = noise(0.45); add(2.40, (lp(n, 18) - lp(n, 80)) * np.hanning(len(n)) * 0.18)
# shot 3: clock ticks
for t in (3.72, 4.05, 4.38):
    add(t, (lp(noise(0.02), 2) * env(int(0.02 * SR), 0.0005, 0.004)) * 0.35 + tone(2400, 0.02, env(int(0.02 * SR), 0.0005, 0.003)) * 0.12)
# shot 4: big yawn (breathy, voiced, falling pitch)
d = 0.85; t = np.arange(int(d * SR)) / SR
f0 = 210 - 90 * t / d
voiced = np.sin(2 * np.pi * np.cumsum(f0) / SR) * (0.5 + 0.5 * np.sin(2 * np.pi * 3 * t)) 
br = lp(noise(d), 10) - lp(noise(d), 60)
sh = np.hanning(len(t)) ** 0.6
add(4.85, (lp(voiced, 12) * 0.25 + br * 0.5) * sh * 0.45)
# shot 5: soft shimmer when the blank faces glow
for k, f in enumerate((1320, 1760, 2093)):
    add(7.80 + 0.03 * k, tone(f, 0.5, env(int(0.5 * SR), 0.01, 0.18)) * 0.03)
# shot 7: fabric rustle (pen out of the pocket), two clicks, four ballpoint dots
add(10.95, (lp(noise(0.35), 4) - lp(noise(0.35), 30)) * np.hanning(int(0.35 * SR)) * 0.25)
for t in (11.42, 11.50):
    add(t, lp(noise(0.012), 2) * env(int(0.012 * SR), 0.0003, 0.003) * 0.9 + tone(3200, 0.012, env(int(0.012 * SR), 0.0003, 0.002)) * 0.25)
for t in (12.03, 12.19, 12.48, 12.64):
    s = noise(0.07); add(t, (s - lp(s, 4)) * env(len(s), 0.002, 0.03) * 0.22)
# shot 8: proud "hmph" nose exhale
n = noise(0.25); add(13.55, (lp(n, 14) - lp(n, 70)) * np.hanning(len(n)) * 0.14)
# shot 9: slow sad footsteps on wood with gallery echo; manager's sharp point (cloth swish)
step = lambda: lp(noise(0.08), 8) * env(int(0.08 * SR), 0.001, 0.022) * 0.6 + tone(95, 0.08, env(int(0.08 * SR), 0.001, 0.03)) * 0.4
for t in (15.62, 16.10, 16.58):
    add(t, step(), 0.45, echo=1.0)
add(15.55, lp(noise(0.3), 20) * np.hanning(int(0.3 * SR)) * 0.10)
# shot 10: the gallery door closes behind him (offscreen) with echo
door = lp(noise(0.3), 25) * env(int(0.3 * SR), 0.002, 0.06) * 0.9 + tone(70, 0.3, env(int(0.3 * SR), 0.002, 0.09)) * 0.6
add(16.95, door, 0.6, echo=1.2)
add(17.05, lp(noise(0.03), 3) * env(int(0.03 * SR), 0.0005, 0.008) * 0.4)   # latch
out = np.clip(out, -1, 1)
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'sfx.wav')
with wave.open(p, 'w') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32000).astype('<i2').tobytes())
print('sfx ok')
