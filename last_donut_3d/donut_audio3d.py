import numpy as np, wave, math
SR = 44100; DUR = 10.0; n = int(SR * DUR); rng = np.random.default_rng(3)
out = np.zeros(n, np.float32)
def note(m): return 440.0 * 2 ** ((m - 69) / 12)
def seg(t0, L): i0 = min(n, max(0, int(t0 * SR))); i1 = min(n, i0 + int(L * SR)); return i0, i1, np.arange(i1 - i0) / SR
def sq(f, tt, h=7): return sum(np.sin(2 * np.pi * f * k * tt) / k for k in range(1, h + 1, 2))
# bouncy original chiptune loop (0 - 6.0), with a tiny lift for the race
BPM = 140; BT = 60 / BPM; mel = [72, 76, 79, 76, 74, 77, 81, 77, 72, 76, 79, 84, 83, 79, 76, 74]
t = 0.0; i = 0
while t < 6.0:
    m = mel[i % len(mel)] + (2 if t > 3.3 else 0)
    i0, i1, tt = seg(t, BT / 2 * 0.9); out[i0:i1] += 0.05 * sq(note(m), tt) * np.exp(-tt * 6)
    if i % 2 == 0:
        i0, i1, tt = seg(t, BT * 0.9); out[i0:i1] += 0.09 * sq(note(m - 24), tt, 3) * np.exp(-tt * 3)
        i0, i1, tt = seg(t, 0.15); f = 50 + 90 * np.exp(-tt * 35); out[i0:i1] += 0.25 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 14)
    t += BT / 2; i += 1
def ding(t0, f=1760, g=0.12):
    i0, i1, tt = seg(t0, 0.5); out[i0:i1] += g * (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * f * 2.01 * tt)) * np.exp(-tt * 7)
def whoosh(t0, g=0.25, L=0.3):
    i0, i1, tt = seg(t0 - L / 2, L); x = np.convolve(rng.normal(0, 1, i1 - i0), np.ones(10) / 10, "same"); out[i0:i1] += g * x * np.sin(np.pi * tt / L) ** 2
def sting(t0):
    i0, i1, tt = seg(t0, 0.45); f = 900 - 500 * tt / 0.45; out[i0:i1] += 0.12 * sq(f, tt, 5) * np.exp(-tt * 3)
def boing(t0):
    i0, i1, tt = seg(t0, 0.4); f = 180 + 260 * tt / 0.4 + 40 * np.sin(2 * np.pi * 14 * tt); out[i0:i1] += 0.2 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 5)
def swish(t0):
    i0, i1, tt = seg(t0, 0.35); x = np.diff(np.concatenate([[0], rng.normal(0, 1, i1 - i0)])); out[i0:i1] += 0.12 * x * np.sin(np.pi * tt / 0.35)
def thud(t0, g=0.6):
    i0, i1, tt = seg(t0, 0.3); f = 40 + 60 * np.exp(-tt * 20); out[i0:i1] += g * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 12)
def squawk(t0):
    for k in range(2):
        i0, i1, tt = seg(t0 + k * 0.16, 0.13); f = 1400 + 900 * np.sin(np.pi * tt / 0.13) + 200 * np.sin(2 * np.pi * 60 * tt)
        out[i0:i1] += 0.12 * np.tanh(3 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.sin(np.pi * tt / 0.13)
ding(0.3); ding(0.9, 2093); whoosh(1.5); sting(1.6); whoosh(2.4); sting(2.5, ) if False else sting(2.5)
for k in range(int(2.7 * 7)): thud(3.35 + k / 7, 0.12)                    # running footsteps
def sx_at(t):
    k = (t - 3.3) / 2.7; e = k * k * (3 - 2 * k); return 10.6 * (e * 0.5 + k * 0.5)
def mx_at(t):
    k = (t - 3.3) / 2.7; e = k * k * (3 - 2 * k); return 1.2 + 9.0 * (e * 0.5 + k * 0.5)
tj = next(t for t in np.arange(3.3, 6.0, 0.005) if sx_at(t) > 5.2); ts_ = next(t for t in np.arange(3.3, 6.0, 0.005) if mx_at(t) > 5.1)
boing(tj); swish(ts_)
i0, i1, tt = seg(6.0, 1.5); out[i0:i1] += 0.12 * np.sin(2 * np.pi * np.cumsum(220 - 120 * tt / 1.5) / SR) * np.sin(np.pi * tt / 1.5)   # slow-mo "wooah"
thud(7.5); ding(7.6, 1320, 0.1); whoosh(8.05, 0.2); squawk(8.25)
for k, (m, L) in enumerate(((58, 0.32), (57, 0.32), (56, 0.32), (55, 0.7))):   # sad "wah wah wah waaah"
    i0, i1, tt = seg(8.6 + k * 0.34, L); f = note(m) * (1 + 0.012 * np.sin(2 * np.pi * 6 * tt) * (k == 3))
    out[i0:i1] += 0.16 * sq(f, tt, 9) * np.minimum(1, tt / 0.03) * np.minimum(1, (L - tt) / 0.08)
out = np.tanh(out * 1.4) * 0.8
fade = np.ones(n); f0 = int(9.6 * SR); fade[f0:] = np.linspace(1, 0, n - f0); out *= fade
st = np.stack([out, out], 1)
with wave.open("donut3d.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
print("ok", round(tj, 2), round(ts_, 2))
