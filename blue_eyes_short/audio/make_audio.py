"""Blue eyes mix: Solo's voice (loudest) + light SFX + a soft music bed. 48 kHz mono-to-stereo wav.
SFX (voice time): soft 'ting' on each glow ("one in ten / fifty / a hundred"), whooshes on the camera travels between
subjects, a soft pop when the comment card appears, and a long rising whoosh as the camera climbs over the huge crowd.
usage: python3 make_audio.py OUT.wav"""
import sys, subprocess, numpy as np, wave
from scipy.signal import lfilter, butter
SR = 48000; LAST = 361; DUR = LAST / 24 + 0.2
HERE = __file__.rsplit('/', 1)[0]
N = int(DUR * SR); rng = np.random.default_rng(11)


def load_voice():
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f'{HERE}/voice.mp3', '-f', 's16le', '-ac', '1',
                          '-ar', str(SR), '-'], capture_output=True).stdout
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
    i = int(at * SR); j = min(N, i + len(x));
    if j > i: buf[i:j] += gain * x[:j - i]
def noise(d): return rng.standard_normal(int(d * SR)).astype(np.float32)


def whoosh(d, lo=300, hi=2500, rise=True):
    n = int(d * SR); x = noise(d); out = np.zeros(n, np.float32); step = n // 24
    for k in range(24):                     # band sweeps up (or down)
        u = k / 23 if rise else 1 - k / 23; c = lo * (hi / lo) ** u
        seg = bp(x[k * step:(k + 1) * step + 2000], c * 0.7, min(c * 1.4, SR / 2 - 100))
        out[k * step:k * step + len(seg)][:len(seg)] += seg[:len(out[k * step:k * step + len(seg)])] * np.hanning(len(seg))[:len(out[k * step:k * step + len(seg)])]
    return norm(out) * np.sin(np.linspace(0, np.pi, n)).astype(np.float32)
def ting(f0=1760, d=0.9):
    t = np.arange(int(d * SR)) / SR
    x = np.sin(2 * np.pi * f0 * t) + 0.4 * np.sin(2 * np.pi * f0 * 2.01 * t) + 0.2 * np.sin(2 * np.pi * f0 * 3.02 * t)
    return (x * np.exp(-t * 5)).astype(np.float32) / 1.6
def click():
    t = np.arange(int(0.05 * SR)) / SR
    return (np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 180) + 0.5 * bp(noise(0.05), 2000, 7000) * np.exp(-t * 250)).astype(np.float32)
def buzzer(d=0.45):
    t = np.arange(int(d * SR)) / SR
    x = np.sign(np.sin(2 * np.pi * 110 * t)) * 0.5 + np.sign(np.sin(2 * np.pi * 116 * t)) * 0.5
    return (lowp(x.astype(np.float32), 1800) * env(len(t), 0.01, 0.08)).astype(np.float32)


sfx = np.zeros(N, np.float32)
for t_, f0 in ((1.533, 1568), (4.22, 1760), (8.68, 1976)): put(sfx, ting(f0), t_, 0.22)
for t_, d, up in ((2.45, 0.6, True), (3.05, 0.5, False), (5.1, 0.7, True), (6.0, 0.5, False), (7.6, 0.5, True),
                  (8.75, 0.6, True)):
    put(sfx, whoosh(d, rise=up), t_, 0.16)
put(sfx, click(), 7.45, 0.45)                     # comment card pops in
put(sfx, whoosh(1.1, 250, 3000, False), 10.2, 0.20)  # down over the plaza to the guy with the phone
put(sfx, click(), 11.84, 0.55)                   # his tap on Subscribe (the button turns grey on this frame)
put(sfx, whoosh(1.8, 200, 5000, True), 12.45, 0.24)  # pull back up to the huge crowd
# soft music bed: warm chord pad (C - Am - F - G, 2 s each) with a gentle pulse; ducked under the voice later
t = np.arange(N) / SR; music = np.zeros(N, np.float32)
chords = [(261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)]
for k in range(int(DUR / 2) + 1):
    i0 = int(k * 2 * SR); i1 = min(N, int((k + 1) * 2 * SR))
    if i0 >= N: break
    tt = t[i0:i1] - k * 2
    seg = sum(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2 * tt) for f in chords[k % 4])
    pulse = 0.65 + 0.35 * (np.sin(2 * np.pi * 4 * tt) > 0)
    music[i0:i1] = (seg * pulse * np.minimum(1, np.minimum(tt / 0.05, (2 - tt) / 0.1))).astype(np.float32)
music = lowp(norm(music), 2500)
voice = load_voice()
venv = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode='same'); duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.3), 0, 1)
mix = voice * 1.0 + sfx + music * 0.07 * duck.astype(np.float32)
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
out = sys.argv[1]
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    s = (np.clip(mix, -1, 1) * 32767).astype(np.int16); w.writeframes(np.repeat(s[:, None], 2, axis=1).tobytes())
print('wrote', out)
