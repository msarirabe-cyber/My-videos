#!/usr/bin/env python3
"""iq30 scene 10 audio (money): voice + synthesized SFX + light playful music bed (numpy only, nothing licensed).
usage: python3 make_scene10_audio.py DURATION_S OUT_WAV
SFX: store hum + air, shopper mumble and far-off register beeps, gum scan beep, bill rustle, register drawer,
bill riffle, brick of bills, a small joy 'ding', leaves / play bills / toilet roll handed over, roll scan, drawer
stuffed with leaves."""
import os, sys, subprocess, wave, json
import numpy as np
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
DUR = float(sys.argv[1]); OUTF = sys.argv[2]
N = int(SR * DUR); rng = np.random.default_rng(34)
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
# store ambience: fridge hum + air, all the way
hum = np.sin(2 * np.pi * 60 * tt) * 0.4 + np.sin(2 * np.pi * 120 * tt) * 0.25 + band(rng.standard_normal(N), 80, 600) * 0.6
put(SFX, hum * np.clip(tt / 0.4, 0, 1), 0.0, 0.03)
put(SFX, band(rng.standard_normal(N), 300, 3000), 0.0, 0.012)
# 1 (0-2.6): shoppers murmuring / shuffling
for k in range(4): step(0.3 + 0.55 * k, 0.02, -0.3 + 0.2 * k)
x = t(2.4); put(SFX, band(rng.standard_normal(len(x)), 250, 1800) * (0.5 + 0.5 * np.sin(2 * np.pi * 3.3 * x)), 0.1, 0.02)   # crowd mumble
beep(1.4, 1250, 0.1, 0.02); beep(2.2, 1250, 0.1, 0.015)                      # far-off registers
# 2 (2.6-6.9): scanner beep (gum), bill handed over, drawer, riffle, brick of bills handed over
beep(2.9, 1250, 0.12, 0.05)
rustle(3.55, 0.3, 0.06)
drawer(4.15, 0.11)
riffle(4.5, 0.75, 0.05)
thump(5.45, 0.06); rustle(5.45, 0.25, 0.05)
x = t(0.5); put(SFX, np.sin(2 * np.pi * (500 + 500 * x) * x) * np.sin(np.pi * x / 0.5), 5.85, 0.025)   # tiny happy "ding" swell at the joy
if DUR > 7:
    # 3 (6.9-10.8): leaves, a fan of play bills, a toilet roll handed over
    rustle(7.9, 0.55, 0.08, 1200, 7000)
    rustle(8.75, 0.35, 0.06)
    thump(9.9, 0.05); rustle(9.85, 0.2, 0.03, 800, 4000)
    # 4 (10.8-15.3): scanner beep on the roll, drawer stuffed with leaves
    beep(11.8, 1250, 0.12, 0.05)
    drawer(12.6, 0.08); rustle(13.1, 0.8, 0.06, 1200, 7000); thump(13.6, 0.04)
# light playful music bed (same style as scene 2): plucky pentatonic melody + soft bass, 112 bpm
bpm = 112; beat = 60 / bpm
def pluck(f, d=0.28):
    x = t(d); return np.exp(-x * 9) * (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(4 * np.pi * f * x))
mel = [587, 659, 784, 880, 784, 659, 587, 523, 587, 784, 880, 988, 880, 784, 659, 587]
bass = [147, 147, 196, 220]
i = 0; tm = 0.0
while tm < DUR:
    put(MUS, pluck(mel[i % len(mel)]), tm, 0.045, 0.15 if i % 2 else -0.15)
    if i % 2 == 0: put(MUS, pluck(bass[(i // 4) % 4], 0.5) * 1.4, tm, 0.055)
    i += 1; tm += beat / 2
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, '..', 'scene10_money_voice.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
v = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64); V = np.zeros((N, 2)); n = min(N, len(v)); V[:n] = v[:n]
venv = np.abs(V[:, 0]); k = int(0.15 * SR); venv = np.convolve(venv, np.ones(k) / k, 'same')
duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.25 + 1e-9), 0, 1)
mix = V * 1.0 + SFX * (1 - 0.35 * (1 - duck))[:, None] + MUS * duck[:, None]
mix[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))[:, None]
mix /= max(1.0, np.abs(mix).max() / 0.95)
with wave.open(OUTF, 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', OUTF, DUR)
