#!/usr/bin/env python3
"""iq30 scene 5 (hospital) audio: voice + synthesized SFX + light playful music bed (numpy only, nothing licensed).
usage: python3 make_scene2_audio.py [duration_s] -> scene2_mix.wav (48 kHz stereo)"""
import os, sys, subprocess, wave, json
import numpy as np
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 16.917
N = int(SR * DUR)
rng = np.random.default_rng(11)

def load_voice():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, '..', 'scene5_hospital_voice.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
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


def noise(d): return rng.standard_normal(int(d * SR))
def tone(f, d, dec=0.0):
    tt = t(d); return np.sin(2 * np.pi * f * tt) * (np.exp(-tt * dec) if dec else 1)
# shot 1 (0-3.3): street ambience - soft traffic rumble + air
amb = band(noise(3.3), 60, 900) * 0.5 + band(noise(3.3), 1500, 6000) * 0.08
put(SFX, fade(amb, 0.05, 0.02), 0.0, 0.10)
# OR (3.3-8.84): heart monitor beeps (1 kHz, 80 ms); the patient's heart races once the surgeon can't decide
tb = 3.38
while tb < 8.84:
    put(SFX, fade(tone(1000, 0.08), 0.003, 0.02), tb, 0.10)
    tb += 0.8 if tb < 6.4 else 0.42
put(SFX, fade(band(noise(8.84 - 3.3), 80, 400), 0.02, 0.02), 3.3, 0.03)       # room hum
# surgeon raises the fork and banana
put(SFX, fade(band(noise(0.25), 400, 3000) * np.sin(np.linspace(0, np.pi, int(0.25 * SR))), 0.01, 0.05), 4.15, 0.08)
put(SFX, fade(tone(3200, 0.12, 30) + np.pad(tone(4100, 0.1, 35), (0, 960)), 0.001, 0.03), 4.45, 0.05)   # little steel 'ting' of the fork
# ward (8.84-11.76): slow monitor beep, cast gauze wrapping rustle, squeaky shoe
tb = 9.0
while tb < 11.76: put(SFX, fade(tone(880, 0.07), 0.003, 0.02), tb, 0.05); tb += 1.0
for k in range(7):
    tw = 9.05 + k * 0.25; nz = band(noise(0.22), 900, 7000) * np.sin(np.linspace(0, np.pi, int(0.22 * SR))) ** 2
    put(SFX, nz, tw, 0.07, 0.2)
tt = t(0.18); sq = np.sin(2 * np.pi * (1800 + 900 * tt / 0.18) * tt) * np.sin(np.linspace(0, np.pi, len(tt)))
put(SFX, sq, 8.95, 0.035)
# exit (11.76-16.92): automatic doors sliding shut behind them, outdoor air, lollipop crinkle, pats, crutch thuds
amb = band(noise(16.92 - 11.76), 60, 900) * 0.5 + band(noise(16.92 - 11.76), 1500, 6000) * 0.08
put(SFX, fade(amb, 0.05, 0.3), 11.76, 0.09)
dr = band(noise(0.9), 150, 1800) * np.sin(np.linspace(0, np.pi, int(0.9 * SR)))
put(SFX, dr, 11.8, 0.12); put(SFX, fade(tone(90, 0.12, 25), 0.002, 0.05), 12.68, 0.15)
for k in range(6):
    put(SFX, band(noise(0.05), 2000, 9000) * np.exp(-t(0.05) * 60), 14.2 + k * 0.045, 0.12)
for tp in (15.18, 15.36):
    put(SFX, fade(band(noise(0.06), 200, 1500) * np.exp(-t(0.06) * 50), 0.001, 0.02), tp, 0.18)
tt = t(0.18); sq = np.sin(2 * np.pi * (2100 - 700 * tt / 0.18) * tt) * np.sin(np.linspace(0, np.pi, len(tt)))
put(SFX, sq, 12.2, 0.03)
tc = 15.75
while tc < 16.9:
    put(SFX, fade(tone(70, 0.1, 30) + band(noise(0.1), 300, 2500) * np.exp(-t(0.1) * 40) * 0.6, 0.001, 0.03), tc, 0.22)
    tc += 0.52
# light playful music bed: plucky pentatonic melody + soft bass, 104 bpm
bpm = 104; beat = 60 / bpm
def pluck(f, d=0.28):
    tt = t(d); return np.exp(-tt * 9) * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt))
mel = [587, 659, 784, 880, 784, 659, 587, 494, 587, 784, 880, 988, 880, 784, 659, 784]
bass = [147, 147, 196, 220]
i = 0; tm = 0.0
while tm < DUR:
    put(MUS, pluck(mel[i % len(mel)]), tm, 0.045, 0.15 if i % 2 else -0.15)
    if i % 2 == 0: put(MUS, pluck(bass[(i // 4) % 4], 0.5) * 1.4, tm, 0.055)
    i += 1; tm += beat / 2
V = load_voice()
venv = np.abs(V[:, 0]); k = int(0.15 * SR); venv = np.convolve(venv, np.ones(k) / k, 'same')
duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.25 + 1e-9), 0, 1)
mix = V * 1.0 + SFX + MUS * duck[:, None]
mix[-int(0.4 * SR):] *= np.linspace(1, 0, int(0.4 * SR))[:, None]
mix /= max(1.0, np.abs(mix).max() / 0.95)
out = os.path.join(HERE, 'scene5_mix.wav')
with wave.open(out, 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', out, DUR)
