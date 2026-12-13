#!/usr/bin/env python3
"""hiccups_short audio: the owner's voice + synthesized SFX (numpy only, nothing licensed) + a light date-night bed.
Times = Whisper word times (hiccups_words.json) and the beats in scripts/h_act.py.
usage: python3 make_audio.py [duration_s] -> hiccups_mix.wav"""
import os, sys, subprocess, wave, json
import numpy as np
SR = 48000; FPS = 24
HERE = os.path.dirname(os.path.abspath(__file__)); VID = os.path.join(HERE, '..')
W = json.load(open(os.path.join(VID, 'hiccups_words.json')))
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 14.5
N = int(SR * DUR); rng = np.random.default_rng(11)
def w(tag, k=0):
    hits = [x for x in W if x['word'].strip(".,'?!").lower() == tag]; return hits[k]['start']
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
    if i >= N or len(x) == 0 or i < 0: return
    buf[i:i + len(x), 0] += x * gain * (1 - max(0, pan)); buf[i:i + len(x), 1] += x * gain * (1 + min(0, pan))
def whoosh(d, lo=300, hi=3000): n = int(d * SR); return fade(band(rng.standard_normal(n), lo, hi) * np.sin(np.linspace(0, np.pi, n)) ** 2, 0.02, 0.08)
def hic(f0=230):
    """a hiccup: glottal click + short voiced 'hic' with a fast upward pitch flick"""
    d = 0.16; tt = t(d)
    f = f0 * (1 + 0.5 * np.exp(-tt * 30)); ph = 2 * np.pi * np.cumsum(f) / SR
    voiced = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)) * np.exp(-tt * 22) * (1 - np.exp(-tt * 400))
    breath = band(rng.standard_normal(len(tt)), 1200, 6000) * np.exp(-tt * 35) * 0.35
    click = np.zeros_like(tt); click[:int(0.004 * SR)] = np.hanning(int(0.004 * SR)) * 0.8
    return fade(band(voiced, 150, 3500) + breath + band(click, 300, 4000), 0.001, 0.04)
def clink(f0=2900):
    tt = t(0.5); x = sum(np.sin(2 * np.pi * f0 * r * tt) * np.exp(-tt * (9 + 4 * i)) * g for i, (r, g) in enumerate(((1, 1), (2.31, 0.5), (3.9, 0.25))))
    return fade(x * 0.6, 0.0005, 0.1)
def scrape(d=0.45):
    """chair legs on the floor: rough band noise with a wobbling pitch"""
    tt = t(d); n = band(rng.standard_normal(len(tt)), 300, 2400) * (0.6 + 0.4 * np.sin(2 * np.pi * 37 * tt))
    tone = np.sign(np.sin(2 * np.pi * np.cumsum(180 + 40 * np.sin(2 * np.pi * 5 * tt)) / SR)) * 0.15
    return fade((n + band(tone, 200, 1500)) * np.sin(np.pi * tt / d) ** 0.7, 0.02, 0.08)
def gulp():
    tt = t(0.28); f = 160 * (1 + 1.5 * np.exp(-tt * 18)); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 16)
    return fade(band(x + band(rng.standard_normal(len(tt)), 200, 1200) * np.exp(-tt * 25) * 0.3, 80, 2000), 0.002, 0.05)
def sip(d=0.5):
    tt = t(d); n = band(rng.standard_normal(len(tt)), 2500, 9000) * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * tt)) ** 2
    return fade(n * np.sin(np.pi * tt / d), 0.03, 0.08)
def shimmer(d=0.7):
    tt = t(d); x = sum(np.sin(2 * np.pi * f * tt) for f in (1320, 1760, 2640)) / 3 * np.exp(-tt * 4)
    zap = band(rng.standard_normal(len(tt)), 3000, 10000) * np.exp(-tt * 18) * 0.4
    return fade((x + zap) * (1 - np.exp(-tt * 60)), 0.003, 0.15)
def thud(d=0.3, f0=80):
    tt = t(d); return fade(np.sin(2 * np.pi * np.cumsum(f0 * (1 - 0.4 * tt / d)) / SR) * np.exp(-tt * 16), 0.001, 0.05)

# restaurant room tone (soft murmur + air), low
amb = band(rng.standard_normal(N), 150, 1800) * 0.008 * (0.8 + 0.2 * np.sin(2 * np.pi * 0.3 * np.arange(N) / SR))
SFX[:, 0] += amb; SFX[:, 1] += np.roll(amb, 900)
# the two hiccups (frames of the torso jolts: 0.22 s and 'hiccups' 1.46 s)
put(SFX, hic(235), 0.20, 0.46, -0.1); put(SFX, hic(250), w('hiccups') - 0.02, 0.44, -0.1)   # = h_anim.HIC (jolt + mouth open on the sound)
# camera pull back / push in
put(SFX, whoosh(0.6, 250, 2200), 0.35, 0.05, 0.2); put(SFX, whoosh(0.45, 300, 2600), 1.3, 0.04, -0.2)
# grab the glass: a soft knock on the table, glass clink
put(SFX, clink(), w('grab') + 0.12, 0.10, -0.2); put(SFX, thud(0.12, 220), w('grab') + 0.12, 0.08)
# chair scrape as he gets up + whoosh of the camera pulling back
put(SFX, scrape(0.5), 3.05, 0.12, -0.3); put(SFX, whoosh(0.7, 200, 1800), 3.0, 0.05)
# the bend (cloth swish)
put(SFX, whoosh(0.35, 1200, 6000), w('bend') + 0.2, 0.05)
# drinking: sips while upside down, then the swallow
for k in range(3): put(SFX, sip(0.45), w('drink') + 0.05 + 0.75 * k, 0.05, 0.1)
put(SFX, gulp(), w('swallow'), 0.22)
# x-ray: dive in (whoosh + low hum), nerve pulse shimmer, diaphragm settles; dive out
put(SFX, whoosh(0.8, 150, 1500), 7.35, 0.07)
hum = np.sin(2 * np.pi * 110 * t(3.3)) * 0.5 + band(rng.standard_normal(int(3.3 * SR)), 60, 300) * 0.5
put(SFX, fade(hum, 0.4, 0.5) * 0.04, 7.5)
put(SFX, shimmer(0.8), w('reset'), 0.09)
put(SFX, thud(0.35, 70), w('hiccup', 0) if False else 10.45, 0.12)
put(SFX, whoosh(0.8, 200, 2400), 10.7, 0.06)
# camera wraps back to the date; end push
put(SFX, whoosh(0.9, 250, 2500), 11.2, 0.05, 0.2)
# light date-night bed: soft jazzy plucks + warm pad, 92 bpm, low, ducked under the voice
bpm = 92; beat = 60 / bpm
def pluck(f, d=0.45):
    tt = t(d); return np.exp(-tt * 7) * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt * 20))
chords = [(220.0, 261.6, 329.6, 392.0), (196.0, 246.9, 293.7, 349.2), (174.6, 220.0, 261.6, 329.6), (196.0, 246.9, 293.7, 392.0)]
tm = 0.0; i = 0
while tm < DUR:
    ch = chords[(i // 8) % 4]
    put(MUS, pluck(ch[(i * 3) % 4] * 2), tm, 0.03, 0.3 * (-1) ** i)
    if i % 4 == 0:
        put(MUS, pluck(ch[0] / 2, 0.9), tm, 0.06)
        pad = sum(np.sin(2 * np.pi * f * t(beat * 4)) for f in ch) / 4
        put(MUS, fade(pad, 0.3, 0.4) * 0.025, tm)
    i += 1; tm += beat / 2
def load_voice():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'voice.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64); out = np.zeros((N, 2)); n = min(N, len(v)); out[:n] = v[:n]; return out
V = load_voice()
venv = np.abs(V[:, 0]); k = int(0.15 * SR); venv = np.convolve(venv, np.ones(k) / k, 'same')
duck = 1 - 0.5 * np.clip(venv / (venv.max() * 0.25 + 1e-9), 0, 1)
mix = V * 2.8 + SFX + MUS * duck[:, None]
mix[-int(0.35 * SR):] *= np.linspace(1, 0, int(0.35 * SR))[:, None]
mix /= max(1.0, np.abs(mix).max() / 0.95)
out = os.path.join(HERE, 'hiccups_mix.wav')
with wave.open(out, 'w') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((mix * 32767).astype('<i2').tobytes())
def rms(x): return float(np.sqrt(np.mean(x ** 2)) + 1e-12)
print('wrote', out, round(DUR, 3), 's | RMS voice', round(rms(V * 2.8), 4), 'sfx', round(rms(SFX), 4), 'music', round(rms(MUS * duck[:, None]), 4))
