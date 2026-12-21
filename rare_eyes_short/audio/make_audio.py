"""rare_eyes_short mix: Solo's voice (loudest) + soft numpy-made SFX + a soft music bed (built like hazel_eyes_short's).
Times are voice seconds (re_words.json): whooshes on the camera travels, a soft 'ting' as each 3D number appears, a
phone tap + pop on 'subscribed', a long rising lift on 'four million', a soft cloth pat when her palm lands on her
shoulder, a light bright 'ta-da' sparkle on 'extremely rare'. usage: python3 make_audio.py OUT.wav"""
import os, sys, subprocess, numpy as np, wave
from scipy.signal import lfilter, butter
import json
SR = 48000
_W = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 're_words.json')))
LAST = int(round((_W[-1][1] + 1.6) * 24)) + 1; DUR = LAST / 24 + 0.2
HERE = os.path.dirname(os.path.abspath(__file__))
N = int(DUR * SR); rng = np.random.default_rng(23)


def load_voice():
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f'{HERE}/voice.mp3', '-f', 's16le',
                          '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    out = np.zeros(N, np.float32); out[:min(N, len(v))] = v[:N]; return out
def bp(x, lo, hi, o=2):
    b, a = butter(o, [lo / (SR / 2), hi / (SR / 2)], 'band'); return lfilter(b, a, x).astype(np.float32)
def lowp(x, hi, o=2):
    b, a = butter(o, hi / (SR / 2)); return lfilter(b, a, x).astype(np.float32)
def norm(x): return (x / (np.abs(x).max() + 1e-6)).astype(np.float32)
def put(buf, x, at, gain=1.0):
    i = int(at * SR); j = min(N, i + len(x))
    if j > i: buf[i:j] += gain * x[:j - i]
def noise(d): return rng.standard_normal(int(d * SR)).astype(np.float32)


def whoosh(d, lo=300, hi=2500, rise=True, peak=0.5):
    """band-swept noise; peak = where in the move it is loudest (0.15 = fast start that lands soft)"""
    n = int(d * SR); x = noise(d + 0.1); out = np.zeros(n, np.float32); K = 24; step = n // K
    for k in range(K):
        u = k / (K - 1) if rise else 1 - k / (K - 1); c = lo * (hi / lo) ** u
        seg = bp(x[k * step:k * step + step + 2000], c * 0.7, min(c * 1.4, SR / 2 - 100))
        m = min(len(seg), n - k * step); out[k * step:k * step + m] += (seg * np.hanning(len(seg)))[:m]
    u = np.linspace(0, 1, n)
    e = np.where(u < peak, np.sin(np.pi / 2 * u / peak), np.cos(np.pi / 2 * (u - peak) / (1 - peak))) ** 2
    return norm(out) * e.astype(np.float32)
def ting(f0=1760, d=0.9):
    t = np.arange(int(d * SR)) / SR
    x = np.sin(2 * np.pi * f0 * t) + 0.4 * np.sin(2 * np.pi * f0 * 2.01 * t) + 0.2 * np.sin(2 * np.pi * f0 * 3.02 * t)
    return (x * np.exp(-t * 5) * np.minimum(1, t / 0.003)).astype(np.float32) / 1.6
def tap():                                          # soft fingertip tap on glass
    t = np.arange(int(0.04 * SR)) / SR
    return (0.6 * np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 220) + 0.5 * bp(noise(0.04), 1500, 6000) * np.exp(-t * 300)).astype(np.float32)
def pop():                                          # tiny UI pop: quick upward blip
    t = np.arange(int(0.09 * SR)) / SR; f = 500 + 700 * (t / t[-1])
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45) * np.minimum(1, t / 0.004)).astype(np.float32)
def pat():                                          # soft palm landing on a cotton shirt
    t = np.arange(int(0.14 * SR)) / SR
    return (0.7 * lowp(noise(0.14), 1200) * np.exp(-t * 40) + 0.4 * np.sin(2 * np.pi * 140 * t) * np.exp(-t * 50)).astype(np.float32)
def sparkle(d=1.2):                                 # light rising chime run (C6 E6 G6 C7), soft
    out = np.zeros(int(d * SR), np.float32)
    for i, f0 in enumerate((1046.5, 1318.5, 1568.0, 2093.0)):
        x = ting(f0, d - i * 0.07); s = int(i * 0.07 * SR); out[s:s + len(x)] += x[:len(out) - s]
    return out


def hum(d):
    """a muffled, nasal 'mmm' that strains (nose pinched): low tone with a little vibrato, heavily low-passed, fading"""
    t = np.arange(int(d * SR)) / SR; f = 165 * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t)) * (1 - 0.06 * t / t[-1])
    ph = np.cumsum(f) / SR; x = np.sin(2 * np.pi * ph) + 0.5 * np.sin(4 * np.pi * ph) + 0.25 * np.sin(6 * np.pi * ph)
    env = np.minimum(1, t / 0.08) * np.clip((t[-1] - t) / 0.25, 0, 1) * (1 - 0.5 * t / t[-1])
    return lowp((x * env).astype(np.float32), 600, 2)


W = _W
def wd(w, n=1):
    k = 0
    for a, b, x in W:
        if x.strip('.,!?').lower() == w:
            k += 1
            if k == n: return a, b
TAP = wd('subscribed')[0] + 0.35
STING = DUR + 5                                     # no sting here: the music runs to the end and fades
sfx = np.zeros(N, np.float32)
for n_, f0 in ((1, 1568), (2, 1661), (3, 1760), (4, 1865), (5, 1976)): put(sfx, ting(f0), wd('one', n_)[0], 0.20)
put(sfx, whoosh(1.1, 400, 2600, False, peak=0.12), 0.0, 0.17)                 # fast pull-back from his amber eye
for n_ in (2, 3, 4):                                                          # glides along the line to the next person
    put(sfx, whoosh(0.8, 300, 2400, False, peak=0.35), wd('if', n_)[0] - 0.3, 0.13)
put(sfx, whoosh(0.7, 300, 2400, True, peak=0.4), wd('if', 5)[0] - 0.2, 0.13)   # up over his head into his phone
put(sfx, tap(), TAP, 0.40); put(sfx, pop(), TAP + 0.03, 0.22)                   # tap Subscribe -> 'Subscribed'
put(sfx, whoosh(1.3, 200, 5000, True, peak=0.6), wd('one', 5)[0] - 0.1, 0.22)  # long rising lift high over the town
put(sfx, whoosh(0.9, 250, 3000, False, peak=0.35), wd('and')[0] + 0.05, 0.17)   # dive down to the blonde woman
put(sfx, pat(), wd('touch')[1] + 0.05, 0.30)                                   # her palm lands on her shoulder
put(sfx, sparkle(), wd('extremely')[0] + 0.05, 0.10)                            # 'extremely rare'
# soft music bed: warm chord pad (Am - F - C - G, 2 s each) with a gentle pulse, ducked under the voice,
# fading out under the sting so the ending turns uneasy
t = np.arange(N) / SR; music = np.zeros(N, np.float32)
chords = [(220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (261.6, 329.6, 392.0), (196.0, 246.9, 293.7)]
for k in range(int(DUR / 2) + 1):
    i0 = int(k * 2 * SR); i1 = min(N, int((k + 1) * 2 * SR))
    if i0 >= N: break
    tt = t[i0:i1] - k * 2
    seg = sum(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2 * tt) for f in chords[k % 4])
    pulse = 0.65 + 0.35 * (np.sin(2 * np.pi * 4 * tt) > 0)
    music[i0:i1] = (seg * pulse * np.minimum(1, np.minimum(tt / 0.05, (2 - tt) / 0.1))).astype(np.float32)
music = lowp(norm(music), 2500) * np.clip((DUR - t) / 1.2, 0, 1).astype(np.float32)
voice = load_voice()
venv = np.convolve(np.abs(voice), np.ones(4800) / 4800, mode='same'); duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.3), 0, 1)
mix = voice * 1.0 + sfx + music * 0.07 * duck.astype(np.float32)
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
mix = (np.tanh(1.6 * mix) / np.tanh(1.6) * 0.95).astype(np.float32)   # gentle soft-knee peak rounding: the one-pass
# loudnorm in assemble.sh lands at ~-9.3 LUFS without it (blue_eyes: -9.1); with it, ~-8.7 (target -8)
out = sys.argv[1]
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    s = (np.clip(mix, -1, 1) * 32767).astype(np.int16); w.writeframes(np.repeat(s[:, None], 2, axis=1).tobytes())
print('wrote', out, f'{DUR:.3f} s')
