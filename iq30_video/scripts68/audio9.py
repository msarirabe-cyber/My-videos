"""Scene 9 audio: voice (loudest) + synthesized playful music bed + synthesized SFX (own work, no licence).
usage: audio6.py <out.wav> [length_s]"""
import sys, subprocess, numpy as np, wave
SR = 48000
rng = np.random.default_rng(6)
out = sys.argv[1]
L = float(sys.argv[2]) if len(sys.argv) > 2 else 20.2
N = int(L * SR)


def load_voice(path):
    raw = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', path, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(float) / 32768


def t(d): return np.arange(int(d * SR)) / SR


def band(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))


def norm(x): return x / (np.abs(x).max() + 1e-9)


mix = np.zeros((N, 2))


def put(x, at, gain, pan=0.0):
    i = int(at * SR)
    x = x[:max(0, N - i)]
    mix[i:i + len(x), 0] += x * gain * (1 - max(0, pan))
    mix[i:i + len(x), 1] += x * gain * (1 + min(0, pan))


# --- music bed: light playful pizzicato + bass, 112 bpm, C major-ish loop
bpm = 112
beat = 60 / bpm
def pluck(f, d=0.35):
    tt = t(d)
    x = sum(np.sin(2 * np.pi * f * k * tt) / k ** 1.6 for k in range(1, 6))
    return x * np.exp(-tt * 9)
def bass(f, d=0.5):
    tt = t(d)
    return (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 5)
mel = [523.25, 659.25, 783.99, 659.25, 587.33, 698.46, 880.0, 698.46, 523.25, 659.25, 783.99, 1046.5, 987.77, 783.99, 587.33, 493.88]
bas = [130.81, 130.81, 174.61, 196.0]
k = 0
tm = 0.0
while tm < L:
    put(norm(pluck(mel[k % len(mel)])), tm, 0.08, pan=0.25 * np.sin(k))
    if k % 2 == 0:
        put(norm(bass(bas[(k // 4) % 4])), tm, 0.10)
    if k % 4 == 2:  # soft brush
        put(norm(band(rng.standard_normal(int(0.08 * SR)), 3000, 9000)) * np.exp(-t(0.08) * 40), tm, 0.025)
    tm += beat / 2
    k += 1

# --- street ambience
amb = band(rng.standard_normal(N), 40, 400) * 0.6 + band(rng.standard_normal(N), 800, 3000) * 0.15
put(norm(amb), 0, 0.05)
def murmur(d):
    x = sum(band(rng.standard_normal(int(d * SR)), 300 + 150 * k, 700 + 200 * k) * (0.5 + 0.5 * np.sin(2 * np.pi * (2 + k) * t(d) + k)) for k in range(4))
    return norm(x)
def step():
    return norm(band(rng.standard_normal(int(0.05 * SR)), 100, 1500)) * np.exp(-t(0.05) * 70)
for k in range(5):
    put(step(), 0.3 + 0.5 * k, 0.05, pan=-0.6)
# temple taps
for tt_ in (2.1, 2.35):
    put(norm(band(rng.standard_normal(int(0.03 * SR)), 300, 2000)) * np.exp(-t(0.03) * 120), tt_, 0.07)
# button reveal: soft whoosh down + glow shimmer
tt = t(0.8)
put(norm(band(rng.standard_normal(len(tt)), 300, 2500) * np.sin(np.pi * tt / 0.8)), 4.4, 0.10)
tt = t(1.0)
put(norm(np.sin(2 * np.pi * 880 * tt) * np.sin(2 * np.pi * 5 * tt) * np.exp(-tt * 3)), 4.9, 0.05)
# crowd shuffling and murmur, footsteps
put(murmur(3.6), 5.7, 0.06)
for k in range(7):
    put(step(), 5.8 + 0.45 * k, 0.05, pan=0.4)

# --- voice on top
v = load_voice('/home/user/My-videos/iq30_video/scene9_subscribe_voice.mp3')
v = v / (np.abs(v).max() + 1e-9) * 0.70
put(v[:N], 0.0, 1.0)
# fade out last 0.4 s, limit
fo = int(0.4 * SR)
mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix = np.clip(mix, -0.98, 0.98)
with wave.open(out, 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
print('AUDIO', out, L)
