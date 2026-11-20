"""Synthesised sound effects + music bed (all generated here - no third-party audio).
python3 sfx.py <out dir>
"""
import numpy as np, sys, os, wave

SR = 44100
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def save(name, x):
    x = np.asarray(x, float)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    x = x / max(1e-9, np.abs(x).max()) * 0.9
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())


def t_(d):
    return np.arange(int(d * SR)) / SR


def env(n, a=0.005, r=0.1, curve=1.0):
    t = np.arange(n) / SR; e = np.minimum(1, t / max(a, 1e-4))
    return e * np.exp(-t / r) ** curve


def lowpass(x, cut):
    a = np.exp(-2 * np.pi * cut / SR); y = np.zeros_like(x); s = 0.0
    for i, v in enumerate(x):
        s = (1 - a) * v + a * s; y[i] = s
    return y


def bandnoise(n, f0, f1):
    """noise filtered by a moving one-pole band (cheap sweep)"""
    x = rng.standard_normal(n); y = np.zeros(n); lo = 0.0; lo2 = 0.0
    fs = np.linspace(f0, f1, n)
    for i in range(n):
        a = np.exp(-2 * np.pi * fs[i] / SR); lo = (1 - a) * x[i] + a * lo
        a2 = np.exp(-2 * np.pi * fs[i] * 0.35 / SR); lo2 = (1 - a2) * lo + a2 * lo2
        y[i] = lo - lo2
    return y


# whoosh: rising then falling noise sweep, 1.1 s
n = int(1.1 * SR); tt = np.arange(n) / n
w = bandnoise(n, 300, 3000) * np.sin(np.pi * tt) ** 1.5
save('whoosh', w)

# record scratch: noisy chirp up/down, 0.45 s
t = t_(0.45); f = 300 + 1600 * np.abs(np.sin(2 * np.pi * 2.2 * t)) ** 0.7
ph = 2 * np.pi * np.cumsum(f) / SR
sc = (np.sign(np.sin(ph)) * 0.5 + rng.standard_normal(len(t)) * 0.6) * env(len(t), 0.003, 0.25)
save('record_scratch', lowpass(sc, 4000))

# shop door bell: two bright bell partials, ring 1.4 s
t = t_(1.4)
bell = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in
           ((2093, 1, 0.5), (2637, 0.6, 0.4), (4186, 0.35, 0.25), (5274, 0.2, 0.18)))
bell2 = np.concatenate([np.zeros(int(0.12 * SR)), bell[:-int(0.12 * SR)] * 0.7])
save('door_bell', bell + bell2)

# pigeon coo: low warbling hum, 0.9 s
t = t_(0.9); f = 290 + 40 * np.sin(2 * np.pi * 7 * t) - 60 * t
ph = 2 * np.pi * np.cumsum(f) / SR
coo = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * np.sin(np.pi * np.minimum(1, t / 0.9)) ** 0.8
coo *= 1 + 0.5 * np.sin(2 * np.pi * 14 * t)
save('pigeon_coo', lowpass(coo, 1200))

# cha-ching: drawer clunk + two coin bells
t = t_(1.0)
clunk = lowpass(rng.standard_normal(len(t)), 900) * env(len(t), 0.001, 0.04)
ching = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / 0.35) for f, a in ((3520, 1), (4435, .7), (5920, .4)))
ching2 = np.concatenate([np.zeros(int(0.16 * SR)), ching[:-int(0.16 * SR)]])
save('cha_ching', clunk * 2 + 0.6 * ching + 0.8 * ching2)

# hammer hit (x1; placed several times)
t = t_(0.35)
hit = (lowpass(rng.standard_normal(len(t)), 2500) * env(len(t), 0.0005, 0.03) * 2 +
       np.sin(2 * np.pi * 180 * t) * env(len(t), 0.001, 0.08))
save('hammer', hit)

# page flip: short paper noise burst
t = t_(0.18); pf = bandnoise(len(t), 2500, 6000) * np.sin(np.pi * t / 0.18) ** 2
save('page_flip', pf)

# clock tick
t = t_(0.06); tick = bandnoise(len(t), 3000, 3000) * env(len(t), 0.0005, 0.008)
save('tick', tick)

# liquid splash: noise burst + bubbly blips
t = t_(1.2)
sp = bandnoise(len(t), 1800, 500) * env(len(t), 0.004, 0.25)
for k in range(14):
    st = rng.uniform(0.05, 0.9); f0 = rng.uniform(500, 1400); tt = t - st; m = tt > 0
    sp[m] += 0.25 * np.sin(2 * np.pi * (f0 + 900 * tt[m]) * tt[m]) * np.exp(-tt[m] / 0.04)
save('splash', sp)

# heavy thunk
t = t_(0.9)
th = np.sin(2 * np.pi * (70 - 25 * t) * t) * env(len(t), 0.002, 0.25) + \
    lowpass(rng.standard_normal(len(t)), 400) * env(len(t), 0.001, 0.05) * 1.5
save('thunk', th)

# cash register drawer: slide + bell
t = t_(0.9)
slide = bandnoise(len(t), 800, 1500) * np.where(t < 0.25, 1, 0) * 0.8
dbell = np.sin(2 * np.pi * 3136 * t) * np.exp(-np.maximum(0, t - 0.25) / 0.3) * (t > 0.25)
save('register_drawer', slide + 0.6 * dbell + np.concatenate([clunk[:len(t)] * 1.5, np.zeros(max(0, len(t) - len(clunk)))])[:len(t)])

# music bed: upbeat, confident, 112 bpm, 27 s (kick, clap, hats, bass, plucked chords)
BPM = 112; beat = 60 / BPM; D = 27.0; N = int(D * SR)
mus = np.zeros((N, 2))


def add(sig, at, pan=0.0, g=1.0):
    i = int(at * SR); j = min(N, i + len(sig))
    if i >= N: return
    mus[i:j, 0] += sig[:j - i] * g * (1 - pan) ; mus[i:j, 1] += sig[:j - i] * g * (1 + pan)


tk = t_(0.35); kick = np.sin(2 * np.pi * (50 + 120 * np.exp(-tk / 0.03)) * tk) * np.exp(-tk / 0.12)
tc = t_(0.2); clap = bandnoise(len(tc), 1500, 1500) * np.exp(-tc / 0.05)
th_ = t_(0.05); hat = bandnoise(len(th_), 8000, 8000) * np.exp(-th_ / 0.012)
chords = [(57, 60, 64), (53, 57, 60), (55, 59, 62), (52, 55, 59)]  # Am F G Em (midi)
mid = lambda m: 440 * 2 ** ((m - 69) / 12)
nb = int(D / beat)
for b in range(nb):
    at = b * beat
    add(kick, at, 0, 1.0)
    if b % 2 == 1: add(clap, at, 0, 0.5)
    add(hat, at + beat / 2, 0.3, 0.25); add(hat, at, -0.3, 0.12)
    ch = chords[(b // 4) % 4]
    tb = t_(beat * 0.9)
    bass = np.sin(2 * np.pi * mid(ch[0] - 12) * tb) * np.exp(-tb / 0.3)
    add(bass, at, 0, 0.55)
    if b % 2 == 0:
        for k, m in enumerate(ch):
            tp = t_(0.6); pl = (np.sin(2 * np.pi * mid(m + 12) * tp) + 0.3 * np.sin(4 * np.pi * mid(m + 12) * tp)) * np.exp(-tp / 0.18)
            add(pl, at + k * 0.03 + beat * 0.5, (k - 1) * 0.4, 0.22)
fade = np.ones(N); fade[-int(1.5 * SR):] = np.linspace(1, 0, int(1.5 * SR)); fade[:int(0.05 * SR)] = np.linspace(0, 1, int(0.05 * SR))
save('music', mus * fade[:, None])
print('ok')
