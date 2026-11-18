"""Sued Short sound: voice on top, synthesized SFX and a goofy bouncy music bed.
usage: python sued_audio.py VOICE.mp3 OUT.wav [duration] [events.json]"""
import sys, subprocess, json, math
import numpy as np

VOICE, OUT = sys.argv[1], sys.argv[2]
DUR = float(sys.argv[3]) if len(sys.argv) > 3 else 41.3
EV = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else {}
SR = 44100; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(7)


def filt(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= ((f > lo) & (f < hi)); return np.fft.irfft(X, len(x))


def env(a, b, fade=0.3): return np.clip((t - a) / fade, 0, 1) * np.clip((b - t) / fade, 0, 1)


def put(buf, x, at, g=1.0):
    i0 = int(at * SR); L = min(len(x), N - i0)
    if L > 0 and i0 >= 0: buf[i0:i0 + L] += g * x[:L]


def tt_(d): return np.arange(int(d * SR)) / SR


def noise(d, lo, hi): return filt(rng.normal(0, 1, int(d * SR)), lo, hi)


sfx = np.zeros(N)
E = lambda k, d: EV.get(k, d)

# --- A: camera flash pops (shutter click + capacitor whine), money crash + coins
for at in E('flash', [0.55, 1.25]):
    x = tt_(0.5); click = noise(0.5, 1500, 9000) * np.exp(-x * 90)
    whine = np.sin(2 * np.pi * (2400 + 4000 * x) * x) * np.exp(-x * 9) * 0.08
    put(sfx, click + whine, at - 0.02, 0.5)
def thud(at, g=0.6, f0=70):
    x = tt_(0.6); y = np.sin(2 * np.pi * f0 * x * (1 - 0.3 * x)) * np.exp(-x * 9) + noise(0.6, 60, 900) * np.exp(-x * 25) * 0.6
    put(sfx, y, at, g)
def coins(at, g=0.25, n=14):
    for k in range(n):
        x = tt_(0.25); f = rng.uniform(3000, 6500)
        put(sfx, np.sin(2 * np.pi * f * x) * np.exp(-x * rng.uniform(25, 45)) * rng.uniform(0.4, 1), at + rng.uniform(0, 0.5), g * 0.4)
thud(E('money_land', 2.31), 0.9, 55); coins(E('money_land', 2.31), 0.5, 18)
for at in E('bags_land', [2.68, 2.85, 3.03, 3.2, 3.33]): thud(at, 0.35, 95); coins(at, 0.25, 6)

# --- B: street ambience (traffic hum, birds, distant car), "nope" buzzer
amb = filt(rng.normal(0, 1, N), 80, 700) * 0.5 + filt(rng.normal(0, 1, N), 1200, 4000) * 0.05
sfx += amb * env(4.05, 8.4, 0.15) * 0.18
for k in range(10):
    at = 4.2 + k * 0.42 + rng.uniform(0, 0.2); x = tt_(0.12); f = rng.uniform(2800, 4200)
    put(sfx, np.sin(2 * np.pi * (f + 900 * np.sin(x * 60)) * x) * np.sin(np.pi * x / 0.12), at, 0.035)
for at in E('steps_B', []):
    x = tt_(0.12); put(sfx, noise(0.12, 200, 3000) * np.exp(-x * 60), at, 0.12)
at = E('buzzer', 7.35); x = tt_(0.55)
bz = np.sign(np.sin(2 * np.pi * 150 * x)) * 0.5 + np.sign(np.sin(2 * np.pi * 151 * x)) * 0.5
put(sfx, filt(bz * np.clip((0.55 - x) / 0.05, 0, 1) * np.clip(x / 0.01, 0, 1), 80, 3000), at, 0.22)

# --- C: night street, drunk hiccups + stumbling footsteps
sfx += filt(rng.normal(0, 1, N), 60, 400) * env(8.4, 11.95, 0.15) * 0.08
def hiccup(at, g=0.35):
    x = tt_(0.18); y = np.sin(2 * np.pi * (420 - 600 * x) * x) * np.exp(-x * 22) + noise(0.18, 500, 3000) * np.exp(-x * 40) * 0.5
    put(sfx, y, at, g)
for at in E('hiccups', [8.62, 9.55, 11.5]): hiccup(at)
for at in E('steps_C', []):
    x = tt_(0.15); put(sfx, noise(0.15, 150, 2500) * np.exp(-x * 45), at, 0.16)

# --- D: door thud + cartoon boing on the butt-bump
at = E('door_bump', 10.9); thud(at, 0.7, 80)
x = tt_(0.6); boing = np.sin(2 * np.pi * (180 + 120 * np.sin(2 * np.pi * 9 * x) * np.exp(-x * 4)) * x) * np.exp(-x * 4.5)
put(sfx, boing, at + 0.02, 0.3)

# --- E: gavel bangs, cell door clang
def gavel(at, g=0.7):
    x = tt_(0.5); y = noise(0.5, 200, 5000) * np.exp(-x * 55) + np.sin(2 * np.pi * 320 * x) * np.exp(-x * 30) * 0.6
    put(sfx, y, at, g); put(sfx, y * 0.25, at + 0.09, g)                       # courtroom slap-back
for at in E('gavel', [12.15, 12.55]): gavel(at)
at = E('clang', 15.05); x = tt_(1.6)
cl = sum(np.sin(2 * np.pi * f * x) * np.exp(-x * d) for f, d in ((220, 3), (587, 4), (1150, 6), (1730, 8))) + noise(1.6, 300, 6000) * np.exp(-x * 30)
put(sfx, cl, at, 0.35)

# --- F: light-bulb ding
at = E('ding', 17.55); x = tt_(1.2)
put(sfx, (np.sin(2 * np.pi * 1760 * x) + 0.5 * np.sin(2 * np.pi * 3520 * x)) * np.exp(-x * 3.5), at, 0.22)

# --- G: frantic pencil scribbles
for a_, b_ in E('scribble', [[19.3, 22.3]]):
    seg = noise(b_ - a_, 1800, 8000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 7 * tt_(b_ - a_))))
    put(sfx, seg * np.clip(tt_(b_ - a_) / 0.05, 0, 1), a_, 0.12)
# --- I: stamp
for at in E('stamp_I', [25.6]): thud(at, 0.4, 120)
# --- J: moth flutter
at = E('moth', 31.3); x = tt_(1.0); put(sfx, noise(1.0, 100, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * 22 * x)) * np.exp(-x * 2), at, 0.12)
# --- K: cash register
at = E('register', 34.0); x = tt_(1.3)
bell = (np.sin(2 * np.pi * 2093 * x) + 0.6 * np.sin(2 * np.pi * 2637 * x)) * np.exp(-x * 4)
drawer = noise(1.3, 150, 2500) * np.exp(-((x - 0.05) ** 2) / 0.002) * 0.8
put(sfx, bell * 0.6 + drawer, at, 0.3)
# --- M: paper crumple, gavel, big stamp THUD
for a_, b_ in E('crumple', [[38.1, 38.5]]):
    put(sfx, noise(b_ - a_, 800, 7000) * (rng.random(int((b_ - a_) * SR)) > 0.6), a_, 0.15)
at = E('dismissed', 38.6); thud(at, 1.0, 45); put(sfx, noise(0.4, 100, 3000) * np.exp(-tt_(0.4) * 18), at, 0.4)
for at in E('gavel_M', []): gavel(at)

# --- goofy bouncy music bed (tuba-ish bass on 1 & 3, pizzicato plucks, 120 bpm, C major, I-IV-V-I)
bpm = 124; beat = 60 / bpm
mus = np.zeros(N)
chords = [(48, 52, 55), (53, 57, 60), (55, 59, 62), (48, 52, 55)]
def note(m): return 440 * 2 ** ((m - 69) / 12)
def tuba(f, d):
    x = tt_(d); y = sum(np.sin(2 * np.pi * f * h * x) / h for h in (1, 2, 3)) * np.clip(x / 0.02, 0, 1) * np.exp(-x * 5); return y
def pluck(f, d=0.25):
    x = tt_(d); return (np.sin(2 * np.pi * f * x) + 0.4 * np.sin(2 * np.pi * 2 * f * x)) * np.exp(-x * 16)
nb = int(DUR / beat) + 1
for b in range(nb):
    at = b * beat; ch = chords[(b // 4) % 4]
    if b % 2 == 0: put(mus, tuba(note(ch[0] - 12 + (7 if b % 4 == 2 else 0)), beat * 0.9), at, 0.5)
    put(mus, pluck(note(ch[1 + (b % 2)] + 12)), at + beat * 0.5, 0.18)
    if b % 4 == 3: put(mus, pluck(note(ch[2] + 24), 0.15), at + beat * 0.75, 0.12)
    put(mus, noise(0.05, 4000, 12000) * np.exp(-tt_(0.05) * 80), at, 0.04)          # hat
mus *= np.clip((t - 0.0) / 0.3, 0, 1) * np.clip((DUR - t) / 0.8, 0, 1)

# --- voice
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', VOICE, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
v = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0; voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]


def norm(x, p): return x / (np.abs(x).max() + 1e-9) * p


voice = norm(voice, 0.95)
# duck the music under the voice
venv = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode='same'); duck = 1 - 0.55 * np.clip(venv / 0.05, 0, 1)
mix = voice + norm(sfx, 0.5) + norm(mus, 0.16) * duck
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
out = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
st = np.stack([out, out], 1)
import wave
w = wave.open(OUT, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes()); w.close()
print('AUDIO', OUT, DUR)
