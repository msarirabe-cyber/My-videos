"""synthesised sound effects + music-box bed (generated here, no third-party audio)"""
import numpy as np, wave, os, sys
SR = 48000
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/user/work/sfx'
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)
def t_(d): return np.arange(int(d * SR)) / SR
def env(n, a=0.01, r=0.1):
    e = np.ones(n); A = int(a * SR); R = int(r * SR)
    if A: e[:A] = np.linspace(0, 1, A)
    if R: e[-R:] *= np.linspace(1, 0, R)
    return e
def lp(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s = (1 - a) * x[i] + a * s; y[i] = s
    return y
def lpf(x, fc):   # fast one-pole via cumulative trick (vectorised approx using FFT)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (f / fc) ** 4); return np.fft.irfft(X, len(x))
def bpf(x, f0, q=4):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= np.exp(-0.5 * ((f - f0) / (f0 / q)) ** 2); return np.fft.irfft(X, len(x))
def hpf(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= (f / fc) ** 2 / (1 + (f / fc) ** 2); return np.fft.irfft(X, len(x))
def norm(x, peak=0.8): return x / (np.abs(x).max() + 1e-9) * peak
def save(name, x):
    x = np.clip(x, -1, 1); st = np.stack([x, x], 1) if x.ndim == 1 else x
    with wave.open(f'{OUT}/{name}.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
def verb(x, mix=0.25, taps=((0.031, .5), (0.053, .4), (0.079, .3), (0.113, .22), (0.17, .15), (0.23, .1))):
    y = x.copy()
    for d, g in taps:
        n = int(d * SR); y[n:] += x[:-n] * g * mix * 3
    return y
# fridge hum (loopable 3 s)
t = t_(3.0)
hum = 0.5 * np.sin(2 * np.pi * 50 * t) + 0.35 * np.sin(2 * np.pi * 100 * t) + 0.12 * np.sin(2 * np.pi * 150 * t)
hum += 0.15 * lpf(rng.normal(size=len(t)), 400)
save('fridge_hum', norm(hum, 0.5) * env(len(t), 0.3, 0.5))
# fridge door: rubber-seal unstick + small clunk
t = t_(0.5); n = rng.normal(size=len(t))
pop = bpf(n, 900, 2) * np.exp(-t * 30) + 0.8 * np.sin(2 * np.pi * 90 * t) * np.exp(-t * 25)
save('fridge_door', norm(pop, 0.7))
# camera beep (two beeps)
t = t_(0.45); b = np.sin(2 * np.pi * 2300 * t) * ((t < 0.09) | ((t > 0.18) & (t < 0.27)))
save('beep', norm(lpf(b, 6000), 0.45))
# wooden floor creak
def creak(d=0.6, f0=260, f1=170, seed=0):
    r = np.random.default_rng(seed); t = t_(d); f = np.linspace(f0, f1, len(t)) * (1 + 0.04 * np.sin(2 * np.pi * 7 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    saw = (ph / (2 * np.pi)) % 1.0 * 2 - 1
    am = (np.abs(r.normal(size=len(t))) > 1.6).astype(float); am = lpf(am, 60) * 6
    x = bpf(saw * (0.4 + am), 700, 2) + bpf(saw, 1400, 3) * 0.4
    return norm(x * env(len(t), 0.05, 0.15), 0.6)
save('creak1', creak(0.6, 280, 180, 1)); save('creak2', creak(0.45, 220, 150, 2)); save('creak3', creak(0.7, 320, 210, 3))
# whoosh (camera travel)
t = t_(0.45); n = rng.normal(size=len(t)); e = np.sin(np.pi * np.clip(t / 0.45, 0, 1)) ** 2
save('whoosh', norm(bpf(n, 500, 1.2) * e, 0.35))
# low drone/tension swell
t = t_(2.5); d = np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 82.4 * t + 0.3) + 0.2 * lpf(rng.normal(size=len(t)), 200)
save('swell', norm(d * np.linspace(0, 1, len(t)) ** 2 * env(len(t), 0.0, 0.3), 0.5))
# neighbourhood ambience: soft wind + distant birds
t = t_(6.0); wind = lpf(rng.normal(size=len(t)), 300) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * t))
birds = np.zeros(len(t))
for k in range(9):
    s = rng.uniform(0, 5.5); d = rng.uniform(0.08, 0.18); i0 = int(s * SR); tt = t_(d)
    f = rng.uniform(2500, 4200) + 900 * np.sin(2 * np.pi * rng.uniform(8, 15) * tt)
    ch = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / d)
    birds[i0:i0 + len(ch)] += ch[:len(birds) - i0] * rng.uniform(0.2, 0.5)
save('ambience', norm(norm(wind, 0.5) + 0.35 * birds, 0.5) * env(len(t), 0.4, 0.6))
# phone vibrate buzz (3 pulses)
t = t_(1.2); bz = np.sign(np.sin(2 * np.pi * 150 * t)) * 0.6 + np.sin(2 * np.pi * 300 * t) * 0.3
gate = ((t % 0.4) < 0.25).astype(float); save('buzz', norm(lpf(bz * gate, 1200), 0.6))
# phone key press clicks
t = t_(0.06); save('key', norm(hpf(rng.normal(size=len(t)), 2500) * np.exp(-t * 120), 0.5))
# gasp (breath in)
t = t_(0.55); n = rng.normal(size=len(t)); e = np.clip(t / 0.12, 0, 1) * np.exp(-np.clip(t - 0.25, 0, None) * 9)
g = bpf(n, 1100, 2.5) + 0.6 * bpf(n, 2400, 3) + 0.3 * bpf(n, 700, 2)
save('gasp', norm(g * e, 0.7))
# clock tick (1 per 0.5 s, 3 s)
t = t_(3.0); x = np.zeros(len(t))
for i in range(6):
    i0 = int(i * 0.5 * SR); tt = t_(0.03); c = bpf(rng.normal(size=len(tt)), 3500 if i % 2 else 2800, 5) * np.exp(-tt * 200)
    x[i0:i0 + len(c)] += c
save('tick', norm(x, 0.5))
# spoon tapping a plastic cup
t = t_(0.25); s = (np.sin(2 * np.pi * 3100 * t) + 0.5 * np.sin(2 * np.pi * 5200 * t)) * np.exp(-t * 40) + bpf(rng.normal(size=len(t)), 4000, 3) * np.exp(-t * 90)
save('spoon', norm(s, 0.5))
# running water / shower
t = t_(2.0); w = bpf(rng.normal(size=len(t)), 2500, 0.8) + 0.5 * bpf(rng.normal(size=len(t)), 6000, 1)
save('water', norm(w * env(len(t), 0.2, 0.3), 0.45))
# sliding paper door (shoji): wood-on-wood friction
t = t_(0.6); n = rng.normal(size=len(t)); fr = bpf(n, 600, 1.5) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 11 * t)))
save('slide', norm(fr * np.sin(np.pi * t / 0.6), 0.5))
# front door: latch click + swing
t = t_(0.9); latch = hpf(rng.normal(size=len(t)), 2000) * np.exp(-t * 80)
swing = creak(0.9, 200, 160, 5) * 0.4
save('door', norm(latch + swing, 0.6))
# footsteps (soft, indoor)
t = t_(0.12); save('step', norm(lpf(rng.normal(size=len(t)), 500) * np.exp(-t * 45), 0.5))
# music box bed: slow minor melody, bell tones with decay, small reverb
notes = [69, 72, 76, 74, 72, 71, 72, 69, 64, 69, 72, 71, 69, 68, 69, 0, 69, 72, 76, 77, 76, 74, 72, 71, 72, 69, 64, 65, 64, 63, 64, 0]
dur = 0.62; L = 48.0; x = np.zeros(int(L * SR))
i = 0; tm = 0.0
while tm < L - 2:
    n = notes[i % len(notes)]; i += 1
    if n:
        f = 440 * 2 ** ((n - 69) / 12); tt = t_(1.8)
        tone = (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt * 3) + 0.2 * np.sin(2 * np.pi * 4.2 * f * tt) * np.exp(-tt * 8)) * np.exp(-tt * 2.6)
        i0 = int(tm * SR); x[i0:i0 + len(tone)] += tone[:len(x) - i0]
        if i % 4 == 1:   # low note under
            fl = f / 4; tl = (np.sin(2 * np.pi * fl * tt)) * np.exp(-tt * 1.5) * 0.5
            x[i0:i0 + len(tl)] += tl[:len(x) - i0]
    tm += dur
save('musicbox', norm(verb(x, 0.4), 0.6))
print('sfx ok')
