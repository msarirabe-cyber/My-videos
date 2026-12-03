#!/usr/bin/env python3
"""iq30 scene 11 audio (language): voice + synthesized SFX + light playful music bed (numpy only, nothing licensed).
usage: python3 make_scene10_audio.py DURATION_S OUT_WAV
SFX: daytime street (distant traffic, birds, air), cloth on the shrug and head scratch, a high-five slap on
"agrees", cafe murmur with cup and saucer clinks, waiter's steps, a phone slipping and landing face-down, a warm
handshake pat, the cap handed over, light warm music bed."""
import os, sys, subprocess, wave, json
import numpy as np
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
DUR = float(sys.argv[1]); OUTF = sys.argv[2]
N = int(SR * DUR); rng = np.random.default_rng(11)
FPS = 24
def ft(f): return (f - 1) / FPS
def t(d): return np.arange(int(d * SR)) / SR
def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); m = np.ones_like(f)
    if lo > 0: m *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4)
    if hi: m *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * m, len(x))
def fade(x, a=0.01, r=0.03):
    x = x.copy(); n = len(x); ai = min(int(a * SR), n // 2); ri = min(int(r * SR), n // 2)
    if ai: x[:ai] *= np.linspace(0, 1, ai)
    if ri: x[-ri:] *= np.linspace(1, 0, ri)
    return x
SFX = np.zeros((N, 2)); MUS = np.zeros((N, 2))
def put(buf, x, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N or len(x) == 0: return
    if i < 0: x = x[-i:]; i = 0
    x = x[:N - i]
    buf[i:i + len(x), 0] += x * gain * min(1, 1 - pan)
    buf[i:i + len(x), 1] += x * gain * min(1, 1 + pan)

def noise(d, lo, hi): return band(rng.standard_normal(int(d * SR)), lo, hi)
def smash(at, g=0.5, pan=0.0):           # hard metal crash: low thump + crunchy band noise + glass
    d = 0.9; x = t(d); thump = np.sin(2 * np.pi * 55 * x) * np.exp(-x * 9)
    crunch = noise(d, 300, 5000) * np.exp(-x * 5) * (1 + 0.6 * np.sign(np.sin(2 * np.pi * 37 * x)))
    put(SFX, thump * 1.2 + crunch * 0.9, at, g, pan); glass(at + 0.03, g * 0.7, pan)
def glass(at, g=0.3, pan=0.0):
    for k in range(14):
        d = 0.08 + 0.1 * rng.random(); x = t(d); f = 3000 + 4000 * rng.random()
        put(SFX, np.sin(2 * np.pi * f * x) * np.exp(-x * 40) + noise(d, 4000, 12000) * np.exp(-x * 30) * 0.6, at + 0.5 * rng.random() ** 2, g * 0.35, pan + rng.uniform(-0.3, 0.3))
def screech(at, d=0.7, g=0.08, pan=0.0):
    x = t(d); sq = np.sin(2 * np.pi * (1700 + 250 * np.sin(2 * np.pi * 7 * x)) * x) * np.sin(np.pi * x / d)
    put(SFX, band(sq + noise(d, 900, 5000) * 0.4, 800, 6000), at, g, pan)
def hiss(at, d=2.0, g=0.04): x = t(d); put(SFX, noise(d, 2500, 9000) * np.minimum(1, x / 0.2) * np.minimum(1, (d - x) / 0.5), at, g)
def step(at, g=0.05, pan=0.0): x = t(0.09); put(SFX, noise(0.09, 80, 2500) * np.exp(-x * 45), at, g, pan)
def whoosh(at, d=0.4, g=0.15): x = t(d); put(SFX, noise(d, 300, 3000) * np.sin(np.pi * x / d) ** 2, at, g)
def beep(at, f=950, d=0.12, g=0.05): x = t(d); put(SFX, fade(np.sign(np.sin(2 * np.pi * f * x)), 0.005, 0.02), at, g)
def clunk(at, g=0.2): x = t(0.35); put(SFX, (np.sin(2 * np.pi * 90 * x) + noise(0.35, 150, 2500) * 0.6) * np.exp(-x * 14), at, g)
def bounce(at, g=0.06): x = t(0.12); put(SFX, (np.sin(2 * np.pi * 220 * x) * 0.6 + noise(0.12, 200, 1500)) * np.exp(-x * 30), at, g)
tt = np.arange(N) / SR
def rustle(at, d=0.35, g=0.05, lo=2500, hi=9000, pan=0.0):
    x = t(d); put(SFX, noise(d, lo, hi) * np.sin(np.pi * x / d) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 23 * x))), at, g, pan)
def riffle(at, d=0.7, g=0.05):                                  # thumbing through a stack of bills
    for k in range(int(d / 0.045)): rustle(at + k * 0.045, 0.04, g * (0.7 + 0.3 * rng.random()), 3000, 10000)
def drawer(at, g=0.12):                                         # register drawer: bell + slide + clunk
    x = t(0.9); put(SFX, (np.sin(2 * np.pi * 2093 * x) + 0.5 * np.sin(2 * np.pi * 3136 * x)) * np.exp(-x * 4), at, g * 0.5)
    put(SFX, noise(0.25, 200, 2500) * np.sin(np.pi * t(0.25) / 0.25), at + 0.05, g * 0.5); clunk(at + 0.3, g * 0.6)
def thump(at, g=0.08): x = t(0.15); put(SFX, (np.sin(2 * np.pi * 110 * x) + noise(0.15, 100, 1200) * 0.5) * np.exp(-x * 30), at, g)
PH = float(os.environ.get('PHONE_T', 14.25)); SHK = float(os.environ.get('SHAKE_T', 14.6)); CAP = float(os.environ.get('CAP_T', 15.75))
def slap(at, g=0.2): x = t(0.12); put(SFX, noise(0.12, 600, 7000) * np.exp(-x * 60) + np.sin(2 * np.pi * 180 * x) * np.exp(-x * 50) * 0.4, at, g)
def clink(at, g=0.03, pan=0.3):
    x = t(0.4); f = 2600 + 900 * rng.random(); put(SFX, (np.sin(2 * np.pi * f * x) + 0.4 * np.sin(2 * np.pi * 2.7 * f * x)) * np.exp(-x * 14), at, g, pan)
def chirp(at, g=0.012, pan=0.5):
    x = t(0.12); f0 = 3200 + 1500 * rng.random(); put(SFX, np.sin(2 * np.pi * (f0 + 2500 * x / 0.12) * x) * np.sin(np.pi * x / 0.12), at, g, pan)
# daytime street: distant traffic rumble + air, birds
put(SFX, band(rng.standard_normal(N), 40, 400) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.13 * tt)), 0.0, 0.03)
put(SFX, band(rng.standard_normal(N), 500, 4000), 0.0, 0.008)
for k in range(int(DUR * 1.3)): chirp(rng.uniform(0, DUR - 0.3), 0.01, rng.uniform(-0.8, 0.8))
# 1 (0-3.9): searching hands (cloth), head scratch, shrug
for a_ in (0.8, 1.5, 2.2): rustle(a_, 0.3, 0.025, 600, 4000, -0.2)
for k in range(6): rustle(0.9 + 0.22 * k, 0.12, 0.02, 2000, 7000, 0.3)     # scratching hair
rustle(2.75, 0.4, 0.035, 500, 3500)                                        # shrug
# 3 (7.6-10): circle nods, high five on "agrees"
slap(9.0, 0.22)
# 4 (10-13.7): cafe murmur, cups, waiter steps
x = t(3.7); put(SFX, band(rng.standard_normal(len(x)), 250, 1800) * (0.6 + 0.4 * np.sin(2 * np.pi * 2.7 * x)) * np.sin(np.pi * x / 3.7) ** 0.3, 10.0, 0.03)
for a_ in (10.3, 11.1, 12.0, 12.9, 13.4): clink(a_, 0.025, rng.uniform(0, 0.6))
for k in range(5): step(10.15 + 0.5 * k, 0.03, 0.4)
# 5 (13.7-17.4): phone slips and lands face-down, handshake, cap
whoosh(PH, 0.25, 0.04); x = t(0.2); put(SFX, (noise(0.2, 800, 6000) + np.sin(2 * np.pi * 400 * x)) * np.exp(-x * 40), PH + 0.33, 0.12); bounce(PH + 0.42, 0.04)
slap(SHK, 0.07); slap(SHK + 0.35, 0.04); rustle(SHK, 0.5, 0.03, 600, 4000)
rustle(CAP, 0.45, 0.05, 800, 5000)
# warm, light music bed: soft pentatonic plucks, slower (96 bpm)
bpm = 96; beat = 60 / bpm
def pluck(f, d=0.32):
    x = t(d); return np.exp(-x * 7) * (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(4 * np.pi * f * x))
mel = [523, 659, 784, 659, 587, 698, 880, 698, 523, 659, 784, 1047, 988, 784, 659, 587]
bass = [131, 175, 147, 196]
i = 0; tm = 0.0
while tm < DUR:
    put(MUS, pluck(mel[i % len(mel)]), tm, 0.04, 0.15 if i % 2 else -0.15)
    if i % 2 == 0: put(MUS, pluck(bass[(i // 4) % 4], 0.6) * 1.4, tm, 0.05)
    i += 1; tm += beat / 2
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, '..', 'scene11_language_voice.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
v = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64); V = np.zeros((N, 2)); n = min(N, len(v)); V[:n] = v[:n]
venv = np.abs(V[:, 0]); k = int(0.15 * SR); venv = np.convolve(venv, np.ones(k) / k, 'same')
duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.25 + 1e-9), 0, 1)
mix = V * 1.0 + SFX * (1 - 0.35 * (1 - duck))[:, None] + MUS * duck[:, None]
mix[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))[:, None]
mix /= max(1.0, np.abs(mix).max() / 0.95)
with wave.open(OUTF, 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', OUTF, DUR)
