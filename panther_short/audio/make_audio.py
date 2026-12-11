"""Panther short mix: owner's voice (loudest) + synthesized SFX + music bed. 48 kHz stereo wav.
usage: python3 make_audio.py OUT.wav"""
import sys, subprocess, numpy as np, wave
from scipy.signal import lfilter, butter
SR = 48000; LAST = 488; DUR = LAST / 24 + 0.2
HERE = __file__.rsplit('/', 1)[0]
N = int(DUR * SR); rng = np.random.default_rng(7)

def load_voice():
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f'{HERE}/voice.mp3', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    v = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    out = np.zeros(N, np.float32); out[:min(N, len(v))] = v[:N]; return out
def bp(x, lo, hi, o=2):
    b, a = butter(o, [lo / (SR / 2), hi / (SR / 2)], 'band'); return lfilter(b, a, x).astype(np.float32)
def lowp(x, hi, o=2):
    b, a = butter(o, hi / (SR / 2)); return lfilter(b, a, x).astype(np.float32)
def env(n, att, rel):
    e = np.ones(n, np.float32); a = max(1, int(att * SR)); r = max(1, int(rel * SR))
    e[:a] = np.linspace(0, 1, a); e[-r:] *= np.linspace(1, 0, r); return e
def norm(x): return x / (np.abs(x).max() + 1e-6)
def put(buf, x, at, gain=1.0):
    i = int(at * SR); j = min(N, i + len(x)); buf[i:j] += gain * x[:j - i]
def noise(d): return rng.standard_normal(int(d * SR)).astype(np.float32)

sfx = np.zeros(N, np.float32)
# night jungle bed: low wind + cricket chirps + a far frog, all the way (the zoo is outdoors too)
wind = norm(lowp(noise(DUR), 300)); put(sfx, wind * env(len(wind), 0.3, 0.6), 0, 0.10)
t = np.arange(N) / SR
chirp = np.sin(2 * np.pi * 4600 * t) * (np.sin(2 * np.pi * 30 * t) > 0.3) * (np.sin(2 * np.pi * 0.7 * t) > -0.2)
put(sfx, chirp.astype(np.float32), 0, 0.010)
chirp2 = np.sin(2 * np.pi * 3700 * t) * (np.sin(2 * np.pi * 22 * t + 1) > 0.5) * (np.sin(2 * np.pi * 0.45 * t + 2) > 0.1)
put(sfx, chirp2.astype(np.float32), 0, 0.008)
def growl(d, f0, rough=1.0):
    n = int(d * SR); tt = np.arange(n) / SR
    am = 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 24 * tt + 3 * np.sin(2 * np.pi * 3 * tt)))
    x = lowp(noise(d), 500) * am * rough + 0.5 * np.sin(2 * np.pi * f0 * tt + 0.8 * np.sin(2 * np.pi * 5 * tt)) * am
    return norm(x) * env(n, 0.12, 0.35)
def snarl(d):
    n = int(d * SR); x = bp(noise(d), 900, 4200) * np.exp(-np.arange(n) / SR * 3)
    return norm(x + 0.6 * growl(d, 90)) * env(n, 0.02, 0.2)
put(sfx, growl(1.6, 65), 0.6, 0.30)          # "panthers": low growl from the ring
put(sfx, growl(1.2, 75), 1.5, 0.18)
put(sfx, growl(1.0, 70), 2.2, 0.28)          # front panther drops into its crouch
put(sfx, snarl(0.7), 7.35, 0.30)             # they flinch at the yell
put(sfx, growl(1.4, 60), 11.0, 0.18)         # eyes locked
put(sfx, growl(1.6, 58), 14.0, 0.22)         # the lone hunter
def step(g=1.0):
    d = 0.12; n = int(d * SR); x = bp(noise(d), 120, 2500) * np.exp(-np.arange(n) / SR * 40)
    return norm(x) * g
for k in (1.78, 2.02, 2.25):                 # he bolts (leaves crunch)
    put(sfx, step(), k, 0.35)
for k in np.arange(9.0, 12.6, 0.62):         # slow steps backward
    put(sfx, step(), k, 0.22)
def whoosh(d):
    n = int(d * SR); return norm(bp(noise(d), 200, 1800) * np.sin(np.linspace(0, np.pi, n)) ** 2)
for at, g in ((0.85, 0.12), (1.75, 0.10), (4.9, 0.08), (5.85, 0.08), (12.6, 0.12), (16.1, 0.12), (17.7, 0.10)):
    put(sfx, whoosh(0.6), at, g)
for at in (5.05, 6.0, 6.95):                  # sleeves swishing as the arms go up / wide / up
    put(sfx, whoosh(0.3), at, 0.09)
# the zoo: soft crowd murmur fades in under "at the zoo" + a camera click
n = N - int(16.8 * SR)
mur = bp(noise(n / SR), 250, 1400) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 3.3 * np.arange(n) / SR + 2 * np.sin(2 * np.pi * 0.7 * np.arange(n) / SR))))
put(sfx, norm(mur) * env(n, 1.2, 0.5), 16.8, 0.10)
click = norm(bp(noise(0.03), 2000, 8000)) * env(int(0.03 * SR), 0.001, 0.02)
put(sfx, click, 18.9, 0.25)

# music: tense low pulse until the twist, then a light plucky tune
mus = np.zeros(N, np.float32)
n = int(12.7 * SR); tt = np.arange(n) / SR
dr = (np.sin(2 * np.pi * 55 * tt) + 0.5 * np.sin(2 * np.pi * 82.4 * tt) + 0.3 * np.sin(2 * np.pi * 58.3 * tt)) * env(n, 0.3, 0.5)
put(mus, dr.astype(np.float32), 0, 0.07)
for at in np.arange(0.0, 12.5, 0.5):          # heartbeat-like low hits
    m = int(0.25 * SR); x = np.sin(2 * np.pi * (60 - 30 * np.arange(m) / m) * np.arange(m) / SR) * np.exp(-np.arange(m) / SR * 14)
    put(mus, x.astype(np.float32), at, 0.10 if at < 7 else 0.14)
notes = [392.0, 493.9, 587.3, 493.9, 440.0, 523.3, 659.3, 523.3]
for i, at in enumerate(np.arange(12.75, DUR - 0.3, 0.25)):
    f = notes[i % 8]; m = int(0.3 * SR); tt = np.arange(m) / SR
    x = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 12)
    put(mus, x.astype(np.float32), at, 0.06)

voice = load_voice()
mix = voice * 1.0 + sfx * 0.7 + mus * 0.8
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
st = np.stack([mix, mix], 1)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('wrote', sys.argv[1], round(DUR, 2), 's')
