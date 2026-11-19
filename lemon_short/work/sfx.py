"""Synthesizes every sound effect + a sneaky goofy heist music bed, mixed under lemon_voice.mp3 -> work/soundtrack.wav"""
import numpy as np, sys, subprocess
from scipy import signal
from scipy.io import wavfile
SR = 44100; DUR = 44.625; N = int(SR * DUR)
rng = np.random.default_rng(11)
ROOT = "/home/user/My-videos/lemon_short/"

def env(n, a, r, shape=2.0):
    e = np.ones(n); a = int(a * SR); r = int(r * SR)
    if a: e[:a] = np.linspace(0, 1, a) ** shape
    if r: e[-r:] *= np.linspace(1, 0, r) ** shape
    return e
def bp(x, lo, hi, order=2): return signal.sosfilt(signal.butter(order, [lo, hi], "band", fs=SR, output="sos"), x)
def lp(x, f, order=2): return signal.sosfilt(signal.butter(order, f, "low", fs=SR, output="sos"), x)
def hp(x, f, order=2): return signal.sosfilt(signal.butter(order, f, "high", fs=SR, output="sos"), x)
def norm(x, peak=1.0): m = np.max(np.abs(x)) + 1e-9; return x / m * peak
def t_(d): return np.arange(int(d * SR)) / SR
def dec(d, k): return np.exp(-t_(d) * k)

def whoosh(d, lo=250, hi=3500):
    n = int(d * SR); x = rng.standard_normal(n); out = np.zeros(n); blk = 2048
    for i in range(0, n, blk // 2):
        u = i / n; c = lo + (hi - lo) * np.sin(np.pi * u) ** 1.5
        seg = x[i:i + blk]
        if len(seg) < 64: break
        out[i:i + len(seg)] += bp(seg, c * 0.6, min(c * 1.6, SR / 2 - 100)) * np.hanning(len(seg))
    return norm(out * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.2)
def shutter():
    a = hp(rng.standard_normal(int(0.03 * SR)), 2500) * dec(0.03, 150)
    b = hp(rng.standard_normal(int(0.04 * SR)), 1800) * dec(0.04, 120)
    out = np.zeros(int(0.12 * SR)); out[:len(a)] += a; out[int(0.06 * SR):int(0.06 * SR) + len(b)] += b * 0.8
    return norm(out)
def flash_pop():
    tt = t_(0.5); whine = np.sin(2 * np.pi * (3000 + 4000 * tt) * tt) * 0.15 * np.exp(-tt * 6)
    pop = lp(rng.standard_normal(len(tt)), 3000) * np.exp(-tt * 40)
    return norm(pop + whine)
def squish():
    tt = t_(0.35); x = lp(rng.standard_normal(len(tt)), 900) * (0.5 + 0.5 * np.sin(2 * np.pi * 18 * tt)) * np.sin(np.pi * tt / 0.35)
    gl = np.sin(2 * np.pi * np.cumsum(500 - 900 * tt) / SR) * np.exp(-tt * 9) * 0.4
    return norm(x + gl)
def sparkle():
    out = np.zeros(int(1.2 * SR))
    for k in range(9):
        f = 2000 + 400 * k + rng.uniform(0, 300); s = int(k * 0.07 * SR); tt = t_(0.5)
        x = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 9); out[s:s + len(x)] += x[:len(out) - s]
    return norm(out)
def whir(d):
    tt = t_(d); f = 160 + 30 * np.sin(2 * np.pi * 6 * tt)
    x = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) * 0.6 + 0.4 * bp(rng.standard_normal(len(tt)), 800, 3000)
    return norm(lp(x, 2500) * env(len(tt), 0.03, 0.08))
def chime():
    tt = t_(1.6); x = np.zeros(len(tt))
    for k, f in enumerate((1318.5, 1046.5)):
        s = int(k * 0.35 * SR); y = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3) + 0.3 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt * 5)
        x[s:] += y[:len(x) - s]
    return norm(x)
def rustle(d):
    n = int(d * SR); x = hp(rng.standard_normal(n), 2500); am = (rng.random(n // 300 + 1) ** 3).repeat(300)[:n]
    return norm(lp(am, 60) * x * env(n, 0.05, 0.1))
def jingle():
    notes = [(523.3, 0.0), (659.3, 0.12), (784, 0.24), (1046.5, 0.36)]; out = np.zeros(int(1.2 * SR))
    for f, at in notes:
        tt = t_(0.7); x = (np.sin(2 * np.pi * f * tt) + 0.4 * signal.square(2 * np.pi * f * tt) * 0.3) * np.exp(-tt * 4)
        s = int(at * SR); out[s:s + len(x)] += x[:len(out) - s]
    return norm(out)
def knock():
    tt = t_(0.18); return norm(np.sin(2 * np.pi * 110 * tt) * np.exp(-tt * 35) + 0.5 * bp(rng.standard_normal(len(tt)), 300, 2500) * np.exp(-tt * 60))
def click(f0=3500):
    tt = t_(0.08); return norm(hp(rng.standard_normal(len(tt)), 2000) * np.exp(-tt * 120) + 0.5 * np.sin(2 * np.pi * f0 * tt) * np.exp(-tt * 80))
def cuffs():
    out = np.zeros(int(0.35 * SR))
    for k in range(5):
        s = int(k * 0.045 * SR); c = click(4200 + 300 * k) * 0.6; out[s:s + len(c)] += c[:len(out) - s]
    m = metallic(0.3); out[:len(m)] += m * 0.5
    return norm(out)
def metallic(d):
    tt = t_(d); return norm(sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * k) for f, k in ((2400, 14), (3700, 18), (5100, 22))))
def squeak(d):
    tt = t_(d); f = 1800 + 500 * np.sin(2 * np.pi * 5 * tt) + 300 * rng.standard_normal(len(tt)).cumsum() / np.sqrt(len(tt))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * (np.sin(2 * np.pi * 11 * tt) > 0))
    return norm(bp(x, 1200, 4000) * env(len(tt), 0.02, 0.05))
def ding():
    tt = t_(2.0); return norm(sum(g * np.sin(2 * np.pi * f * tt) * np.exp(-tt * k) for f, g, k in ((1568, 1, 2.2), (3136, 0.5, 3), (4704, 0.25, 4.5))))
def step():
    tt = t_(0.18); return norm(np.sin(2 * np.pi * 70 * tt) * np.exp(-tt * 30) + 0.4 * bp(rng.standard_normal(len(tt)), 200, 2500) * np.exp(-tt * 45))

def pluck(freq, d=0.3):
    n = int(d * SR); p = max(2, int(SR / freq)); buf = rng.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]; buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.992
    return out
def music():
    """sneaky pizzicato heist: tiptoe staccato in E minor, tuba-ish bass, finger snaps"""
    bpm = 132; beat = 60 / bpm; out = np.zeros(N)
    E3, G3, A3, B3, C4, D4, E4, Fs4, G4, B2 = 164.8, 196, 220, 246.9, 261.6, 293.7, 329.6, 370, 392, 123.5
    mel = [E3, 0, G3, 0, A3, 0, B3, 0, C4, B3, A3, 0, G3, 0, E3, 0, E3, 0, G3, 0, A3, 0, B3, D4, E4, 0, D4, 0, B3, 0, 0, 0]
    bass = [82.4, 0, 0, 0, 98, 0, 0, 0, 110, 0, 0, 0, 98, 0, 61.7, 0]
    cache = {}
    i = 0; t = 0.0
    while t < DUR:
        f = mel[i % len(mel)]; s = int(t * SR)
        if f:
            if f not in cache: cache[f] = norm(pluck(f * 2))
            x = cache[f]; e = min(N, s + len(x)); out[s:e] += 0.45 * x[:e - s]
        bf = bass[i % len(bass)]
        if bf:
            tt = t_(beat * 0.9); b = (signal.sawtooth(2 * np.pi * bf * tt, 0.5) * 0.8 + np.sin(2 * np.pi * bf * tt)) * np.exp(-tt * 5)
            b = lp(b, 700); e = min(N, s + len(b)); out[s:e] += 0.7 * b[:e - s]
        if i % 4 == 2:
            n = int(0.05 * SR); sn = bp(rng.standard_normal(n), 1500, 6000) * np.exp(-np.arange(n) / (0.008 * SR))
            e = min(N, s + n); out[s:e] += 0.35 * sn[:e - s]
        t += beat / 2; i += 1
    return norm(out)

def place(track, x, at, gain):
    s = int(at * SR); e = min(len(track), s + len(x))
    if 0 <= s < len(track): track[s:e] += x[:e - s] * gain

def build(out_path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", ROOT + "lemon_voice.mp3", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    voice = norm(np.frombuffer(raw, np.float32).astype(np.float64), 0.9)
    V = np.zeros(N); V[:min(N, len(voice))] = voice[:N]
    fx = np.zeros(N); DB = lambda d: 10 ** (d / 20)
    sys.path.insert(0, ROOT + "work")
    SHOTS = [0.0, 2.2, 4.2, 5.8, 7.6, 9.75, 11.25, 12.95, 14.0, 14.75, 16.65, 18.3, 20.4, 21.95, 23.55, 24.75, 25.85, 27.4, 28.2, 29.3, 30.55, 33.05, 35.1, 37.25, 40.1, 42.0]
    place(fx, whoosh(2.0, 200, 3000), 0.0, DB(-9))                     # the zoom
    for ft in (0.12, 0.5, 0.9, 1.3, 1.72):
        place(fx, shutter(), ft, DB(-8)); place(fx, flash_pop(), ft + 0.02, DB(-13))
    for s in SHOTS[1:]: place(fx, whoosh(0.3, 500, 4500), s - 0.15, DB(-17))   # whip pans
    for k in range(3): place(fx, squish(), 2.35 + k * 0.33, DB(-9))
    place(fx, squish(), 3.3, DB(-14)); place(fx, squish(), 3.7, DB(-15))
    for k in range(4): place(fx, step(), 5.85 + k * 0.42, DB(-16))
    place(fx, squeak(1.2) * 0.3, 7.8, DB(-20))
    place(fx, rustle(0.4), 9.8, DB(-15))
    place(fx, squish(), 15.1, DB(-14)); place(fx, squish(), 15.6, DB(-15))
    place(fx, shutter(), 18.36, DB(-7)); place(fx, flash_pop(), 18.38, DB(-9))
    place(fx, whir(0.55), 18.5, DB(-11))
    place(fx, sparkle(), 22.9, DB(-8))
    place(fx, chime(), 23.7, DB(-10)); place(fx, chime(), 24.8, DB(-13))
    for k in range(4): place(fx, step(), 23.6 + k * 0.42, DB(-15))
    place(fx, rustle(0.6), 24.85, DB(-12)); place(fx, rustle(0.4), 25.4, DB(-13))
    place(fx, jingle(), 27.42, DB(-10))
    for k in range(3): place(fx, knock(), 28.22 + k * 0.125, DB(-6))
    place(fx, click(1800) * 0.5 + 0.0, 28.62, DB(-14))
    place(fx, cuffs(), 29.6, DB(-7))
    place(fx, rustle(0.5), 30.7, DB(-15))
    place(fx, squeak(1.2), 33.15, DB(-15)); place(fx, squeak(0.7), 34.3, DB(-16))
    for k in range(4): place(fx, knock() * 0.3, 35.62 + k * 0.4, DB(-18))
    place(fx, ding(), 40.15, DB(-7))
    place(fx, click(5000), 42.4, DB(-7)); place(fx, ding() * 0.4, 42.45, DB(-16))
    mu = music()
    ve = np.convolve(np.abs(V), np.ones(4410) / 4410, "same"); duck = 1 - 0.55 * np.clip(ve / (ve.max() * 0.25), 0, 1)
    # user request: voice only (no background sfx / music) and a louder "idiot"
    import json
    words = json.load(open(ROOT + "work/words.json"))
    g = np.ones(N)
    for w in words:
        if w["w"].lower().strip(",.!?") == "idiot":
            a, b = int((w["s"] - 0.04) * SR), int((w["e"] + 0.04) * SR); r = int(0.02 * SR)
            ramp = np.ones(b - a) * 3.0; ramp[:r] = np.linspace(1, 3.0, r); ramp[-r:] = np.linspace(3.0, 1, r); g[a:b] = ramp
    V = V * g
    V = np.tanh(V * 1.15) / np.tanh(1.15)     # soft limit so the boosted word does not clip
    mix = V
    tail = np.linspace(1, 0, int(1.2 * SR)); mix[-len(tail):] *= tail
    if np.max(np.abs(mix)) > 0.95: mix = norm(mix, 0.95)
    wavfile.write(out_path, SR, (np.stack([mix, mix], 1) * 32767).astype(np.int16))
    print("WROTE", out_path, "peak", round(float(np.max(np.abs(mix))), 3))

if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else ROOT + "work/soundtrack.wav")
