#!/usr/bin/env python3
"""iq30 scene 15 audio (the next morning / the end): voice + synthesized SFX + light playful music bed (numpy only, nothing licensed).
usage: python3 make_scene15_audio.py DURATION_S OUT_WAV
SFX: dawn birds swelling, bed sheets + a yawn-stretch rustle, a soft window/street wash, morning street ambience
(traffic, birds, steps), a hedge rustle, steps of the cone man and a pat on the head, cafe chairs/bowls, a crowd
murmur that freezes on "yesterday", commuters' steps, toilet lid + a squelch in the paste, brushing strokes, and a light
upbeat ending music bed that resolves at the end."""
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

S = {'1a': 0.0, '1b': 1.6, '2': 4.2, '3a': 5.8, '3b': 7.25, '4': 9.4, '5': 12.6, '6': 17.0, '7a': 19.8, '7b': 23.3}
# dawn: birds swell (shots 1a-2), then morning street birds throughout the street shots
for k in range(40): chirp(rng.uniform(0, 5.8), 0.006 + 0.012 * rng.random(), rng.uniform(-0.8, 0.8))
for k in range(60): chirp(rng.uniform(5.8, 19.8), 0.008, rng.uniform(-0.8, 0.8))
# street ambience (traffic rumble + air) on the street shots only
def amb(a, b, g=0.03):
    d = b - a; x = t(d); env = np.minimum(1, x / 0.08) * np.minimum(1, (d - x) / 0.08)
    put(SFX, band(rng.standard_normal(len(x)), 40, 400) * env, a, g); put(SFX, band(rng.standard_normal(len(x)), 500, 4000) * env, a, g * 0.25)
amb(0.0, 1.6, 0.012); amb(5.8, 17.0, 0.03); amb(17.0, 19.8, 0.03)
# 1b: sheets as he sits up, stretch, yawn-breath
rustle(1.75, 0.8, 0.05, 300, 3000); rustle(2.6, 0.6, 0.04, 400, 3500)
x = t(0.9); put(SFX, band(rng.standard_normal(len(x)), 200, 1200) * np.sin(np.pi * x / 0.9) ** 2, 2.75, 0.03)
# 2: a soft swell as the view opens on the street
whoosh(4.9, 0.8, 0.03)
# 3a: hedge leaves rustle
rustle(5.85, 0.6, 0.05, 1500, 8000, -0.4)
# 3b: cone man's steps, the pat on the head
for k in range(5): step(7.35 + 0.48 * k, 0.04, 0.2)
slap(8.6, 0.06); slap(8.85, 0.05)
# 4: cafe: chairs/bowl clinks, murmur
x = t(3.2); put(SFX, band(rng.standard_normal(len(x)), 250, 1800) * np.sin(np.pi * x / 3.2) ** 0.3, 9.4, 0.02)
for a_ in (9.9, 10.4, 10.9, 11.5): clink(a_, 0.03, rng.uniform(0, 0.6)); rustle(a_ + 0.05, 0.25, 0.03, 500, 3000)
# 5: murmur that thins to silence when everyone freezes on "yesterday"
x = t(3.2); put(SFX, band(rng.standard_normal(len(x)), 250, 1800) * np.minimum(1, (3.2 - x) / 1.0), 12.6, 0.025)
for a_ in (13.15, 13.6, 14.0, 14.35, 14.7, 15.0, 15.2, 15.35, 15.5): rustle(a_, 0.2, 0.025, 700, 4000, rng.uniform(-0.6, 0.6))
# 6: commuters' steps
for k in range(14): step(17.1 + 0.2 * k + 0.05 * rng.random(), 0.03, rng.uniform(-0.6, 0.6))
# 7a: lid up, squelch in the paste, brushing
clunk(19.85, 0.06)
x = t(0.35); put(SFX, band(rng.standard_normal(len(x)), 100, 900) * np.exp(-x * 9) * (1 + np.sin(2 * np.pi * 14 * x)), 20.85, 0.08)   # squelch
def brushing(a, b, g=0.035):
    tm = a
    while tm < b: rustle(tm, 0.17, g, 3000, 11000, 0.1); tm += 1 / 2.6 / 2
brushing(21.45, 27.1)
# light upbeat music bed (pentatonic plucks + bass), bright, resolving on the tonic at the end
bpm = 112; beat = 60 / bpm
def pluck(f, d=0.3):
    x = t(d); return np.exp(-x * 7) * (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(4 * np.pi * f * x))
mel = [523, 587, 659, 784, 880, 784, 659, 587, 523, 659, 784, 1047, 880, 784, 659, 784]
bass = [131, 196, 175, 196]
i = 0; tm = 1.6
while tm < DUR - 1.2:
    g = 0.025 if tm < 4.2 else 0.04
    put(MUS, pluck(mel[i % len(mel)]), tm, g, 0.15 if i % 2 else -0.15)
    if i % 2 == 0: put(MUS, pluck(bass[(i // 4) % 4], 0.6) * 1.4, tm, g * 1.2)
    i += 1; tm += beat / 2
for f_ in (523, 659, 784, 1047): put(MUS, pluck(f_, 1.4), DUR - 1.15, 0.035)
put(MUS, pluck(131, 1.6) * 1.4, DUR - 1.15, 0.05)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, '..', 'scene15_morning_voice.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
v = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64); V = np.zeros((N, 2)); n = min(N, len(v)); V[:n] = v[:n]
venv = np.abs(V[:, 0]); k = int(0.15 * SR); venv = np.convolve(venv, np.ones(k) / k, 'same')
duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.25 + 1e-9), 0, 1)
mix = V * 1.0 + SFX * (1 - 0.35 * (1 - duck))[:, None] + MUS * duck[:, None]
mix[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))[:, None]
mix /= max(1.0, np.abs(mix).max() / 0.95)
with wave.open(OUTF, 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', OUTF, DUR)
