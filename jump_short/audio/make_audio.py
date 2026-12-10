#!/usr/bin/env python3
"""jump_short audio: the owner's voice + synthesized SFX (numpy only, nothing licensed) + a light curious bed.
Times = Whisper word times (jump_words.json) and the beat frames of scripts/shots_j.py.
usage: python3 make_audio.py LOOK [duration_s]   LOOK = clean | ps1 (PS1 voice crunch, as on harvestmen) -> jump_mix_LOOK.wav"""
import os, sys, subprocess, wave, json
import numpy as np
SR = 48000; FPS = 24
HERE = os.path.dirname(os.path.abspath(__file__)); VID = os.path.join(HERE, '..')
LOOK = sys.argv[1] if len(sys.argv) > 1 else 'clean'
W = json.load(open(os.path.join(VID, 'jump_words.json')))
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else W[-1][1] + 0.85
N = int(SR * DUR); rng = np.random.default_rng(7)
def w(tag, k=0):
    hits = [x for x in W if x[2].strip(".,'?!").lower() == tag]; return hits[k][0]
def fr(tt): return int(round(tt * FPS)) + 1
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
def glide(f0, f1, d):
    tt = t(d); f = f0 * (f1 / f0) ** (tt / d); return np.sin(2 * np.pi * np.cumsum(f) / SR)
SFX = np.zeros((N, 2)); MUS = np.zeros((N, 2))
def put(buf, x, at, gain=1.0, pan=0.0):
    i = int(at * SR); x = x[:max(0, N - i)]
    if i >= N or len(x) == 0: return
    buf[i:i + len(x), 0] += x * gain * (1 - max(0, pan)); buf[i:i + len(x), 1] += x * gain * (1 + min(0, pan))
def whoosh(d, lo=300, hi=3000): n = int(d * SR); return fade(band(rng.standard_normal(n), lo, hi) * np.sin(np.linspace(0, np.pi, n)) ** 2, 0.02, 0.08)
def click(f0=2400, d=0.02):
    tt = t(d); return np.sin(2 * np.pi * f0 * tt) * np.exp(-tt * 260) + band(rng.standard_normal(len(tt)), 1500, 9000) * np.exp(-tt * 300) * 0.5

# beats (same as shots_j.py)
F_TAKEOFF = fr(1.30); T_OFF = ft(F_TAKEOFF); T_LAND = T_OFF + 0.62
def thud(d=0.35, f0=70):
    tt = t(d); return fade(np.sin(2 * np.pi * np.cumsum(f0 * (1 - 0.4 * tt / d)) / SR) * np.exp(-tt * 14) + band(rng.standard_normal(len(tt)), 60, 900) * np.exp(-tt * 30) * 0.6, 0.001, 0.05)
# street ambience (only while in the street: 0-2.7 s and from 13.8 s)
amb = band(rng.standard_normal(N), 100, 2500) * 0.010; env = np.zeros(N)
env[:int(2.8 * SR)] = 1; env[int(13.9 * SR):] = 1; env = np.convolve(env, np.ones(int(0.3 * SR)) / int(0.3 * SR), 'same')
SFX[:, 0] += amb * env; SFX[:, 1] += np.roll(amb, 700) * env
# crowd crouch: shuffling feet; then many push-offs (spread a few ms) + a big landing thud
for k in range(10): put(SFX, whoosh(0.08, 800, 5000), 0.15 + 0.05 * k, 0.04, -0.6 + 0.12 * k)
# camera: crane up over the crowd, then the dive to the ground
put(SFX, whoosh(0.45, 400, 4000), 0.18, 0.10, 0.3); put(SFX, whoosh(0.5, 250, 2500), ft(22) - 0.05, 0.13, -0.3)
# the push-off (everyone at once: many soft thumps a few ms apart), then the slow-motion rise: a deep slowed whoom
for k in range(14): put(SFX, thud(0.22, 95 + 4 * k), T_OFF + rng.uniform(-0.04, 0.04), 0.08, rng.uniform(-0.6, 0.6))
put(SFX, thud(0.45, 60), T_OFF, 0.28)
put(SFX, band(rng.standard_normal(int(1.1 * SR)), 60, 400) * np.sin(np.linspace(0, np.pi, int(1.1 * SR))) ** 2, T_OFF + 0.05, 0.22)
# crane into the sky, into space: rising whoosh + space hush
put(SFX, whoosh(1.0, 300, 3500), 1.95, 0.12)
hush = band(rng.standard_normal(N), 40, 300) * 0.02; senv = np.zeros(N); senv[int(2.6 * SR):int(13.9 * SR)] = 1
senv = np.convolve(senv, np.ones(int(0.4 * SR)) / int(0.4 * SR), 'same'); SFX[:, 0] += hush * senv; SFX[:, 1] += np.roll(hush, 400) * senv
# dive into the surface; atom shimmer; the grid's tiny nudge
put(SFX, whoosh(0.8, 400, 4500), w('less') - 0.1, 0.12)
put(SFX, fade(glide(1500, 3200, 0.5) * np.exp(-t(0.5) * 5), 0.01, 0.1), w('than') + 0.4, 0.05)
put(SFX, click(3800, 0.015), w('atom') + 0.05, 0.10)
# people pile: pitter-patter of tiny landings, the beam creaks down on "weigh"
tp = w('all')
for k in range(60): put(SFX, click(rng.uniform(600, 1300), 0.02), tp + 1.35 * (k / 60) ** 1.1 + 0.25, 0.05, rng.uniform(-0.5, 0.2))
def creak(d=0.8):
    tt = t(d); f = 160 + 40 * np.sin(2 * np.pi * 3 * tt); x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * tt))
    return fade(band(x, 200, 2000) * np.sin(np.pi * tt / d), 0.03, 0.1)
put(SFX, creak(), w('weigh'), 0.06)
# Earth falls (falling whistle), SLAM, the pile flung (whoosh)
put(SFX, fade(glide(1800, 500, 0.55) * 0.5, 0.05, 0.05), w('earth', 1) - 0.25, 0.05)
put(SFX, thud(0.9, 42), w('weighs'), 0.6); put(SFX, thud(0.4, 120), w('weighs') + 0.01, 0.25)
put(SFX, whoosh(0.9, 500, 5000), w('weighs') + 0.08, 0.14)
# back to the street; tiny "so yeah" shrug (cloth flick)
put(SFX, whoosh(0.9, 250, 2500), 13.65, 0.10)
put(SFX, whoosh(0.18, 1500, 6000), w('so') + 0.1, 0.06)
# curious bed: soft marimba-ish plucks, 100 bpm, low
bpm = 100; beat = 60 / bpm
def pluck(f, d=0.35):
    tt = t(d); return np.exp(-tt * 9) * (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * 4 * f * tt) * np.exp(-tt * 30))
mel = [523, 659, 587, 784, 659, 523, 587, 494]; bass = [131, 131, 147, 123]
tm = 0.0; i = 0
while tm < DUR:
    put(MUS, pluck(mel[i % 8]), tm, 0.035, 0.25 * (-1) ** i)
    if i % 2 == 0: put(MUS, pluck(bass[(i // 8) % 4], 0.5), tm, 0.06)
    i += 1; tm += beat / 2
def load_voice():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'voice.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64); out = np.zeros((N, 2)); n = min(N, len(v)); out[:n] = v[:n]; return out
def ps1_voice(V, rate=12000, bits=8):
    """same PS1 voice treatment the owner picked on harvestmen: band EQ, sample-and-hold to 12 kHz, 8-bit, soft clip, short room echo"""
    out = np.zeros_like(V); n = len(V); idx = np.minimum((np.floor(np.arange(n) * rate / SR) * SR / rate).astype(int), n - 1); q = 2 ** (bits - 1) - 1
    for c in range(V.shape[1]):
        x = band(V[:, c], 200, 3900); x = x / (np.abs(x).max() + 1e-9); x = x[idx]; x = np.round(x * q) / q; x = np.tanh(2.0 * x) / np.tanh(2.0)
        wet = np.zeros_like(x)
        for dms, g in ((47, 0.19), (83, 0.13), (131, 0.085), (197, 0.05)):
            d = int(dms * SR / 1000); wet[d:] += x[:-d] * g
        out[:, c] = band(x + wet, 110, 6800)
    return out * ((np.sqrt(np.mean(V ** 2)) + 1e-12) / (np.sqrt(np.mean(out ** 2)) + 1e-12))
V = load_voice()
if LOOK == 'ps1': V = ps1_voice(V)
venv = np.abs(V[:, 0]); k = int(0.15 * SR); venv = np.convolve(venv, np.ones(k) / k, 'same')
duck = 1 - 0.5 * np.clip(venv / (venv.max() * 0.25 + 1e-9), 0, 1)
mix = V * 2.8 + SFX + MUS * duck[:, None]
mix[-int(0.35 * SR):] *= np.linspace(1, 0, int(0.35 * SR))[:, None]
mix /= max(1.0, np.abs(mix).max() / 0.95)
out = os.path.join(HERE, f'jump_mix_{LOOK}.wav')
with wave.open(out, 'w') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((mix * 32767).astype('<i2').tobytes())
def rms(x): return float(np.sqrt(np.mean(x ** 2)) + 1e-12)
print('wrote', out, round(DUR, 3), 's | RMS voice', round(rms(V * 2.8), 4), 'sfx', round(rms(SFX), 4), 'music', round(rms(MUS * duck[:, None]), 4))
