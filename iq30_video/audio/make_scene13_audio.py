#!/usr/bin/env python3
"""iq30 scene 13 audio (lights out): voice + synthesized SFX + light playful music bed (numpy only, nothing licensed).
usage: python3 make_scene10_audio.py DURATION_S OUT_WAV
SFX: daytime street (distant traffic, birds, air), cloth on the shrug and head scratch, a high-five slap on
"agrees", cafe murmur with cup and saucer clinks, waiter's steps, a phone slipping and landing face-down, a warm
handshake pat, the cap handed over, light warm music bed."""
import os, sys, subprocess, wave, json
import numpy as np
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
DUR = float(sys.argv[1]); OUTF = sys.argv[2]
N = int(SR * DUR); rng = np.random.default_rng(13)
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

def hum(at, d, f=60.0, g=0.03, die=0.0):
    """mains hum; die>0 = pitch + level fall over the last `die` s (power-down)."""
    x = t(d); env = np.ones_like(x)
    if die: k = x > d - die; env[k] = np.linspace(1, 0, k.sum())
    ph = 2 * np.pi * np.cumsum(f * (0.6 + 0.4 * env)) / SR
    put(SFX, (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)) * env * np.minimum(1, x / 0.05), at, g)
def click(at, g=0.12, pan=0.0):
    x = t(0.05); put(SFX, noise(0.05, 1500, 9000) * np.exp(-x * 160) + np.sin(2 * np.pi * 2500 * x) * np.exp(-x * 200) * 0.5, at, g, pan)
def blip(at, f=1200, g=0.02, pan=0.2): x = t(0.07); put(SFX, np.sin(2 * np.pi * f * x) * np.sin(np.pi * x / 0.07), at, g, pan)
def squish(at, g=0.06): x = t(0.18); put(SFX, noise(0.18, 200, 2000) * np.sin(np.pi * x / 0.18) ** 2, at, g)
def gasp(at, g=0.05, pan=0.0):
    x = t(0.45); put(SFX, noise(0.45, 600, 5000) * np.minimum(1, x / 0.08) * np.exp(-x * 4), at, g, pan)
def munch(at, g=0.06):
    for k in range(3): x = t(0.09); put(SFX, noise(0.09, 300, 4000) * np.exp(-x * 40), at + k * 0.16, g)
# 1a (0-1.3): banana bashing the desk keys (3 a second) + panel blips
for k in range(4): thump(0.12 + k * 0.33, 0.07); click(0.14 + k * 0.33, 0.05, -0.2)
for k in range(10): blip(rng.uniform(0, 1.3), rng.choice([900, 1200, 1500]), 0.012, rng.uniform(-0.5, 0.5))
hum(0.0, 1.3, 60, 0.012)
# 1b (1.3-2.2): water lapping at the tank wall, reel tick
x = t(0.9); put(SFX, band(rng.standard_normal(len(x)), 150, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * 1.3 * x) ** 2), 1.3, 0.05)
for k in range(5): click(1.45 + k * 0.08, 0.02, 0.3)
# 1c (2.2-3.6): distant jet whine outside the glass, the empty chair creaking as it spins, a donut bite
x = t(1.4); put(SFX, (band(rng.standard_normal(len(x)), 800, 4000) * 0.6 + np.sin(2 * np.pi * 2200 * x) * 0.15) * np.sin(np.pi * x / 1.4), 2.2, 0.035, -0.4)
for k in range(3): x = t(0.25); put(SFX, np.sin(2 * np.pi * (700 + 300 * x / 0.25) * x) * np.sin(np.pi * x / 0.25) * 0.5, 2.3 + k * 0.42, 0.012, 0.4)
munch(2.92, 0.06)
# 1d (3.6-6.5): blinking panel blips, head scratch
for k in range(22): blip(3.6 + rng.uniform(0, 2.9), rng.choice([800, 1000, 1300, 1600]), 0.01, rng.uniform(-0.6, 0.6))
for k in range(8): rustle(4.55 + 0.2 * k, 0.12, 0.02, 2000, 7000, 0.2)
hum(3.6, 2.9, 60, 0.012)
# 2 (6.5-9.6): street at dusk: lamps die far -> near, each with a flicker buzz and a clunk; electric hum fades
put(SFX, band(rng.standard_normal(int(3.1 * SR)), 40, 300), 6.5, 0.02)
LAMPS = sorted(6.85 + (42 - yy) / 70.0 * 2.15 for y in range(-24, 44, 9) for yy in (y, y + 4.5))
for i, tf in enumerate(LAMPS):
    gain = 0.02 + 0.05 * i / len(LAMPS); pan = 0.5 if i % 2 else -0.5
    for k in range(3): click(tf - 0.25 + k * 0.07, gain * 0.5, pan)
    clunk(tf, gain * 0.6)
hum(6.5, 9.1 - 6.5, 120, 0.02, die=0.5)
# 3 (9.6-11.2): the city's hum falls away with the sweep
hum(9.6, 1.4, 55, 0.04, die=1.1); whoosh(9.75, 1.1, 0.05)
# 4 (11.2-15.5): dark room: switch clicks (each flip), bread squishes, the magnifier rustle
T0 = (270 - 1) / FPS
for k in range(5):
    for ph in (1 / 6, 5 / 6):
        tc = T0 + k + ph
        if tc - T0 >= 10 / 24 and tc < 15.5: click(tc, 0.16, 0.25)
B0 = T0 + 6 / 24
for k in range(4): squish(B0 + (k + 0.5) / 0.9, 0.05)
rustle(11.4, 0.5, 0.02, 600, 4000, -0.3)
# 5 (15.5-20.5): wind on the hilltop, crowd gasp when the sun goes (~18.85), shimmer of the sky turning blue
x = t(5.0); put(SFX, band(rng.standard_normal(len(x)), 100, 1500) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.3 * x)), 15.5, 0.03)
for i in range(5): gasp(18.85 + 0.08 * i + 0.05, 0.05, -0.6 + 0.3 * i)
x = t(1.2); put(SFX, sum(np.sin(2 * np.pi * f * x) for f in (880, 1320, 1760)) * np.sin(np.pi * x / 1.2) * 0.3, 18.7, 0.02)
# calm, slightly mysterious music bed (slow minor plucks, darker as the lights die)
bpm = 80; beat = 60 / bpm
def pluck(f, d=0.5):
    x = t(d); return np.exp(-x * 5) * (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(4 * np.pi * f * x))
mel = [440, 523, 659, 523, 494, 587, 698, 587, 440, 523, 659, 784, 740, 659, 587, 494]
bass = [110, 87, 98, 82]
i = 0; tm = 0.0
while tm < DUR:
    lvl = 1.0 if tm < 6.5 else (0.7 if tm < 15.5 else 0.85)
    put(MUS, pluck(mel[i % len(mel)]), tm, 0.035 * lvl, 0.15 if i % 2 else -0.15)
    if i % 2 == 0: put(MUS, pluck(bass[(i // 4) % 4], 0.9) * 1.4, tm, 0.05 * lvl)
    i += 1; tm += beat / 2
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, '..', 'scene13_lights_voice.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
v = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64); V = np.zeros((N, 2)); n = min(N, len(v)); V[:n] = v[:n]
venv = np.abs(V[:, 0]); k = int(0.15 * SR); venv = np.convolve(venv, np.ones(k) / k, 'same')
duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.25 + 1e-9), 0, 1)
mix = V * 1.0 + SFX * (1 - 0.35 * (1 - duck))[:, None] + MUS * duck[:, None]
mix[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))[:, None]
mix /= max(1.0, np.abs(mix).max() / 0.95)
with wave.open(OUTF, 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', OUTF, DUR)
