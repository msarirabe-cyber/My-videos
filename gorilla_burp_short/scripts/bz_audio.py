"""Gorilla short mix: owner's voice (loudest) + synthesized SFX + music bed. 48 kHz stereo wav.
usage: python3 make_audio.py OUT.wav"""
import sys, os, subprocess, numpy as np, wave
from scipy.signal import lfilter, butter
SR = 48000; LAST = 350; DUR = LAST / 24 + 0.2
HERE = __file__.rsplit('/', 1)[0]
N = int(DUR * SR); rng = np.random.default_rng(7)

def load_voice():
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', '/mnt/project-files/gorilla_burp_short/voice_howto.mp3', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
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

sfx = np.zeros(N, np.float32); bur = np.zeros(N, np.float32)
# daytime zoo bed: light wind + birds
wind = norm(lowp(noise(DUR), 300)); put(sfx, wind * env(len(wind), 0.3, 0.6), 0, 0.10)
t = np.arange(N) / SR
bird = np.sin(2 * np.pi * (3200 + 500 * np.sin(2 * np.pi * 11 * t)) * t) * (np.sin(2 * np.pi * 0.7 * t) > 0.9)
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

def rustle(d, g=1.0): n = int(d * SR); return norm(bp(noise(d), 800, 6000)) * env(n, 0.02, d * 0.6) * g
def step(g=1.0):
    d = 0.12; n = int(d * SR); return norm(bp(noise(d), 120, 2500) * np.exp(-np.arange(n) / SR * 40)) * g
def buzz(d):          # "wrong" buzzer for the red X
    n = int(d * SR); tt = np.arange(n) / SR
    x = np.sign(np.sin(2 * np.pi * 110 * tt)) * 0.6 + np.sign(np.sin(2 * np.pi * 116 * tt)) * 0.4
    return norm(lowp(x.astype(np.float32), 2500)) * env(n, 0.01, 0.08)
put(sfx, whoosh(0.55), 0.0, 0.35)                       # falling past the wall
put(sfx, thud(1.0, 48), 0.48, 0.55); put(sfx, rustle(0.4), 0.5, 0.25)   # lands on his back in the grass
for at in (1.0, 4.2, 6.9):
    put(sfx, growl(0.6, 60, 0.6), at, 0.12)              # gorillas huffing
for k in np.arange(1.35, 2.3, 0.3): put(sfx, rustle(0.18, 0.6), k, 0.15)   # scrambles up
put(sfx, buzz(0.45), 2.45, 0.30)                        # red X lands
for k in np.arange(2.45, 3.4, 0.17): put(sfx, step(), k, 0.28)            # running steps
put(sfx, norm(bp(noise(0.35), 150, 1500)) * env(int(0.35 * SR), 0.02, 0.3), 3.35, 0.2)   # skids to a stop
put(sfx, rustle(0.3), 3.9, 0.22)                        # pulls the phone out of his pocket
put(sfx, whoosh(0.5), 4.8, 0.10)                        # camera pushes into the screen
put(bur, burp(0.6, 120) * 0.35, 6.72, 0.5)              # the burp in the video on his phone (v2: when the screen shows it)
put(sfx, rustle(0.35), 7.1, 0.2)                        # he crouches
put(bur, burp(0.75, 82), 7.85, 0.7)                     # his burp (mouth open 7.85-8.6)
put(bur, burp(0.75, 78), 9.55, 0.7)                     # and again ("do it for about one minute")
put(bur, burp(0.7, 54), 10.98, 0.95)                    # the gorilla burps back (mouth open 11.0-11.6)
for k in np.arange(12.35, DUR - 0.2, 0.55): put(sfx, step(0.7), k, 0.18)   # casual stroll out
mus = np.zeros(N, np.float32)
n = int(10.5 * SR); tt = np.arange(n) / SR
dr = (np.sin(2 * np.pi * 55 * tt) + 0.5 * np.sin(2 * np.pi * 82.4 * tt)) * env(n, 0.3, 0.5)
put(mus, dr.astype(np.float32), 0, 0.07)
for at in np.arange(0.0, 10.4, 0.5):
    m = int(0.25 * SR); x = np.sin(2 * np.pi * (60 - 30 * np.arange(m) / m) * np.arange(m) / SR) * np.exp(-np.arange(m) / SR * 14)
    put(mus, x.astype(np.float32), at, 0.07)
notes = [392.0, 493.9, 587.3, 493.9, 440.0, 523.3, 659.3, 523.3]
for i, at in enumerate(np.arange(11.8, DUR - 0.3, 0.25)):     # light plucky tune as he strolls off
    f = notes[i % 8]; m = int(0.3 * SR); tt2 = np.arange(m) / SR
    x = (np.sin(2 * np.pi * f * tt2) + 0.3 * np.sin(4 * np.pi * f * tt2)) * np.exp(-tt2 * 12)
    put(mus, x.astype(np.float32), at, 0.06)
voice = load_voice()
BG = float(os.environ.get('BURP_GAIN', 2.0))   # v3: 1.1 - burps sit beside the voice, no ducking anywhere
mix = voice * 1.0 + sfx * 0.25 + mus * 0.1 + bur * BG
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
st = np.stack([mix, mix], 1)
def wr(path, x):
    st2 = np.stack([x, x], 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st2, -1, 1) * 32767).astype(np.int16).tobytes())
if os.environ.get('STEMS'):     # v3: separate voice and effects stems, so the voice is processed on its own (never ducked)
    base = sys.argv[1][:-4]; wr(base + '_voice.wav', voice * 0.9); wr(base + '_fx.wav', (sfx * 0.25 + mus * 0.1 + bur * BG) * 0.9)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('wrote', sys.argv[1], round(DUR, 2), 's')
