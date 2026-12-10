"""Scene 7 audio: voice (loudest) + synthesized playful music bed + synthesized SFX (own work, no licence).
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

# --- room tone / crowd
amb = band(rng.standard_normal(N), 40, 400) * 0.6 + band(rng.standard_normal(N), 800, 3000) * 0.15
put(norm(amb), 0, 0.035)
def murmur(d):
    x = sum(band(rng.standard_normal(int(d * SR)), 300 + 150 * k, 700 + 200 * k) * (0.5 + 0.5 * np.sin(2 * np.pi * (2 + k) * t(d) + k)) for k in range(4))
    return norm(x)
def tick():
    return norm(band(rng.standard_normal(int(0.01 * SR)), 2500, 7000)) * np.exp(-t(0.01) * 300)
def ping(f=1760):
    tt = t(0.25)
    return (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.5 * tt)) * np.exp(-tt * 14)
def crunch(d=0.25):
    x = band(rng.standard_normal(int(d * SR)), 1200, 6000) * (rng.uniform(0, 1, int(d * SR)) > 0.85)
    return norm(x) * np.exp(-t(d) * 6)
# shot 1: phone scroll taps, idea ding
for tt_ in (0.3, 0.7, 1.05):
    put(tick(), tt_, 0.12)
put(norm(ping(1320)), 1.5, 0.10)
# shot 2: foot lands on the counter (soft thud), lettuce rustle
put(norm(band(rng.standard_normal(int(0.2 * SR)), 60, 400) * np.exp(-t(0.2) * 20)), 2.35, 0.18)
put(norm(band(rng.standard_normal(int(0.5 * SR)), 2000, 8000)) * np.sin(np.pi * t(0.5) / 0.5), 5.8, 0.05)
# shot 3: time-lapse whoosh, bowl pop, likes pinging
tt = t(1.5)
put(norm(band(rng.standard_normal(len(tt)), 300, 3000) * np.sin(np.pi * tt / 1.5)), 7.45, 0.10)
put(norm(np.sin(2 * np.pi * (300 + 700 * t(0.12)) * t(0.12)) * np.exp(-t(0.12) * 20)), 8.62, 0.16)
for k in range(12):
    put(norm(ping(rng.choice([1568, 1760, 2093]))), 10.4 + k * 0.13, 0.06, pan=rng.uniform(-0.6, 0.6))
# shot 4: restaurant murmur, bowl set down on the counter
put(murmur(3.9), 12.0, 0.05)
tt = t(0.3)
put(norm(sum(np.sin(2 * np.pi * f * tt) / i for i, f in enumerate((1900, 3100, 4700), 1)) * np.exp(-tt * 25)), 12.75, 0.12)
# shot 5: crunchy bites, phone taps
for tt_ in (14.6, 14.9, 15.3):
    put(crunch(), tt_, 0.10, pan=rng.uniform(-0.4, 0.4))
# shot 6-7: gym room, weights clank, bite, likes, fans cheer
put(norm(band(rng.standard_normal(int(6.4 * SR)), 80, 1200)), 15.9, 0.02)
for tt_ in (16.3, 18.1):
    tt = t(0.4)
    put(norm(sum(np.sin(2 * np.pi * f * tt) for f in (420, 980, 1630)) * np.exp(-tt * 12)), tt_, 0.06, pan=0.5)
put(crunch(0.3), 17.4, 0.12)
for k in range(10):
    put(norm(ping(rng.choice([1568, 1760, 2093]))), 19.2 + k * 0.2, 0.06, pan=rng.uniform(-0.6, 0.6))
cheer = murmur(2.8) * 0.6 + norm(band(rng.standard_normal(int(2.8 * SR)), 500, 3000)) * np.sin(np.pi * t(2.8) / 2.8)
put(norm(cheer), 19.3, 0.11)

# --- voice on top
v = load_voice('/home/user/My-videos/iq30_video/scene7_trend_voice.mp3')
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
