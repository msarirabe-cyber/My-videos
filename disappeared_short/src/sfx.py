"""3D sound effects for 'I Disappeared' (synthesised, no third-party audio). Writes a 48 kHz stereo wav."""
import numpy as np, wave, sys
SR = 48000; DUR = 108.0; n = int(SR * DUR); rng = np.random.default_rng(7)
out = np.zeros((n, 2))
def add(sig, t0, gain=1.0, pan=0.0):
    i0 = int(t0 * SR); i1 = min(n, i0 + len(sig)); s = sig[:i1 - i0] * gain
    out[i0:i1, 0] += s * (1 - pan) / 1.0; out[i0:i1, 1] += s * (1 + pan) / 1.0
def env(L, a=0.002, r=0.1):
    t = np.arange(L) / SR; return np.minimum(1, t / a) * np.exp(-t / r)
def lowpass(x, k):
    c = np.ones(k) / k; return np.convolve(x, c, 'same')
def rain(t0, t1, gain):
    L = int((t1 - t0) * SR); w = rng.standard_normal(L)
    hiss = w - lowpass(w, 6); body = lowpass(w, 30)
    drops = np.zeros(L); idx = rng.integers(0, L, int((t1 - t0) * 90)); drops[idx] = rng.uniform(0.3, 1, len(idx))
    drops = np.convolve(drops, env(400, 0.0005, 0.002)[:400], 'same')
    s = 0.6 * hiss + 0.5 * body + 0.8 * drops
    fade = np.minimum(1, np.minimum(np.arange(L), L - np.arange(L)) / (0.4 * SR))
    add(s / np.abs(s).max() * fade, t0, gain)
def step(t, gain, wet=True):
    L = int(0.18 * SR); t_ = np.arange(L) / SR
    thump = np.sin(2 * np.pi * 70 * t_) * env(L, 0.003, 0.03)
    click = lowpass(rng.standard_normal(L), 3) * env(L, 0.001, 0.012)
    splash = (rng.standard_normal(L) - lowpass(rng.standard_normal(L), 8)) * env(L, 0.004, 0.05) if wet else 0
    add(0.7 * thump + 0.5 * click + 0.4 * splash, t, gain, pan=rng.uniform(-0.1, 0.1))
def beep(t, gain):
    L = int(0.12 * SR); t_ = np.arange(L) / SR
    add(np.sign(np.sin(2 * np.pi * 2000 * t_)) * 0.5 * np.minimum(1, np.minimum(t_, 0.12 - t_) / 0.005), t, gain)
def rustle(t0, d, gain):
    L = int(d * SR); w = rng.standard_normal(L); s = w - lowpass(w, 4)
    e = np.abs(np.sin(np.linspace(0, np.pi * 3, L))) * np.hanning(L)
    add(lowpass(s, 2) * e, t0, gain)
def buzz(t0, t1, gain):
    L = int((t1 - t0) * SR); t_ = np.arange(L) / SR
    s = 0.6 * np.sin(2 * np.pi * 120 * t_) + 0.3 * np.sin(2 * np.pi * 240 * t_)
    fl = np.ones(L)
    for k in range(int((t1 - t0) * 1.5)):
        i = rng.integers(0, L - 3000); fl[i:i + 2500] *= 0.2
    fade = np.minimum(1, np.minimum(np.arange(L), L - np.arange(L)) / (0.3 * SR))
    add(s * fl * fade, t0, gain)

buzz(4.0, 9.4, 0.05)                                   # neon sign outside the club
rain(24.2, 28.5, 0.10)                                 # walk home
for k in range(int(4.3 * 1.6)): step(24.4 + k / 1.6, 0.12)   # slow sad steps
rustle(40.2, 1.6, 0.05)                                # sits up in bed (sheets)
for k in range(4): beep(64.6 + k * 0.35, 0.05)         # 6:00 alarm
rustle(65.3, 0.9, 0.05)                                # straight out of bed
for k in range(int(2.2 * 2.0)): step(66.1 + k / 2.0, 0.10, wet=False)   # walks out
rain(68.2, 81.0, 0.10)                                 # dawn run + night fence
for k in range(int(4.8 * 2.9)): step(68.25 + k / 2.9, 0.13)   # running
for k in range(3): step(73.05 + k * 0.4, 0.10)                # slows down at the lamp
for k in range(4): step(79.4 + k * 0.55, 0.09)                # keeps going
rustle(82.2, 1.4, 0.05); rustle(86.0, 1.6, 0.05)       # sits / lies down
add(lowpass(rng.standard_normal(int(0.06 * SR)), 3) * env(int(0.06 * SR), 0.001, 0.01), 84.1, 0.15)   # phone set down
out = np.clip(out, -1, 1)
with wave.open(sys.argv[1], 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((out * 32767).astype(np.int16).tobytes())
print('sfx peak', float(np.abs(out).max()))
