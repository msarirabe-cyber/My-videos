"""Seagull short mix: owner's voice (loudest) + synthesized SFX + light music bed. 48 kHz stereo wav.
usage: python3 make_audio.py OUT.wav"""
import sys, subprocess, numpy as np, wave
SR = 48000; DUR = 302 / 24 + 0.2
HERE = __file__.rsplit('/', 1)[0]
N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(4)

def load_voice():
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f'{HERE}/voice.mp3', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    v = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    out = np.zeros(N, np.float32); out[:min(N, len(v))] = v[:N]; return out

def lp(x, a):          # one-pole low-pass, a in (0,1): smaller = darker
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s += a * (x[i] - s); y[i] = s
    return y

def env(n, att, rel):
    e = np.ones(n, np.float32); a = int(att * SR); r = int(rel * SR)
    e[:a] = np.linspace(0, 1, a); e[-r:] *= np.linspace(1, 0, r); return e

def put(buf, x, at, gain=1.0):
    i = int(at * SR); j = min(N, i + len(x)); buf[i:j] += gain * x[:j - i]

sfx = np.zeros(N, np.float32)
# beach waves 0-7.3 s: slow swelling filtered noise
wv = lp(rng.standard_normal(int(7.6 * SR)).astype(np.float32), 0.05)
wv *= (0.55 + 0.45 * np.sin(2 * np.pi * np.arange(len(wv)) / SR / 3.2)) * env(len(wv), 0.3, 0.5)
put(sfx, wv / (np.abs(wv).max() + 1e-6), 0.0, 0.12)
# wing flaps while the gull is flying (flap clip 50 frames ~ 2 flaps/s): soft low thumps
for k in np.arange(0.05, 7.6, 0.5):
    n = int(0.09 * SR); x = lp(rng.standard_normal(n).astype(np.float32), 0.12) * env(n, 0.01, 0.07)
    put(sfx, x / (np.abs(x).max() + 1e-6), k, 0.13 if k < 6.2 else 0.16)
# gull cries: "kyow" - falling pitched tone with harmonics + rasp
def cry(dur, f0, f1):
    n = int(dur * SR); tt = np.arange(n) / SR; f = np.linspace(f0, f1, n) * (1 + 0.03 * np.sin(2 * np.pi * 28 * tt))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph) + 0.15 * rng.standard_normal(n)
    return (x * env(n, 0.02, dur * 0.5)).astype(np.float32) / 2
put(sfx, cry(0.35, 1500, 950), 0.25, 0.22); put(sfx, cry(0.28, 1450, 900), 0.75, 0.16)
put(sfx, cry(0.22, 1700, 1300), 6.2, 0.25)       # startled squawk at "scare"
put(sfx, cry(0.25, 1600, 1100), 2.95, 0.2)       # squawk as it darts back from his waving arms
# whooshes: camera glides + gull flying off
def whoosh(dur):
    n = int(dur * SR); x = rng.standard_normal(n).astype(np.float32)
    x = lp(x, 0.08) * np.sin(np.linspace(0, np.pi, n)) ** 2; return x / (np.abs(x).max() + 1e-6)
for at, g in ((1.4, 0.10), (3.6, 0.08), (6.3, 0.18), (7.1, 0.14), (8.3, 0.08), (10.2, 0.10)):
    put(sfx, whoosh(0.6), at, g)
for at in (2.75, 3.05, 3.35):                     # his arms swishing as he shoos it
    put(sfx, whoosh(0.25), at, 0.09)
# jungle from 7.1 s: low wind bed + insect trill + distant bird
n = N - int(7.1 * SR); jw = lp(rng.standard_normal(n).astype(np.float32), 0.02); jw /= np.abs(jw).max() + 1e-6
tt = np.arange(n) / SR
ins = np.sin(2 * np.pi * 4200 * tt) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 18 * tt))) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.4 * tt))
put(sfx, (jw * 0.10 + ins * 0.012) * env(n, 0.4, 0.4), 7.1)
# panther: low growl under "stare down" and a stronger one on "predator"
def growl(dur, g0):
    n = int(dur * SR); tt = np.arange(n) / SR
    am = 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 22 * tt + 3 * np.sin(2 * np.pi * 3 * tt)))
    x = lp(rng.standard_normal(n).astype(np.float32), 0.03) * am + 0.4 * np.sin(2 * np.pi * g0 * tt) * am
    return (x / (np.abs(x).max() + 1e-6) * env(n, 0.15, 0.4)).astype(np.float32)
put(sfx, growl(1.4, 70), 8.4, 0.22); put(sfx, growl(1.6, 60), 10.2, 0.38)
# low hit on "predator"
n = int(0.8 * SR); tt = np.arange(n) / SR
put(sfx, (np.sin(2 * np.pi * (55 * tt - 8 * tt * tt)) * np.exp(-tt * 5)).astype(np.float32), 10.28, 0.35)

# music bed: playful plucked loop on the beach (C major), tense low drone in the jungle
mus = np.zeros(N, np.float32)
notes = [261.6, 329.6, 392.0, 329.6, 293.7, 349.2, 440.0, 349.2]
for i, at in enumerate(np.arange(0.0, 7.0, 0.25)):
    f = notes[i % 8]; n = int(0.3 * SR); tt = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 12)
    put(mus, x.astype(np.float32), at, 0.06)
n = N - int(7.0 * SR); tt = np.arange(n) / SR
dr = (np.sin(2 * np.pi * 55 * tt) + 0.5 * np.sin(2 * np.pi * 82.4 * tt) + 0.3 * np.sin(2 * np.pi * 58.3 * tt)) * env(n, 0.6, 0.6)
put(mus, dr.astype(np.float32), 7.0, 0.07)

voice = load_voice()
mix = voice * 1.0 + sfx * 0.7 + mus * 0.8
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
st = np.stack([mix, mix], 1)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('wrote', sys.argv[1], round(DUR, 2), 's')
