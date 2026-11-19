import numpy as np, wave
SR = 44100; DUR = 104.0; n = int(SR * DUR)
rng = np.random.default_rng(7)
def note(m): return 440.0 * 2 ** ((m - 69) / 12)
def seg(t0, length): i0 = int(t0 * SR); i1 = min(n, i0 + int(length * SR)); return i0, i1, np.arange(i1 - i0) / SR

# ---------------- part 1: the same slow, dark piece as before (0 - 57.4) ----------------
p1 = np.zeros(n, np.float32)
BEAT1 = 60 / 64; BAR1 = BEAT1 * 4
P1 = [[57, 60, 64], [53, 57, 60], [50, 53, 57], [52, 56, 59]]
b = 0
while b * BAR1 < 56.4:
    c = P1[b % 4]; s0 = b * BAR1; g = 0.35 if s0 < 6 else (0.5 if s0 < 17 else 0.85)
    i0, i1, tt = seg(s0, min(BAR1 + 1.2, 56.4 - s0))
    env = np.minimum(1, tt / 0.8) * np.exp(-np.maximum(0, tt - BAR1) * 3)
    pad = sum(np.sin(2 * np.pi * note(m) * tt) + 0.25 * np.sin(2 * np.pi * note(m) * 2.003 * tt) for m in c) / 3
    p1[i0:i1] += (0.16 * pad + 0.12 * np.sin(2 * np.pi * note(c[0] - 12) * tt) * np.minimum(1, tt / 0.3)) * env * g
    for k, m in enumerate([c[0], c[1], c[2], c[1] + 12, c[2], c[1], c[0] + 12, c[2]]):
        s = s0 + k * BEAT1 / 2
        if s >= 56.4: break
        j0, j1, t2 = seg(s, min(1.6, 56.4 - s)); f = note(m + 12)
        p1[j0:j1] += 0.09 * g * (np.sin(2 * np.pi * f * t2) + 0.35 * np.sin(4 * np.pi * f * t2)) * np.exp(-t2 * 3.2) * np.minimum(1, t2 / 0.005)
    b += 1
p1 = p1 / np.max(np.abs(p1)) * 0.5
f_ = np.ones(n, np.float32); a_, b_ = int(55.4 * SR), int(56.4 * SR); f_[a_:b_] = np.linspace(1, 0, b_ - a_); f_[b_:] = 0; p1 *= f_

# ---------------- part 2: DARK, but with beats (60 - 104) ----------------
p2 = np.zeros(n, np.float32)
BPM = 64; BT = 60 / BPM; BAR = BT * 4                                # slow and heavy
P2 = [[45, 48, 52], [41, 45, 48], [38, 41, 45], [40, 44, 47]]          # Am  F  Dm  E  (minor, same mood as part 1)
DROP, HIT = 56.4, 97.6
def kick(s, g=1.0):
    i0, i1, t = seg(s, 0.4); f = 42 + 120 * np.exp(-t * 30)
    p2[i0:i1] += g * 0.95 * np.tanh(1.6 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-t * 7)
def noise_hit(s, length, decay, g, hp=True):
    i0, i1, t = seg(s, length); x = rng.normal(0, 1, i1 - i0)
    if hp: x = np.diff(np.concatenate([[0], x]))
    p2[i0:i1] += g * x * np.exp(-t * decay)
def snare(s, g=1.0):
    noise_hit(s, 0.3, 14, 0.2 * g, hp=False)
    i0, i1, t = seg(s, 0.15); p2[i0:i1] += g * 0.25 * np.sin(2 * np.pi * 185 * t) * np.exp(-t * 30)
def sub808(s, m, length, g=1.0):
    i0, i1, t = seg(s, length); f = note(m) * (1 + 0.06 * np.exp(-t * 25))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    p2[i0:i1] += g * 0.55 * np.tanh(2.2 * x) * np.exp(-t * 1.6) * np.minimum(1, t / 0.005) * np.minimum(1, (length - t) / 0.03)
def bell(s, m, g=1.0):                                                 # eerie, slightly inharmonic
    i0, i1, t = seg(s, 1.4); f = note(m)
    x = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 4) + 0.15 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 8)
    p2[i0:i1] += g * 0.07 * x * np.exp(-t * 2.4) * np.minimum(1, t / 0.004)
def pad(s, chord, length, g=1.0):
    i0, i1, t = seg(s, length)
    x = sum(np.sin(2 * np.pi * note(m) * t) + 0.5 * np.sin(2 * np.pi * note(m) * 1.004 * t) for m in chord) / len(chord)
    p2[i0:i1] += g * 0.09 * x * np.minimum(1, t / 0.6) * np.minimum(1, (length - t) / 0.4)

# the drop 64.2 -> 97.6
bar = 0; s0 = DROP
while s0 < HIT - 0.01:
    c = P2[bar % 4]; full = s0 >= 64.0                                # one chord per (long) bar; hats + bells join at the run
    pad(s0, [m + 12 for m in c], min(BAR, HIT - s0), 0.9)
    sub808(s0, c[0] - 12, min(BAR - 0.05, HIT - s0))
    for beat, kk in ((0, 1.0), (1.5, 0.8)):                          # kick on 1 and the "and" of 2
        if s0 + beat * BT < HIT: kick(s0 + beat * BT, kk)
    if s0 + 2 * BT < HIT: snare(s0 + 2 * BT)                           # snare on 3 (half-time)
    for h in range(8 if full else 4):                                  # sparse hats (quarters at first, 8ths later)
        hs = s0 + h * BT / (2 if full else 1)
        if hs < HIT: noise_hit(hs, 0.05, 60, 0.04 if h % 2 else 0.055)
    if full and bar % 2 == 1:
        for r in range(6):
            rs = s0 + 3.25 * BT + r * BT / 8
            if rs < HIT: noise_hit(rs, 0.03, 90, 0.03)
    for q, m in enumerate([c[0] + 24, c[2] + 12, c[1] + 24]):          # sparse dark bells
        bs = s0 + q * BT * 1.5
        if bs < HIT and full: bell(bs, m, 0.9)
    bar += 1; s0 += BAR

# THE REAL ME: heavy impact, drums stop, low minor chord rings out
kick(HIT, 1.3); sub808(HIT, 33, 4.0, 1.0); noise_hit(HIT, 2.5, 1.8, 0.12)
i0, i1, tt = seg(HIT, DUR - HIT)
ch = sum(np.sin(2 * np.pi * note(m) * tt) + 0.4 * np.sin(2 * np.pi * note(m) * 1.004 * tt) for m in (45, 52, 57, 60)) / 4
p2[i0:i1] += 0.28 * ch * np.minimum(1, tt / 0.05) * np.exp(-tt * 0.18)
p2 = p2 / np.max(np.abs(p2)) * 0.62

out = p1 + p2
fade = np.ones(n, np.float32); fade[:int(1.5 * SR)] = np.linspace(0, 1, int(1.5 * SR))
f0 = int(102.0 * SR); fade[f0:] = np.linspace(1, 0, n - f0)
out = out * fade
rev = out.copy(); d1, d2 = int(0.09 * SR), int(0.19 * SR); rev[d1:] += 0.2 * out[:-d1]; rev[d2:] += 0.1 * out[:-d2]
rev = np.tanh(rev * 1.2) * 0.8
st = np.stack([rev, np.roll(rev, 150)], 1)
with wave.open("music.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print("ok")
