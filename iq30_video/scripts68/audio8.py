"""Scene 8 audio: voice (loudest) + synthesized playful music bed + synthesized SFX (own work, no licence).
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

# --- street / crowd ambience
amb = band(rng.standard_normal(N), 40, 400) * 0.6 + band(rng.standard_normal(N), 800, 3000) * 0.15
put(norm(amb), 0, 0.045)
def murmur(d):
    x = sum(band(rng.standard_normal(int(d * SR)), 300 + 150 * k, 700 + 200 * k) * (0.5 + 0.5 * np.sin(2 * np.pi * (2 + k) * t(d) + k)) for k in range(4))
    return norm(x)
put(murmur(5.2), 0.0, 0.05)
# camera shutters at the flash times (shot 1) - short double clicks
for tt_ in (0.6, 1.1, 1.7, 2.3, 2.9, 3.4, 3.9, 4.5):
    for d_ in (0.0, 0.035):
        put(norm(band(rng.standard_normal(int(0.012 * SR)), 2000, 8000)), tt_ + d_, 0.12, pan=rng.uniform(-0.6, 0.6))
# mic feedback squeal at the microphone (2.8), soft
tt = t(0.7)
put(np.sin(2 * np.pi * (2600 + 300 * tt) * tt) * np.sin(np.pi * tt / 0.7) ** 2, 2.85, 0.05)
# dream bubble bloop / pop
tt = t(0.25)
put(norm(np.sin(2 * np.pi * (300 + 900 * tt / 0.25) * tt) * np.sin(np.pi * tt / 0.25)), 6.33, 0.2)
put(norm(band(rng.standard_normal(int(0.06 * SR)), 800, 6000) * np.exp(-t(0.06) * 60)), 9.3, 0.3)
# coin clinks, faster and faster (9.4-11.0), roof burst at 11.15 + tiles clatter
def clink(f):
    tt = t(0.2)
    return sum(np.sin(2 * np.pi * f * m * tt) / m for m in (1, 2.76, 5.4)) * np.exp(-tt * 25)
tm, gap = 9.45, 0.22
while tm < 11.1:
    put(norm(clink(rng.uniform(2600, 3600))), tm, 0.08, pan=0.2)
    tm += gap
    gap = max(0.04, gap * 0.9)
burst = band(rng.standard_normal(int(0.5 * SR)), 60, 3000) * np.exp(-t(0.5) * 8)
put(norm(burst), 11.15, 0.35)
for k in range(10):
    put(norm(band(rng.standard_normal(int(0.08 * SR)), 300, 2500) * np.exp(-t(0.08) * 40)), 11.4 + 0.06 * k, 0.1, pan=rng.uniform(-0.7, 0.7))
# salon street (12-14.5): quiet murmur
put(murmur(2.5), 12.0, 0.03)
# rocket creak (14.6-15.9) and a deep thud at 16.0
tt = t(1.3)
put(norm(band(np.sign(np.sin(2 * np.pi * (40 + 25 * tt) * tt)) * rng.uniform(0.6, 1, len(tt)), 80, 900) * np.sin(np.pi * tt / 1.3)), 14.6, 0.12)
put(norm(band(rng.standard_normal(int(0.6 * SR)), 30, 250) * np.exp(-t(0.6) * 7)), 15.95, 0.3)
# gulp 17.85, balloon inflate 17.95-18.55, rising whoosh 18.6+, crowd cheer 18.8+
tt = t(0.15)
put(norm(np.sin(2 * np.pi * (180 - 300 * tt) * tt) * np.exp(-tt * 15)), 17.85, 0.15)
tt = t(0.6)
put(norm(band(rng.standard_normal(len(tt)), 400, 1400) * (0.3 + tt / 0.6) + 0.4 * np.sin(2 * np.pi * (220 + 500 * tt) * tt)), 17.95, 0.1)
tt = t(1.5)
put(norm(band(rng.standard_normal(len(tt)), 300, 2500) * np.sin(np.pi * tt / 1.5)), 18.6, 0.12)
cheer = murmur(1.6) * 0.6 + norm(band(rng.standard_normal(int(1.6 * SR)), 500, 3000)) * np.sin(np.pi * t(1.6) / 1.6)
put(norm(cheer), 18.8, 0.12)

# --- voice on top
v = load_voice('/home/user/My-videos/iq30_video/scene8_richest_voice.mp3')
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
