#!/usr/bin/env python3
"""iq30 scene 2B audio: voice + synthesized SFX + light playful music bed (numpy only, nothing licensed).
usage: python3 make_scene2b_audio.py [duration_s] -> scene2b_mix.wav (48 kHz stereo)"""
import os, sys, subprocess, wave, json
import numpy as np
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 13.40
N = int(SR * DUR)
rng = np.random.default_rng(11)

def load_voice():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, '..', 'scene2b_iq_voice.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64); out = np.zeros((N, 2)); n = min(N, len(v)); out[:n] = v[:n]; return out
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
    i = int(at * SR); x = x[:max(0, N - i)]
    if i >= N or len(x) == 0: return
    buf[i:i + len(x), 0] += x * gain * (1 - pan) / 1.0 if pan > 0 else x * gain
    buf[i:i + len(x), 1] += x * gain * (1 + pan) / 1.0 if pan < 0 else x * gain

# --- shot 1 (0-3.6): brushing, whoosh out of the window, city ambience, lamp-post clang, hose spray ---
nz = rng.standard_normal(int(0.9 * SR)); put(SFX, fade(band(nz, 700, 3800) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t(0.9))), 0.05, 0.2), 0.0, 0.035)  # brushing
nz = rng.standard_normal(int(1.1 * SR)); env = np.sin(np.linspace(0, np.pi, len(nz))) ** 2
put(SFX, band(nz, 200, 2500) * env, 0.35, 0.25)                                   # whoosh out of the window
def ambience(d):
    nz = rng.standard_normal(int(d * SR)); hum = band(nz, 60, 500) * 0.8 + band(rng.standard_normal(int(d * SR)), 900, 3000) * 0.15
    return fade(hum, 0.4, 0.3)
put(SFX, ambience(3.6 - 0.8), 0.8, 0.10)                                           # city
put(SFX, ambience(13.4 - 8.3), 8.3, 0.11)
nz = rng.standard_normal(int(2.6 * SR)); put(SFX, fade(band(nz, 2500, 9000), 0.3, 0.1), 1.0, 0.03)   # hose spray hiss
def clang(f0=420, d=0.9):
    tt = t(d); return sum(np.exp(-tt * (4 + k)) * np.sin(2 * np.pi * f0 * r * tt) / (k + 1) for k, r in enumerate((1.0, 2.76, 5.4, 8.9)))
put(SFX, clang(), 2.55, 0.10)                                                     # head meets the lamp post
def car_pass(d, f=55):
    tt = t(d); eng = np.sign(np.sin(2 * np.pi * f * tt + 0.3 * np.sin(2 * np.pi * 3 * tt))) * 0.5 + band(rng.standard_normal(len(tt)), 100, 1200)
    return band(eng, 40, 1600) * np.sin(np.linspace(0, np.pi, len(tt))) ** 2
put(SFX, car_pass(3.0), 0.6, 0.05, 0.4)
# --- shot 2 (3.6-5.8): TV static hum, falling "wah-wah" beep as the graph crashes on "70", a blip when the red 30 pops ---
tt = t(2.2); hum = 0.5 * np.sin(2 * np.pi * 60 * tt) + 0.25 * np.sin(2 * np.pi * 120 * tt) + 0.35 * band(rng.standard_normal(len(tt)), 3000, 9000)
put(SFX, fade(hum, 0.05, 0.1), 3.60, 0.05)
for k, (t0, f0) in enumerate(((4.06, 660), (4.30, 560), (4.54, 470))):
    d = 0.42 if k < 2 else 0.7; tk = t(d); f = f0 * np.exp(-tk * (0.6 if k < 2 else 1.4)) * (1 + 0.03 * np.sin(2 * np.pi * 6 * tk))
    ph = 2 * np.pi * np.cumsum(f) / SR; sq = np.sign(np.sin(ph)) * 0.5 + np.sin(ph) * 0.5
    put(SFX, fade(band(sq, 150, 4000), 0.01, 0.08), t0, 0.10)
tk = t(0.12); put(SFX, fade(np.sign(np.sin(2 * np.pi * 1320 * tk)) * 0.5, 0.003, 0.03), 4.70, 0.06)
# --- shot 3 (5.8-8.2): footsteps, door-frame bonk, little grunt-less bounce ---
def step():
    tk = t(0.12); return np.exp(-tk * 45) * band(rng.standard_normal(len(tk)), 80, 1800)
for ts in (5.88, 6.30): put(SFX, step(), ts, 0.22)
tk = t(0.35); bonk = np.exp(-tk * 18) * (np.sin(2 * np.pi * 150 * tk) + 0.5 * np.sin(2 * np.pi * 310 * tk)) + np.exp(-tk * 60) * band(rng.standard_normal(len(tk)), 200, 3000) * 0.6
put(SFX, bonk, 6.62, 0.45)
# --- shot 4 (8.2-13.4): front door opens, car rolling along the sidewalk, footsteps ---
tk = t(0.12); put(SFX, np.exp(-tk * 50) * band(rng.standard_normal(len(tk)), 300, 4000), 8.36, 0.25)   # latch
tk = t(0.7); f = 180 + 90 * np.sin(np.linspace(0, 3, len(tk))); ph = 2 * np.pi * np.cumsum(f) / SR
put(SFX, fade(band(np.sign(np.sin(ph)) * 0.3, 150, 2500), 0.05, 0.2), 8.45, 0.06)                     # hinge creak
put(SFX, car_pass(4.2, 48), 8.6, 0.12, -0.3)
for k in range(9): put(SFX, step(), 9.0 + k * 0.5, 0.05)
# light playful music bed: plucky pentatonic melody + soft bass, 112 bpm
bpm = 112; beat = 60 / bpm
def pluck(f, d=0.28):
    tt = t(d); return np.exp(-tt * 9) * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt))
mel = [523, 587, 659, 784, 659, 587, 523, 440, 523, 659, 784, 880, 784, 659, 587, 659]
bass = [131, 131, 165, 196]
i = 0; tm = 0.0
while tm < DUR:
    put(MUS, pluck(mel[i % len(mel)]), tm, 0.05, 0.15 if i % 2 else -0.15)
    if i % 2 == 0: put(MUS, pluck(bass[(i // 4) % 4], 0.5) * 1.4, tm, 0.06)
    i += 1; tm += beat / 2
V = load_voice()
# duck music under the voice
venv = np.abs(V[:, 0]); k = int(0.15 * SR); venv = np.convolve(venv, np.ones(k) / k, 'same')
duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.25 + 1e-9), 0, 1)
mix = V * 1.0 + SFX + MUS * duck[:, None]
# fade out the last 0.4 s, normalize so the voice stays loudest
mix[-int(0.4 * SR):] *= np.linspace(1, 0, int(0.4 * SR))[:, None]
mix /= max(1.0, np.abs(mix).max() / 0.95)
out = os.path.join(HERE, 'scene2b_mix.wav')
with wave.open(out, 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', out, DUR)
