"""rare_traits_long mix (48 kHz stereo wav): no voice recording yet for the 12 new lines (captions carry them; Solo can
record the 19 lines and the video is retimed to the recording). The 7 reused clips keep Solo's own recorded voice from
their Shorts. SFX: a soft rising whoosh on every pull back, a 'ting' as each number lands, a real-sounding piano note
for perfect pitch, a shimmer on the golden drop; a warm music bed under it all (ducked under the voices).
usage: python3 rt_audio.py OUT.wav"""
import sys, json, subprocess, numpy as np, wave
from scipy.signal import lfilter, butter
REPO = '/home/user/My-videos/'
SR = 48000
S = json.load(open(REPO + 'rare_traits_long/timeline.json'))
DUR = S[-1]['t1'] + 0.3
N = int(DUR * SR); rng = np.random.default_rng(19)
VOICE = {'om': REPO + 'one_in_a_million_short/audio/voice_joined.mp3', 'be': REPO + 'blue_eyes_short/audio/voice.mp3'}


def load(path):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', path, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768
def bp(x, lo, hi, o=2):
    b, a = butter(o, [lo / (SR / 2), hi / (SR / 2)], 'band'); return lfilter(b, a, x).astype(np.float32)
def lowp(x, hi, o=2):
    b, a = butter(o, hi / (SR / 2)); return lfilter(b, a, x).astype(np.float32)
def norm(x): return x / (np.abs(x).max() + 1e-6)
def put(buf, x, at, gain=1.0):
    i = int(at * SR); j = min(N, i + len(x))
    if j > i >= 0: buf[i:j] += gain * x[:j - i]
def noise(d): return rng.standard_normal(int(d * SR)).astype(np.float32)


def whoosh(d, lo=250, hi=3500, rise=True):
    n = int(d * SR); x = noise(d + 0.1); out = np.zeros(n, np.float32); K = 24; step = n // K
    for k in range(K):
        u = k / (K - 1) if rise else 1 - k / (K - 1); c = lo * (hi / lo) ** u
        seg = bp(x[k * step:k * step + step + 2000], c * 0.7, min(c * 1.4, SR / 2 - 100)) * np.hanning(step + 2000)
        e = min(n, k * step + len(seg)); out[k * step:e] += seg[:e - k * step]
    return norm(out) * np.sin(np.linspace(0, np.pi, n)).astype(np.float32) ** 1.5
def ting(f0=1760, d=1.0):
    t = np.arange(int(d * SR)) / SR
    x = np.sin(2 * np.pi * f0 * t) + 0.4 * np.sin(2 * np.pi * f0 * 2.01 * t) + 0.2 * np.sin(2 * np.pi * f0 * 3.02 * t)
    return (x * np.exp(-t * 5)).astype(np.float32) / 1.6
def thud(d=0.5):
    t = np.arange(int(d * SR)) / SR
    return (np.sin(2 * np.pi * (70 - 25 * t) * t) * np.exp(-t * 9)).astype(np.float32)
def piano(f0=440.0, d=3.0):
    """a struck string: slightly sharp (stiff) partials, each fading at its own rate, a soft hammer knock"""
    t = np.arange(int(d * SR)) / SR; x = np.zeros_like(t); B = 0.0004
    for n in range(1, 14):
        fn = n * f0 * np.sqrt(1 + B * n * n)
        if fn > SR / 2 - 500: break
        amp = (1.0 / n ** 1.1) * (1.0 if n < 6 else 0.6)
        x += amp * np.sin(2 * np.pi * fn * t + rng.uniform(0, 6.28)) * (0.6 * np.exp(-t * (1.2 + 0.5 * n)) + 0.4 * np.exp(-t * (0.35 + 0.08 * n)))
    knock = bp(noise(0.03), 400, 3000) * np.exp(-np.arange(int(0.03 * SR)) / SR * 150)
    x[:len(knock)] += 0.25 * knock
    x *= np.minimum(1, t / 0.003)
    return (norm(x.astype(np.float32)) * 0.9)
def shimmer(d=1.6):
    t = np.arange(int(d * SR)) / SR; x = np.zeros_like(t)
    for k, f in enumerate((2093, 2637, 3136, 3951, 4186)):
        on = 0.08 * k; x += np.sin(2 * np.pi * f * t) * np.exp(-np.maximum(0, t - on) * 4) * (t > on)
    return (norm(x.astype(np.float32)) * np.minimum(1, t / 0.02)).astype(np.float32)


voice = np.zeros(N, np.float32); sfx = np.zeros(N, np.float32)
cache = {}
for s in S:
    if s['kind'] in VOICE:
        v = cache.setdefault(s['kind'], load(VOICE[s['kind']]))
        a, b = int(s['src_in'] * SR), int(s['src_out'] * SR)
        seg = v[a:b].copy(); r = int(0.03 * SR); seg[:r] *= np.linspace(0, 1, r); seg[-r:] *= np.linspace(1, 0, r)
        put(voice, seg, s['t0'])
    if s['one'] is not None:
        put(sfx, whoosh(1.6, rise=False), s['one'] - 0.55, 0.13)          # the pull back
        put(sfx, thud(), s['one'] + 0.4, 0.22)                             # the number lands on the paving
        put(sfx, ting(1568 if s['i'] % 2 else 1760), s['one'] + 0.45, 0.14)
    if s['key'] == 'pitch': put(sfx, piano(440.0), s['t0'] + 0.35, 0.42)   # the note she names (A4)
    if s['key'] == 'golden': put(sfx, shimmer(), s['t0'] + 0.25, 0.16); put(sfx, whoosh(3.0, 200, 5000, True), s['one'] - 0.4, 0.2)
    if s['key'] == 'opening': put(sfx, whoosh(2.0, 300, 2500, True), s['t0'] + 1.0, 0.10)
# music bed: warm chord pad (C - Am - F - G, 2 s a chord) with a light pulse, then a soft low end and a bell melody line
t = np.arange(N) / SR; music = np.zeros(N, np.float32)
chords = [(261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)]
bass = [130.8, 110.0, 87.3, 98.0]
for k in range(int(DUR / 2) + 1):
    i0 = int(k * 2 * SR); i1 = min(N, int((k + 1) * 2 * SR))
    if i0 >= N: break
    tt = t[i0:i1] - k * 2
    seg = sum(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2 * tt) for f in chords[k % 4])
    seg += 0.9 * np.sin(2 * np.pi * bass[k % 4] * tt) * np.exp(-tt * 1.2)
    pulse = 0.65 + 0.35 * (np.sin(2 * np.pi * 4 * tt) > 0)
    music[i0:i1] = (seg * pulse * np.minimum(1, np.minimum(tt / 0.05, (2 - tt) / 0.1))).astype(np.float32)
music = lowp(norm(music), 2400)
fade = np.minimum(1, np.minimum(t / 1.0, (DUR - t) / 2.0)).astype(np.float32)
venv = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode='same')
duck = (1 - 0.55 * np.clip(venv / (venv.max() * 0.3 + 1e-6), 0, 1)).astype(np.float32)
mix = voice * 1.0 + sfx + music * 0.10 * duck * fade
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    s16 = (np.clip(mix, -1, 1) * 32767).astype(np.int16); w.writeframes(np.repeat(s16[:, None], 2, axis=1).tobytes())
print('wrote', sys.argv[1], round(DUR, 2), 's')
