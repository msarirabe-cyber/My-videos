#!/usr/bin/env python3
"""Synthesize skyscraper_short sound effects (numpy only) and mix under the voice.
Output: burj_short/audio/sfx_mix.wav, 48 kHz stereo, 42.6 s. No music.
Voice is untouched; effects sit ~12 dB under the voice RMS."""
import os, subprocess, wave
import numpy as np

SR = 48000
DUR = 17.0
N = int(SR * DUR)
HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = os.path.join(HERE, '..', 'skyscraper_voice.mp3')
OUT = os.path.join(HERE, 'mix.wav')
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


def grunt(d=0.35, f0=105):
    """short voiced effort grunt: glottal saw through two vowel formants"""
    tt = t(d); f = f0 * (1 + 0.15 * np.sin(np.pi * tt / d))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(k * ph) / k for k in range(1, 30))
    x = band(x, 300, 700) + 0.6 * band(x, 1000, 1400) + 0.15 * band(noise(d), 300, 2000)
    return x * np.sin(np.pi * np.linspace(0, 1, len(tt))) ** 0.7

def shutter(d=0.09):
    a = band(noise(0.025), 2000, 9000) * env_exp(0.025, 120)
    b = band(noise(0.03), 1500, 7000) * env_exp(0.03, 110)
    x = np.zeros(int(d * SR)); x[:len(a)] += a; i = int(0.05 * SR); x[i:i + len(b)] += b[:len(x) - i]
    return x

def flashpop(d=0.25):
    tt = t(d); return band(noise(d), 3000, 12000) * env_exp(d, 25) + 0.4 * np.sin(2 * np.pi * 4200 * tt) * env_exp(d, 40)

def beep(d=0.18, f=1750):
    tt = t(d); return np.sin(2 * np.pi * f * tt) * (tt < d * 0.9)

def bigclick(d=0.18):
    tt = t(d); return band(noise(d), 600, 6000) * env_exp(d, 60) + 0.8 * np.sin(2 * np.pi * 180 * tt) * env_exp(d, 30)

# ---- timeline (Whisper times, word_times.json) ----
put(wind(17.0), 0.0, 0.10)                            # wind at the top (under everything; lower during street + flashback)
put(scrape(0.35), 0.05, 0.35, -0.2)                   # fingers scraping the ledge (slip)
put(scrape(0.25), 0.28, 0.35, 0.2)
put(whoosh(1.45, 120, 2500), 0.42, 0.55)              # whoosh while falling
put(thud(0.3, 70, 18), 1.88, 0.45)                    # lands on his feet
put(bigclick(), 2.30, 0.7)                            # the big button CLICK
put(thud(0.45, 50, 10), 3.35, 0.6)                    # soft thud: falls on his back
for tt_ in (6.40, 6.75, 7.20):                        # camera shutters + flash pops (flashback); 4.95 dropped: its click read as a "k" right before "he" once "lowkirk" was cut; 5.65 falls in the cut
    put(shutter(), tt_ - 0.04, 0.35, 0.3); put(flashpop(), tt_, 0.25, -0.2)
put(beep(), 7.75, 0.25, 0.3)                          # phone record beep
for tt_ in (9.25, 10.85, 12.10, 12.55):               # grunts on the pull-ups (3rd one twice, struggling)
    put(grunt(0.4 if tt_ < 12 else 0.55, 100 if tt_ < 12 else 92), tt_, 0.30)
put(scrape(0.45), 13.25, 0.4, -0.2)                   # fingers sliding off
put(scrape(0.3), 13.55, 0.35, 0.2)
put(whoosh(3.2, 120, 2500), 13.80, 0.55)              # the same fall as shot 1: wind rush to the last frame
# wind dips while on the street / in the flashback
def duck(a, b, g):
    i, j = int(a * SR), int(b * SR); sfx[i:j] *= g
voice = load_voice()
vr = np.sqrt(np.mean(voice[np.abs(voice).sum(1) > 1e-3] ** 2))
sr_ = np.sqrt(np.mean(sfx[np.abs(sfx).sum(1) > 1e-4] ** 2))
sfx *= (vr / max(sr_, 1e-9)) * 10 ** (-12 / 20)       # effects ~12 dB under the voice
mix = voice + sfx
mix /= max(1.0, np.max(np.abs(mix)) / 0.97)
def save(x, path):
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
save(mix, OUT)
save(voice / max(1.0, np.max(np.abs(voice)) / 0.97), os.path.join(HERE, 'voice_only.wav'))
save(sfx / max(1.0, np.max(np.abs(sfx)) / 0.97), os.path.join(HERE, 'sfx_only.wav'))
print('audio ok')
