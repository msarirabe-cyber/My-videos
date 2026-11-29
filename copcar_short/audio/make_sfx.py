"""copcar_short sound: every effect SYNTHESIZED here (numpy/scipy - filtered noise, impulses, resonators),
no downloaded files. Voice copcar_voice.mp3 from 0.0 s, always loudest. No music (owner adds his own).
    python make_sfx.py  ->  mix.wav (48 kHz stereo, 16.6 s) + mix_preview6s.wav"""
import os, subprocess, numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 48000
DUR = 16.6
HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)
N = int(SR * DUR)
L = np.zeros(N); R = np.zeros(N)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype='band', fs=SR, output='sos'), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, btype='low', fs=SR, output='sos'), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, btype='high', fs=SR, output='sos'), x)


def env(n, a, d):
    t = np.arange(n) / SR
    return (1 - np.exp(-t / max(a, 1e-4))) * np.exp(-t / d)


def put(x, t, db, pan=0.0):
    i = int(t * SR)
    g = 10 ** (db / 20)
    x = x[:max(0, N - i)]
    L[i:i + len(x)] += x * g * np.sqrt(0.5 * (1 - pan))
    R[i:i + len(x)] += x * g * np.sqrt(0.5 * (1 + pan))


def norm(x):
    return x / (np.max(np.abs(x)) + 1e-9)


def resonator(freqs, decay, n, amp=None):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for i, f in enumerate(freqs):
        a = 1.0 if amp is None else amp[i]
        out += a * np.sin(2 * np.pi * f * t) * np.exp(-t / (decay / (1 + 0.4 * i)))
    return out


# --- night ambience: crickets (pulsed 4.2-4.8 kHz chirps) + low wind
def crickets():
    out = np.zeros(N)
    for c in range(3):
        f0 = 4300 + c * 260
        rate = 15 + c * 2.5
        t = np.arange(N) / SR
        chirp = np.sin(2 * np.pi * f0 * t) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * rate * t)))
        gate = (np.sin(2 * np.pi * (0.55 + 0.1 * c) * t + c) > 0.1).astype(float)
        gate = lp(gate, 30)
        out += chirp * gate * (0.6 + 0.2 * c)
    return norm(out)


amb = crickets()
L += amb * 10 ** (-36 / 20); R += np.roll(amb, 900) * 10 ** (-36 / 20)
wind = norm(lp(rng.standard_normal(N), 300))
L += wind * 10 ** (-42 / 20); R += np.roll(wind, 3000) * 10 ** (-42 / 20)


# --- distant dog bark (two barks)
def bark():
    n = int(0.18 * SR)
    t = np.arange(n) / SR
    f = 520 * np.exp(-t * 3)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    s = s + 0.6 * bp(rng.standard_normal(n), 400, 1800)
    return lp(norm(s * env(n, 0.005, 0.06)), 1500)


put(bark(), 2.15, -30, 0.6); put(bark(), 2.42, -31, 0.6)
put(bark(), 10.2, -32, -0.5)


# --- footsteps on asphalt (soft rubber soles)
def step(heavy=1.0):
    n = int(0.12 * SR)
    x = bp(rng.standard_normal(n), 120, 2500) * env(n, 0.002, 0.025 * heavy)
    x += 0.6 * lp(rng.standard_normal(n), 200) * env(n, 0.003, 0.04)
    return norm(x)


IDIOT_STEPS = [1.95, 2.35, 2.72, 3.05, 3.92, 4.18, 4.42, 5.28, 5.55]
for t in IDIOT_STEPS:
    put(step(), t, -24, 0.1)

# --- the sedan's locked handle: two tugs -> metallic clack
def clack():
    n = int(0.15 * SR)
    x = resonator([1850, 3100, 4700], 0.03, n, [1, 0.6, 0.35]) * env(n, 0.0005, 0.04)
    x += 0.5 * bp(rng.standard_normal(n), 1500, 6000) * env(n, 0.0003, 0.008)
    return norm(x)


put(clack(), 0.55, -14, 0.25); put(clack(), 0.74, -15, 0.25)


# --- grey car: latch click, door creak/swing, interior-light click
def latch():
    n = int(0.12 * SR)
    x = resonator([950, 2300, 3900], 0.025, n, [1, 0.7, 0.4]) * env(n, 0.0005, 0.03)
    x += 0.7 * lp(rng.standard_normal(n), 400) * env(n, 0.001, 0.02)
    return norm(x)


def creak(d=0.42):
    n = int(d * SR)
    t = np.arange(n) / SR
    f = 380 + 120 * np.sin(2 * np.pi * 2.3 * t)
    ph = np.cumsum(f) / SR
    pulses = (np.sin(2 * np.pi * ph * 1.0) > 0.92).astype(float)
    x = bp(pulses + 0.2 * rng.standard_normal(n), 300, 2600) * np.hanning(n)
    return norm(x)


put(latch(), 5.22, -13, -0.1)
put(creak(), 5.26, -22, -0.1)
put(norm(bp(rng.standard_normal(int(0.03 * SR)), 2000, 7000)) * np.hanning(int(0.03 * SR)), 5.45, -20, -0.2)


# --- surprised gasp (breathy in-breath with a vowel-ish formant)
def gasp(d=0.32):
    n = int(d * SR)
    x = rng.standard_normal(n)
    x = 0.6 * bp(x, 600, 1100) + 0.5 * bp(x, 1500, 2600) + 0.3 * bp(x, 2800, 4000)
    e = np.sin(np.linspace(0, np.pi, n)) ** 0.6 * np.exp(-np.linspace(0, 1.5, n))
    return norm(x * e)


put(gasp(), 5.6, -17, 0.05)

# --- later beats: officer's door + stepping out, hands on roof, handcuff ratchet, footsteps
put(latch(), 9.35, -16, -0.2)
for t in (9.55, 9.9, 10.25, 10.6):
    put(step(1.3), t, -23, -0.2)
put(norm(lp(rng.standard_normal(int(0.08 * SR)), 900)) * env(int(0.08 * SR), 0.002, 0.03), 10.35, -20, 0.1)  # hands on roof


def ratchet():
    out = np.zeros(int(0.22 * SR))
    for k in range(7):
        n = int(0.03 * SR)
        c = resonator([3200, 5100, 6900], 0.01, n, [1, .6, .4]) * env(n, 0.0002, 0.006)
        i = int(k * 0.028 * SR)
        out[i:i + n] += c[:len(out) - i]
    return norm(out)


put(ratchet(), 11.62, -12, 0.0)
put(ratchet(), 11.95, -13, 0.05)
for t in (13.1, 13.5, 13.9):
    put(step(), t, -28, 0.0)

# --- voice: always the loudest
VOICE = os.path.join(HERE, "..", "copcar_voice.mp3")
tmp = os.path.join(HERE, "_voice.wav")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", VOICE, "-ac", "2", "-ar", str(SR), tmp], check=True)
sr, v = wavfile.read(tmp)
v = v.astype(np.float64) / 32768.0
v = v[:N]
v = v / (np.max(np.abs(v)) + 1e-9) * 10 ** (-3 / 20)
L[:len(v)] += v[:, 0]; R[:len(v)] += v[:, 1]
os.remove(tmp)
mix = np.stack([L, R], 1)
fade = int(0.4 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix = mix / max(1.0, np.max(np.abs(mix)) / 0.97)
wavfile.write(os.path.join(HERE, "mix.wav"), SR, (mix * 32767).astype(np.int16))
wavfile.write(os.path.join(HERE, "mix_preview6s.wav"), SR, (mix[:6 * SR] * 32767).astype(np.int16))
print("ok", mix.shape)
