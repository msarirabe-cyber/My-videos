"""Sound for asleep_short (no music - the owner adds it).
Writes  <out>/voice_only.wav, <out>/sfx_only.wav, <out>/mix.wav  (48 kHz stereo, 23.5 s).
All sound effects are synthesized here (no sample libraries), timed to the shots."""
import sys, os, json, subprocess
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
DUR = 23.5
HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = os.path.join(HERE, '..', 'asleep_voice.mp3')
rng = np.random.default_rng(7)


def t_arr(d):
    return np.arange(int(d * SR)) / SR


def bp(x, lo, hi, order=2):
    b, a = signal.butter(order, [lo / (SR / 2), min(hi / (SR / 2), 0.99)], 'band')
    return signal.lfilter(b, a, x)


def lp(x, hi, order=2):
    b, a = signal.butter(order, hi / (SR / 2), 'low'); return signal.lfilter(b, a, x)


def hp(x, lo, order=2):
    b, a = signal.butter(order, lo / (SR / 2), 'high'); return signal.lfilter(b, a, x)


def env(n, a, d, shape=4.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) * shape / max(d, 1e-4))
    return e


def norm(x, peak=1.0):
    m = np.abs(x).max() or 1
    return x / m * peak


# ---------------------------------------------------------------- sounds
def footstep(soft=1.0):
    n = int(0.12 * SR)
    x = lp(rng.standard_normal(n), 400) * env(n, 0.004, 0.05, 5)
    x += 0.4 * bp(rng.standard_normal(n), 800, 3000) * env(n, 0.002, 0.02, 6)
    return norm(x, 0.5 * soft)


def creak(d=0.7, f0=260, f1=420):
    t = t_arr(d)
    f = np.linspace(f0, f1, len(t)) * (1 + 0.08 * np.sin(2 * np.pi * 9 * t)) + 30 * rng.standard_normal(len(t)).cumsum() / np.sqrt(np.arange(1, len(t) + 1))
    ph = 2 * np.pi * np.cumsum(f) / SR
    saw = 2 * (ph / (2 * np.pi) % 1) - 1
    x = bp(saw, 300, 2500) * (0.6 + 0.4 * (rng.random(len(t)) > 0.3))
    x *= np.sin(np.pi * np.minimum(1, t / d)) ** 0.7
    return norm(x, 0.35)


def click(ring=(2500, 3700, 5100), dec=0.06, amp=0.5):
    n = int(0.15 * SR); t = np.arange(n) / SR
    x = hp(rng.standard_normal(n), 2000) * env(n, 0.0005, 0.004, 6)
    for f in ring:
        x += 0.3 * np.sin(2 * np.pi * f * t) * np.exp(-t / dec)
    return norm(x, amp)


def swish(d=0.35, lo=600, hi=4000, amp=0.3):
    n = int(d * SR)
    x = bp(rng.standard_normal(n), lo, hi) * np.sin(np.pi * np.arange(n) / n) ** 2
    return norm(x, amp)


def zipper(d=0.55, rate=90, amp=0.35):
    n = int(d * SR); x = np.zeros(n)
    k = 0.0
    while k < d:
        i = int(k * SR)
        m = min(n - i, int(0.006 * SR))
        x[i:i + m] += hp(rng.standard_normal(m), 3000) * np.exp(-np.arange(m) / (0.0015 * SR))
        k += 1 / (rate * (0.8 + 0.4 * rng.random()))
    x += 0.2 * bp(rng.standard_normal(n), 1500, 6000)
    x *= np.sin(np.pi * np.arange(n) / n) ** 0.5
    return norm(x, amp)


def thud(amp=0.7, f=70):
    n = int(0.35 * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t * (1 - 0.3 * t)) * np.exp(-t / 0.08)
    x += 0.5 * lp(rng.standard_normal(n), 900) * np.exp(-t / 0.04)
    return norm(x, amp)


def squish(d=0.45, amp=0.35):
    n = int(d * SR); t = np.arange(n) / SR
    x = lp(rng.standard_normal(n), 700) * np.sin(np.pi * t / d) ** 1.5
    x += 0.3 * np.sin(2 * np.pi * (120 - 60 * t / d) * t) * np.sin(np.pi * t / d)
    return norm(x, amp)


def snore(d_in=0.85, d_out=0.65, amp=0.6, whistle=True):
    """cartoon snore: a rattling in-breath (soft-palate flutter ~28 Hz) and a whistling out-breath"""
    t = t_arr(d_in)
    flutter = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * t)) * 0.8
    body = bp(rng.standard_normal(len(t)), 90, 700) * flutter
    tone = 0.5 * signal.sawtooth(2 * np.pi * (85 + 10 * t / d_in) * t) * flutter
    e = np.sin(np.pi * np.minimum(1, t / d_in)) ** 1.2
    x_in = lp(body + tone, 1200) * e
    t2 = t_arr(d_out)
    e2 = np.sin(np.pi * t2 / d_out) ** 1.5
    x_out = 0.35 * bp(rng.standard_normal(len(t2)), 400, 2500) * e2
    if whistle:
        x_out += 0.25 * np.sin(2 * np.pi * np.cumsum(900 + 500 * t2 / d_out) / SR) * e2
    x = np.concatenate([norm(x_in, 1.0), np.zeros(int(0.05 * SR)), x_out])
    return norm(x, amp)


def chirp_bird(amp=0.12):
    out = []
    for k in range(rng.integers(2, 5)):
        d = rng.uniform(0.04, 0.09); t = t_arr(d)
        f0, f1 = rng.uniform(2500, 4000), rng.uniform(3500, 6000)
        f = f0 + (f1 - f0) * (t / d) ** rng.uniform(0.5, 2)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d)
        out += [x, np.zeros(int(rng.uniform(0.03, 0.08) * SR))]
    return norm(np.concatenate(out), amp)


def gasp(amp=0.4):
    n = int(0.35 * SR); t = np.arange(n) / SR
    x = bp(rng.standard_normal(n), 700, 3500) * np.exp(-((t - 0.08) / 0.07) ** 2)
    x += 0.4 * bp(rng.standard_normal(n), 300, 1200) * np.exp(-((t - 0.1) / 0.09) ** 2)
    return norm(x, amp)


def stair_creak():
    return creak(0.35, 180, 240) * 0.8


def car_door():
    x = thud(0.6, 55)
    c = click((1800, 2600), 0.03, 0.25)
    x[:len(c)] += c
    return norm(x, 0.55)


def aww(amp=0.22):
    """dreamy sigh: breathy voiced 'aww' (glottal pulses through vowel formants), falling pitch"""
    d = 0.75; t = t_arr(d)
    f0 = 170 - 60 * t / d
    ph = np.cumsum(f0) / SR
    pulses = (np.diff(np.floor(ph), prepend=0) > 0).astype(float)
    src = lp(pulses, 3000) + 0.3 * rng.standard_normal(len(t)) * 0.2
    x = np.zeros_like(t)
    for F, bw, g in ((600, 90, 1.0), (900, 110, 0.6), (2400, 200, 0.2)):
        b, a = signal.iirpeak(F / (SR / 2), F / bw)
        x += g * signal.lfilter(b, a, src)
    e = np.minimum(1, t / 0.12) * np.exp(-np.maximum(0, t - 0.25) * 3)
    return norm(x * e, amp)


# ---------------------------------------------------------------- timeline
def build_sfx():
    n = int(DUR * SR)
    L = np.zeros(n); R = np.zeros(n)

    def add(x, t, gain=1.0, pan=0.0):
        i = int(t * SR)
        if i >= n: return
        m = min(len(x), n - i)
        L[i:i + m] += x[:m] * gain * (1 - pan) ** 0.5 / 1.41 * 1.41
        R[i:i + m] += x[:m] * gain * (1 + pan) ** 0.5 / 1.41 * 1.41

    # 1-2 sneaking in through the window
    add(creak(0.8, 240, 380), 0.25, 0.8, 0.2)
    for k, t in enumerate((0.15, 0.70, 1.22, 1.75)):
        add(footstep(0.6), t, 0.7, 0.3 if k % 2 else -0.1)
    # 3 flash-forward snore (quiet)
    for t in (1.8, 3.0):
        add(snore(amp=0.35), t, 0.6)
    # 4 TV: unplug click + lift
    add(click((1800, 2400), 0.03, 0.4), 3.98, 0.9, -0.2)
    add(swish(0.4, 300, 1500, 0.25), 4.22, 1.0)
    add(thud(0.15, 90), 4.62, 1.0)
    # 5-6 laptop into the bag, zipper
    add(swish(0.35, 800, 5000, 0.3), 4.92, 1.0)
    add(thud(0.2, 120), 5.20, 1.0)
    add(zipper(0.6), 5.45, 0.9)
    # 7-8 dreamy sigh, bag slips and lands
    add(aww(), 7.55, 1.0)
    add(swish(0.25, 400, 2500, 0.2), 8.12, 1.0)
    add(thud(0.75, 60), 8.42, 1.0)
    # 9-10 couch cushion, pillow hug
    add(squish(0.5, 0.4), 8.55, 1.0)
    add(squish(0.35, 0.3), 10.15, 1.0)
    # 11 -> loud cartoon snoring (follows the mouth: in-breath at each 1.7 s period from 11.1)
    t = 11.1
    while t < DUR - 0.5:
        loud = 0.75 if t < 13.0 else 0.45
        add(snore(amp=loud), t + 0.05, 1.0)
        t += 1.7
    # dawn birds
    for k in range(14):
        add(chirp_bird(), 12.4 + k * 0.17 + rng.uniform(0, 0.12), 1.0, rng.uniform(-0.6, 0.6))
    # 12 stairs creaking
    for t in (13.25, 13.75, 14.2):
        add(stair_creak(), t, 0.7, -0.4)
    # 13 family gasp
    for k in range(3):
        add(gasp(0.35), 15.30 + k * 0.05, 1.0, -0.3 + k * 0.3)
    # 14 police car door, footsteps outside
    add(car_door(), 17.15, 1.0, 0.3)
    for k, t in enumerate(np.arange(17.55, 18.7, 0.55)):
        add(footstep(0.5), t, 0.6, 0.2)
    # 15 handcuff clicks
    add(click(), 19.80, 1.0)
    add(click(), 19.98, 0.9)
    m = np.stack([L, R], 1)
    return m


def load_voice():
    tmp = os.path.join(os.path.dirname(OUT), 'voice_tmp.wav') if False else '/tmp/_voice_tmp.wav'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', VOICE, '-ar', str(SR), '-ac', '2', tmp], check=True)
    sr, v = wavfile.read(tmp)
    v = v.astype(np.float64) / 32768.0
    out = np.zeros((int(DUR * SR), 2))
    m = min(len(v), len(out)); out[:m] = v[:m]
    return out


def write(path, x):
    wavfile.write(path, SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))


if __name__ == '__main__':
    OUT = sys.argv[-1]
    os.makedirs(OUT, exist_ok=True)
    v = load_voice()
    s = build_sfx()
    vp = np.abs(v).max()
    s = s / (np.abs(s).max() or 1) * vp * 0.55          # voice always loudest
    write(os.path.join(OUT, 'voice_only.wav'), v)
    write(os.path.join(OUT, 'sfx_only.wav'), s)
    mix = v + s
    mix = mix / max(1.0, np.abs(mix).max() / 0.97)
    write(os.path.join(OUT, 'mix.wav'), mix)
    print('AUDIO OK')
