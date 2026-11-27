"""Voice + synthesized sound effects (no music) -> build/mix.wav  (plain python3 + numpy; ffmpeg decodes the voice)"""
import os, subprocess, numpy as np, wave
HERE = os.path.dirname(os.path.abspath(__file__))
VID = os.path.join(HERE, '..')
SR = 48000
DUR = 20.8
N = int(SR * DUR)
rng = np.random.default_rng(7)

def voice():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(VID, 'gator_voice.mp3'), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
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
    f = 700 + 500 * (0.5 - 0.5 * np.cos(2 * np.pi * t / dur * 1.5))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + 0.3 * np.sin(2 * ph)) * env(n, 0.03, 0.2)

def sting():
    n = int(0.45 * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((880, 1), (1320, 0.5), (1760, 0.3)))
    return s * np.exp(-t * 9) * env(n, 0.003, 0.05)

def room(dur):
    n = int(dur * SR)
    return lp_fast(rng.normal(0, 1, n), 250) * 0.6

def main():
    v = voice()
    fx = np.zeros(N)
    put(fx, 0.0, sting(), 0.25)
    # arrival: engine slowing down, brakes, stop
    put(fx, 0.0, engine(2.35, lambda x: 55 - 15 * min(1, x / 2.3)) * env(int(2.35 * SR), 0.02, 0.3), 0.55)
    put(fx, 1.55, squeal(0.6), 0.05)
    put(fx, 2.2, engine(6.6, lambda x: 32), 0.18)                 # idling at the window
    put(fx, 3.0, noise_burst(0.5, 200, 2500, 0.05, 0.3), 0.08)   # lifting rustle
    put(fx, 3.85, noise_burst(0.25, 150, 2000, 0.02, 0.15), 0.08)
    put(fx, 4.05, whoosh(0.35, 400, 2200), 0.35)                 # the throw
    put(fx, 4.4, whoosh(0.8, 250, 1200), 0.25)                   # slow-motion flight
    put(fx, 5.37, thud(60, 0.5), 0.55)                            # lands on the tile floor
    put(fx, 5.4, noise_burst(0.12, 1500, 6000, 0.002, 0.1), 0.15)
    put(fx, 5.75, hiss(1.2), 0.22)                               # alligator hiss
    put(fx, 6.25, noise_burst(0.18, 300, 3000, 0.01, 0.12), 0.12) # startled step
    put(fx, 7.35, whoosh(0.4, 300, 1500), 0.25)                  # the jump
    put(fx, 7.95, thud(90, 0.3), 0.4)                            # lands outside
    put(fx, 8.0, noise_burst(0.15, 400, 4000, 0.002, 0.12), 0.12)
    put(fx, 8.8, engine(2.0, lambda x: 32 + 60 * min(1, x / 1.2)) * env(int(2.0 * SR), 0.05, 0.6), 0.6)  # drives off
    put(fx, 8.95, squeal(0.5, 2200), 0.08)
    put(fx, 10.65, engine(1.5, lambda x: 30), 0.15)
    put(fx, 10.75, siren(1.0), 0.12)                             # police whoop
    put(fx, 11.1, engine(1.0, lambda x: 45 - 15 * x) * env(int(1.0 * SR), 0.05, 0.3), 0.3)
    put(fx, 11.4, squeal(0.3, 3000), 0.04)
    put(fx, 12.1, room(8.7) * env(int(8.7 * SR), 0.1, 1.0), 0.05)  # courtroom room tone
    put(fx, 14.2, noise_burst(0.4, 300, 3000, 0.05, 0.3), 0.08)  # shrug rustle
    put(fx, 15.75, noise_burst(0.35, 200, 2500, 0.05, 0.25), 0.08)
    put(fx, 16.0, whoosh(0.3, 300, 1500), 0.15)                  # the point
    put(fx, 16.95, thud(55, 0.4), 0.0)
    put(fx, 17.2, noise_burst(0.6, 200, 1500, 0.1, 0.4), 0.05)   # slump
    mix = v * 1.0 + fx * 0.3     # voice well above the effects
    peak = np.abs(mix).max()
    mix = mix / max(peak, 1e-6) * 0.89
    out = os.path.join(VID, 'build', 'mix.wav')
    with wave.open(out, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    print('wrote', out, 'voice peak', np.abs(v).max(), 'fx peak', np.abs(fx).max())

if __name__ == '__main__':
    main()
