"""Voice + synthesized sound effects (no music) -> work/mix.wav  (plain python3 + numpy; ffmpeg decodes the voice)"""
import os, subprocess, numpy as np, wave
HERE = os.path.dirname(os.path.abspath(__file__))
VID = os.path.join(HERE, '..')
SR = 48000
DUR = 19.6
N = int(SR * DUR)
rng = np.random.default_rng(7)

def voice():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(VID, 'wrongnumber_voice.mp3'), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.int16).astype(float) / 32768
    out = np.zeros(N); out[:min(N, len(v))] = v[:N]
    return out

def env(n, a=0.01, r=0.1):
    e = np.ones(n); ia = int(a * SR); ir = int(r * SR)
    if ia: e[:ia] = np.linspace(0, 1, ia)
    if ir: e[-ir:] *= np.linspace(1, 0, ir)
    return e

def lp(x, k):
    """simple one-pole low-pass, k in (0,1): bigger = brighter"""
    y = np.zeros_like(x); s = 0.0
    for i in range(len(x)):
        s += k * (x[i] - s); y[i] = s
    return y

def lp_fast(x, cutoff):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / cutoff) ** 4)
    return np.fft.irfft(X, len(x))

def bp(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= ((f > lo) & (f < hi)).astype(float)
    return np.fft.irfft(X, len(x))

def put(buf, t, sig, gain):
    i = int(t * SR); j = min(N, i + len(sig))
    if j > i: buf[i:j] += sig[:j - i] * gain

def engine(dur, f_fn, rough=0.3):
    n = int(dur * SR); t = np.arange(n) / SR
    f = np.array([f_fn(x) for x in t[::480]]); f = np.interp(np.arange(n), np.arange(0, n, 480)[:len(f)], f)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph + 1) + 0.2 * np.sign(np.sin(0.5 * ph))
    s += rough * lp_fast(rng.normal(0, 1, n), 300)
    return lp_fast(s, 900) * 0.25

def noise_burst(dur, lo, hi, a=0.005, r=None):
    n = int(dur * SR)
    return bp(rng.normal(0, 1, n), lo, hi) * env(n, a, r if r else dur * 0.7)

def whoosh(dur, f0=300, f1=2000):
    n = int(dur * SR); x = rng.normal(0, 1, n)
    out = np.zeros(n); seg = 2048
    for i in range(0, n, seg):
        c = f0 + (f1 - f0) * np.sin(np.pi * i / n)
        out[i:i + seg] = bp(x[i:i + seg], c * 0.6, c * 1.4)
    return out * np.sin(np.linspace(0, np.pi, n)) ** 2

def thud(f=70, dur=0.35):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t * (1 - 0.3 * t)) * np.exp(-t * 14) + 0.4 * bp(rng.normal(0, 1, n), 80, 900) * np.exp(-t * 30))

def squeal(dur, f=2600):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * (f + 120 * np.sin(2 * np.pi * 7 * t)) * t) + 0.3 * bp(rng.normal(0, 1, n), 1500, 4000)
    return s * env(n, 0.05, 0.15)

def hiss(dur):
    n = int(dur * SR)
    x = bp(rng.normal(0, 1, n), 2500, 9000)
    e = np.minimum(1, np.linspace(0, 6, n)) * np.linspace(1, 0.3, n)
    return x * e


def siren(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 700 + 500 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.9 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + 0.25 * np.sin(2 * ph)) * env(n, 0.3, 0.6)

def tap():
    n = int(0.03 * SR); t = np.arange(n) / SR
    return bp(rng.normal(0, 1, n), 1500, 6000) * np.exp(-t * 300)

def ding(f1=880, f2=1320):
    n = int(0.45 * SR); t = np.arange(n) / SR
    a = np.sin(2 * np.pi * f1 * t) * np.exp(-t * 9) * (t < 0.12)
    b = np.sin(2 * np.pi * f2 * (t - 0.11)) * np.exp(-(t - 0.11) * 7) * (t >= 0.11)
    return (a + b) * 0.6

def step(soft=1.0):
    n = int(0.12 * SR); t = np.arange(n) / SR
    return (bp(rng.normal(0, 1, n), 150, 2500) * np.exp(-t * 45) + 0.5 * np.sin(2 * np.pi * 90 * t) * np.exp(-t * 40)) * soft

def zipper(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    clicks = (np.sin(2 * np.pi * 55 * t) > 0.6).astype(float)
    return bp(rng.normal(0, 1, n), 2000, 7000) * (0.3 + 0.7 * clicks) * env(n, 0.02, 0.05)

def drawer(dur):
    n = int(dur * SR)
    return lp_fast(rng.normal(0, 1, n), 700) * env(n, 0.05, 0.1) * 1.4

def room_tone(lo, hi, gain):
    return

if __name__ == '__main__':
    import json, sys
    sys.path.insert(0, HERE)
    from timing import *
    T = lambda fr_: (fr_ - 1) / 30.0
    v = voice()
    fx = np.zeros(N)
    # room: soft taps while typing, send swoosh, ding on the reply
    for k in range(5): put(fx, T(TEXTS - 12 + 6 * k), tap(), 0.25)
    put(fx, T(BUYER - 3), whoosh(0.35, 800, 3000), 0.18)
    put(fx, T(J1 - 4), whoosh(0.5, 300, 1500), 0.12)              # through the screen
    put(fx, T(POLICE - 30), ding(660, 990), 0.20)                  # it arrives on the officer's phone
    put(fx, T(SURE), tap(), 0.35); put(fx, T(SURE + 2), whoosh(0.35, 800, 3000), 0.18)
    put(fx, T(J2 - 6), whoosh(0.5, 300, 1500), 0.12)
    put(fx, T(J2 - 4), ding(), 0.25)                               # reply lands on his phone
    # lot: footsteps, bag on the trunk, zipper, sting when the detectives are revealed
    for k in range(8): put(fx, T(CUT1) + k * 0.27, step(0.8), 0.22)
    put(fx, T(POUND - 6), thud(110, 0.3), 0.35)
    put(fx, T(POUND), zipper(0.5), 0.25)
    put(fx, T(DETECTIVES), thud(55, 0.8), 0.55)
    # house: drawer slides open
    put(fx, T(FIND - 10), drawer(0.45), 0.35)
    # arrest: siren whoop in the distance
    put(fx, T(WIPE), siren(2.4) * 0.5, 0.10)
    mix = v * 1.0 + fx
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    out = os.path.join(VID, 'work', 'mix.wav')
    w = wave.open(out, 'w'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close()
    print('mix ->', out)
