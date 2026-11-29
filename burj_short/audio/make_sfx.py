#!/usr/bin/env python3
"""Synthesize burj_short sound effects (numpy only) and mix under the voice.
Output: burj_short/audio/sfx_mix.wav, 48 kHz stereo, 42.6 s. No music.
Voice is untouched; effects sit ~12 dB under the voice RMS."""
import os, subprocess, wave
import numpy as np

SR = 48000
DUR = 42.6
N = int(SR * DUR)
HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = os.path.join(HERE, '..', 'burj_voice.mp3')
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

# --- timeline ---
for k, at in enumerate([0.35, 0.95, 1.5, 2.1]):
    put(scrape(0.28), at, 0.6, -0.2 + 0.15 * k); put(thud(0.3, 70), at + 0.22, 0.8)
put(whoosh(0.7, 60, 500), 1.94, 0.9)
put(rumble(2.3), 2.9, 1.0); put(creak(1.6, 140), 3.3, 0.35, 0.3)
for at in np.arange(5.8, 8.0, 0.35): put(thud(0.3, 48, 12), at, 0.9)
put(pour(0.6) * env_exp(0.6, 3), 7.9, 0.8)
put(trickle(2.2), 8.6, 0.6, -0.2); put(band(noise(2.0), 4000, 11000) * swell(2.0), 8.7, 0.12, 0.3)
put(tone(0.9, 220), 11.0, 0.45); put(tone(0.9, 165), 11.8, 0.4); put(whoosh(1.8, 80, 400), 11.0, 0.6)
put(crackle(1.9), 13.3, 0.45)
for at in (13.9, 14.3, 14.7): put(snap(), at, 0.9, rng.uniform(-.4, .4))
put(crickets(2.1), 15.4, 0.12, 0.4); put(pour(1.6), 15.6, 0.6)
for at in np.linspace(16.5, 17.2, 5): put(clink(0.25, rng.uniform(2300, 3200)), at, 0.4, rng.uniform(-.3, .3))
put(engine(2.9, 26), 17.6, 0.6)
for at in np.arange(17.8, 19.3, 0.4): put(band(noise(0.25), 150, 800) * swell(0.25), at, 0.4)
put(engine(0.35, 15) * np.abs(np.sin(2 * np.pi * 9 * t(0.35))), 19.4, 0.6); put(splat(), 19.6, 0.7)
put(engine(3.5, 19, 0.6), 20.6, 0.75)
w = band(noise(2.4), 100, 400) * np.linspace(0.2, 1, int(2.4 * SR)) * swell(2.4) ** .3
put(w + 0.5 * band(noise(2.4), 600, 2500) * np.linspace(0, 1, int(2.4 * SR)), 21.4, 0.55)
put(wind(2.6, 250, 1500), 24.1, 0.8, -0.3); put(creak(1.4, 120), 24.8, 0.35, 0.4)
put(wind(2.0, 300, 900) * np.linspace(1, 0.3, int(2.0 * SR)), 26.7, 0.6, 0.2)
put(band(noise(2.1), 3000, 9000) * swell(2.1) + 0.3 * np.sin(2 * np.pi * 120 * t(2.1)) * swell(2.1), 28.8, 0.4)
for at in np.arange(31.0, 33.5, 1 / 12): put(click(0.03, rng.uniform(3000, 4200)), at, 0.35, rng.uniform(-.5, .5))
put(shimmer(1.2), 32.94, 0.45)
put(wind(4.0, 300, 1000), 34.9, 0.35, 0.3)
for k, at in enumerate(np.arange(35.0, 39.0, 0.6)):
    put(hiss(0.4), at, 0.25, -0.3); put(thud(0.2, 140, 25) + 0.4 * clink(0.2, 900), at + 0.38, 0.55)
put(wind(3.2, 150, 700), 39.4, 0.5)
put(band(noise(0.7), 800, 5000) * swell(0.7), 39.8, 0.35)
for at in (40.7, 41.0): put(click(0.04, 1800), at, 0.3)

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
