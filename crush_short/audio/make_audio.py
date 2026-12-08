#!/usr/bin/env python3
"""crush_short audio: voice + synthesized SFX (numpy only, nothing licensed) + light deadpan "documentary" bed.
Times are the Whisper word times (crush_words.json). usage: python3 make_audio.py [duration_s] -> crush_mix.wav"""
import os, sys, subprocess, wave, json
import numpy as np
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__)); VID = os.path.join(HERE, '..')
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 479 / 24
N = int(SR * DUR); rng = np.random.default_rng(5)
W = json.load(open(os.path.join(VID, 'crush_words.json')))
def word(w, k=0):
    hits = [x for x in W if x[2].strip('.,').lower() == w]; return hits[k][0]
def load_voice():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(VID, 'crush_voice.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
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

def w(tag, k=0):
    hits = [x for x in W if x[2].strip('.,').lower() == tag]; return hits[k][0]
# bar room tone: very soft murmur (band-limited noise, slow swell) the whole way
n_ = rng.standard_normal(N); murmur = band(n_, 180, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.21 * np.arange(N) / SR)); SFX[:, 0] += murmur * 0.012; SFX[:, 1] += np.roll(murmur, 977) * 0.012
# nervous rumble while he needs to go (shot 2-3: 1.54-5.3): low stomach gurgle + rattle
t0 = ft(38); d = ft(145) - t0; tt = t(d)
gur = (np.sin(2 * np.pi * (60 + 18 * np.sin(2 * np.pi * 1.7 * tt)) * tt) * 0.8 + band(rng.standard_normal(len(tt)), 70, 260) * 0.7) * (0.4 + 0.6 * (np.sin(2 * np.pi * 4.8 * tt) > 0)) * np.clip(tt / 0.8, 0, 1)
put(SFX, gur, t0, 0.16)
# logo pop (3.70 s)
tl = ft(90); put(SFX, fade(glide(300, 900, 0.09) * np.exp(-t(0.09) * 14), 0.002, 0.03), tl, 0.20); put(SFX, fade(glide(1500, 400, 0.4) * np.exp(-t(0.4) * 6), 0.005, 0.1), tl + 1.1, 0.05)
# cartoon fart (5.75 s): buzzy sawtooth glide + wet flutter
tf = ft(fr(5.75)); dfa = 0.75; tt = t(dfa); fl = 78 - 30 * (tt / dfa); ph = 2 * np.pi * np.cumsum(fl * (1 + 0.28 * np.sin(2 * np.pi * 23 * tt))) / SR
saw = 2 * ((ph / (2 * np.pi)) % 1) - 1; fa = band(saw + 0.6 * np.sign(np.sin(ph * 2.02)), 50, 1800) * np.clip(1 - tt / dfa, 0, 1) ** 0.6 * (0.7 + 0.3 * np.sin(2 * np.pi * 31 * tt))
put(SFX, fade(fa, 0.01, 0.12), tf, 0.34)
# red X thunk ("regular way")
tx = ft(fr(6.56)); put(SFX, fade(glide(140, 55, 0.22) * np.exp(-t(0.22) * 16) + band(rng.standard_normal(int(0.22 * SR)), 80, 600) * np.exp(-t(0.22) * 40) * 0.5, 0.001, 0.05), tx, 0.34)
# the puff climbs (7.6-10.8): rising bloops, one per ~0.5 s
for k, tb_ in enumerate(np.arange(7.75, 10.75, 0.46)):
    f0_ = 180 * (1.12 ** k); put(SFX, fade(glide(f0_, f0_ * 1.6, 0.16) * np.exp(-t(0.16) * 9), 0.005, 0.05), tb_, 0.17)
# mouth opens wide (12.02): big soft pop + airy exhale
tm_ = 12.02; put(SFX, fade(glide(420, 120, 0.1) * np.exp(-t(0.1) * 22), 0.001, 0.03), tm_ - 0.05, 0.26); put(SFX, fade(band(rng.standard_normal(int(0.5 * SR)), 1500, 7000) * np.sin(np.linspace(0, np.pi, int(0.5 * SR))) ** 2, 0.02, 0.15), tm_, 0.07)
# mint sparkle shimmer (16.56)
tp = 16.56; sh = np.zeros(int(1.1 * SR)); ts_ = t(1.1)
for k, f in enumerate((1568, 2093, 2637, 3136, 3951)): sh += np.sin(2 * np.pi * f * ts_ + k) * np.exp(-ts_ * (3 + k)) * (0.5 + 0.5 * np.sin(2 * np.pi * (7 + k) * ts_))
put(SFX, fade(sh, 0.01, 0.2), tp, 0.07, 0.2); put(SFX, fade(sh, 0.01, 0.2), tp + 0.06, 0.05, -0.2)
# hearts (18.5): little rising blips
for k in range(7): put(SFX, fade(glide(880 + 110 * k, 1320 + 110 * k, 0.07) * np.exp(-t(0.07) * 18), 0.002, 0.02), 18.5 + 0.17 * k, 0.07, 0.3 * (-1) ** k)
# thumbs-up ding
put(SFX, fade(np.sin(2 * np.pi * 1318 * t(0.5)) * np.exp(-t(0.5) * 7) + 0.4 * np.sin(2 * np.pi * 2637 * t(0.5)) * np.exp(-t(0.5) * 9), 0.002, 0.1), 18.9, 0.10)
# warm lounge bed: slow chords + soft bass, 92 bpm, low
bpm = 92; beat = 60 / bpm
def keys(fs, d=1.4):
    tt = t(d); x = sum(np.sin(2 * np.pi * f * tt) * (0.6 + 0.4 * np.exp(-tt * 3)) + 0.25 * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 6) for f in fs)
    return fade(x * np.exp(-tt * 1.5), 0.005, 0.25)
def pizz(f, d=0.35):
    tt = t(d); return np.exp(-tt * 11) * (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(4 * np.pi * f * tt))
chords = [(220, 277, 330), (196, 247, 294), (175, 220, 262), (165, 208, 247)]
bassl = [110, 98, 87, 82]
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
out = os.path.join(HERE, 'crush_mix.wav')
with wave.open(out, 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
# loudness check: voice must stay loudest
def rms(x): return float(np.sqrt(np.mean(x ** 2)) + 1e-12)
print('wrote', out, round(DUR, 3), 's | RMS voice', round(rms(V), 4), 'sfx', round(rms(SFX), 4), 'music', round(rms(MUS * duck[:, None]), 4))
