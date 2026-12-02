#!/usr/bin/env python3
"""iq30 scenes 3-4 audio: voice + synthesized SFX + light playful music bed (numpy only, nothing licensed).
usage: python3 make_scene34_audio.py DURATION_S DRIVE_INFO_JSON OUT_WAV
SFX so far (shots 1-3): his engine (idle -> pulling out -> cruising), each oncoming car passing (doppler whoosh +
engine), honks from the swerving cars, tyre squeal on two swerves, distant city traffic bed."""
import os, sys, subprocess, wave, json
import numpy as np
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
DUR = float(sys.argv[1]); INFO = json.load(open(sys.argv[2])); OUTF = sys.argv[3]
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

# his engine: rumble whose rpm follows the speed (0 -> 7.5 m/s between 0.7 and 3.0 s)
tt = np.arange(N) / SR
spd = np.clip((tt - 0.7) / 2.3, 0, 1); spd = spd * spd * (3 - 2 * spd)
f0 = 38 + 42 * spd + 6 * np.sin(2 * np.pi * 0.7 * tt)
ph = 2 * np.pi * np.cumsum(f0) / SR
eng = np.sign(np.sin(ph)) * 0.35 + np.sin(2 * ph) * 0.4 + np.sin(0.5 * ph) * 0.3
eng = band(eng + rng.standard_normal(N) * 0.15, 30, 900)
end_drive = ft(INFO.get('END', 230))
env = np.clip((end_drive + 0.3 - tt) / 0.3, 0, 1) * (0.55 + 0.45 * spd)
put(SFX, eng * env, 0.0, 0.10)
# passing cars: a doppler whoosh (filtered noise swelling and falling) + their own engine pitch dropping
for k, (pf, side) in enumerate(INFO['passes']):
    tp = ft(pf); d = 1.6; x = t(d); u = (x - d / 2) / 0.35
    sw = np.exp(-u ** 2) ; nz = band(rng.standard_normal(len(x)), 150, 3500) * sw
    fe = 70 * np.where(x < d / 2, 1.12, 0.88); ph2 = 2 * np.pi * np.cumsum(fe) / SR
    e2 = band(np.sign(np.sin(ph2)) * 0.5 + np.sin(2 * ph2) * 0.3, 40, 1200) * sw
    put(SFX, nz * 0.5 + e2 * 0.6, tp - d / 2, 0.13, -0.55 * side)
    if k in (1, 3, 6, 8):                                  # honk: two-tone car horn
        hd = 0.38 if k % 2 else 0.22; x = t(hd)
        horn = band(np.sign(np.sin(2 * np.pi * 415 * x)) + np.sign(np.sin(2 * np.pi * 523 * x)), 200, 3000)
        put(SFX, fade(horn, 0.01, 0.05), tp - 0.45, 0.06, -0.4 * side)
    if k in (2, 5):                                        # tyre squeal on the hardest swerves
        x = t(0.45); sq = np.sin(2 * np.pi * (1900 + 300 * np.sin(2 * np.pi * 9 * x)) * x) * np.sin(np.pi * x / 0.45)
        put(SFX, band(sq + rng.standard_normal(len(x)) * 0.3, 900, 5000), tp - 0.6, 0.035, -0.5 * side)
# ---- shots 4-12 (times from the plan / Whisper) ----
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
if DUR > 10:
    hiss(9.55, 2.9, 0.035)                                       # 4a: steam hissing from the wrecks
    screech(12.75, 0.55, 0.09, -0.4); smash(13.3, 0.55, -0.2)    # 4b: T-bone
    x = t(1.2); put(SFX, band(rng.standard_normal(len(x)), 600, 4000) * np.exp(-x * 2.5) * (0.6 + 0.4 * np.sin(2 * np.pi * 6 * x)), 13.35, 0.06)  # spin-out tyre scrub
    screech(14.0, 0.4, 0.08, 0.3); smash(14.4, 0.6, 0.2)        # rear-end slam
    x = t(1.3); put(SFX, noise(1.3, 300, 4000) * np.exp(-x * 2.2) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 9 * x))), 14.45, 0.07, 0.3)   # bumper skidding
    hiss(14.6, 1.9, 0.04)
    for k in range(5): step(15.45 + 0.42 * k, 0.04)
    for k in range(5): step(16.55 + 0.5 * k, 0.035, 0.3)        # 5: pedestrian; sidewalk car engine
    x = t(2.1); ph = 2 * np.pi * np.cumsum(np.full(len(x), 45.0)) / SR; put(SFX, band(np.sign(np.sin(ph)) + rng.standard_normal(len(x)) * 0.2, 30, 800) * 0.6, 16.5, 0.08)
    for k, tp in enumerate((19.4, 20.3, 21.4, 22.2)):          # 6: highway cars swerving past, honks
        x = t(1.4); u = (x - 0.7) / 0.3; put(SFX, noise(1.4, 150, 3500) * np.exp(-u ** 2), tp - 0.7, 0.12, 0.5 if k % 2 else -0.5)
        if k % 2 == 0:
            x = t(0.3); put(SFX, fade(band(np.sign(np.sin(2 * np.pi * 415 * x)) + np.sign(np.sin(2 * np.pi * 523 * x)), 200, 3000), 0.01, 0.05), tp - 0.5, 0.05)
    for k in range(6): step(18.7 + 0.45 * k, 0.03)
    for k in range(10): step(22.7 + 0.8 * k + 0.2 * (k % 3), 0.025)   # 7a: shuffling, impatient feet
    x = t(1.0); put(SFX, np.sin(2 * np.pi * 70 * x) * 0.3 * np.sin(np.pi * x), 25.9, 0.05)   # soft time-passing swell
    for k in range(7): step(28.8 + 0.55 * k, 0.025)              # 8: sneaking steps
    clunk(30.95, 0.08)                                           # fuel flap
    for k in range(6): beep(31.9 + 0.66 * k, 880, 0.15, 0.06); beep(32.23 + 0.66 * k, 660, 0.12, 0.04)   # hazard tick-tock
    for k in range(5): step(32.3 + 0.28 * k, 0.05)              # runs off
    clunk(34.25, 0.25); glass(34.27, 0.12)                       # 9: bank doors burst open
    for k in range(9): step(34.35 + 0.3 * k, 0.05)
    for k, tb in enumerate((36.55, 36.85, 37.05, 37.2)): bounce(tb, 0.07 * (0.8 ** k))   # toilet roll bounces
    for k in range(3): step(37.45 + 0.25 * k, 0.05)
    whoosh(38.2, 0.4, 0.18)                                      # 10a: lunge whoosh, cut before contact
    x = t(2.4); put(SFX, noise(2.4, 1500, 6000) * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * x)) * 0.5, 38.6, 0.04)   # 10b: stretcher wheels
    for k in range(8): step(38.65 + 0.3 * k, 0.045)
    clunk(42.2, 0.35); clunk(42.27, 0.25)                        # ambulance doors slam
    x = t(0.6); put(SFX, noise(0.6, 2000, 6000) * np.exp(-x * 6), 46.45, 0.05)   # 11: straw rustle
    x = t(1.5); put(SFX, noise(1.5, 200, 1200) * 0.4 * np.sin(np.pi * x / 1.5), 47.4, 0.04)   # 12: soft wind through the grass
# distant city traffic bed
bed = band(rng.standard_normal(N), 60, 700); put(SFX, bed * np.clip(tt / 0.5, 0, 1), 0.0, 0.03)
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
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, '..', 'scene3_4_voice.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
v = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64); V = np.zeros((N, 2)); n = min(N, len(v)); V[:n] = v[:n]
venv = np.abs(V[:, 0]); k = int(0.15 * SR); venv = np.convolve(venv, np.ones(k) / k, 'same')
duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.25 + 1e-9), 0, 1)
mix = V * 1.0 + SFX * (1 - 0.35 * (1 - duck))[:, None] + MUS * duck[:, None]
mix[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))[:, None]
mix /= max(1.0, np.abs(mix).max() / 0.95)
with wave.open(OUTF, 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', OUTF, DUR)
