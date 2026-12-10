#!/usr/bin/env python3
"""pigeon_short audio: the owner's voice + synthesized SFX (numpy only, nothing licensed) + a light curious bed.
Times = Whisper word times (pigeon_words.json) and the beat frames of scripts/shots_p.py.
usage: python3 make_audio.py LOOK [duration_s]   LOOK = clean | ps1 (PS1 voice crunch, as on harvestmen) -> pigeon_mix_LOOK.wav"""
import os, sys, subprocess, wave, json
import numpy as np
SR = 48000; FPS = 24
HERE = os.path.dirname(os.path.abspath(__file__)); VID = os.path.join(HERE, '..')
LOOK = sys.argv[1] if len(sys.argv) > 1 else 'clean'
W = json.load(open(os.path.join(VID, 'pigeon_words.json')))
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else W[-1][1] + 0.85
N = int(SR * DUR); rng = np.random.default_rng(7)
def w(tag, k=0):
    hits = [x for x in W if x[2].strip(".,'").lower() == tag]; return hits[k][0]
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

# beats (same as shots_p.py)
F_PICT = fr(w('pictures')); F_VIDEO2 = fr(w('video', 1)); F_24 = fr(w('24'))
IN0, OUT0 = 96, 160
# room tone: quiet night room + the old TV's faint high whine and hum (only while we are in the room)
n_ = rng.standard_normal(N); tone = band(n_, 80, 1200) * 0.006 + 0.0025 * np.sin(2 * np.pi * 60 * np.arange(N) / SR) + 0.0012 * np.sin(2 * np.pi * 7800 * np.arange(N) / SR)
room = np.ones(N); i0, i1 = int(ft(IN0 + 2) * SR), int(ft(OUT0 + 2) * SR); room[i0:i1] = 0.25
SFX[:, 0] += tone * room; SFX[:, 1] += np.roll(tone, 900) * room
# the TV programme's ball bouncing (soft rubber bounces, quieter in the room, louder inside the TV world)
sys.path.insert(0, os.path.join(VID, 'scripts'))
def play_frames(f):
    start = 9.0
    if f < F_PICT: return start + (f - 1)
    if f < F_VIDEO2: return start + (F_PICT - 1)
    return start + (F_PICT - 1) + (f - F_VIDEO2)
def tv_t(f):
    q = play_frames(f) % 46; i = q if q <= 23 else 46 - q; return i / 23
def zb(f): return abs(np.sin(tv_t(f) * 3 * np.pi))
for f in range(2, int(DUR * FPS)):
    if F_PICT <= f < F_VIDEO2 + 1 or f >= fr(w('video', 2)): continue
    if zb(f) < 0.2 and zb(f) <= zb(f - 1) and zb(f) < zb(f + 1):       # ground contact = local minimum of the bounce
        inside = IN0 + 2 <= f <= OUT0 + 2
        tt = t(0.09); bnc = np.sin(2 * np.pi * (190 - 70 * tt / 0.09) * tt) * np.exp(-tt * 40)
        put(SFX, fade(bnc, 0.001, 0.02), ft(f), 0.22 if inside else 0.05, 0.0 if inside else -0.2)
# opening: soft whoosh as the camera pulls back from the eye; a curious pigeon "coo" (short, synthesized)
put(SFX, whoosh(0.7), 0.02, 0.08)
def coo(d=0.55):
    tt = t(d); f = 260 + 60 * np.sin(np.pi * tt / d) - 40 * tt / d
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * np.sin(2 * np.pi * 18 * tt)); return fade(band(x, 150, 1400) * np.sin(np.pi * tt / d) ** 1.5, 0.02, 0.05)
put(SFX, coo(), ft(F_PICT + 2), 0.10, 0.2)
# "pictures": the picture freezes - a soft camera-shutter click
put(SFX, click(1800, 0.03), ft(F_PICT), 0.22); put(SFX, fade(band(rng.standard_normal(int(0.05 * SR)), 2000, 9000) * np.exp(-t(0.05) * 70), 0.001, 0.01), ft(F_PICT) + 0.04, 0.10)
# push into the TV: rising whoosh + a little glassy shimmer at the dissolve
put(SFX, whoosh(0.9, 400, 4000), ft(IN0 - 16), 0.10)
put(SFX, fade(glide(1200, 2600, 0.35) * np.exp(-t(0.35) * 6), 0.01, 0.08), ft(IN0), 0.05)
# 24 prints pop up in one second: 24 projector-like ticks, one per frame
for k in range(24): put(SFX, click(2200 + 25 * k, 0.018), ft(F_24 + k), 0.12, -0.5 + k / 23)
# the slide along the prints, then pull back out of the TV
put(SFX, whoosh(0.8, 250, 2200), ft(F_24 + 14), 0.06)
put(SFX, whoosh(0.9, 300, 2600), ft(OUT0 - 6), 0.08)
put(SFX, fade(glide(2600, 1200, 0.35) * np.exp(-t(0.35) * 6), 0.01, 0.08), ft(OUT0 + 2), 0.04)
# shot 6: glide down + dive in on its eye (soft whoosh), the eye blink (tiny wet tick)
put(SFX, whoosh(1.1, 250, 2500), ft(218), 0.08); put(SFX, click(3200, 0.012), ft(252), 0.05)
# shot 7: pull back; two quick head bobs (short feathery flicks)
put(SFX, whoosh(0.8, 300, 2800), ft(270), 0.06)
for b in (279, 291): put(SFX, whoosh(0.12, 1500, 7000), ft(b), 0.10, 0.2)
# shot 8: to its eye-view; the TV as a slideshow - a projector-like clack on every new still, then the wrap round to its face
F_SLIDE = fr(w('video', 2)); put(SFX, whoosh(0.9, 300, 2600), ft(316), 0.06)
for f in range(F_SLIDE, int(DUR * FPS) - 6, 6): put(SFX, click(1400, 0.03), ft(f), 0.10, -0.15)
put(SFX, whoosh(0.7, 300, 2600), ft(362), 0.06); put(SFX, coo(0.6), ft(fr(w('still')) + 2), 0.10, 0.1)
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
out = os.path.join(HERE, f'pigeon_mix_{LOOK}.wav')
with wave.open(out, 'w') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((mix * 32767).astype('<i2').tobytes())
def rms(x): return float(np.sqrt(np.mean(x ** 2)) + 1e-12)
print('wrote', out, round(DUR, 3), 's | RMS voice', round(rms(V * 2.8), 4), 'sfx', round(rms(SFX), 4), 'music', round(rms(MUS * duck[:, None]), 4))
