"""Gorilla short mix: owner's voice (loudest) + synthesized SFX + music bed. 48 kHz stereo wav.
usage: python3 make_audio.py OUT.wav"""
import sys, subprocess, numpy as np, wave
from scipy.signal import lfilter, butter
SR = 48000; LAST = 372; DUR = LAST / 24 + 0.2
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
bur = np.zeros(N, np.float32)   # owner Dec 14: burps on their own track so they can be bigger than the other sounds
# forest bed: low wind + birds far off (daytime rainforest)
wind = norm(lowp(noise(DUR), 300)); put(sfx, wind * env(len(wind), 0.3, 0.6), 0, 0.10)
t = np.arange(N) / SR
bird = np.sin(2 * np.pi * (2900 + 400 * np.sin(2 * np.pi * 9 * t)) * t) * (np.sin(2 * np.pi * 0.9 * t) > 0.85)
put(sfx, bird.astype(np.float32), 0, 0.012)
def growl(d, f0, rough=1.0):
    n = int(d * SR); tt = np.arange(n) / SR
    am = 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 24 * tt + 3 * np.sin(2 * np.pi * 3 * tt)))
    x = lowp(noise(d), 600) * am * rough + 0.5 * np.sin(2 * np.pi * f0 * tt + 0.8 * np.sin(2 * np.pi * 5 * tt)) * am
    return norm(x) * env(n, 0.08, 0.35)
def roar(d, f0):
    n = int(d * SR); x = bp(noise(d), 300, 2600) * (0.7 + 0.3 * np.sin(2 * np.pi * 7 * np.arange(n) / SR))
    return norm(x + 0.9 * growl(d, f0)) * env(n, 0.05, 0.4)
def thud(g=1.0, f=55):
    d = 0.25; n = int(d * SR); tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * (f - 25 * tt / d) * tt) * np.exp(-tt * 18) + 0.4 * lowp(noise(d), 400) * np.exp(-tt * 30)
    return norm(x).astype(np.float32) * g
def burp(d, f0):
    n = int(d * SR); tt = np.arange(n) / SR
    am = 0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 22 * tt + 2 * np.sin(2 * np.pi * 2 * tt)))
    x = (np.sin(2 * np.pi * f0 * tt) + 0.6 * np.sin(2 * np.pi * 2 * f0 * tt)) * am + 0.5 * bp(noise(d), 150, 700) * am
    x = x + 0.8 * np.sin(2 * np.pi * (f0 / 2) * tt) * am          # sub layer: a big, chesty burp
    x = np.tanh(2.2 * norm(x))                                     # a little grit so it cuts through
    return norm(x).astype(np.float32) * env(n, 0.03, 0.25)
def whoosh(d):
    n = int(d * SR); return norm(bp(noise(d), 200, 1800) * np.sin(np.linspace(0, np.pi, n)) ** 2)
for k in np.arange(0.0, 1.5, 0.27):         # knuckle-walk charge: heavy thuds (gorilla skids to a stop by 1.7 s)
    put(sfx, thud(), k, 0.42)
put(sfx, roar(1.1, 70), 0.45, 0.32)          # charge roar (mouth open)
put(sfx, norm(bp(noise(0.5), 150, 1500)) * env(int(0.5 * SR), 0.02, 0.4), 1.38, 0.22)   # skids to a stop in the leaves
for k in (1.7, 1.95):                         # Jake's step back
    put(sfx, norm(bp(noise(0.12), 120, 2500) * np.exp(-np.arange(int(0.12 * SR)) / SR * 40)), k, 0.25)
put(sfx, whoosh(0.5), 3.5, 0.10)              # he crouches (clothes rustle)
for k in np.arange(5.55, 6.4, 0.11):          # chest beats as it rears
    put(sfx, thud(0.8, 90), k, 0.22)
put(sfx, roar(1.2, 62), 5.7, 0.26)            # rearing roar
put(bur, burp(1.4, 76), 7.1, 0.75)            # owner: Jake's burp loud and powerful (jaw open 7.0-8.55)
put(sfx, thud(1.0, 50), 9.25, 0.35)           # the gorilla sits down
put(bur, burp(0.95, 56), 11.82, 0.9)          # owner: the gorilla's big burp back (jaw open 11.65-12.7)
for at, g in ((1.4, 0.10), (2.3, 0.08), (9.9, 0.08), (13.1, 0.10)):
    put(sfx, whoosh(0.6), at, g)                # camera moves
# music: tense low pulse until "congratulations", then a light plucky tune
mus = np.zeros(N, np.float32)
n = int(12.4 * SR); tt = np.arange(n) / SR
dr = (np.sin(2 * np.pi * 55 * tt) + 0.5 * np.sin(2 * np.pi * 82.4 * tt) + 0.3 * np.sin(2 * np.pi * 58.3 * tt)) * env(n, 0.3, 0.5)
put(mus, dr.astype(np.float32), 0, 0.07)
for at in np.arange(0.0, 12.2, 0.5):
    m = int(0.25 * SR); x = np.sin(2 * np.pi * (60 - 30 * np.arange(m) / m) * np.arange(m) / SR) * np.exp(-np.arange(m) / SR * 14)
    put(mus, x.astype(np.float32), at, 0.08 if at < 7 else 0.05)
notes = [392.0, 493.9, 587.3, 493.9, 440.0, 523.3, 659.3, 523.3]
for i, at in enumerate(np.arange(12.4, DUR - 0.3, 0.25)):
    f = notes[i % 8]; m = int(0.3 * SR); tt = np.arange(m) / SR
    x = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 12)
    put(mus, x.astype(np.float32), at, 0.06)

voice = load_voice()
mix = voice * 1.0 + sfx * 0.2 + mus * 0.1 + bur * 2.2   # owner Dec 14: background WAY lower, burps WAY louder, sfx a little up from 0.1
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
st = np.stack([mix, mix], 1)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('wrote', sys.argv[1], round(DUR, 2), 's')
