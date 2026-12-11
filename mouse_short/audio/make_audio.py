"""Mouse short mix: owner's voice (loudest) + synthesized SFX + light music bed. 48 kHz stereo wav.
usage: python3 make_audio.py OUT.wav    (times = timeline seconds, 24 fps, before the 1.1x speed-up)"""
import sys, subprocess, numpy as np, wave
SR = 48000; DUR = 318 / 24 + 0.2
HERE = __file__.rsplit('/', 1)[0]
N = int(DUR * SR); rng = np.random.default_rng(7)
def load_voice():
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f'{HERE}/voice.mp3', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    v = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    out = np.zeros(N, np.float32); out[:min(N, len(v))] = v[:N]; return out
def lp(x, a):
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s += a * (x[i] - s); y[i] = s
    return y
def env(n, att, rel):
    e = np.ones(n, np.float32); a = max(1, int(att * SR)); r = max(1, int(rel * SR))
    e[:a] = np.linspace(0, 1, a); e[-r:] *= np.linspace(1, 0, r); return e
def put(buf, x, at, gain=1.0):
    i = int(at * SR); j = min(N, i + len(x)); buf[i:j] += gain * x[:j - i]
def norm(x): return (x / (np.abs(x).max() + 1e-6)).astype(np.float32)
def squeak(dur, f0, f1):
    n = int(dur * SR); tt = np.arange(n) / SR; f = np.linspace(f0, f1, n) * (1 + 0.04 * np.sin(2 * np.pi * 30 * tt))
    ph = 2 * np.pi * np.cumsum(f) / SR; return norm((np.sin(ph) + 0.3 * np.sin(2 * ph)) * env(n, 0.01, dur * 0.4))
def whoosh(dur, a=0.08):
    n = int(dur * SR); x = lp(rng.standard_normal(n).astype(np.float32), a) * np.sin(np.linspace(0, np.pi, n)) ** 2; return norm(x)
def thud(dur, f0):
    n = int(dur * SR); tt = np.arange(n) / SR; return norm(np.sin(2 * np.pi * (f0 * tt - 10 * tt * tt)) * np.exp(-tt * 9))
def gurgle(dur):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = 90 + 60 * np.abs(np.sin(2 * np.pi * 7 * tt)) + 40 * rng.standard_normal(n).cumsum() / np.sqrt(n) / 10
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sin(2 * np.pi * 11 * tt)) + 0.3 * lp(rng.standard_normal(n).astype(np.float32), 0.03)
    return norm(x * env(n, 0.05, 0.2))
sfx = np.zeros(N, np.float32)
# room tone at night (0-2.0) and in the ER (4.7-end: soft ventilation + heart monitor beeps)
n = int(2.0 * SR); put(sfx, norm(lp(rng.standard_normal(n).astype(np.float32), 0.01)) * env(n, 0.2, 0.3), 0.0, 0.04)
n = N - int(4.7 * SR); put(sfx, norm(lp(rng.standard_normal(n).astype(np.float32), 0.02)) * env(n, 0.3, 0.3), 4.7, 0.05)
for at in np.arange(4.9, DUR - 0.3, 0.85):
    m = int(0.09 * SR); tt = np.arange(m) / SR; put(sfx, (np.sin(2 * np.pi * 1000 * tt) * env(m, 0.005, 0.05)).astype(np.float32), at, 0.05)
# scurrying feet + squeaks as it runs up his chest; gulp as it slips in; slide down the throat
for at in np.arange(0.0, 1.25, 0.07):
    m = int(0.02 * SR); put(sfx, norm(rng.standard_normal(m).astype(np.float32) * env(m, 0.002, 0.015)), at, 0.06)
put(sfx, squeak(0.18, 3200, 2600), 0.35, 0.12); put(sfx, squeak(0.14, 3400, 2900), 0.95, 0.1)
put(sfx, thud(0.25, 140), 1.25, 0.3)                      # gulp
put(sfx, whoosh(0.9, 0.04), 1.35, 0.22)                    # sliding down
put(sfx, thud(0.3, 90), 1.9, 0.25)                         # lands in the stomach
def retch(dur):        # dry heave: a throaty strained 'hurk' (no vomit sound)
    n = int(dur * SR); tt = np.arange(n) / SR
    x = lp(rng.standard_normal(n).astype(np.float32), 0.06) * (0.6 + 0.4 * np.sin(2 * np.pi * 35 * tt)) + 0.5 * np.sin(2 * np.pi * (140 - 60 * tt / tt[-1]) * tt)
    return norm(x * env(n, 0.03, dur * 0.6))
put(sfx, retch(0.35), 2.6, 0.30); put(sfx, retch(0.4), 3.0, 0.34)    # he gags over the toilet
n_ = int(1.5 * SR); put(sfx, norm(lp(rng.standard_normal(n_).astype(np.float32), 0.015)) * env(n_, 0.1, 0.2), 2.0, 0.05)   # bathroom room tone
put(sfx, gurgle(0.5), 3.68, 0.30); put(sfx, gurgle(0.45), 4.05, 0.26)  # stomach heaves in the X-ray
put(sfx, squeak(0.12, 3000, 3300), 4.3, 0.08)              # still in there
put(sfx, whoosh(0.5), 1.8, 0.14)                           # through black to the bathroom
put(sfx, whoosh(0.8), 4.45, 0.2)                           # camera flies out to the ER
put(sfx, whoosh(0.6, 0.05), 6.6, 0.1)                      # glide to the doctor
put(sfx, whoosh(1.0, 0.03), 8.1, 0.18)                     # tube slides down
put(sfx, thud(0.2, 200), 9.35, 0.15)                       # tip reaches it
put(sfx, whoosh(0.8, 0.06), 9.5, 0.2)                      # pulled up
m = int(0.12 * SR); tt = np.arange(m) / SR
put(sfx, norm(np.sin(2 * np.pi * (300 + 900 * tt / tt[-1]) * tt) * env(m, 0.005, 0.08)), 10.2, 0.25)   # pop out
put(sfx, squeak(0.2, 2800, 3500), 10.35, 0.14); put(sfx, squeak(0.15, 3300, 3700), 11.7, 0.1)
put(sfx, thud(0.15, 260), 10.8, 0.1)                       # lands on his chest
# music: playful pluck loop (C major); darker for the X-ray; bright resolve for the pet
mus = np.zeros(N, np.float32)
notes = [261.6, 329.6, 392.0, 329.6, 293.7, 349.2, 440.0, 349.2]
for i, at in enumerate(np.arange(0.0, DUR - 0.5, 0.25)):
    f = notes[i % 8] * (0.84 if 1.4 < at < 4.6 or 8.6 < at < 10.2 else 1.0); m = int(0.3 * SR); tt = np.arange(m) / SR
    put(mus, ((np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 12)).astype(np.float32), at, 0.05)
for f in (523.3, 659.3, 784.0):
    m = int(1.6 * SR); tt = np.arange(m) / SR; put(mus, (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 2)).astype(np.float32), 10.85, 0.04)
voice = load_voice()
mix = voice * 1.0 + sfx * 0.7 + mus * 0.8
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
st = np.stack([mix, mix], 1)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('wrote', sys.argv[1], round(DUR, 2), 's')
