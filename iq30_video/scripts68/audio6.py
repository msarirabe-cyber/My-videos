"""Scene 6 audio: voice (loudest) + synthesized playful music bed + synthesized SFX (own work, no licence).
usage: audio6.py <out.wav> [length_s]"""
import sys, subprocess, numpy as np, wave
SR = 48000
rng = np.random.default_rng(6)
out = sys.argv[1]
L = float(sys.argv[2]) if len(sys.argv) > 2 else 16.5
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

# --- street ambience (whole scene): distant traffic rumble + air
amb = band(rng.standard_normal(N), 40, 400) * 0.6 + band(rng.standard_normal(N), 800, 3000) * 0.15
put(norm(amb), 0, 0.045)

# --- dream bubble: soft rising "bloop" at 2.30, pop at 4.33
tt = t(0.25)
bloop = np.sin(2 * np.pi * (300 + 900 * tt / 0.25) * tt) * np.sin(np.pi * tt / 0.25)
put(norm(bloop), 2.28, 0.22)
pop = band(rng.standard_normal(int(0.06 * SR)), 800, 6000) * np.exp(-t(0.06) * 60)
put(norm(pop), 4.32, 0.35)

# --- shot 2 from 4.40: crowd chanting nonsense syllables (rhythmic, formant-ish), marching footsteps
def syllable(d, f0, f1, f2):
    tt = t(d)
    src = np.sign(np.sin(2 * np.pi * f0 * tt)) * 0.5 + rng.standard_normal(len(tt)) * 0.05
    x = band(src, f1 - 120, f1 + 120) + 0.7 * band(src, f2 - 200, f2 + 200)
    return x * np.sin(np.pi * tt / d) ** 0.7
vowels = [(700, 1200), (400, 2100), (500, 900), (300, 2300)]
tm = 4.45
i = 0
while tm < L - 0.3:
    for v in range(5):  # five voices, slightly out of sync
        f1, f2 = vowels[(i + (v % 2)) % 4]
        put(norm(syllable(0.26, 105 + 18 * v, f1, f2)), tm + rng.uniform(0, 0.04), 0.035, pan=(v - 2) * 0.3)
    tm += 0.38 if i % 4 != 3 else 0.6
    i += 1
tm = 4.42
while tm < L - 0.2:
    step = band(rng.standard_normal(int(0.07 * SR)), 80, 900) * np.exp(-t(0.07) * 45)
    put(norm(step), tm + rng.uniform(-0.03, 0.03), 0.06, pan=rng.uniform(-0.5, 0.5))
    tm += 0.26

# --- voice on top
v = load_voice('/home/user/My-videos/iq30_video/scene6_toenail_voice.mp3')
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
