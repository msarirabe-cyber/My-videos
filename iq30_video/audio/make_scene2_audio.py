#!/usr/bin/env python3
"""iq30 scene 2 audio: voice + synthesized SFX + light playful music bed (numpy only, nothing licensed).
usage: python3 make_scene2_audio.py [duration_s] -> scene2_mix.wav (48 kHz stereo)"""
import os, sys, subprocess, wave, json
import numpy as np
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 20.5
N = int(SR * DUR)
rng = np.random.default_rng(11)
info = json.load(open(os.path.join(HERE, 'bedroom_info.json'))) if os.path.exists(os.path.join(HERE, 'bedroom_info.json')) else {'release_frame': 128}
REL = (info['release_frame'] - 1) / 24.0

def load_voice():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, '..', 'scene2_alarm_voice.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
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

# electric alarm: 4 quick beeps per 0.5 s bar (2.7 kHz square-ish), from 2.06 s until it falls away
def beep(d=0.07, f=2700):
    tt = t(d); return fade(np.sign(np.sin(2 * np.pi * f * tt)) * 0.6 + np.sin(2 * np.pi * f * tt) * 0.4, 0.003, 0.01)
start, stop = 2.06, REL + 1.3
k = 0; tb = start
while tb < stop:
    for j in range(4):
        ts = tb + j * 0.09
        if ts >= stop: break
        dist = 1.0 if ts < REL else max(0.05, 1 / (1 + 3.5 * (ts - REL)))          # falls away after the throw
        put(SFX, band(beep(), 300, 9000 * (1 if ts < REL else 0.5)), ts, 0.16 * dist)
    tb += 0.5
# buzz / vibration on the nightstand wood (until he grabs it - the cut at 4.9)
tt = t(4.9 - 2.06); buzz = np.sign(np.sin(2 * np.pi * 118 * tt)) * (0.5 + 0.5 * (np.sin(2 * np.pi * 2 * tt) > 0))
put(SFX, fade(band(buzz, 80, 900), 0.02, 0.02), 2.06, 0.05)
# bed rustle as he jolts up
nz = rng.standard_normal(int(0.75 * SR)); env = np.sin(np.linspace(0, np.pi, len(nz))) ** 1.5
put(SFX, band(nz, 400, 3500) * env, 2.95, 0.10)
# throw: whoosh past the window
nz = rng.standard_normal(int(0.45 * SR)); env = np.sin(np.linspace(0, np.pi, len(nz))) ** 2
sweep = band(nz, 250, 2200) * env
put(SFX, sweep, REL - 0.08, 0.22)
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
out = os.path.join(HERE, 'scene2_mix.wav')
with wave.open(out, 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', out, DUR, 's; release', REL)
