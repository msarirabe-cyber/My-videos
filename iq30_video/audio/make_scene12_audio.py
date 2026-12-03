#!/usr/bin/env python3
"""iq30 scene 12 audio (animals): voice + synthesized SFX + light playful music bed (numpy only, nothing licensed).
usage: python3 make_scene12_audio.py DURATION_S OUT_WAV
SFX: living-room tone, the dog's ears flick + a soft huff, crows' caws, plastic gnawing (remote), the toaster
lever, wing flaps + caws + foil rustle (crows' loot), a wave, raccoon claw-taps, trash-can lid clank, fridge seal
pop + hum, a back-door creak, street ambience, a cow's moo, a horse's snort, playful pizzicato music bed."""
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
def slap(at, g=0.2): x = t(0.12); put(SFX, noise(0.12, 600, 7000) * np.exp(-x * 60) + np.sin(2 * np.pi * 180 * x) * np.exp(-x * 50) * 0.4, at, g)
def chirp(at, g=0.012, pan=0.5):
    x = t(0.12); f0 = 3200 + 1500 * rng.random(); put(SFX, np.sin(2 * np.pi * (f0 + 2500 * x / 0.12) * x) * np.sin(np.pi * x / 0.12), at, g, pan)
def caw(at, g=0.07, pan=0.0, f=520):
    d = 0.32; x = t(d); env = np.sin(np.pi * x / d) ** 0.6 * np.exp(-x * 2)
    tone = np.sign(np.sin(2 * np.pi * (f + 90 * np.sin(2 * np.pi * 3 * x)) * x)) * 0.5 + noise(d, 600, 3500) * 0.8
    put(SFX, band(tone * env, 400, 4000), at, g, pan)
def flap(at, g=0.05, pan=0.0):
    x = t(0.09); put(SFX, noise(0.09, 150, 1800) * np.sin(np.pi * x / 0.09), at, g, pan)
def gnaw(at, g=0.07):
    x = t(0.07); put(SFX, noise(0.07, 1500, 8000) * np.exp(-x * 70) + np.sin(2 * np.pi * 900 * x) * np.exp(-x * 90) * 0.3, at, g)
def clank(at, g=0.12):
    x = t(0.6); f = 640; put(SFX, (np.sin(2 * np.pi * f * x) + 0.6 * np.sin(2 * np.pi * 2.76 * f * x) + 0.3 * np.sin(2 * np.pi * 5.4 * f * x)) * np.exp(-x * 9) + noise(0.6, 1000, 6000) * np.exp(-x * 40) * 0.5, at, g)
def creak(at, d=0.6, g=0.05):
    x = t(d); f = 180 + 120 * np.sin(2 * np.pi * 1.3 * x); put(SFX, band(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.sin(np.pi * x / d), 300, 3000), at, g)
def moo(at, g=0.09):
    d = 1.3; x = t(d); f = 140 - 25 * x / d; ph = 2 * np.pi * np.cumsum(f) / SR
    v = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph)) * np.sin(np.pi * x / d) ** 0.5
    put(SFX, band(v, 80, 2500), at, g, -0.3)
def snort(at, g=0.06): x = t(0.4); put(SFX, noise(0.4, 200, 2500) * np.exp(-x * 6) * (1 + np.sin(2 * np.pi * 28 * x)), at, g, -0.5)
def tap(at, g=0.02): x = t(0.03); put(SFX, noise(0.03, 2000, 9000) * np.exp(-x * 150), at, g, 0.2)
# --- 1 (0-3.3) living room tone, ears flick, huff, crows caw
put(SFX, band(rng.standard_normal(N), 60, 300), 0.0, 0.0)
x = t(9.9); put(SFX, band(rng.standard_normal(len(x)), 80, 600) * 0.5, 0.0, 0.01)
rustle(0.28, 0.12, 0.03, 1500, 6000); x = t(0.35); put(SFX, noise(0.35, 300, 2500) * np.sin(np.pi * x / 0.35), 0.5, 0.035)
caw(1.55, 0.05, 0.6); caw(1.75, 0.04, 0.7, 480)
# --- 2a (3.3-5.9) gnawing the remote like a corn cob
for k in range(12): gnaw(3.45 + 0.13 * k + 0.03 * rng.random(), 0.06)
# --- 2b (5.9-9.9) remote pushed into the toaster slot, lever wiggle
x = t(0.25); put(SFX, noise(0.25, 800, 5000) * np.sin(np.pi * x / 0.25), 6.8, 0.04); clunk(7.25, 0.08); clunk(8.4, 0.05)
# --- street (9.9-21) ambience + birds
x = t(DUR - 9.9); put(SFX, band(rng.standard_normal(len(x)), 40, 400), 9.9, 0.03); put(SFX, band(rng.standard_normal(len(x)), 500, 4000), 9.9, 0.006)
for k in range(14): chirp(rng.uniform(9.9, DUR - 0.3), 0.008, rng.uniform(-0.8, 0.8))
# --- 3 (9.9-12.4) crows take off with the loot, caws, foil rustle, the shopkeeper's polite wave
for i, t0 in enumerate((10.04, 10.33, 10.62)):
    caw(t0 - 0.05, 0.06, -0.3 + 0.3 * i, 500 + 40 * i); rustle(t0, 0.25, 0.04, 2500, 9000)
    for k in range(9): flap(t0 + 0.08 + k * 0.25, 0.045 * (1 - k / 12), -0.3 + 0.3 * i)
rustle(10.5, 0.4, 0.02, 600, 3500)
# --- 4 (12.4-16.3) raccoon: claw taps, lid clank, fridge pop + hum, door creak
for k in range(int(3.8 / 0.17)): tap(12.45 + k * 0.17 + 0.02 * rng.random(), 0.018)
clank(13.55, 0.08); clank(14.2, 0.1)
x = t(0.15); put(SFX, noise(0.15, 200, 3000) * np.exp(-x * 25), 14.75, 0.08); x = t(1.4); put(SFX, np.sin(2 * np.pi * 120 * x) * 0.4 * np.sin(np.pi * x / 1.4), 14.8, 0.02)
creak(15.65, 0.7, 0.06)
# --- 5 (16.3-21) the animals in charge: moo, snort, caws on the wire, a murmur from the queue
moo(17.2, 0.08); snort(18.6, 0.05); caw(19.3, 0.03, 0.5); caw(20.1, 0.025, 0.4, 470)
for k in range(10): step(16.4 + 0.45 * k, 0.012, 0.2)
# playful pizzicato bed (104 bpm)
bpm = 104; beat = 60 / bpm
def pluck(f, d=0.28):
    x = t(d); return np.exp(-x * 9) * (np.sin(2 * np.pi * f * x) + 0.35 * np.sin(4 * np.pi * f * x))
mel = [392, 440, 494, 587, 494, 440, 392, 330, 349, 392, 440, 523, 494, 392, 349, 330]
bass = [98, 131, 110, 147]
i = 0; tm = 0.0
while tm < DUR:
    if i % 4 != 3: put(MUS, pluck(mel[i % len(mel)]), tm, 0.035, 0.15 if i % 2 else -0.15)
    if i % 2 == 0: put(MUS, pluck(bass[(i // 4) % 4], 0.5) * 1.4, tm, 0.045)
    i += 1; tm += beat / 2
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, '..', 'scene12_animals_voice.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
v = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64); V = np.zeros((N, 2)); n = min(N, len(v)); V[:n] = v[:n]
venv = np.abs(V[:, 0]); k = int(0.15 * SR); venv = np.convolve(venv, np.ones(k) / k, 'same')
duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.25 + 1e-9), 0, 1)
mix = V * 1.0 + SFX * (1 - 0.35 * (1 - duck))[:, None] + MUS * duck[:, None]
mix[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))[:, None]
mix /= max(1.0, np.abs(mix).max() / 0.95)
with wave.open(OUTF, 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', OUTF, DUR)
