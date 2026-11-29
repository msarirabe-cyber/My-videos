"""turkey_short audio: synthesized SFX (own work, numpy/scipy) + voice -> mix.wav
Run: python3 turkey_short/audio/make_mix.py   (needs numpy, scipy, pyloudnorm, ffmpeg)
All event times are in EV below - change them there if the animation timing moves.
"""
import os, subprocess, numpy as np
from scipy import signal
from scipy.io import wavfile
import pyloudnorm as pyln

SR = 48000
DUR = 20.3
HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = os.path.join(HERE, '..', 'turkey_voice.mp3')
rng = np.random.default_rng(7)

# ---- event times (seconds) ----
EV = dict(
    fire_open=(0.0, 2.34),      # opening: burning garage
    dissolve=2.34,              # 5-frame dissolve -> earlier that morning
    calm=(2.34, 8.64),          # calm garage: burner + sizzle + birds
    walk_in=(2.55, 4.6),        # idiot walks in carrying turkey (concrete)
    contact=8.64,               # turkey hits oil -> violent bubbling + steam
    whoosh=10.10,               # fireball
    alarm=(10.6, 13.9),         # smoke alarm in garage
    run=(11.9, 13.2),           # running steps on concrete
    lawn=(13.9, 17.1),          # family on the lawn (fire quieter)
    grass=(13.9, 15.2),         # slow steps on grass
    end=DUR,
)

N = int(DUR * SR)
t_all = np.arange(N) / SR


def db(x):
    return 10 ** (x / 20)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x)


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, 'lowpass', fs=SR, output='sos'), x)


def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, 'highpass', fs=SR, output='sos'), x)


def env(points):
    """piecewise-linear envelope from [(t, gain_db or None=silence)]"""
    ts = [p[0] for p in points]
    gs = [0.0 if p[1] is None else db(p[1]) for p in points]
    return np.interp(t_all, ts, gs)


def norm(x):
    return x / (np.max(np.abs(x)) + 1e-12)


def smooth_noise(rate, n=N):
    """slowly varying random 0..1 (for flicker/wind)"""
    k = int(n / SR * rate) + 3
    v = rng.random(k)
    return np.interp(np.linspace(0, k - 3, n), np.arange(k), v)


def stereo(m, pan=0.0, width=0.0):
    """pan -1..1; width adds a decorrelated copy"""
    l = m * np.sqrt((1 - pan) / 2)
    r = m * np.sqrt((1 + pan) / 2)
    if width:
        d = int(0.011 * SR)
        r = (1 - width) * r + width * np.concatenate([np.zeros(d), r[:-d]])
    return np.stack([l, r], 1)


def place(buf, clip, t0, gain=1.0):
    i = int(t0 * SR)
    if i >= len(buf):
        return
    c = clip[: len(buf) - i]
    buf[i:i + len(c)] += gain * c


def reverb(x, rt=0.6, mix=0.25, pre=0.01):
    """cheap room: exponentially decaying filtered noise IR"""
    n = int(rt * SR)
    ir = rng.standard_normal(n) * np.exp(-6.9 * np.arange(n) / n)
    ir = lp(ir, 5000)
    ir = np.concatenate([np.zeros(int(pre * SR)), ir])
    ir /= np.sqrt(np.sum(ir ** 2))
    wet = signal.fftconvolve(x, ir)[: len(x)]
    return (1 - mix) * x + mix * wet * 0.7


S = {}   # name -> stereo track (each normalised then scaled)

# ---------------- 1. ambience: suburban daytime (wind + birds) ----------------
wind = lp(rng.standard_normal(N), 400) * (0.4 + 0.6 * smooth_noise(0.4))
wind = norm(wind)
birds = np.zeros(N)
for _ in range(38):
    t0 = rng.uniform(0, DUR - 0.5)
    f0 = rng.uniform(2600, 4800)
    nchirp = rng.integers(2, 6)
    for k in range(nchirp):
        d = rng.uniform(0.04, 0.11)
        tt = np.arange(int(d * SR)) / SR
        sweep = f0 * (1 + rng.uniform(-0.25, 0.35) * tt / d)
        ph = 2 * np.pi * np.cumsum(sweep) / SR
        ch = np.sin(ph + 0.3 * np.sin(2 * np.pi * 40 * tt)) * np.sin(np.pi * tt / d) ** 2
        place(birds, ch, t0 + k * rng.uniform(0.1, 0.18), rng.uniform(0.3, 1.0))
birds = norm(birds)
amb = stereo(wind, 0, 0.6) * 0.6 + np.stack([birds * 0.8, np.roll(birds, 1300) * 0.6], 1)
# under calm parts; ducked during the big fire beats
S['ambience'] = amb * env([(0, -40), (2.2, -40), (2.6, -30), (8.5, -30), (9.6, -42),
                           (13.6, -42), (14.2, -33), (DUR, -33)])[:, None]

# ---------------- 2. dissolve swoosh at 2.34 ----------------
d = 0.55
tt = np.arange(int(d * SR)) / SR
sw = rng.standard_normal(len(tt))
fc = 300 + 2500 * np.sin(np.pi * tt / d) ** 2
out = np.zeros_like(sw)
zi = None
# time-varying band-pass via short blocks
blk = 256
for i in range(0, len(sw), blk):
    f = fc[i]
    sos = signal.butter(2, [f * 0.6, f * 1.6], 'bandpass', fs=SR, output='sos')
    out[i:i + blk] = signal.sosfilt(sos, sw[i:i + blk])
out *= np.sin(np.pi * tt / d) ** 1.5
sw_tr = np.zeros(N)
place(sw_tr, norm(out), EV['dissolve'] - 0.25)
S['swoosh'] = stereo(sw_tr, 0, 0.5) * db(-24)

# ---------------- 3. propane burner hiss (calm garage) ----------------
burner = hp(rng.standard_normal(N), 1500) * 0.6 + bp(rng.standard_normal(N), 150, 600) * 0.8
burner *= 1 + 0.08 * (smooth_noise(6) - 0.5)
burner = norm(burner)
S['burner'] = stereo(burner, 0.15, 0.3) * env([(0, None), (2.34, None), (2.6, -31), (8.6, -31),
                                                (9.2, -36), (10.05, -36), (10.2, None)])[:, None]

# ---------------- 4. oil sizzle (calm: gentle; later: harsh frying) ----------------
def crackle_bed(rate, lo, hi, n=N, dec=0.004):
    """random tiny pops -> sizzle/crackle texture"""
    x = np.zeros(n)
    k = int(rate * n / SR)
    idx = rng.integers(0, n - 2000, k)
    amps = rng.pareto(2.5, k) + 0.2
    x[idx] = amps * rng.choice([-1, 1], k)
    ln = int(dec * 8 * SR)
    kern = np.exp(-np.arange(ln) / (dec * SR))
    x = signal.fftconvolve(x, kern)[:n]
    return norm(bp(x, lo, hi))

sizzle = crackle_bed(900, 2500, 12000, dec=0.0008) * 0.7 + norm(hp(rng.standard_normal(N), 4000)) * 0.15
sizzle = norm(sizzle)
S['sizzle'] = stereo(sizzle, 0.1, 0.4) * env([(0, None), (2.34, None), (2.7, -36), (8.0, -33),
                                              (8.6, -31), (8.7, -20), (10.0, -21), (10.3, -30),
                                              (11.8, -34), (12.0, None)])[:, None]

# ---------------- 5. violent bubbling at contact 8.64 ----------------
bub = np.zeros(N)
t0, t1 = EV['contact'], EV['whoosh'] + 0.4
nb = 1100
for _ in range(nb):
    tb = t0 + (t1 - t0) * rng.random() ** 0.8
    f = rng.uniform(250, 1400)
    dd = rng.uniform(0.012, 0.05)
    tt = np.arange(int(dd * SR)) / SR
    b = np.sin(2 * np.pi * f * tt * (1 + 2.0 * tt / dd)) * np.exp(-tt / (dd / 3))
    place(bub, b, tb, rng.uniform(0.2, 1.0))
bub = norm(bub + 0.5 * norm(bp(rng.standard_normal(N), 80, 400)) * (t_all > t0) * (t_all < t1))
S['bubbling'] = stereo(bub, 0.05, 0.4) * env([(0, None), (8.62, None), (8.66, -12), (9.2, -13),
                                              (10.0, -14), (10.4, -22), (10.7, None)])[:, None]

# steam burst (white hiss) at contact
steam = norm(hp(rng.standard_normal(N), 2500))
S['steam'] = stereo(steam, 0, 0.6) * env([(0, None), (8.63, None), (8.68, -16), (9.0, -19),
                                          (9.6, -26), (10.1, None)])[:, None]
# the plunge itself: a low "whump"
tt = np.arange(int(0.35 * SR)) / SR
pl = np.sin(2 * np.pi * (90 - 40 * tt) * tt) * np.exp(-tt / 0.07) + 0.5 * lp(rng.standard_normal(len(tt)), 800) * np.exp(-tt / 0.05)
pl_tr = np.zeros(N); place(pl_tr, norm(pl), EV['contact'] - 0.01)
S['plunge'] = stereo(pl_tr) * db(-14)

# ---------------- 6. fire WHOOSH at 10.10 ----------------
dw = 1.6
tt = np.arange(int(dw * SR)) / SR
nz = rng.standard_normal(len(tt))
body = lp(nz, 900, 3) * 1.0 + bp(nz, 900, 4000) * 0.35
a = (1 - np.exp(-tt / 0.03)) * np.exp(-tt / 0.45)
boom = np.sin(2 * np.pi * (55 - 15 * tt) * tt) * np.exp(-tt / 0.25)
wh = norm(body * a + 0.8 * boom * (1 - np.exp(-tt / 0.01)))
wh_tr = np.zeros(N); place(wh_tr, wh, EV['whoosh'] - 0.03)
S['whoosh'] = stereo(wh_tr, 0, 0.5) * db(-7)

# ---------------- 7. fire: roar + crackle (open 0-2.34, then 10.1 -> end) ----------------
roar = lp(rng.standard_normal(N), 350, 3) * (0.6 + 0.4 * smooth_noise(3))
roar = norm(roar)
crk = crackle_bed(60, 300, 5000, dec=0.006) * 0.9 + crackle_bed(300, 1500, 9000, dec=0.0015) * 0.5
fire = norm(norm(roar) * 0.8 + norm(crk))
fire_env = env([(0, -17), (2.1, -18), (2.34, -40), (2.45, None), (10.05, None), (10.15, -15),
                (11.8, -15), (12.0, -14), (13.4, -16), (13.9, -24), (17.1, -24), (17.6, -22), (DUR, -24)])
S['fire'] = stereo(fire, -0.1, 0.6) * fire_env[:, None]

# ---------------- 8. smoke alarm beeping (garage, from 10.6) ----------------
al = np.zeros(N)
# classic T3 pattern: 3 x (0.5 on, 0.5 off) then 1.5 s pause -> here simplified to a fast 3-beep
tb = EV['alarm'][0]
while tb < EV['alarm'][1]:
    for k in range(3):
        d = 0.42
        tt = np.arange(int(d * SR)) / SR
        tone = np.sign(np.sin(2 * np.pi * 3150 * tt)) * 0.5 + np.sin(2 * np.pi * 3150 * tt)
        tone *= np.minimum(1, np.minimum(tt / 0.004, (d - tt) / 0.004))
        place(al, tone, tb + k * 0.6)
    tb += 3 * 0.6 + 1.2
al = reverb(lp(al, 7000), rt=0.5, mix=0.3)
al = norm(al)
S['alarm'] = stereo(al, 0.35) * env([(0, -22), (11.8, -22), (13.2, -28), (13.9, -34), (DUR, -34)])[:, None]

# ---------------- 9. footsteps ----------------
def step(surface, heavy=1.0):
    if surface == 'concrete':
        d = 0.12
        tt = np.arange(int(d * SR)) / SR
        x = bp(rng.standard_normal(len(tt)), 200, 4000) * np.exp(-tt / 0.012)
        x += 0.6 * np.sin(2 * np.pi * 95 * tt) * np.exp(-tt / 0.02) * heavy
        # heel then toe scuff
        sc = bp(rng.standard_normal(len(tt)), 2000, 7000) * np.exp(-((tt - 0.05) / 0.015) ** 2) * 0.35
        return norm(x + sc)
    else:  # grass
        d = 0.3
        tt = np.arange(int(d * SR)) / SR
        x = crackle_bed(4000, 1500, 8000, n=len(tt), dec=0.0005) * np.exp(-((tt - 0.09) / 0.07) ** 2)
        x += 0.5 * lp(rng.standard_normal(len(tt)), 250) * np.exp(-tt / 0.03)
        return norm(x)

walk = np.zeros(N)
tt0 = EV['walk_in'][0]
while tt0 < EV['walk_in'][1]:
    place(walk, step('concrete', 0.6), tt0 + rng.normal(0, 0.01), rng.uniform(0.7, 1.0))
    tt0 += 0.52
S['steps_walkin'] = stereo(reverb(walk, 0.4, 0.2), 0.1) * db(-27)

run = np.zeros(N)
tt0 = EV['run'][0]
while tt0 < EV['run'][1]:
    place(run, step('concrete', 1.2), tt0 + rng.normal(0, 0.008), rng.uniform(0.8, 1.0))
    tt0 += 1 / 3.1
# run_to_stop: two decelerating steps
place(run, step('concrete', 1.2), EV['run'][1] + 0.05, 0.8)
place(run, step('concrete', 1.0), EV['run'][1] + 0.45, 0.6)
S['steps_run'] = stereo(run, 0, 0.2) * db(-17)

grass = np.zeros(N)
tt0 = EV['grass'][0]
while tt0 < EV['grass'][1]:
    place(grass, step('grass'), tt0 + rng.normal(0, 0.01), rng.uniform(0.75, 1.0))
    tt0 += 1 / 1.25
S['steps_grass'] = stereo(grass, 0, 0.3) * db(-22)

# ---------------- mix ----------------
sfx = sum(S.values())

# voice
tmp = os.path.join(HERE, '_voice48k.wav')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', VOICE, '-ar', str(SR), '-ac', '1', tmp], check=True)
_, v = wavfile.read(tmp); os.remove(tmp)
v = v.astype(np.float64) / 32768.0
voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]
voice = voice / np.max(np.abs(voice)) * db(-3)

# duck SFX gently under the voice (sidechain, 3 dB max)
venv = signal.sosfiltfilt(signal.butter(2, 8, 'lowpass', fs=SR, output='sos'), np.abs(voice))
venv = np.clip(venv / (np.max(venv) + 1e-9) * 3, 0, 1)
sfx = sfx * (db(-3) ** venv)[:, None]

mix = sfx + np.stack([voice, voice], 1)

# fades
fi = int(0.02 * SR); fo = int(0.4 * SR)
mix[:fi] *= np.linspace(0, 1, fi)[:, None]
mix[-fo:] *= np.linspace(1, 0, fo)[:, None]

# loudness -> -14 LUFS, true-peak-ish limit at -1 dBFS
meter = pyln.Meter(SR)
L = meter.integrated_loudness(mix)
mix = mix * db(-14 - L)
def limit(x, ceil_db=-1.2, look=0.003, rel=0.08):
    """look-ahead gain limiter (no clipping distortion): gain = min over window, smoothed"""
    th = db(ceil_db)
    a = np.max(np.abs(x), 1)
    g = np.minimum(1.0, th / (a + 1e-12))
    w = int(look * SR) * 2 + 1
    from scipy.ndimage import minimum_filter1d
    g = minimum_filter1d(g, w)
    # release smoothing (one-pole, only upward), then short symmetric smoothing
    out = g.copy(); c = np.exp(-1 / (rel * SR))
    for i in range(1, len(out)):
        out[i] = min(g[i], c * out[i - 1] + (1 - c) * g[i])
    k = np.hanning(w); k /= k.sum()
    out = np.minimum(out, np.convolve(out, k, 'same'))
    return x * out[:, None]

for _ in range(3):   # limiter lowers loudness a little; iterate gain + limit
    mix = limit(mix * db(-14 - meter.integrated_loudness(mix)))
L2 = meter.integrated_loudness(mix)
print('LUFS before %.2f after %.2f, peak %.2f dBFS' % (L, L2, 20 * np.log10(np.max(np.abs(mix)))))

# report SFX peak levels relative to voice peak
vp = np.max(np.abs(voice))
for k, x in S.items():
    print('%-13s peak %+6.1f dB vs voice' % (k, 20 * np.log10(np.max(np.abs(x)) / vp + 1e-12)))

out = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
wavfile.write(os.path.join(HERE, 'mix.wav'), SR, out)
wavfile.write(os.path.join(HERE, 'mix_preview6s.wav'), SR, out[: 6 * SR])
print('wrote mix.wav', out.shape[0] / SR, 's')
