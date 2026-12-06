#!/usr/bin/env python3
"""snakebite_short audio: voice + synthesized SFX (numpy only, nothing licensed) + light deadpan "documentary" bed.
Times are the Whisper word times (snakebite_words.json). usage: python3 make_audio.py [duration_s] -> snakebite_mix.wav"""
import os, sys, subprocess, wave, json
import numpy as np
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__)); VID = os.path.join(HERE, '..')
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 447 / 24
N = int(SR * DUR); rng = np.random.default_rng(5)
W = json.load(open(os.path.join(VID, 'snakebite_words.json')))
def word(w, k=0):
    hits = [x for x in W if x[2].strip('.,').lower() == w]; return hits[k][0]
def load_voice():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(VID, 'snakebite_voice.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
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
def glide(f0, f1, d, shape=np.sin):
    tt = t(d); f = f0 * (f1 / f0) ** (tt / d); ph = 2 * np.pi * np.cumsum(f) / SR; return shape(ph)
SFX = np.zeros((N, 2)); MUS = np.zeros((N, 2))
def put(buf, x, at, gain=1.0, pan=0.0):
    i = int(at * SR); x = x[:max(0, N - i)]
    if i >= N or len(x) == 0: return
    buf[i:i + len(x), 0] += x * gain * (1 - max(0, pan)); buf[i:i + len(x), 1] += x * gain * (1 + min(0, pan))
FPS = 24
def fr(tt): return int(round(tt * FPS)) + 1
def ft(f): return (f - 1) / FPS
# phone scroll taps (shot 1: he scrolls before the bite)
for ts in (0.12, 0.42, 0.66):
    put(SFX, fade(band(rng.standard_normal(int(0.018 * SR)), 1500, 7000), 0.001, 0.01), ts, 0.10)
# sharp cartoon chomp on "bites"
tb = word('bites') + 0.04
ch = np.concatenate([fade(band(rng.standard_normal(int(0.03 * SR)), 900, 8000), 0.0005, 0.02), np.zeros(int(0.025 * SR)),
                     fade(band(rng.standard_normal(int(0.05 * SR)), 600, 6000), 0.0005, 0.04)])
put(SFX, ch, tb, 0.22)
put(SFX, fade(glide(220, 70, 0.12) * np.exp(-t(0.12) * 25), 0.001, 0.03), tb + 0.055, 0.25)     # bite thump
# toilet seat creak as he jolts (frame 24 = 0.95 s)
tc = 0.97; cr = glide(320, 170, 0.32, lambda p: np.sign(np.sin(p)) * 0.6 + np.sin(p * 2.01) * 0.4)
am = 0.6 + 0.4 * (np.sin(2 * np.pi * 38 * t(0.32)) > 0)
put(SFX, fade(band(cr * am, 200, 2500), 0.02, 0.08), tc, 0.11)
# thunk for the red X ("NOT")
tx = word('not') if any(x[2].lower().startswith('not') for x in W) else 2.78
put(SFX, fade(glide(140, 55, 0.22) * np.exp(-t(0.22) * 16) + band(rng.standard_normal(int(0.22 * SR)), 80, 600) * np.exp(-t(0.22) * 40) * 0.5, 0.001, 0.05), tx, 0.30)
# tense low hum during the stare-down (shots 3-4: 6.08-11.40)
t0, t1 = ft(147), ft(275); d = t1 - t0; tt = t(d)
hum = (np.sin(2 * np.pi * 55 * tt) + 0.5 * np.sin(2 * np.pi * 110.4 * tt) + 0.25 * np.sin(2 * np.pi * 82.6 * tt)) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.35 * tt - 1.5))
env = np.clip(tt / 0.6, 0, 1) * np.clip((d - tt) / 0.5, 0, 1)
put(SFX, hum * env, t0, 0.04)
# rope-slide zip as the tail comes out ("take its tail" 12.22-12.94)
tz = word('take'); dz = 0.6; nz = rng.standard_normal(int(dz * SR))
zip_ = np.zeros_like(nz); seg = int(0.05 * SR)
for i in range(0, len(nz), seg):
    lo = 600 + 3000 * i / len(nz); zip_[i:i + seg] = band(nz[i:i + seg], lo, lo * 2.5) if len(nz[i:i + seg]) > 64 else 0
put(SFX, fade(zip_ * np.sin(np.linspace(0, np.pi, len(zip_))) ** 0.7, 0.01, 0.05), tz + 0.05, 0.22)
# soft gulp for each push (same frames as the shrinking loop in shots.py)
for gf in (fr(13.60), fr(14.30), fr(15.25), fr(15.86), fr(16.42), fr(16.90), fr(17.26)):
    g = glide(260, 110, 0.14) * np.exp(-t(0.14) * 14); put(SFX, fade(band(g, 60, 900), 0.005, 0.04), ft(gf) + 0.06, 0.28)
# pop + shimmer at the vanish
tp = ft(fr(17.55))
put(SFX, fade(glide(900, 300, 0.05) * np.exp(-t(0.05) * 60) + band(rng.standard_normal(int(0.05 * SR)), 1200, 9000) * np.exp(-t(0.05) * 90) * 0.6, 0.0005, 0.02), tp, 0.35)
sh = np.zeros(int(0.9 * SR)); ts_ = t(0.9)
for k, f in enumerate((1568, 2093, 2637, 3136, 3951)):
    sh += np.sin(2 * np.pi * f * ts_ + k) * np.exp(-ts_ * (3 + k)) * (0.5 + 0.5 * np.sin(2 * np.pi * (7 + k) * ts_))
put(SFX, fade(sh, 0.01, 0.2), tp + 0.03, 0.06, 0.2); put(SFX, fade(sh[::-1][:len(sh)] * 0 + sh, 0.01, 0.2), tp + 0.08, 0.05, -0.2)
# deadpan documentary bed: slow soft piano-ish chords + a walking pizzicato bass, 84 bpm, low
bpm = 84; beat = 60 / bpm
def keys(fs, d=1.3):
    tt = t(d); x = sum(np.sin(2 * np.pi * f * tt) * (0.6 + 0.4 * np.exp(-tt * 3)) + 0.25 * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 6) for f in fs)
    return fade(x * np.exp(-tt * 1.6), 0.005, 0.25)
def pizz(f, d=0.35):
    tt = t(d); return np.exp(-tt * 11) * (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(4 * np.pi * f * tt))
chords = [(262, 330, 392), (220, 262, 330), (175, 220, 262), (196, 247, 294)]
bassl = [131, 110, 87, 98]
tm = 0.0; i = 0
while tm < DUR:
    if i % 4 == 0: put(MUS, keys(chords[(i // 4) % 4]), tm, 0.035)
    put(MUS, pizz(bassl[(i // 4) % 4] * (1.5 if i % 4 == 2 else 1.0)), tm, 0.05, 0.1 if i % 2 else -0.1)
    i += 1; tm += beat
def ps1_voice(V, rate=12000, bits=8):
    """owner: PS1 voice, heavier again (between the 11 kHz/7-bit and 16 kHz/9-bit tries) - band EQ, crude sample-and-hold down to 12 kHz (aliasing crunch), 8-bit
    quantize, soft clip, short SPU-style room echo, gentle top roll-off; same loudness as the clean voice"""
    out = np.zeros_like(V); n = len(V)
    idx = np.minimum((np.floor(np.arange(n) * rate / SR) * SR / rate).astype(int), n - 1)
    q = 2 ** (bits - 1) - 1
    for c in range(V.shape[1]):
        x = band(V[:, c], 200, 3900)
        pk = np.abs(x).max() + 1e-9; x = x / pk
        x = x[idx]                                   # sample-and-hold at 12 kHz
        x = np.round(x * q) / q                      # 8-bit steps
        x = np.tanh(2.0 * x) / np.tanh(2.0)          # crunchy soft clip
        wet = np.zeros_like(x)
        for dms, g in ((47, 0.19), (83, 0.13), (131, 0.085), (197, 0.05)):
            d = int(dms * SR / 1000); wet[d:] += x[:-d] * g
        x = band(x + wet, 110, 6800)
        out[:, c] = x
    r0 = np.sqrt(np.mean(V ** 2)) + 1e-12; r1 = np.sqrt(np.mean(out ** 2)) + 1e-12
    return out * (r0 / r1)
V = load_voice()
if os.environ.get('PS1_VOICE', 'heavy') == 'heavy': V = ps1_voice(V)
venv = np.abs(V[:, 0]); k = int(0.15 * SR); venv = np.convolve(venv, np.ones(k) / k, 'same')
duck = 1 - 0.5 * np.clip(venv / (venv.max() * 0.25 + 1e-9), 0, 1)
mix = V * 2.8 + SFX + MUS * duck[:, None]          # owner: louder voice
mix[-int(0.35 * SR):] *= np.linspace(1, 0, int(0.35 * SR))[:, None]
mix /= max(1.0, np.abs(mix).max() / 0.95)
out = os.path.join(HERE, 'snakebite_mix.wav')
with wave.open(out, 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
# loudness check: voice must stay loudest
def rms(x): return float(np.sqrt(np.mean(x ** 2)) + 1e-12)
print('wrote', out, round(DUR, 3), 's | RMS voice', round(rms(V), 4), 'sfx', round(rms(SFX), 4), 'music', round(rms(MUS * duck[:, None]), 4))
