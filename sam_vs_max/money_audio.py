import numpy as np, wave
SR = 44100; DUR = 49.24; n = int(SR * DUR); rng = np.random.default_rng(4)
out = np.zeros(n, np.float32)
def note(m): return 440.0 * 2 ** ((m - 69) / 12)
def seg(t0, L):
    i0 = min(n, max(0, int(t0 * SR))); i1 = min(n, i0 + int(L * SR)); return i0, i1, np.arange(i1 - i0) / SR
# ---- light, playful background loop (original) ----
BPM = 104; BT = 60 / BPM
PROG = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]]           # C  Am  F  G
mus = np.zeros(n, np.float32); t = 0.0; b = 0
while t < DUR:
    c = PROG[(b // 4) % 4]
    i0, i1, tt = seg(t, 0.28)                                            # bouncy staccato bass
    f = note(c[0] - 24 + (7 if b % 2 else 0))
    mus[i0:i1] += 0.30 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 12)
    for k, m in enumerate((c[0] + 12, c[2] + 12)):                       # plucky off-beat chords
        i0, i1, tt = seg(t + BT / 2 + k * 0.01, 0.25); f = note(m)
        mus[i0:i1] += 0.10 * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 14)
    if b % 2 == 0:
        i0, i1, tt = seg(t, 0.25); fk = 50 + 80 * np.exp(-tt * 30); mus[i0:i1] += 0.25 * np.sin(2 * np.pi * np.cumsum(fk) / SR) * np.exp(-tt * 10)
    for h in range(2):
        i0, i1, tt = seg(t + h * BT / 2, 0.04); x = rng.normal(0, 1, i1 - i0); mus[i0:i1] += 0.03 * np.diff(np.concatenate([[0], x])) * np.exp(-tt * 80)
    t += BT; b += 1
mus /= np.max(np.abs(mus)); mus *= 0.16
fade = np.ones(n, np.float32); fade[:int(0.4 * SR)] = np.linspace(0, 1, int(0.4 * SR)); f0 = int((DUR - 1.2) * SR); fade[f0:] = np.linspace(1, 0, n - f0)
out += mus * fade
# ---- sound effects ----
def pop(t0, g=0.25):
    i0, i1, tt = seg(t0, 0.12); f = 500 + 900 * np.exp(-tt * 40); out[i0:i1] += g * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 30)
def whoosh(t0, g=0.12):
    i0, i1, tt = seg(t0 - 0.15, 0.35); x = np.convolve(rng.normal(0, 1, i1 - i0), np.ones(12) / 12, "same")
    out[i0:i1] += g * x * np.sin(np.pi * tt / 0.35) ** 2
def clink(t0, g=0.07):
    i0, i1, tt = seg(t0, 0.08); f = rng.uniform(2400, 3400)
    out[i0:i1] += g * (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.5 * tt)) * np.exp(-tt * 60)
for p in (1.8, 3.6, 10.3, 12.8, 14.0, 17.3, 17.8, 20.7, 22.2, 28.0, 28.4, 30.2, 34.6, 36.1, 36.4, 36.7, 43.1, 44.2, 45.3): pop(p)
pop(15.6, 0.4); pop(42.15, 0.4)
for w_ in (1.6, 6.3, 10.1, 14.0, 17.2, 20.6, 24.2, 30.1, 35.7, 39.2, 42.0, 43.0, 46.6, 47.4): whoosh(w_)
t = 6.5
while t < 10.1: clink(t + 0.23, 0.09); t += 1 / 2.4          # coins dropping into the piggy bank
for a_, b_, step in ((17.4, 20.4, 0.16), (30.4, 33.4, 0.09), (39.4, 41.2, 0.06)):
    t = a_
    while t < b_: clink(t); t += step
out = np.tanh(out * 1.2) * 0.8
st = np.stack([out, out], 1)
with wave.open("money_bed.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
print("ok")
