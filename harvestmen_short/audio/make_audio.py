#!/usr/bin/env python3
"""harvestmen_short audio (adapted from crush_short): voice + synthesized SFX (numpy only, nothing licensed) + light deadpan "documentary" bed.
Times are the Whisper word times (harvestmen_words.json). usage: python3 make_audio.py [duration_s] -> harvestmen_mix.wav"""
import os, sys, subprocess, wave, json
import numpy as np
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__)); VID = os.path.join(HERE, '..')
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 336 / 24
N = int(SR * DUR); rng = np.random.default_rng(5)
W = json.load(open(os.path.join(VID, 'harvestmen_words.json')))
def word(w, k=0):
    hits = [x for x in W if x[2].strip('.,').lower() == w]; return hits[k][0]
def load_voice():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(VID, 'harvestmen_voice.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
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
    hits = [x for x in W if x[2].strip(".,'").lower() == tag]; return hits[k][0]
def click(f0=2400, d=0.02, g=1.0):
    tt = t(d); return np.sin(2 * np.pi * f0 * tt) * np.exp(-tt * 260) * g + band(rng.standard_normal(len(tt)), 1500, 9000) * np.exp(-tt * 300) * 0.5
# forest floor room tone: soft air + far bird chirps
n_ = rng.standard_normal(N); air = band(n_, 150, 2500) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.17 * np.arange(N) / SR)); SFX[:, 0] += air * 0.010; SFX[:, 1] += np.roll(air, 1201) * 0.010
for tb_ in (1.3, 4.6, 8.9, 12.2):
    for j in range(3): put(SFX, fade(glide(3200, 4200, 0.07) * np.exp(-t(0.07) * 20), 0.003, 0.02), tb_ + 0.11 * j, 0.025, 0.6)
# logo pop (frame 4)
tl = ft(4); put(SFX, fade(glide(300, 900, 0.09) * np.exp(-t(0.09) * 14), 0.002, 0.03), tl, 0.20)
# fast whoosh: camera pull-back in the first second
put(SFX, fade(band(rng.standard_normal(int(0.6 * SR)), 300, 3000) * np.sin(np.linspace(0, np.pi, int(0.6 * SR))) ** 2, 0.02, 0.1), 0.05, 0.10)
# v2 events (frames from shots_h.py: SLAM = fr(holding)+3, tugs at +8/+20/+32/+43, LIFT0 = fr(grab)+12, POP = fr(off), TOSS = POP+10, LAND = TOSS+10)
fH = fr(w('holding')); fSLAM = fH + 3; POPf = fr(w('off'))
# he creeps in with his front legs up: a few light ticks
for tb_ in np.arange(1.9, ft(fH) - 0.2, 0.32): put(SFX, click(1800 + 300 * rng.random(), 0.02), tb_ + 0.03 * rng.random(), 0.035, -0.3)
# SLAM: a soft cartoon thud + dust puff
tt = t(0.18); thud = np.sin(2 * np.pi * (140 - 60 * tt / 0.18) * tt) * np.exp(-tt * 22) + 0.4 * band(rng.standard_normal(len(tt)), 200, 1800) * np.exp(-tt * 35)
put(SFX, fade(thud, 0.001, 0.03), ft(fSLAM) - 0.02, 0.40); put(SFX, fade(band(rng.standard_normal(int(0.35 * SR)), 600, 5000) * np.exp(-t(0.35) * 9), 0.005, 0.05), ft(fSLAM), 0.06)
# her struggle: 4 strained yanks (short rubbery stretch squeaks) - his legs hold, nothing moves
for c in (fH + 8, fH + 20, fH + 32, fH + 43): put(SFX, fade(glide(520, 300, 0.16) * (0.7 + 0.3 * np.sin(2 * np.pi * 30 * t(0.16))), 0.01, 0.04), ft(c) - 0.1, 0.07, 0.3)
# she rises: comedic rising slide whistle ("which is bigger")
put(SFX, fade(glide(380, 1150, 0.55) * (0.8 + 0.2 * np.sin(2 * np.pi * 7 * t(0.55))), 0.02, 0.1), w('which') - 0.1, 0.07)
# grab: two quick clamps
for k in range(2): put(SFX, fade(glide(900, 500, 0.05) * np.exp(-t(0.05) * 40), 0.001, 0.02), w('grab') + 0.25 + 0.12 * k, 0.15, 0.2 * (-1) ** k)
# she lifts his leg off her foot: quick whoosh up
put(SFX, fade(band(rng.standard_normal(int(0.4 * SR)), 500, 4000) * np.sin(np.linspace(0, np.pi, int(0.4 * SR))) ** 2, 0.02, 0.08), ft(fr(w('grab')) + 12), 0.06)
# tug, tug: two stretchy creaks
for c in (fr(w('and')) + 4, fr(w('pull')) + 4): put(SFX, fade(glide(220, 330, 0.18) * np.exp(-t(0.18) * 6), 0.01, 0.04), ft(c) - 0.12, 0.09)
# strain creak before the pop
tt = t(0.45); creak = np.sign(np.sin(2 * np.pi * (70 + 50 * tt) * tt)) * (np.sin(2 * np.pi * 9 * tt) > 0.3); put(SFX, fade(band(creak, 200, 1800), 0.02, 0.05), w('off') - 0.5, 0.05)
# POP (cartoon cork pop) on "off"
tp_ = w('off') + 0.04; put(SFX, fade(glide(900, 160, 0.07) * np.exp(-t(0.07) * 30), 0.0005, 0.02) + 0.6 * band(rng.standard_normal(int(0.07 * SR)), 800, 6000) * np.exp(-t(0.07) * 60), tp_, 0.45)
put(SFX, fade(glide(600, 1400, 0.25) * np.exp(-t(0.25) * 8), 0.002, 0.05), tp_ + 0.08, 0.10)
# he falls on his bottom; the leg is tossed and lands
put(SFX, fade(np.sin(2 * np.pi * 110 * t(0.12)) * np.exp(-t(0.12) * 30), 0.001, 0.03), ft(POPf + 6), 0.22)
put(SFX, fade(band(rng.standard_normal(int(0.3 * SR)), 700, 5000) * np.sin(np.linspace(0, np.pi, int(0.3 * SR))) ** 2, 0.02, 0.05), ft(POPf + 10), 0.05)
put(SFX, fade(click(900, 0.04), 0.001, 0.02), ft(POPf + 20), 0.20)
# her scurrying feet as she goes free (light taps, 9-frame gait cycle -> ~5 taps/s)
for tb_ in np.arange(ft(POPf + 14), DUR - 0.3, 0.11): put(SFX, click(1600 + 300 * rng.random(), 0.015), tb_, 0.035, 0.3)
# the detached leg twitching: ticks every 14 frames
for tb_ in np.arange(ft(POPf + 24), DUR - 0.2, 13 / 24): put(SFX, fade(glide(1300, 700, 0.05) * np.exp(-t(0.05) * 50), 0.001, 0.02), tb_, 0.09, -0.3)
# goofy bed: bouncy pizzicato + bassoon-ish bass, 120 bpm, low
bpm = 120; beat = 60 / bpm
def pizz(f, d=0.25):
    tt = t(d); return np.exp(-tt * 14) * (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(4 * np.pi * f * tt))
mel = [392, 330, 392, 440, 392, 330, 294, 330]; bass = [98, 98, 131, 123]
tm = 0.0; i = 0
while tm < DUR:
    put(MUS, pizz(mel[i % 8]), tm, 0.05, 0.2 * (-1) ** i)
    if i % 2 == 0: put(MUS, pizz(bass[(i // 8) % 4], 0.4), tm, 0.08)
    i += 1; tm += beat / 2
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
out = os.path.join(HERE, 'harvestmen_mix.wav')
with wave.open(out, 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
# loudness check: voice must stay loudest
def rms(x): return float(np.sqrt(np.mean(x ** 2)) + 1e-12)
print('wrote', out, round(DUR, 3), 's | RMS voice', round(rms(V), 4), 'sfx', round(rms(SFX), 4), 'music', round(rms(MUS * duck[:, None]), 4))
