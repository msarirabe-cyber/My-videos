"""synthesized SFX bed (no music) -> wav, 48 kHz mono.  usage: python3 make_sfx.py DUR OUT.wav"""
import sys, wave, numpy as np
SR = 48000; dur = float(sys.argv[1]); out = sys.argv[2]
x = np.zeros(int(SR * dur)); rng = np.random.default_rng(1)
def add(t, s, g=1.0):
    i = int(t * SR); n = min(len(s), len(x) - i)
    if n > 0: x[i:i + n] += s[:n] * g
def env(n, a, r):
    e = np.ones(n); A = int(a * SR); R = int(r * SR)
    e[:A] = np.linspace(0, 1, A) if A else 1; e[-R:] = np.linspace(1, 0, R) if R else 1; return e
# evening park ambience: soft wind + distant birds
amb = rng.normal(0, 1, len(x)); amb = np.convolve(amb, np.ones(400) / 400, 'same') * 0.05
add(0, amb)
for t in np.arange(0.3, dur, 1.7):
    n = int(0.12 * SR); tt = np.arange(n) / SR
    add(t + rng.uniform(0, 0.6), np.sin(2 * np.pi * (3200 + 900 * np.sin(tt * 60)) * tt) * env(n, 0.01, 0.06) * 0.025)
# handshake slap at 1.36 s (+ soft second pump)
for t, g in ((1.30, 0.55), (1.62, 0.25)):
    n = int(0.06 * SR); s = rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR * 70)
    s = np.convolve(s, [1, -0.6], 'same'); add(t, s, g)
# thick soap glug from 3.85 s: low bubbling pulses
t = 3.85
while t < min(dur, 5.9):
    n = int(0.11 * SR); tt = np.arange(n) / SR; f = rng.uniform(110, 190)
    s = np.sin(2 * np.pi * f * tt * (1 + 2 * tt)) * np.exp(-tt * 28)
    add(t, s, 0.35); t += rng.uniform(0.13, 0.2)
# soap splat on hair
n = int(0.25 * SR); add(4.05, np.convolve(rng.normal(0, 1, n), np.ones(30) / 30, 'same') * env(n, 0.005, 0.2) * 0.6)
x = x / max(1e-6, np.abs(x).max()) * 0.5
w = wave.open(out, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((x * 32767).astype('<i2').tobytes()); w.close()
