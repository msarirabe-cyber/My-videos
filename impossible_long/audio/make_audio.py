"""impossible_long mix: Solo's voice (loudest) + soft numpy-made SFX + a light music bed (from ring_finger_short).
Times are voice seconds (il_words.json): a soft whoosh on each camera travel between people, a cloth pat (palm near
the shoulder), a muffled strained hum (nose pinched), a phone tap + pop (subscribe), a soft table knock (ring finger),
a creak (chair), a gulp (swallow), a sneeze, a short tick as the eyes jump, and a soft pop as each red mark appears.
usage: python3 make_audio.py OUT.wav"""
import os, sys, subprocess, numpy as np, wave, json
from scipy.signal import lfilter, butter
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
W = json.load(open(os.path.join(HERE, '..', 'il_words.json')))
LAST = int(round((W[-1][1] + 1.7) * 24)) + 1; DUR = LAST / 24 + 0.2
N = int(DUR * SR); rng = np.random.default_rng(29)


def load_voice():
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f'{HERE}/voice.mp3', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    out = np.zeros(N, np.float32); out[:min(N, len(v))] = v[:N]; return out
def bp(x, lo, hi, o=2): b, a = butter(o, [lo / (SR / 2), hi / (SR / 2)], 'band'); return lfilter(b, a, x).astype(np.float32)
def lowp(x, hi, o=2): b, a = butter(o, hi / (SR / 2)); return lfilter(b, a, x).astype(np.float32)
def norm(x): return (x / (np.abs(x).max() + 1e-6)).astype(np.float32)
def put(buf, x, at, gain=1.0):
    i = int(at * SR); j = min(N, i + len(x))
    if j > i: buf[i:j] += gain * x[:j - i]
def noise(d): return rng.standard_normal(int(d * SR)).astype(np.float32)
def whoosh(d, lo=300, hi=2500, rise=True, peak=0.5):
    n = int(d * SR); x = noise(d + 0.1); out = np.zeros(n, np.float32); K = 24; step = n // K
    for k in range(K):
        u = k / (K - 1) if rise else 1 - k / (K - 1); c = lo * (hi / lo) ** u
        seg = bp(x[k * step:k * step + step + 2000], c * 0.7, min(c * 1.4, SR / 2 - 100))
        m = min(len(seg), n - k * step); out[k * step:k * step + m] += (seg * np.hanning(len(seg)))[:m]
    u = np.linspace(0, 1, n)
    e = np.where(u < peak, np.sin(np.pi / 2 * u / peak), np.cos(np.pi / 2 * (u - peak) / (1 - peak))) ** 2
    return norm(out) * e.astype(np.float32)
def tap():
    t = np.arange(int(0.04 * SR)) / SR
    return (0.6 * np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 220) + 0.5 * bp(noise(0.04), 1500, 6000) * np.exp(-t * 300)).astype(np.float32)
def pop(f0=500, f1=1200):
    t = np.arange(int(0.09 * SR)) / SR; f = f0 + (f1 - f0) * (t / t[-1])
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45) * np.minimum(1, t / 0.004)).astype(np.float32)
def pat():
    t = np.arange(int(0.14 * SR)) / SR
    return (0.7 * lowp(noise(0.14), 1200) * np.exp(-t * 40) + 0.4 * np.sin(2 * np.pi * 140 * t) * np.exp(-t * 50)).astype(np.float32)
def knock():
    t = np.arange(int(0.12 * SR)) / SR
    return (0.8 * np.sin(2 * np.pi * 210 * t) * np.exp(-t * 60) + 0.3 * bp(noise(0.12), 400, 2500) * np.exp(-t * 90)).astype(np.float32)
def creak(d=0.5):
    t = np.arange(int(d * SR)) / SR; f = 90 + 40 * np.sin(2 * np.pi * 3 * t)
    x = (np.sin(2 * np.pi * np.cumsum(f) / SR) > 0.6).astype(np.float32) * np.exp(-((t - d / 2) / (d / 3)) ** 2)
    return bp(x, 300, 2200) * 0.8
def gulp():
    t = np.arange(int(0.22 * SR)) / SR; f = 260 - 140 * t / t[-1]
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / t[-1]) ** 2 * 0.8 + 0.15 * lowp(noise(0.22), 800) * np.exp(-t * 20)).astype(np.float32)
def hum(d):
    t = np.arange(int(d * SR)) / SR; f = 165 * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t)) * (1 - 0.06 * t / t[-1])
    ph = np.cumsum(f) / SR; x = np.sin(2 * np.pi * ph) + 0.5 * np.sin(4 * np.pi * ph) + 0.25 * np.sin(6 * np.pi * ph)
    env = np.minimum(1, t / 0.08) * np.clip((t[-1] - t) / 0.25, 0, 1) * (1 - 0.5 * t / t[-1])
    return lowp((x * env).astype(np.float32), 600, 2)
def sneeze():
    a = 0.35; t = np.arange(int(a * SR)) / SR                      # quick in-breath, then the burst
    inb = bp(noise(a), 1500, 5000) * (t / a) ** 2 * 0.35
    b = 0.32; tb = np.arange(int(b * SR)) / SR
    burst = (bp(noise(b), 600, 6000) * np.exp(-tb * 9) * np.minimum(1, tb / 0.01) + 0.3 * np.sin(2 * np.pi * 220 * tb) * np.exp(-tb * 14))
    return norm(np.concatenate([inb, burst]).astype(np.float32))
def tick():
    t = np.arange(int(0.025 * SR)) / SR; return (np.sin(2 * np.pi * 2600 * t) * np.exp(-t * 300)).astype(np.float32)


def wd(w, n=1):
    k = 0
    for a, b, x in W:
        if x.strip('.,!?').lower() == w:
            k += 1
            if k == n: return a, b
    raise KeyError((w, n))


sfx = np.zeros(N, np.float32)
# camera travels from one person to the next (soft, low; the camera is brisk-to-slow)
for at, d in ((wd('your', 1)[0] - 0.9, 1.0), (wd('pinch')[0] - 0.7, 1.0), (wd('put', 2)[0] - 0.6, 1.0), (wd('fold')[0] - 1.2, 1.3),
              (wd('try', 1)[0] - 0.6, 1.1), (wd('sit')[0] - 0.6, 0.9), (wd('balance')[1] + 0.1, 1.6), (wd('try', 2)[0] - 0.6, 1.0),
              (wd('put', 3)[0] - 0.8, 1.2), (wd('look')[0] - 0.4, 0.9), (wd('and', 9)[0] - 0.3 if False else wd('kiss')[0] - 0.9, 1.1)):
    put(sfx, whoosh(d, 250, 2200, False, peak=0.35), at, 0.10)
put(sfx, whoosh(1.0, 400, 2600, False, peak=0.12), 0.0, 0.13)                     # easing back from the host's face
put(sfx, pat(), wd('shoulder')[0] + 0.25, 0.30)
h0 = wd('hum')[0]; put(sfx, hum(1.4), h0 + 0.05, 0.22)
TAP = wd('button')[1] + 0.05; put(sfx, tap(), TAP, 0.40); put(sfx, pop(), TAP + 0.03, 0.20)
put(sfx, knock(), wd('lift')[0] + 0.1, 0.18)
put(sfx, creak(0.5), wd('stand')[0] + 0.2, 0.20); put(sfx, creak(0.4), wd("can't", 2)[0], 0.16)
put(sfx, gulp(), wd('swallow', 1)[0] + 0.05, 0.30); put(sfx, gulp(), wd('swallow', 2)[0] + 0.05, 0.26)
put(sfx, sneeze(), wd('body')[0] - 0.30, 0.33)
for t_ in (wd('left', 3)[0] - 0.25, wd('right')[0] + 0.02): put(sfx, tick(), t_, 0.16)
# a soft pop as each red mark appears (times match il_overlay: the mark starts drawing at its window's start)
for t_ in (wd('shoulder')[0] - 0.1, wd('nose', 2)[0] - 0.2, wd('button')[0] - 0.1, wd('tendon')[0] - 0.1, wd('straight')[0] - 0.1,
           wd('balance')[0] - 0.1, wd('flap')[0] - 0.1, wd('eyes', 1)[0] - 0.1, wd('elbows')[0] - 0.1, wd('elbow', 2)[0] - 0.1):
    put(sfx, pop(700, 1100), t_ + 0.05, 0.12)
# music bed: warm, curious pad (Dm - Bb - F - C, 2 s each) with a light pulse, ducked under the voice
t = np.arange(N) / SR; music = np.zeros(N, np.float32)
chords = [(146.8, 174.6, 220.0), (116.5, 146.8, 174.6), (174.6, 220.0, 261.6), (130.8, 164.8, 196.0)]
for k in range(int(DUR / 2) + 1):
    i0 = int(k * 2 * SR); i1 = min(N, int((k + 1) * 2 * SR))
    if i0 >= N: break
    tt = t[i0:i1] - k * 2
    seg = sum(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2 * tt) for f in chords[k % 4])
    pulse = 0.7 + 0.3 * (np.sin(2 * np.pi * 2 * tt) > 0)
    music[i0:i1] = (seg * pulse * np.minimum(1, np.minimum(tt / 0.05, (2 - tt) / 0.1))).astype(np.float32)
music = lowp(norm(music), 2200) * np.clip((DUR - t) / 1.5, 0, 1).astype(np.float32) * np.clip(t / 0.5, 0, 1).astype(np.float32)
voice = load_voice()
venv = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode='same'); duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.3), 0, 1)
mix = voice * 1.0 + sfx + music * 0.06 * duck.astype(np.float32)
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
mix = (np.tanh(1.6 * mix) / np.tanh(1.6) * 0.95).astype(np.float32)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    s = (np.clip(mix, -1, 1) * 32767).astype(np.int16); w.writeframes(np.repeat(s[:, None], 2, axis=1).tobytes())
print('wrote', sys.argv[1], f'{DUR:.3f} s')
