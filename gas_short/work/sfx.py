"""Synthesizes every sound effect + the music bed and mixes them with the voice -> work/soundtrack.wav"""
import numpy as np, json, sys, subprocess
from scipy import signal
from scipy.io import wavfile
SR = 44100; DUR = 34.0; N = int(SR * DUR)
rng = np.random.default_rng(7)
ROOT = "/home/user/My-videos/gas_short/"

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

def whoosh(d, lo=250, hi=3500):
    n = int(d * SR); x = rng.standard_normal(n); out = np.zeros(n); blk = 2048
    for i in range(0, n, blk // 2):
        u = i / n; c = lo + (hi - lo) * np.sin(np.pi * u) ** 1.5
        seg = x[i:i + blk]
        if len(seg) < 64: break
        y = bp(seg, c * 0.6, min(c * 1.6, SR / 2 - 100)) * np.hanning(len(seg))
        out[i:i + len(seg)] += y
    return norm(out * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.2)

def snore(d, period=2.2):
    out = np.zeros(int(d * SR)); t = 0.0
    while t < d:
        n = int(1.0 * SR); tt = t_(1.0)
        rattle = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * tt)) * 0.8
        x = lp(rng.standard_normal(n), 420) * rattle + 0.3 * np.sin(2 * np.pi * 85 * tt) * rattle
        x *= np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
        ex = bp(rng.standard_normal(int(0.8 * SR)), 300, 1200) * 0.25 * np.sin(np.pi * np.linspace(0, 1, int(0.8 * SR)))
        s = int(t * SR); seg = np.concatenate([norm(x), np.zeros(int(0.15 * SR)), ex])
        e = min(len(out), s + len(seg)); out[s:e] += seg[:e - s]; t += period
    return out

def buzz(d):
    tt = t_(d); x = sum(np.sin(2 * np.pi * 120 * k * tt) / k for k in range(1, 9))
    flick = 1 - 0.3 * (rng.random(len(tt) // 2205 + 1) < 0.05).repeat(2205)[:len(tt)]
    return norm(x) * flick
def tick(): n = int(0.05 * SR); return norm(hp(rng.standard_normal(n), 2000) * np.exp(-np.arange(n) / (0.004 * SR)) + 0.5 * np.sin(2 * np.pi * 2400 * t_(0.05)) * np.exp(-np.arange(n) / (0.006 * SR)))
def formant_voice(f0, d, formants, breath=0.3):
    tt = t_(d); ph = 2 * np.pi * np.cumsum(f0) / SR
    src = signal.sawtooth(ph) + breath * rng.standard_normal(len(tt))
    return norm(sum(bp(src, f * 0.85, f * 1.15) * g for f, g in formants))
def yawn():
    d = 1.4; tt = t_(d); f0 = np.interp(tt, [0, 0.4, 1.0, 1.4], [170, 260, 200, 120])
    v = formant_voice(f0, d, [(750, 1.0), (1150, 0.7), (2600, 0.2)], 0.6)
    return v * np.sin(np.pi * tt / d) ** 0.8
def mumble(d):
    tt = t_(d); f0 = 230 + 40 * np.sin(2 * np.pi * 3.1 * tt) + 25 * rng.standard_normal(len(tt)).cumsum()[::1] / np.sqrt(len(tt)) * 0
    syl = (0.5 + 0.5 * np.sin(2 * np.pi * 7.5 * tt + 2 * np.sin(2 * np.pi * 1.3 * tt))) ** 2
    fm = [(600 + 250 * np.sin(5 * tt).mean(), 1.0), (1700, 0.5), (2500, 0.2)]
    return formant_voice(f0, d, fm, 0.4) * syl * env(len(tt), 0.05, 0.1, 1)
def sting():
    tt = t_(1.2); x = sum(np.sin(2 * np.pi * f * tt) for f in (233.1, 246.9, 349.2, 466.2, 698.5)) * np.exp(-tt * 3)
    x += 2 * np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 5) + hp(rng.standard_normal(len(tt)), 3000) * np.exp(-tt * 25)
    return norm(x)
def drawer():
    slide = bp(rng.standard_normal(int(0.25 * SR)), 900, 4000) * np.linspace(0.3, 1, int(0.25 * SR))
    tt = t_(0.5); clunk = np.sin(2 * np.pi * 90 * tt) * np.exp(-tt * 25) + 0.5 * hp(rng.standard_normal(len(tt)), 1500) * np.exp(-tt * 60)
    tt2 = t_(0.8); bell = sum(np.sin(2 * np.pi * f * tt2) * np.exp(-tt2 * (8 + i)) for i, f in enumerate((2093, 2637, 3136, 4186)))
    out = np.zeros(int(1.0 * SR)); out[:len(slide)] += norm(slide) * 0.6; o = len(slide) - 400
    out[o:o + len(clunk)] += norm(clunk); out[o + 2000:o + 2000 + len(tt2)][:len(out) - o - 2000] += (norm(bell) * 0.35)[:max(0, len(out) - o - 2000)]
    return norm(out)
def rustle(d):
    n = int(d * SR); x = hp(rng.standard_normal(n), 2500); am = (rng.random(n // 300 + 1) ** 3).repeat(300)[:n]
    return norm(lp(am, 60) * x * env(n, 0.05, 0.1))
def step():
    tt = t_(0.18); return norm(np.sin(2 * np.pi * 70 * tt) * np.exp(-tt * 30) + 0.4 * bp(rng.standard_normal(len(tt)), 200, 2500) * np.exp(-tt * 45))
def siren(d):
    tt = t_(d); f = 780 + 220 * np.sin(2 * np.pi * 0.55 * tt); ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.3 * np.sin(2 * ph); x = lp(x, 2500)
    for dl, g in ((0.09, 0.5), (0.21, 0.35), (0.37, 0.2)):
        k = int(dl * SR); x[k:] += g * x[:-k]
    return norm(x)
def ding():
    tt = t_(2.0); return norm(sum(g * np.sin(2 * np.pi * f * tt) * np.exp(-tt * dcy) for f, g, dcy in ((1318.5, 1, 2.2), (2637, 0.5, 3), (3955, 0.25, 4.5), (5274, 0.12, 6))))

def pluck(freq, d=0.45):
    n = int(d * SR); p = int(SR / freq); buf = rng.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]; buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.994
    return out
def music():
    bpm = 116; beat = 60 / bpm; out = np.zeros(N)
    A3, C4, D4, E4, G4, A4, B3, F3 = 220, 261.6, 293.7, 329.6, 392, 440, 246.9, 174.6
    pat = [A3, C4, E4, C4, D4, E4, G4, E4, A3, C4, E4, A4, G4, E4, D4, B3]
    cache = {}
    i = 0; t = 0.0
    while t < DUR:
        f = pat[i % len(pat)] * (1.0 if (i // 32) % 2 == 0 else 1.0)
        if f not in cache: cache[f] = norm(pluck(f))
        s = int(t * SR); x = cache[f]; e = min(N, s + len(x)); out[s:e] += 0.5 * x[:e - s]
        if i % 4 == 0:  # bass: low sine-saw on beats, minor walk
            bf = [55, 55, 43.65, 49][(i // 16) % 4]; tt = t_(beat * 1.9); b = (np.sin(2 * np.pi * bf * tt) + 0.3 * signal.sawtooth(2 * np.pi * bf * tt)) * np.exp(-tt * 1.6)
            e = min(N, s + len(b)); out[s:e] += 0.55 * b[:e - s]
        n = int(0.03 * SR); hh = hp(rng.standard_normal(n), 7000) * np.exp(-np.arange(n) / (0.006 * SR)) * (0.5 if i % 2 else 0.25)
        e = min(N, s + n); out[s:e] += hh[:e - s]
        t += beat / 2; i += 1
    # low tension drone
    tt = t_(DUR); out += 0.12 * np.sin(2 * np.pi * 110 * tt) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * tt)) + 0.08 * np.sin(2 * np.pi * 116.5 * tt)
    return norm(out)

def place(track, x, at, gain):
    s = int(at * SR); e = min(len(track), s + len(x))
    if s < len(track): track[s:e] += x[:e - s] * gain

def build(out_path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", ROOT + "gas_voice.mp3", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    voice = np.frombuffer(raw, np.float32).astype(np.float64); voice = norm(voice, 0.89)
    V = np.zeros(N); V[:min(N, len(voice))] = voice[:N]
    fx = np.zeros(N)
    DB = lambda d: 10 ** (d / 20)
    shots = [0.0, 1.6, 3.4, 5.5, 7.45, 9.35, 12.0, 14.55, 15.95, 17.55, 20.35, 21.75, 23.4, 25.2, 26.55, 27.6, 30.6]
    place(fx, whoosh(1.5, 200, 2500), 0.0, DB(-10))
    place(fx, whoosh(0.55, 600, 5000), 1.05, DB(-8))          # through the door
    for s in shots[2:]: place(fx, whoosh(0.32, 500, 4500), s - 0.16, DB(-16))   # whip pans
    place(fx, snore(3.2), 0.25, DB(-11))
    place(fx, snore(1.1, 1.0), 10.95, DB(-12))
    place(fx, snore(1.4, 1.4), 14.55, DB(-15)); place(fx, snore(2.8), 17.55, DB(-15))
    place(fx, snore(3.3), 27.6, DB(-11))
    b = buzz(DUR); be = np.ones(N)
    for a, z in ((0, 1.1), (3.4, 5.5), (21.75, 27.6)): be[int(a * SR):int(z * SR)] = 0.0
    be = np.convolve(be, np.ones(2000) / 2000, "same"); fx += b * be * DB(-30)
    for k in range(4): place(fx, tick(), 5.55 + k * 0.25 if False else 5.6 + k * 0.29, DB(-22))
    place(fx, tick(), 6.46, DB(-8)); place(fx, sting() * 0.0 + bp(sting(), 400, 3000), 6.46, DB(-24))
    place(fx, yawn(), 7.55, DB(-9))
    place(fx, mumble(1.6), 12.2, DB(-13)); place(fx, sting(), 13.7, DB(-9))
    place(fx, drawer(), 15.0, DB(-10)); place(fx, rustle(0.8), 15.2, DB(-14))
    place(fx, drawer(), 16.0, DB(-13)); place(fx, rustle(0.5), 18.3, DB(-15))
    for k in range(5): place(fx, step(), 18.1 + k * 0.48, DB(-13))
    for k in range(7): place(fx, step(), 21.8 + k * 0.48, DB(-15))
    sr_ = siren(2.4); sr_ *= np.linspace(0.6, 1, len(sr_)) * env(len(sr_), 0.2, 0.6); place(fx, lp(sr_, 1800), 25.2, DB(-13))
    place(fx, ding(), 31.45, DB(-8))
    mu = music()
    # duck music under the voice
    ve = np.convolve(np.abs(V), np.ones(4410) / 4410, "same"); duck = 1 - 0.55 * np.clip(ve / (ve.max() * 0.25), 0, 1)
    mix = V * 1.0 + fx + mu * DB(-21) * duck
    tail = np.linspace(1, 0, int(1.2 * SR)); mix[-len(tail):] *= tail
    mix = norm(mix, 0.95) if np.max(np.abs(mix)) > 0.95 else mix
    st = np.stack([mix, mix], 1)
    wavfile.write(out_path, SR, (st * 32767).astype(np.int16))
    print("WROTE", out_path, "peak", np.max(np.abs(mix)))

if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else ROOT + "work/soundtrack.wav")
