import numpy as np, wave
SR = 44100; DUR = 70.2; n = int(SR * DUR)
rng = np.random.default_rng(11)
def note(m): return 440.0 * 2 ** ((m - 69) / 12)
def seg(t0, length): i0 = int(t0 * SR); i1 = min(n, i0 + int(length * SR)); return i0, i1, np.arange(i1 - i0) / SR
mus = np.zeros(n, np.float32)
# cold open: low drone under the hood going up
i0, i1, tt = seg(0, 2.4); mus[i0:i1] += (0.14 * np.sin(2 * np.pi * 46 * tt) * np.minimum(1, tt / 0.5) + 0.05 * np.sin(2 * np.pi * 92.5 * tt) * (tt / 2.4)) * np.minimum(1, (2.4 - tt) / 0.1)
# slow dark part 3.4 -> 34.0 (same chords as the long video)
BEAT1 = 60 / 64; BAR1 = BEAT1 * 4; P1 = [[57, 60, 64], [53, 57, 60], [50, 53, 57], [52, 56, 59]]
p1 = np.zeros(n, np.float32); s0 = 2.4; b = 0
while s0 < 38.4:
    c = P1[b % 4]; L = min(BAR1 + 1.2, 38.4 - s0)
    i0, i1, tt = seg(s0, L); env = np.minimum(1, tt / 0.8) * np.exp(-np.maximum(0, tt - BAR1) * 3)
    pad = sum(np.sin(2 * np.pi * note(m) * tt) + 0.25 * np.sin(2 * np.pi * note(m) * 2.003 * tt) for m in c) / 3
    p1[i0:i1] += (0.16 * pad + 0.12 * np.sin(2 * np.pi * note(c[0] - 12) * tt) * np.minimum(1, tt / 0.3)) * env
    for k, m in enumerate([c[0], c[1], c[2], c[1] + 12, c[2], c[1], c[0] + 12, c[2]]):
        s = s0 + k * BEAT1 / 2
        if s >= 38.4: break
        j0, j1, t2 = seg(s, min(1.6, 38.4 - s)); f = note(m + 12)
        p1[j0:j1] += 0.09 * (np.sin(2 * np.pi * f * t2) + 0.35 * np.sin(4 * np.pi * f * t2)) * np.exp(-t2 * 3.2) * np.minimum(1, t2 / 0.005)
    b += 1; s0 += BAR1
f_ = np.ones(n, np.float32); a_, b_ = int(37.6 * SR), int(38.4 * SR); f_[a_:b_] = np.linspace(1, 0, b_ - a_); f_[b_:] = 0
f_[:int(2.4 * SR)] = 0; f_[int(2.4 * SR):int(3.4 * SR)] = np.linspace(0, 1, int(1.0 * SR))
mus += p1 / np.max(np.abs(p1)) * 0.45 * f_
# slow dark beat 34.0 -> 53.6, impact at THE REAL ME
p2 = np.zeros(n, np.float32)
BT = 60 / 64; BAR = BT * 4; P2 = [[45, 48, 52], [41, 45, 48], [38, 41, 45], [40, 44, 47]]; DROP, HIT, FULL = 38.4, 67.2, 45.2
def kick(s, g=1.0):
    i0, i1, t = seg(s, 0.4); f = 42 + 120 * np.exp(-t * 30); p2[i0:i1] += g * 0.95 * np.tanh(1.6 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-t * 7)
def nh(s, L, dec, g, hp=True):
    i0, i1, t = seg(s, L); x = rng.normal(0, 1, i1 - i0)
    if hp: x = np.diff(np.concatenate([[0], x]))
    p2[i0:i1] += g * x * np.exp(-t * dec)
def snare(s, g=1.0):
    nh(s, 0.3, 14, 0.2 * g, False); i0, i1, t = seg(s, 0.15); p2[i0:i1] += g * 0.25 * np.sin(2 * np.pi * 185 * t) * np.exp(-t * 30)
def sub(s, m, L, g=1.0):
    i0, i1, t = seg(s, L); f = note(m) * (1 + 0.06 * np.exp(-t * 25)); x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    p2[i0:i1] += g * 0.55 * np.tanh(2.2 * x) * np.exp(-t * 1.6) * np.minimum(1, t / 0.005) * np.minimum(1, (L - t) / 0.03)
def bell(s, m, g=1.0):
    i0, i1, t = seg(s, 1.4); f = note(m)
    x = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 4) + 0.15 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 8)
    p2[i0:i1] += g * 0.07 * x * np.exp(-t * 2.4) * np.minimum(1, t / 0.004)
def pad(s, ch, L):
    i0, i1, t = seg(s, L); x = sum(np.sin(2 * np.pi * note(m) * t) + 0.5 * np.sin(2 * np.pi * note(m) * 1.004 * t) for m in ch) / len(ch)
    p2[i0:i1] += 0.09 * x * np.minimum(1, t / 0.6) * np.minimum(1, (L - t) / 0.4)
bar = 0; s0 = DROP
while s0 < HIT - 0.01:
    c = P2[bar % 4]; full = s0 >= FULL - 0.01
    pad(s0, [m + 12 for m in c], min(BAR, HIT - s0)); sub(s0, c[0] - 12, min(BAR - 0.05, HIT - s0))
    for beat, kk in ((0, 1.0), (1.5, 0.8)):
        if s0 + beat * BT < HIT: kick(s0 + beat * BT, kk)
    if s0 + 2 * BT < HIT: snare(s0 + 2 * BT)
    for h in range(8 if full else 4):
        hs = s0 + h * BT / (2 if full else 1)
        if hs < HIT: nh(hs, 0.05, 60, 0.04 if h % 2 else 0.055)
    if full:
        for q, m in enumerate([c[0] + 24, c[2] + 12, c[1] + 24]):
            bs = s0 + q * BT * 1.5
            if bs < HIT: bell(bs, m, 0.9)
    bar += 1; s0 += BAR
kick(HIT, 1.3); sub(HIT, 33, 3.0, 1.0); nh(HIT, 2.5, 1.8, 0.12)
i0, i1, tt = seg(HIT, DUR - HIT)
ch = sum(np.sin(2 * np.pi * note(m) * tt) + 0.4 * np.sin(2 * np.pi * note(m) * 1.004 * tt) for m in (45, 52, 57, 60)) / 4
p2[i0:i1] += 0.28 * ch * np.minimum(1, tt / 0.05) * np.exp(-tt * 0.18)
mus += p2 / np.max(np.abs(p2)) * 0.6
# effects: copied from the long video's effects track along the same cut list
with wave.open("fx_only.wav") as w:
    fx = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1).astype(np.float32) / 32767
SEG = [(0.0, 2.4, 54.6), (2.4, 10.4, 0.6), (10.4, 15.4, 9.0), (15.4, 18.4, 20.6), (18.4, 22.9, 26.0),
       (22.9, 27.4, 36.3), (27.4, 31.4, 40.4), (31.4, 36.2, 46.4), (36.2, 39.4, 54.2),
       (41.6, 45.2, 60.0), (45.2, 47.2, 64.2), (47.2, 51.2, 69.5), (51.2, 55.2, 77.6), (55.2, 60.8, 85.4), (60.8, 70.2, 91.2)]
efx = np.zeros(n, np.float32)
for a, b, src in SEG:
    i0, i1 = int(a * SR), int(b * SR); j0 = int(src * SR); piece = fx[j0:j0 + (i1 - i0)].copy()
    r = int(0.02 * SR); piece[:r] *= np.linspace(0, 1, r); piece[-r:] *= np.linspace(1, 0, r)
    efx[i0:i0 + len(piece)] += piece
j0 = int(57.4 * SR); boom = fx[j0:j0 + int(2.2 * SR)]; i0 = int(39.4 * SR); efx[i0:i0 + len(boom)] += boom      # the boom on the cut to black
out = 0.9 * mus + efx
fade = np.ones(n, np.float32); f0 = int((DUR - 1.2) * SR); fade[f0:] = np.linspace(1, 0, n - f0); out *= fade
rev = out.copy(); d1, d2 = int(0.09 * SR), int(0.19 * SR); rev[d1:] += 0.2 * out[:-d1]; rev[d2:] += 0.1 * out[:-d2]
rev = np.tanh(rev * 1.1) * 0.85
st = np.stack([rev, np.roll(rev, 150)], 1)
with wave.open("short_audio.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
print("ok")
