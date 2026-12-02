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
