#!/usr/bin/env python3
"""Synthesize phone_short sound effects (numpy only) and mix under the voice.
Output: phone_short/audio/sfx_mix.wav, 48 kHz stereo, 42.6 s. No music.
Voice is untouched; effects sit ~12 dB under the voice RMS."""
import os, subprocess, wave
import numpy as np

SR = 48000
DUR = 51.4
N = int(SR * DUR)
HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = os.path.join(HERE, '..', 'phone_voice.mp3')
OUT = os.path.join(HERE, 'sfx_mix.wav')
rng = np.random.default_rng(7)

def load_voice():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', VOICE, '-f', 'f32le',
                          '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
    out = np.zeros((N, 2)); n = min(N, len(v)); out[:n] = v[:n]
    return out

def t(d): return np.arange(int(d * SR)) / SR
def noise(d): return rng.standard_normal(int(d * SR))

def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(f)
    if lo > 0: m *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4)
    if hi: m *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * m, len(x))

def fade(x, a=0.02, r=0.05):
    x = x.copy(); n = len(x); ai = min(int(a * SR), n // 2); ri = min(int(r * SR), n // 2)
    if ai: x[:ai] *= 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, ai))
    if ri: x[-ri:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, ri))
    return x

def norm(x):
    p = np.max(np.abs(x)); return x / p if p > 0 else x

def env_exp(d, k): return np.exp(-t(d) * k)

def swell(d):  # smooth up-down envelope
    return np.sin(np.pi * np.linspace(0, 1, int(d * SR))) ** 1.5

sfx = np.zeros((N, 2))
def put(x, at, gain=1.0, pan=0.0):
    x = fade(norm(x)) * gain
    i = int(at * SR); j = min(N, i + len(x)); x = x[:j - i]
    l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
    sfx[i:j, 0] += x * l * 1.414; sfx[i:j, 1] += x * r * 1.414

# --- sound recipes ---
def thud(d=0.35, f=55, k=14):
    tt = t(d); return np.sin(2 * np.pi * f * tt * (1 + 0.6 * np.exp(-tt * 20))) * env_exp(d, k) + 0.3 * band(noise(d), 40, 300) * env_exp(d, 30)
def scrape(d=0.3):
    return band(noise(d), 800, 5000) * swell(d) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t(d)))
def whoosh(d, lo=150, hi=1500, up=False):
    x = band(noise(d), lo, hi) * swell(d)
    return x
def rumble(d):
    tt = t(d); return band(noise(d), 20, 110) * swell(d) + 0.3 * np.sin(2 * np.pi * 38 * tt) * swell(d)
def creak(d, f0=180):
    tt = t(d); f = f0 * (1 + 0.15 * np.sin(2 * np.pi * 0.7 * tt)); ph = 2 * np.pi * np.cumsum(f) / SR
    puls = (np.sin(ph) > 0.6).astype(float); return band(puls * (1 + 0.5 * np.sin(2 * np.pi * 3 * tt)), 150, 2500) * swell(d)
def click(d=0.03, f=3500):
    tt = t(d); return np.sin(2 * np.pi * f * tt) * env_exp(d, 250) + 0.4 * band(noise(d), 2000, 9000) * env_exp(d, 300)
def snap(d=0.15):
    return band(noise(d), 1200, 9000) * env_exp(d, 45) + 0.5 * np.sin(2 * np.pi * 900 * t(d)) * env_exp(d, 60)
def crackle(d, rate=40):
    x = np.zeros(int(d * SR))
    for _ in range(int(d * rate)):
        i = rng.integers(0, len(x) - 400); x[i:i + 300] += rng.uniform(.3, 1) * band(noise(300 / SR), 2000, 8000) * env_exp(300 / SR, 200)
    return x * swell(d) ** 0.3
def trickle(d):
    x = band(noise(d), 600, 3000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 5.3 * t(d)) * np.sin(2 * np.pi * 1.7 * t(d))))
    return x * swell(d) ** 0.4 + 0.15 * band(noise(d), 5000, 12000) * swell(d)
def tone(d, f):
    tt = t(d); return (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * env_exp(d, 3)
def crickets(d):
    tt = t(d); g = (np.sin(2 * np.pi * 15 * tt) > 0.3) * (np.sin(2 * np.pi * 0.9 * tt) > -0.2)
    return np.sin(2 * np.pi * 4300 * tt) * g * swell(d) ** 0.3
def pour(d):
    return band(noise(d), 120, 900) * swell(d) ** 0.4 * (0.7 + 0.3 * np.sin(2 * np.pi * 4 * t(d)))
def clink(d=0.25, f=2600):
    tt = t(d); return (np.sin(2 * np.pi * f * tt) + 0.6 * np.sin(2 * np.pi * f * 2.76 * tt)) * env_exp(d, 22)
def engine(d, f=28, deep=1.0):
    tt = t(d); ph = 2 * np.pi * f * tt; x = np.sign(np.sin(ph)) * 0.5 + np.sin(2 * ph) * 0.3
    x = band(x + 0.4 * noise(d), 25, 600 * deep); return x * swell(d) ** 0.25
def splat(d=0.3):
    return band(noise(d), 200, 2500) * env_exp(d, 18)
def wind(d, lo=200, hi=1200):
    tt = t(d); g = 0.55 + 0.45 * np.sin(2 * np.pi * 0.35 * tt + rng.uniform(0, 6)) * np.sin(2 * np.pi * 0.13 * tt + 1)
    return band(noise(d), lo, hi) * g * swell(d) ** 0.4
def hiss(d):
    return band(noise(d), 2500, 10000) * swell(d) ** 0.5
def shimmer(d=0.9):
    tt = t(d); x = sum(np.sin(2 * np.pi * f * tt) for f in (2093, 2637, 3136, 4186))
    return x * env_exp(d, 4) * (1 - np.exp(-tt * 60))


def zap(d=0.35):
    tt = t(d); f = 900 * np.exp(-tt * 9) + 180
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.4 + band(noise(d), 2500, 9000)
    return x * env_exp(d, 9)
def hum(d, f=110):
    tt = t(d); x = np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * 2 * f * tt) + 0.25 * np.sin(2 * np.pi * 3.01 * f * tt)
    return x * (0.8 + 0.2 * np.sin(2 * np.pi * 7 * tt)) * swell(d) ** 0.25
def blip(d=0.09, f=1500):
    tt = t(d); return np.sin(2 * np.pi * f * tt) * env_exp(d, 40) * (1 - np.exp(-tt * 400))
def bubbles(d, rate=14):
    x = np.zeros(int(d * SR))
    for _ in range(int(d * rate)):
        i = rng.integers(0, len(x) - 3000); f0 = rng.uniform(350, 900); n = 2500; tt = np.arange(n) / SR
        x[i:i + n] += np.sin(2 * np.pi * f0 * tt * (1 + 3 * tt)) * np.exp(-tt * 45) * rng.uniform(.4, 1)
    return x * swell(d) ** 0.3 + 0.25 * band(noise(d), 200, 900) * swell(d)
def tinkle(d=1.0, n=10):
    x = np.zeros(int(d * SR))
    for _ in range(n):
        i = rng.integers(0, len(x) - 9000); c = clink(0.18, rng.uniform(2800, 5200)) * rng.uniform(.2, .7)
        x[i:i + len(c)] += c
    return x
def shatter(d=0.8):
    tt = t(d); x = band(noise(d), 1500, 12000) * env_exp(d, 7) + 0.6 * band(noise(d), 300, 2000) * env_exp(d, 20)
    for f in (2900, 3700, 4600, 5900, 7100): x += 0.25 * np.sin(2 * np.pi * f * tt) * env_exp(d, 10)
    return x + thud(d, 90, 30) * 0.5
def tap(d=0.08):
    return thud(d, 260, 70) * 0.6 + 0.6 * band(noise(d), 1200, 6000) * env_exp(d, 120)

def A(*xs):
    n = max(len(x) for x in xs); o = np.zeros(n)
    for x in xs: o[:len(x)] += x
    return o

# --- timeline ---
put(whoosh(0.5, 400, 4000), 1.70, 0.35); put(shimmer(0.8), 1.78, 0.25)
put(whoosh(0.6, 120, 900), 2.35, 0.35, 0.4)
put(scrape(0.12) * 0.4, 3.95, 0.25); put(A(click(0.04, 3000), thud(0.12, 220, 60) * 0.5), 4.27, 0.9)
put(whoosh(0.5, 300, 3000, True), 4.30, 0.5)
for at in np.arange(5.0, 7.0, 0.11): put(blip(0.05, rng.uniform(1800, 3200)), at, 0.12, rng.uniform(-.6, .6))
put(whoosh(0.8, 80, 600), 7.0, 0.5)
put(hum(0.9, 220) + 0.4 * hiss(0.9), 8.00, 0.55); put(crackle(0.7, 60), 8.05, 0.35)
put(rumble(2.3), 8.6, 0.55)
put(whoosh(0.6, 300, 3000), 10.55, 0.45)
put(whoosh(0.5, 200, 1500), 11.15, 0.3); put(click(0.03, 2400), 11.62, 0.5)
put(hiss(1.5) * 0.7 + crackle(1.5, 30) * 0.4, 11.78, 0.45)
for at in (12.05, 12.10, 12.55, 12.62): put(A(click(0.03, 900), blip(0.04, 300)), at, 0.35)
put(tap(), 14.28, 0.9)
put(whoosh(0.5, 200, 2000), 15.40, 0.35); put(scrape(0.4) * 0.5, 15.62, 0.3); put(A(click(0.05, 1800), thud(0.15, 160, 40) * 0.4), 16.05, 0.7)
put(bubbles(2.5, 10), 16.40, 0.35)
put(whoosh(0.5, 200, 1500), 19.35, 0.35); put(clink(0.12, 3000) * 0.5, 19.85, 0.6)
put(scrape(0.25), 19.95, 0.55); put(whoosh(0.4, 150, 1200), 20.15, 0.45)
put(shatter(0.9), 20.52, 1.0); put(tinkle(1.0, 14), 20.62, 0.5)
put(whoosh(0.8, 150, 1200), 22.55, 0.35); put(hiss(0.8) + crackle(0.8, 80) * 0.5, 23.25, 0.55); put(bubbles(2.2, 12), 23.4, 0.35)
put(whoosh(0.5, 300, 3000, True), 23.85, 0.4)
for at in np.arange(24.05, 25.4, 0.09): put(blip(0.05, rng.uniform(500, 900)), at, 0.12, rng.uniform(-.5, .5))
put(whoosh(0.5, 300, 3000), 25.50, 0.4); put(whoosh(0.45, 200, 1600), 25.98, 0.35)
put(A(thud(0.25, 140, 30), clink(0.25, 2600) * 0.5), 26.42, 0.95); put(A(thud(0.15, 160, 40) * 0.6, clink(0.15, 2900) * 0.3), 26.62, 0.6)
put(whoosh(0.8, 150, 1800, True), 26.85, 0.45); put(click(0.03, 2200), 27.30, 0.4); put(clink(0.1, 3200) * 0.5, 27.60, 0.5)
put(tap(), 28.12, 0.9)
put(shimmer(1.0) * 0.6, 29.92, 0.25)
put(tap(), 31.62, 0.8); put(zap(0.35), 31.88, 0.75); put(blip(0.2, 880) + blip(0.2, 1320) * 0.6, 31.98, 0.35)
put(whoosh(0.5, 200, 2000), 33.72, 0.35); put(whoosh(0.5, 120, 900), 34.05, 0.35); put(A(thud(0.2, 120, 30), click(0.03, 1500) * 0.4), 34.62, 0.75)
put(hiss(0.9) * np.linspace(0.2, 1, int(0.9 * SR)), 35.2, 0.4); put(crackle(0.9, 70) + band(noise(0.9), 200, 1500) * swell(0.9) * 0.4, 36.0, 0.5)
put(whoosh(0.35, 200, 2500) * 1.0, 36.86, 0.55)
put(whoosh(0.4, 200, 2000), 37.0, 0.3); put(whoosh(0.5, 300, 3000, True), 37.6, 0.4)
put(scrape(0.7) * 0.5 + whoosh(0.7, 400, 3000) * 0.5, 38.34, 0.45); put(thud(0.15, 120, 40) * 0.5, 39.1, 0.4)
put(whoosh(1.3, 100, 700), 38.95, 0.3)
put(whoosh(0.5, 300, 3000), 40.2, 0.4)
for at in np.arange(40.72, 42.3, 0.75): put(blip(0.08, 2200), at, 0.3)
put(whoosh(0.6, 150, 1500), 41.65, 0.3); put(click(0.04, 2600), 42.20, 0.5)
for k in range(3): put(blip(0.12, 1000 + 120 * k), 42.6 + 0.13 * k, 0.25, -0.5)
for k in range(3): put(A(click(0.04, 700), thud(0.12, 300, 50) * 0.4), 43.2 + 0.13 * k, 0.45, -0.3)
for k in range(6): put(A(zap(0.08) * 0.6, click(0.03, 4000)), 44.88 + 0.05 * k, 0.4, rng.uniform(-.4, .4))
put(shimmer(0.9) * 0.5, 46.95, 0.25)
for k in range(8): put(blip(0.10, 1200 + 150 * (k % 3)), 47.36 + 0.22 * k, 0.25, rng.uniform(-.5, .5))
put(whoosh(1.0, 150, 1500, True), 48.55, 0.4); put(thud(0.15, 120, 40) * 0.4, 49.65, 0.4)
put(blip(0.25, 660) + blip(0.25, 990) * 0.7, 49.74, 0.35)

voice = load_voice()
vr = np.sqrt(np.mean(voice[voice[:, 0] ** 2 > 1e-5] ** 2))
sr_ = np.sqrt(np.mean(sfx[np.abs(sfx[:, 0]) > 1e-4] ** 2))
sfx *= vr * 10 ** (-12 / 20) / sr_
# ducking safety: keep sum below clipping, reduce sfx only
mix = voice + sfx
over = np.max(np.abs(mix), axis=1)
g = np.minimum(1, np.where(over > 0.97, 0.97 / np.maximum(over, 1e-9), 1))
k = int(0.02 * SR); g = np.minimum.accumulate(g) if False else g
g = np.convolve(np.minimum(g, 1), np.ones(k) / k, 'same')  # smooth
mix = voice + sfx * g[:, None]
mix = np.clip(mix, -0.99, 0.99)
pcm = (mix * 32767).astype('<i2')
with wave.open(OUT, 'wb') as w_:
    w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes(pcm.tobytes())
print('wrote', OUT, len(pcm) / SR, 's  voice rms', round(20 * np.log10(vr), 1), 'dB')
