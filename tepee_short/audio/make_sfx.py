#!/usr/bin/env python3
"""Synthesize tepee_short sound effects (numpy only) and mix under the voice.
Output: burj_short/audio/sfx_mix.wav, 48 kHz stereo, 51.6 s. No music.
Voice is untouched; effects sit ~12 dB under the voice RMS."""
import os, subprocess, wave
import numpy as np

SR = 48000
DUR = 51.6
N = int(SR * DUR)
HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = os.path.join(HERE, '..', 'tepee_voice.mp3')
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
def knock(d=0.25, f=320):          # wooden pole knocking on pole
    tt = t(d); return (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 2.3 * tt)) * env_exp(d, 30) + 0.3 * band(noise(d), 500, 4000) * env_exp(d, 60)
def rustle(d):                     # hide / leather rustle
    return band(noise(d), 700, 6000) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 7 * t(d)))) * swell(d) ** 0.6
def grass_drag(d):
    return band(noise(d), 1500, 7000) * (0.6 + 0.4 * np.sin(2 * np.pi * 2 * t(d))) * swell(d) ** 0.3
def fire_roar(d):
    return band(noise(d), 60, 400) * swell(d) ** 0.2

# --- timeline (seconds = PLAN.txt word times) ---
put(wind(DUR, 150, 900), 0.0, 0.45)                       # prairie wind bed, whole video
put(grass_drag(DUR) * 0.5, 0.0, 0.18, 0.2)                # grass rustle bed
put(whoosh(0.4, 300, 3000), 1.1, 0.35)                     # tipi dissolves
put(grass_drag(1.8), 1.1, 0.5, -0.4)                       # bundle sliding over the grass
for k in range(3): put(grass_drag(0.9), 3.0 + 0.08 * k, 0.4, -0.2); put(knock(0.2, 260), 3.95 + 0.07 * k, 0.6)
for k in range(3): put(knock(0.15, 380), 4.95 + 0.05 * k, 0.4)   # poles lean together
put(wind(1.4, 250, 2000), 5.4, 0.9, -0.6)                  # gust
for k in range(3): put(thud(0.35, 70, 12) + 0.6 * knock(0.35, 200), 6.22 + 0.09 * k, 0.9, 0.2)  # they fall
for k in range(3): put(grass_drag(0.5), 6.6 + 0.05 * k, 0.35)
put(rustle(0.5) * 0.6 + 0.4 * creak(0.5, 300), 7.35, 0.55)   # rope winds tight
put(creak(0.8, 160), 8.3, 0.45); put(whoosh(0.7, 100, 700), 8.3, 0.5)
for k in range(3): put(knock(0.2, 240), 9.05 + 0.15 * k, 0.6)    # feet spread, settle
for k in range(17): put(whoosh(0.35, 300, 2500), 10.05 + 0.085 * k, 0.25, -0.5 + k / 17); put(knock(0.18, rng.uniform(260, 420)), 10.85 + 0.085 * k, 0.5, -0.4 + k / 20)
put(wind(2.4, 400, 3200), 12.3, 1.0, -0.7); put(tone(1.6, 520) * swell(1.6) * 0.15 + band(noise(1.6), 900, 1400) * swell(1.6), 12.6, 0.4)  # howl
for k in range(9): put(click(0.04, 1400), 14.9 + k * 0.178 + 0.08, 0.35); put(rustle(0.12), 14.9 + k * 0.178 + 0.1, 0.25)  # awl + sinew
put(rustle(0.9), 16.6, 0.4); put(whoosh(0.9, 150, 1200), 16.6, 0.4)
put(rustle(1.4), 17.5, 0.8, 0.2)                           # cover wraps
put(snap(0.15), 20.0, 0.6); put(crackle(31.0, 28), 20.1, 0.55); put(fire_roar(26.0), 20.4, 0.35)
put(whoosh(1.2, 80, 500), 21.2, 0.35)
put(grass_drag(1.2), 23.0, 0.3)                             # her steps out
put(rustle(0.5), 25.6, 0.4); put(rustle(0.4), 25.9, 0.35)  # flaps
put(creak(0.9, 220) + 0.5 * rustle(0.9), 27.2, 0.55)       # flap pole swings
put(whoosh(1.2, 200, 900), 27.6, 0.35)                      # smoke draws out
put(wind(1.6, 300, 1500), 29.6, 0.8, -0.3)                  # cold air rushes in
put(rustle(0.9), 31.5, 0.6)                                 # liner rises
put(whoosh(3.5, 150, 900), 33.4, 0.5); put(whoosh(1.5, 300, 1500), 36.4, 0.6)
put(wind(2.8, 120, 900), 37.5, 1.0, -0.8); put(creak(1.4, 120), 38.4, 0.35)  # west wind, poles strain
put(creak(1.8, 150), 40.6, 0.5)                             # the cone tilts
put(shimmer(1.4), 44.6, 0.25)  # sunrise
put(rustle(0.8), 46.0, 0.6)
for k in range(20): put(knock(0.18, rng.uniform(200, 380)), 47.15 + 0.055 * k, 0.45, rng.uniform(-.5, .5))
put(grass_drag(2.4), 49.2, 0.5, 0.3)

voice = load_voice()
vr = np.sqrt(np.mean(voice[voice[:, 0] ** 2 > 1e-5] ** 2))
sr_ = np.sqrt(np.mean(sfx[np.abs(sfx[:, 0]) > 1e-4] ** 2))
sfx *= vr * 10 ** (-13 / 20) / sr_
mix = voice + sfx
over = np.max(np.abs(mix), axis=1)
g = np.minimum(1, np.where(over > 0.97, 0.97 / np.maximum(over, 1e-9), 1))
k = int(0.02 * SR); g = np.convolve(np.minimum(g, 1), np.ones(k) / k, 'same')
mix = np.clip(voice + sfx * g[:, None], -0.99, 0.99)
pcm = (mix * 32767).astype('<i2')
with wave.open(OUT, 'wb') as w_:
    w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes(pcm.tobytes())
print('wrote', OUT, len(pcm) / SR, 's  voice rms', round(20 * np.log10(vr), 1), 'dB')
