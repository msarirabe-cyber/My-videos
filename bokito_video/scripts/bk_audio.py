#!/usr/bin/env python3
"""Bokito video sound (48 kHz stereo). numpy + ffmpeg only.

Owner rules: the voice (voice_final.wav) is the loudest thing and is NEVER ducked or dipped - it is processed on its
own (steady compressor + peak limiter, the same at every moment) and the effects/music are added underneath. Where a
sum would clip, only the effects/music are pulled down for those few milliseconds, never the voice.

Layers: ambience per place, synthesized effects at the PLAN.md moments (EVENTS below - change times there), and a
music bed: calm 0-61.4 s, tense from 61.4 s, soft for the hospital, a soft tail at the end. The last 1.5 s
(104.0-105.5) has only the soft music tail.

usage: python3 bk_audio.py OUT.wav          (also writes OUT_voice.wav, OUT_fx.wav, OUT_music.wav stems)
env:   LUFS=-10 (finished mix), FX_UNDER=13 / MUSIC_UNDER=15 (LU under the voice), FX_DB / MUSIC_DB (trims), DUR=105.5
"""
import os, sys, subprocess, json, wave, numpy as np

SR = 48000
DUR = float(os.environ.get('DUR', 105.5))
N = int(DUR * SR)
VOICE = os.environ.get('BK_VOICE', '/mnt/project-files/bokito_video/voice_final.wav')
TARGET = float(os.environ.get('LUFS', -9.0))
FX_DB = float(os.environ.get('FX_DB', 0)); MUSIC_DB = float(os.environ.get('MUSIC_DB', 0))
FX_UNDER = float(os.environ.get('FX_UNDER', 13)); MUSIC_UNDER = float(os.environ.get('MUSIC_UNDER', 15))   # LU under the voice
rng = np.random.default_rng(20070518)
T = np.arange(N) / SR

# ---------------------------------------------------------------------------------------------- the moments (seconds)
EVENTS = dict(
    heart_eyes=12.3, album_open=14.7, flips=(16.7, 18.85, 20.25, 21.35), hearts_rise=24.4,
    rise_to_road=24.9, car_view=29.9, rotterdam=31.2,
    hand_glass=38.6, bubble_in=44.6, bubble_out=47.6, grumble=52.2, chest_beat=53.6, keeper_steps=(54.5, 56.4),
    tense=61.4, walk=(66.9, 69.6), splash=69.8, climb_out=71.25, land=72.85, roar1=72.9, run=(72.9, 76.35),
    screams=74.3, roar2=76.6, grab=77.3, drag=(77.5, 80.25), bite_flash=80.1, crowd=80.3, keepers=(82.6, 84.2),
    crane=999.0, window=89.9, beeps=(92.2, 100.0), shutter=(95.05, 95.35, 95.9, 97.25, 97.55), end_glass=100.2,
    xray=(86.3, 89.9), cracks=(86.5, 87.5, 88.5, 88.62, 88.74),
    fx_end=104.0,
)
JOINS = (14.7, 31.4, 84.4, 100.2)     # Zack D takes: album, Rotterdam, hospital (bandages), ending


# ---------------------------------------------------------------------------------------------- tools
def bandmask(n, lo, hi, soft=0.35):
    """smooth band-pass gain over the rfft bins (log-frequency raised-cosine edges, `soft` octaves wide)"""
    f = np.fft.rfftfreq(n, 1 / SR); lf = np.log2(np.maximum(f, 1.0)); g = np.ones_like(f)
    if lo: g *= np.clip((lf - np.log2(lo)) / soft + 0.5, 0, 1)
    if hi: g *= np.clip((np.log2(hi) - lf) / soft + 0.5, 0, 1)
    return 0.5 - 0.5 * np.cos(np.pi * g)


def filt(x, lo=None, hi=None, soft=0.35):
    if len(x) < 8: return x
    n = len(x); return np.fft.irfft(np.fft.rfft(x) * bandmask(n, lo, hi, soft), n).astype(np.float32)


def noise(d, lo=None, hi=None, soft=0.35):
    return filt(rng.standard_normal(max(8, int(round(d * SR)))).astype(np.float32), lo, hi, soft)


def peak(x): return x / (np.abs(x).max() + 1e-9)


def env(n, att, rel, hold=None):
    e = np.ones(n, np.float32); a = min(n, max(1, int(att * SR))); r = min(n, max(1, int(rel * SR)))
    e[:a] *= np.linspace(0, 1, a) ** 1.5; e[n - r:] *= np.linspace(1, 0, r) ** 1.5; return e


def dec(n, rate): return np.exp(-np.arange(n) / SR * rate).astype(np.float32)


def fade(x, a=0.01, b=0.02): return x * env(len(x), a, b)


class Bus:
    def __init__(self): self.b = np.zeros((N, 2), np.float32)

    def put(self, x, at, gain=1.0, pan=0.0):
        """mono x at time `at` (s), pan -1..1 (equal power); stereo x (n,2) is placed as is"""
        i = int(round(at * SR))
        if i >= N: return
        if x.ndim == 1:
            th = (pan + 1) * np.pi / 4; x = np.stack([x * np.cos(th), x * np.sin(th)], 1) * np.sqrt(2)
        j0 = max(0, -i); i = max(0, i); j = min(N, i + len(x) - j0)
        if j > i: self.b[i:j] += gain * x[j0:j0 + j - i]


def stereo_noise(d, lo, hi, corr=0.3):
    a, b, c = noise(d, lo, hi), noise(d, lo, hi), noise(d, lo, hi)
    return np.stack([a * (1 - corr) + c * corr, b * (1 - corr) + c * corr], 1)


def ramp(t, pts):
    """piecewise-linear gain over time t from [(t, g), ...]"""
    tt, gg = zip(*pts); return np.interp(t, tt, gg).astype(np.float32)


def segment_gain(t0, t1, fin=0.4, fout=0.4):
    return ramp(T, [(0, 0), (t0 - fin, 0), (t0, 1), (t1, 1), (t1 + fout, 0), (DUR + 1, 0)])


# ---------------------------------------------------------------------------------------------- sound makers
def chatter(d, density=1.0):
    """distant crowd murmur: many voice-band 'syllables' (no words)"""
    n = int(d * SR); out = np.zeros(n, np.float32); base = noise(d, 250, 2600)
    am = np.zeros(n, np.float32)
    for _ in range(int(d * 7 * density)):
        c = rng.uniform(0, d); w = rng.uniform(0.08, 0.22); i0 = int(c * SR); m = int(w * SR)
        if i0 + m < n: am[i0:i0 + m] += np.hanning(m).astype(np.float32) * rng.uniform(0.4, 1)
    out = base * filt(am, None, 30)
    return out / (np.abs(out).max() + 1e-9)


def bird(f0=3200):
    """one short chirp phrase (2-4 notes)"""
    parts = []
    for _ in range(rng.integers(2, 5)):
        d = rng.uniform(0.05, 0.12); n = int(d * SR); tt = np.arange(n) / SR
        f = f0 * rng.uniform(0.85, 1.25) + rng.uniform(-900, 900) * tt / d
        ph = 2 * np.pi * np.cumsum(f) / SR
        parts.append(np.sin(ph + 0.6 * np.sin(2 * np.pi * 55 * tt)) * np.hanning(n)); parts.append(np.zeros(int(rng.uniform(0.03, 0.09) * SR)))
    return np.concatenate(parts).astype(np.float32)


def rustle(d, lo=900, hi=7000):
    n = int(d * SR); am = filt(np.abs(rng.standard_normal(n)).astype(np.float32), None, 18)
    return peak(noise(d, lo, hi) * am) * env(n, 0.03, d * 0.5)


def thump(f=62, d=0.32, click=0.35):
    n = int(d * SR); tt = np.arange(n) / SR
    body = np.sin(2 * np.pi * (f + 40 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 14)
    return peak(body + click * noise(d, 150, 1800) * np.exp(-tt * 60)).astype(np.float32)


def footstep(hard=True, g=1.0):
    d = 0.16; n = int(d * SR); tt = np.arange(n) / SR
    heel = noise(d, 180, 3500 if hard else 1500) * np.exp(-tt * 55)
    toe = np.zeros(n, np.float32); k = int(0.045 * SR); toe[k:] = noise((n - k) / SR, 400, 5000)[:n - k] * np.exp(-tt[:n - k] * 80) * 0.5
    return peak(heel + toe + 0.3 * np.sin(2 * np.pi * 90 * tt) * np.exp(-tt * 40)).astype(np.float32) * g


def page_flip(d=0.45):
    n = int(d * SR); s = np.sin(np.linspace(0, np.pi, n)) ** 2
    sw = noise(d, 1200, 9000) * s * (0.6 + 0.4 * filt(rng.standard_normal(n).astype(np.float32), None, 25) )
    land = np.zeros(n, np.float32); k = int(0.78 * n); m = n - k
    land[k:] = noise(m / SR, 300, 4000) * dec(m, 35)
    return peak(sw * 0.7 + land).astype(np.float32)


def chime(notes=(1568, 1976, 2349, 3136), step=0.06, d=1.4):
    n = int(d * SR); out = np.zeros(n, np.float32)
    for k, f in enumerate(notes):
        i = int(k * step * SR); m = n - i; tt = np.arange(m) / SR
        out[i:] += (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * 2.76 * f * tt) * np.exp(-tt * 6)) * np.exp(-tt * 3.2)
    return peak(out)


def whoosh(d, lo=250, hi=3000):
    n = int(d * SR); x = noise(d, lo, hi); s = np.sin(np.linspace(0, np.pi, n)) ** 2.5
    # moving band: brighter at the middle
    return peak(x * s + 0.5 * noise(d, hi, hi * 2.5) * s ** 3).astype(np.float32)


def glass_tap():
    d = 0.35; n = int(d * SR); tt = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * tt) * np.exp(-tt * r) for f, a, r in ((1180, 1, 22), (2710, .5, 30), (4630, .25, 45)))
    return peak(x + 0.6 * noise(d, 200, 1200) * np.exp(-tt * 70)).astype(np.float32)


def bubble(up=True):
    d = 0.35; n = int(d * SR); tt = np.arange(n) / SR
    f = (300 + 900 * (tt / d) ** 0.6) if up else (900 - 700 * (tt / d) ** 0.4)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * (np.sin(np.pi * tt / d) ** 1.5)
    sh = chime((2093, 2637, 3136), 0.05, d) * 0.4 if up else 0
    return peak(x + sh).astype(np.float32)


def pop():
    d = 0.09; n = int(d * SR); tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * np.cumsum(1100 - 800 * tt / d) / SR) * np.exp(-tt * 45) + 0.5 * noise(d, 800, 6000) * np.exp(-tt * 120)
    return peak(x).astype(np.float32)


def growl(d, f0=58, rough=1.0):
    n = int(d * SR); tt = np.arange(n) / SR
    am = 0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 21 * tt + 3 * np.sin(2 * np.pi * 2.5 * tt)))
    tone = sum(np.sin(2 * np.pi * f0 * h * tt + 0.5 * np.sin(2 * np.pi * 4 * tt)) / h for h in range(1, 7))
    x = tone * am + rough * noise(d, 80, 900) * am * 1.6
    return peak(filt(x.astype(np.float32), 40, 1600)) * env(n, 0.08, 0.3)


def roar(d, f0=95):
    n = int(d * SR); tt = np.arange(n) / SR
    cont = 1 + 0.35 * np.sin(np.pi * tt / d)                        # pitch rises then falls
    ph = 2 * np.pi * np.cumsum(f0 * cont * (1 + 0.03 * np.sin(2 * np.pi * 9 * tt))) / SR
    tone = sum(np.sin(h * ph) / h ** 0.8 for h in range(1, 14))
    am = 0.7 + 0.3 * np.abs(np.sin(2 * np.pi * 31 * tt))
    x = filt(tone.astype(np.float32), 70, 3500) * am + 1.4 * noise(d, 250, 3200) * am
    x = np.tanh(2.0 * peak(x))
    return peak(filt(x.astype(np.float32), 60, 5000)) * env(n, 0.05, d * 0.45)


def chest_beat(hits=5, rate=7.5):
    d = hits / rate + 0.3; n = int(d * SR); out = np.zeros(n, np.float32)
    for k in range(hits):
        i = int(k / rate * SR); m = int(0.16 * SR); tt = np.arange(m) / SR; f = rng.uniform(150, 210)
        x = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 28) + 0.6 * np.sin(2 * np.pi * f * 1.7 * tt) * np.exp(-tt * 40)
        x += 0.5 * noise(0.16, 300, 2500) * np.exp(-tt * 90)
        out[i:i + m] += x * (0.85 + 0.3 * rng.random())
    return peak(out)


def splash():
    d = 2.6; n = int(d * SR); tt = np.arange(n) / SR
    impact = thump(48, 0.6, 0.0); body = noise(d, 120, 9000) * (np.exp(-tt * 3.2) * (1 - np.exp(-tt * 300)))
    hiss = noise(d, 2000, 12000) * np.exp(-tt * 1.6) * 0.5
    out = body + hiss; out[:len(impact)] += impact * 0.9
    for _ in range(70):                                         # droplets falling back
        c = 0.25 + rng.exponential(0.45); i = int(c * SR)
        if i + 3000 < n:
            m = int(rng.uniform(0.02, 0.05) * SR); t2 = np.arange(m) / SR; f = rng.uniform(900, 3200)
            out[i:i + m] += np.sin(2 * np.pi * (f + 4000 * t2) * t2) * np.exp(-t2 * 120) * rng.uniform(0.05, 0.25)
    return peak(out).astype(np.float32)


def water_pour(d=1.2):
    n = int(d * SR); x = noise(d, 300, 6000) * env(n, 0.05, 0.7)
    for _ in range(25):
        i = int(rng.uniform(0.1, d - 0.1) * SR); m = int(0.03 * SR); t2 = np.arange(m) / SR
        x[i:i + m] += np.sin(2 * np.pi * rng.uniform(700, 2000) * t2) * np.exp(-t2 * 100) * 0.4
    return peak(x)


def scream(d, f0=1000, rough=0.4):
    """a frightened shout (formant-shaped harsh tone + breath)"""
    n = int(d * SR); tt = np.arange(n) / SR
    cont = np.interp(tt, [0, d * 0.15, d * 0.6, d], [0.8, 1.08, 1.0, 0.82])
    f = f0 * cont * (1 + 0.025 * np.sin(2 * np.pi * 6.2 * tt) + 0.01 * filt(rng.standard_normal(n).astype(np.float32), None, 40) * 8)
    ph = 2 * np.pi * np.cumsum(f) / SR
    src = sum(np.sin(h * ph) / h ** 0.7 for h in range(1, 9)) * (1 + rough * np.sin(ph / 2) * 0.6)  # sub-harmonic roughness
    x = 0.0
    for fc, bw, a in ((1100, 400, 1.0), (2900, 700, 0.6), (4100, 900, 0.3)):   # 'aah' formants
        x = x + a * filt(src.astype(np.float32), fc - bw, fc + bw, 0.6)
    x = x + 0.35 * noise(d, 800, 6000)
    return peak(np.tanh(1.6 * peak(x))) * env(n, 0.06, d * 0.4)


def shutter():
    d = 0.18; n = int(d * SR); tt = np.arange(n) / SR
    a = noise(d, 1500, 9000) * np.exp(-tt * 160); b = np.zeros(n, np.float32); k = int(0.07 * SR)
    b[k:] = noise((n - k) / SR, 800, 6000)[:n - k] * np.exp(-tt[:n - k] * 140) * 0.7
    return peak(a + b)


def beep(f=1046.5, d=0.13):
    n = int(d * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * tt) + 0.12 * np.sin(2 * np.pi * 3 * f * tt)).astype(np.float32) * env(n, 0.004, 0.03)


def engine(d, f0=38, load=1.0):
    n = int(d * SR); tt = np.arange(n) / SR
    fl = f0 * (1 + 0.02 * np.sin(2 * np.pi * 0.3 * tt))
    ph = 2 * np.pi * np.cumsum(fl) / SR
    x = sum(np.sin(h * ph + rng.uniform(0, 6)) / h ** 0.9 for h in range(1, 18))
    x = x * (1 + 0.25 * np.sin(ph * 0.5))                         # firing unevenness
    return peak(filt(x.astype(np.float32), 25, 900) + 0.25 * load * noise(d, 200, 1500))


# ---------------------------------------------------------------------------------------------- ambience + effects
def build_fx():
    E = EVENTS; fx = Bus()
    # 0-14.3 Berlin indoor ape house: room tone, faint visitors, straw under the baby
    room = stereo_noise(DUR, 60, 500, 0.5) * 0.10 + stereo_noise(DUR, 500, 3000, 0.2) * 0.012
    fx.b += room * segment_gain(0.0, JOINS[0], 0.01, 0.5)[:, None] * 0.9
    ch = chatter(15, 0.8); fx.put(ch * env(len(ch), 0.5, 1.0), 0, 0.022, -0.3)
    for at, d, g in ((0.05, 1.2, 0.10), (2.0, 0.6, 0.06), (5.3, 0.8, 0.09), (6.8, 0.5, 0.05)):
        fx.put(rustle(d, 1500, 8000), at, g, rng.uniform(-0.3, 0.3))       # straw rustles as the baby moves
    fx.put(growl(0.45, 140, 0.4), 5.45, 0.045, 0.1)                       # soft baby grunt on "Bokito"
    fx.put(chime(), E['heart_eyes'], 0.07, 0.0)                           # hearts pop into her eyes
    # 14.3-24.9 the album: quiet room, cover, page turns, hearts
    room2 = stereo_noise(DUR, 70, 400, 0.6) * 0.05
    fx.b += room2 * segment_gain(JOINS[0], E['rise_to_road'], 0.3, 0.5)[:, None]
    fx.put(whoosh(0.6, 400, 4000), JOINS[0] - 0.3, 0.05)                  # soft dissolve swish
    fx.put(page_flip(0.6) * 0.8, E['album_open'], 0.16, -0.1)            # cover lifts
    fx.put(thump(90, 0.25, 0.6), E['album_open'] + 0.55, 0.10)            # cover lands
    for k, at in enumerate(E['flips']): fx.put(page_flip(0.42), at, 0.15, 0.25 if k % 2 else -0.25)
    fx.put(chime((1319, 1568, 1976, 2637, 3136), 0.07, 1.8), E['hearts_rise'], 0.06)
    # 24.9-31.2 the road: rise whoosh, truck ahead, then inside her car
    fx.put(whoosh(1.1, 200, 2500), E['rise_to_road'] - 0.2, 0.10)
    tr = engine(7.2, 36) ; road = noise(7.2, 150, 1800) * 0.6 + noise(7.2, 1800, 6000) * 0.12
    g_out = ramp(np.arange(len(tr)) / SR + E['rise_to_road'] - 0.3, [(0, 0), (E['rise_to_road'] + 0.3, 1), (E['car_view'], 1),
                                                                    (E['car_view'] + 0.6, 0.45), (JOINS[1], 0.45), (JOINS[1] + 0.6, 0)])
    fx.put((tr * 0.9 + road) * g_out, E['rise_to_road'] - 0.3, 0.045)
    car = filt(engine(2.0, 31, 0.3), 20, 300) * env(int(2.0 * SR), 0.5, 0.6)  # her car, muffled, from the windshield view
    fx.put(car, E['car_view'] - 0.2, 0.07)
    fx.put(whoosh(0.9, 300, 2600), E['car_view'] - 0.2, 0.06, 0.4)         # camera swings round
    # 31.2-89.6 Rotterdam zoo outside: wind, birds, distant visitors (thins out in the attack, back for the crane)
    zoo_g = segment_gain(JOINS[1], JOINS[2], 0.5, 0.6) * ramp(T, [(0, 1), (76.0, 1), (77.0, 0.55), (84.0, 0.55), (86, 0.9), (200, 0.9)])
    wind = stereo_noise(DUR, 60, 700, 0.3); wind *= (0.7 + 0.3 * filt(rng.standard_normal(N).astype(np.float32), None, 0.3)[:, None] * 6).clip(0.3, 1.3)
    fx.b += wind * (0.05 * zoo_g)[:, None]
    zc = chatter(60, 0.9); fx.put(zc * env(len(zc), 0.5, 1.5), JOINS[1] - 0.3, 0.018 * 1.0, 0.25)
    for at in np.cumsum(rng.uniform(0.7, 2.6, 80)) + JOINS[1]:
        if at < 68.0 or 85.0 < at < JOINS[2] - 0.6:
            fx.put(bird(rng.uniform(2600, 4200)), at, rng.uniform(0.010, 0.022), rng.uniform(-0.8, 0.8))
    fx.put(glass_tap(), E['hand_glass'] + 0.05, 0.06)                     # palm meets the glass
    fx.put(bubble(True), E['bubble_in'], 0.08); fx.put(pop(), E['bubble_out'], 0.12)
    fx.put(growl(1.1, 55, 1.0), E['grumble'], 0.09, 0.2)                  # Bokito's low grumble
    fx.put(chest_beat(5, 7.5), E['chest_beat'], 0.20, 0.15)               # one chest beat (a quick run of thumps)
    for k, at in enumerate(np.arange(E['keeper_steps'][0], E['keeper_steps'][1], 0.54)):
        fx.put(footstep(True), at, 0.07, 0.35)                            # keeper walks up
    # 61.4 on: the couple walk away, the splash, the charge
    for k, at in enumerate(np.arange(E['walk'][0] + 0.1, E['walk'][1], 0.52)):
        fx.put(footstep(True), at, 0.065, -0.15); fx.put(footstep(True), at + 0.26, 0.055, 0.15)
    fx.put(splash(), E['splash'] - 0.03, 0.42)
    fx.put(water_pour(1.4), E['climb_out'], 0.13, 0.1)
    fx.put(thump(50, 0.5, 0.5), E['land'], 0.32)                          # drops onto the path
    fx.put(roar(0.75, 92), E['roar1'], 0.26, 0.05)
    t = E['run'][0] + 0.15; side = 1
    while t < E['run'][1]:                                                 # knuckle-run: 4 contacts a stride
        for off, g in ((0.0, 1.0), (0.09, 0.8), (0.23, 0.9), (0.31, 0.7)):
            fx.put(thump(rng.uniform(52, 70), 0.25, 0.7), t + off, 0.16 * g, 0.2 * side)
            fx.put(rustle(0.1, 600, 4000), t + off, 0.03 * g)
        t += 0.46; side = -side
    for k, (at, f0, d, pan) in enumerate(((E['screams'], 1050, 1.3, -0.5), (E['screams'] + 0.55, 1250, 1.1, 0.4),
                                          (E['screams'] + 1.2, 900, 1.4, 0.1))):
        fx.put(scream(d, f0), at, 0.085, pan)                             # visitors he runs past
    pan_ch = chatter(10, 3.0); fx.put(pan_ch * env(len(pan_ch), 0.3, 2.5), E['screams'], 0.035, 0.0)   # panic
    fx.put(roar(0.9, 88), E['roar2'], 0.26, -0.05)
    fx.put(rustle(0.5, 400, 5000), E['grab'] - 0.05, 0.12); fx.put(thump(80, 0.3, 0.8), E['grab'] + 0.15, 0.16)
    dd = E['drag'][1] - E['drag'][0]; nd = int(dd * SR)
    drag = noise(dd, 250, 3500) * (0.5 + 0.5 * np.abs(np.sin(np.pi * 0.75 * np.arange(nd) / SR))) * env(nd, 0.15, 0.4)
    fx.put(drag, E['drag'][0], 0.10, 0.1)
    hit = thump(45, 0.9, 0.9) + 0.6 * whoosh(0.9, 80, 1200); fx.put(peak(hit), E['bite_flash'] - 0.02, 0.34)  # white flash hit
    for k, (dt, f0, d, pan) in enumerate(((0.15, 1150, 1.6, -0.6), (0.35, 950, 1.8, 0.5), (0.9, 1300, 1.2, -0.2),
                                          (1.5, 1050, 1.5, 0.3), (2.4, 1200, 1.1, 0.6))):
        fx.put(scream(d, f0), E['crowd'] + dt, 0.08, pan)                  # the screaming crowd
    pc = chatter(6, 3.5); fx.put(pc * env(len(pc), 0.2, 2.5), E['crowd'], 0.04)
    for k, at in enumerate(np.arange(E['keepers'][0], E['keepers'][1], 0.17)):
        fx.put(footstep(True), at, 0.07, 0.5 - 0.6 * (at - E['keepers'][0]) / 1.6)   # keepers run in
    fx.put(whoosh(2.5, 120, 1500), E['crane'], 0.07)                       # crane up, wind
    # 89.6-100.6 hospital: through the window, room tone, monitor, reporters' cameras
    fx.put(whoosh(0.8, 300, 3000), E['window'] - 0.35, 0.07)
    hosp = stereo_noise(DUR, 90, 450, 0.7) * 0.05 + stereo_noise(DUR, 2000, 6000, 0.7) * 0.004
    fx.b += hosp * segment_gain(JOINS[2], E['end_glass'], 0.4, 0.6)[:, None]
    for at in np.arange(E['beeps'][0], E['beeps'][1], 0.92):
        g = 1.0 if at < E['end_glass'] - 0.4 else 0.5
        fx.put(beep(), at, 0.045 * g, 0.35)
    rc = chatter(6, 1.2); fx.put(rc * env(len(rc), 0.6, 1.2), 94.6, 0.02, -0.2)          # reporters murmur
    for k, at in enumerate(E['shutter']): fx.put(shutter(), at, 0.06, [-0.4, 0.3, -0.1, 0.45, -0.3][k % 5])
    # 100.6-104 the ending: Bokito behind his glass again - soft zoo air, a bird
    endg = segment_gain(E['end_glass'], E['fx_end'] - 0.4, 0.5, 0.4)
    fx.b += wind * (0.04 * endg)[:, None]
    fx.put(bird(3000), 101.4, 0.012, 0.6); fx.put(bird(3600), 102.9, 0.009, -0.6)
    # Zack D cuts: a short swish on every zoom / whip transition (CUTS.txt), under the voice
    cf = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'CUTS.txt')
    if os.path.exists(cf):
        for ln in open(cf):
            if not ln.strip(): continue
            c, k = ln.split()[:2]; at = (int(c) - 1) / 30.0
            if k == 'ZOOM': fx.put(whoosh(0.30, 500, 5000), at - 0.16, 0.05)
            elif k == 'WHIP': fx.put(whoosh(0.26, 700, 6000), at - 0.12, 0.05, 0.5)
    # E2 X-ray: a low electric hum while it is on screen, a dry crack on each break
    xg = segment_gain(E['xray'][0], E['xray'][1], 0.08, 0.08)
    hum = (np.sin(2 * np.pi * 60 * T) * 0.5 + np.sin(2 * np.pi * 120 * T) * 0.3).astype(np.float32) * 0.010
    fx.b += (hum * xg)[:, None]
    for at in E['cracks']: fx.put(peak(noise(0.05, 1500, 9000) * dec(int(0.05 * SR), 60)), at, 0.05)
    # nothing but the music tail after fx_end
    fx.b *= ramp(T, [(0, 1), (E['fx_end'] - 0.3, 1), (E['fx_end'], 0), (DUR + 1, 0)])[:, None]
    return fx.b


# ---------------------------------------------------------------------------------------------- music
def tone(f, d, kind='pad', vel=1.0):
    n = int(d * SR); tt = np.arange(n) / SR
    if kind == 'pad':        # soft string-ish pad: detuned saws, low-passed, slow attack
        x = 0
        for det in (-0.004, 0.0, 0.0045):
            ph = 2 * np.pi * f * (1 + det) * tt + rng.uniform(0, 6)
            x = x + sum(np.sin(h * ph) / h for h in range(1, 7))
        x = filt(x.astype(np.float32), 60, 1800 if f < 400 else 2600) * env(n, min(1.2, d / 3), min(2.2, d / 2.5))
    elif kind == 'pluck':    # music-box / soft piano
        x = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 3) + 0.1 * np.sin(6 * np.pi * f * tt) * np.exp(-tt * 6))
        x = x * np.exp(-tt * 2.6) * env(n, 0.004, 0.25)
    elif kind == 'drone':    # low dark drone
        ph = 2 * np.pi * f * tt
        x = sum(np.sin(h * ph + 0.3 * np.sin(2 * np.pi * 0.2 * tt)) / h for h in range(1, 10))
        x = filt(x.astype(np.float32), 30, 700) * env(n, 1.5, 1.5)
    elif kind == 'pulse':    # heartbeat-like low hit
        x = (np.sin(2 * np.pi * (f + 30 * np.exp(-tt * 25)) * tt) * np.exp(-tt * 9))
    return (x * vel).astype(np.float32)


def hz(note):
    names = {'C': 0, 'C#': 1, 'D': 2, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'Ab': 8, 'A': 9, 'Bb': 10, 'B': 11}
    nm, oc = note[:-1], int(note[-1]); return 440.0 * 2 ** ((names[nm] + 12 * (oc + 1) - 69) / 12)


def build_music():
    m = Bus(); E = EVENTS
    # calm, warm, a little quirky (0 - 47.6): G major, I - vi - IV - V, 5 s a chord
    calm = [('G2', 'B3', 'D4', 'G4'), ('E2', 'G3', 'B3', 'E4'), ('C3', 'E3', 'G3', 'C4'), ('D3', 'F#3', 'A3', 'D4')]
    box = {'G': ('B4', 'D5', 'G5', 'D5'), 'E': ('G4', 'B4', 'E5', 'B4'), 'C': ('E5', 'G5', 'C5', 'G4'), 'D': ('F#4', 'A4', 'D5', 'A4')}
    t, k = 0.0, 0
    while t < 47.6:
        ch = calm[k % 4]; d = min(6.6, 49.0 - t)
        for nt in ch: m.put(tone(hz(nt), d, 'pad', 0.5 if nt[-1] in '23' else 0.32), t, 1.0, rng.uniform(-0.4, 0.4))
        if 12.0 <= t < 44.0:                                              # music box joins for the love story
            pat = box[ch[0][0]]
            for i in range(8): m.put(tone(hz(pat[i % 4]), 1.2, 'pluck', 0.55), t + i * 0.625, 1.0, 0.3 if i % 2 else -0.3)
        t += 5.0; k += 1
    # 47.6 - 61.4 "but she didn't know": same calm bed, minor and thinner
    uneasy = [('E2', 'G3', 'B3'), ('C3', 'E3', 'G3'), ('A2', 'C3', 'E3'), ('B2', 'D#3' if False else 'D3', 'F#3')]
    t, k = 47.6, 0
    while t < 61.4:
        ch = uneasy[k % 4]; d = min(4.8, 62.0 - t)
        for nt in ch: m.put(tone(hz(nt), d, 'pad', 0.42), t, 1.0, rng.uniform(-0.4, 0.4))
        t += 3.45; k += 1
    # 61.4 - 84: tense. D drone, heartbeat pulse speeding up, rising cluster to the splash, hits through the attack
    m.put(tone(hz('D2'), 84.5 - 61.0, 'drone', 0.9), 61.0, 1.0)
    m.put(tone(hz('A2'), 84.5 - 66.0, 'drone', 0.45), 66.0, 1.0, 0.2)
    bpm = lambda tt: np.interp(tt, [61.4, 69.8, 70.5, 80.1, 84.0], [70, 96, 120, 132, 80])
    tt = 61.6
    while tt < 84.0:
        g = np.interp(tt, [61.4, 69.8, 70.6, 80.1, 81.0, 84.0], [0.35, 0.8, 1.0, 1.0, 0.6, 0.2])
        m.put(tone(45, 0.5, 'pulse', g), tt, 1.0); m.put(tone(45, 0.5, 'pulse', g * 0.6), tt + 0.17, 1.0)
        tt += 60 / bpm(tt)
    for k, nt in enumerate(('D3', 'Eb3', 'A3', 'C4')):                     # dissonant strings swelling in
        n0 = 62.5 + k * 1.6; d = 69.8 - n0 + 0.3; x = tone(hz(nt), d, 'pad', 0.5)
        x *= np.linspace(0.2, 1.0, len(x)) ** 1.5; m.put(x, n0, 1.0, (-0.5, 0.5, -0.2, 0.3)[k])
    m.put(thump(40, 1.6, 0.3), E['splash'], 0.9)                         # low boom under the splash
    ost = ['D3', 'D3', 'F3', 'D3', 'Eb3', 'D3', 'C3', 'D3']                 # 70.6-80.1 driving low ostinato
    tt, i = 70.6, 0
    while tt < 80.1:
        m.put(tone(hz(ost[i % 8]), 0.3, 'pluck', 0.8), tt, 1.0, -0.2); m.put(tone(hz(ost[i % 8]) / 2, 0.3, 'pluck', 0.6), tt, 1.0, 0.2)
        tt += 0.25; i += 1
    hi = tone(hz('D4'), 80.4 - 70.6, 'pad', 0.35); hi *= np.linspace(0.3, 1, len(hi)); m.put(hi, 70.6, 1.0, 0.4)
    hi2 = tone(hz('Eb4'), 80.4 - 74.0, 'pad', 0.3); hi2 *= np.linspace(0.2, 1, len(hi2)); m.put(hi2, 74.0, 1.0, -0.4)
    m.put(thump(36, 2.0, 0.2), E['bite_flash'], 0.8)                     # hit on the white flash
    # 84 - 89.6 aftermath: low, sad, thinning
    for nt in ('D2', 'A2', 'F3', 'D4'): m.put(tone(hz(nt), 6.8, 'pad', 0.4), 83.6, 1.0, rng.uniform(-0.4, 0.4))
    # 89.6 - 105.5 hospital + ending: soft, bittersweet, the music box comes back, soft tail
    soft = [('F2', 'A3', 'C4', 'F4'), ('D2', 'F3', 'A3', 'D4'), ('Bb2', 'D3', 'F3', 'Bb3'), ('C3', 'E3', 'G3', 'C4'),
            ('F2', 'A3', 'C4', 'F4')]
    t = 89.3
    for k, ch in enumerate(soft):
        d = 5.4 if k < 4 else DUR - t
        for nt in ch: m.put(tone(hz(nt), d, 'pad', 0.42 if nt[-1] in '23' else 0.28), t, 1.0, rng.uniform(-0.4, 0.4))
        t += 3.6
    melody = [('C5', 92.0), ('A4', 92.6), ('F4', 93.2), ('G4', 94.4), ('A4', 95.0), ('D5', 96.8), ('C5', 97.4), ('A4', 98.0),
              ('Bb4', 100.2), ('A4', 100.8), ('G4', 101.4), ('F4', 102.6), ('C5', 103.6), ('A4', 104.2), ('F5', 104.8)]
    for nt, at in melody: m.put(tone(hz(nt), 1.6, 'pluck', 0.45), at, 1.0, rng.uniform(-0.3, 0.3))
    # overall shape: calm bed low, louder in the tense part, soft at the end; fade the tail to silence at DUR
    shape = ramp(T, [(0, 0.0), (0.4, 0.75), (47.6, 0.75), (61.2, 0.7), (61.6, 0.9), (69.8, 1.25), (80.1, 1.3), (84.0, 0.8),
                     (89.6, 0.7), (100.6, 0.7), (104.0, 0.65), (DUR - 0.05, 0.0), (DUR + 1, 0)])
    return m.b * shape[:, None]


# ---------------------------------------------------------------------------------------------- loudness + mix
def ff_loud(path):
    out = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    summ = out[out.rfind('Summary:'):]; I = TP = None
    for ln in summ.splitlines():
        ln = ln.strip()
        if ln.startswith('I:'): I = float(ln.split()[1])
        if ln.startswith('Peak:'): TP = float(ln.split()[1])
    return I, TP


def wr(path, x):
    x = np.asarray(x, np.float32)
    if x.ndim == 1: x = np.stack([x, x], 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def rd(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


VOICE_CHAIN = ('highpass=f=70,'
               'acompressor=threshold=-36dB:ratio=3:attack=15:release=250:knee=6:makeup=4,'      # slow leveller
               'acompressor=threshold=-20dB:ratio=4:attack=2:release=60:knee=3:makeup=2')        # fast compressor


def limiter(x, ceil=0.68, look=0.0015, rel=0.045):
    """look-ahead peak limiter (stereo-linked): the gain is down before a peak arrives, recovers in `rel` s"""
    from numpy.lib.stride_tricks import sliding_window_view as swv
    L = max(2, int(look * SR)); a = np.abs(x).max(axis=1)
    need = np.minimum(1.0, ceil / np.maximum(a, 1e-9)).astype(np.float32)
    p = np.concatenate([np.ones(L, np.float32), need, np.ones(L, np.float32)])
    g = swv(p, 2 * L + 1).min(axis=1)                                     # min over +-L
    g = np.convolve(g, np.ones(L + 1, np.float32) / (L + 1), 'same')      # ramp, never above the min within L/2
    g = np.minimum(g, need)
    blk = 48; nb = len(g) // blk; gb = g[:nb * blk].reshape(nb, blk).min(1); k = blk / (rel * SR)
    out = np.empty_like(gb); cur = 1.0
    for i in range(nb):                                                    # release, 1 ms steps
        cur = min(gb[i], cur + (1 - cur) * k * 3); out[i] = cur
    gg = np.ones_like(g); gg[:nb * blk] = np.repeat(out, blk)
    g = np.minimum(np.convolve(gg, np.ones(blk, np.float32) / blk, 'same'), g)
    return x * g[:, None], g


def voice_stem(tmp, gain_db):
    """voice alone: high-pass, leveller + compressor, gain, look-ahead limiter. Same processing at every moment."""
    out = tmp + '_v.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', VOICE, '-af', f'aresample={SR},{VOICE_CHAIN}', '-ac', '2',
                    '-c:a', 'pcm_f32le', out], check=True)
    v = rd(out) * 10 ** (gain_db / 20); x = np.zeros((N, 2), np.float32); x[:min(N, len(v))] = v[:N]
    x, g = limiter(x)
    act = np.abs(x).max(1) > 0.01
    print(f'   voice limiter: gain reduction median {-20 * np.log10(np.median(g[act])):.1f} dB, '
          f'99th pct {-20 * np.log10(np.percentile(g[act], 1)):.1f} dB', flush=True)
    return x


def protect(v, bed, lim=0.84, blk=240):
    """pull the bed (effects+music) down only in the few ms where voice+bed would pass `lim`; the voice is never
    touched. Per 5 ms block, the largest bed gain g (<=1) with max|v + g*bed| <= lim (bisection)."""
    nb = N // blk; L = nb * blk
    vb = v[:L].reshape(nb, blk, 2); bb = bed[:L].reshape(nb, blk, 2)
    g = np.ones(nb, np.float32); bad = np.abs(vb + bb).max(axis=(1, 2)) > lim
    if bad.any():
        lo = np.zeros(bad.sum(), np.float32); hi = np.ones(bad.sum(), np.float32)
        for _ in range(14):
            mid = (lo + hi) / 2; ok = np.abs(vb[bad] + mid[:, None, None] * bb[bad]).max(axis=(1, 2)) <= lim
            lo = np.where(ok, mid, lo); hi = np.where(ok, hi, mid)
        g[bad] = lo
    g = np.minimum.reduce([np.roll(g, s) for s in (-2, -1, 0, 1, 2)])     # hold 2 blocks each side
    for i in range(1, nb): g[i] = min(g[i], g[i - 1] + 0.08)              # release ~60 ms
    gs = np.ones(N, np.float32); gs[:L] = np.convolve(np.repeat(g, blk), np.ones(blk, np.float32) / blk, 'same')
    gs[:L] = np.minimum(gs[:L], np.repeat(g, blk) + 0.0)                  # smooth edges, never above the block gain
    return bed * gs[:, None], float((g < 0.97).mean())


def main(out):
    tmp = out[:-4]
    fx = build_fx() * 10 ** (FX_DB / 20); mu = build_music() * 10 ** (MUSIC_DB / 20)
    # level the bed by measurement: effects and music sit FX_UNDER / MUSIC_UNDER LU under the voice target
    fx = fx / np.abs(fx).max(); mu = mu / np.abs(mu).max()               # (no clipping while measuring)
    wr(tmp + '_fx.wav', fx); wr(tmp + '_music.wav', mu)
    If0, _ = ff_loud(tmp + '_fx.wav'); Im0, _ = ff_loud(tmp + '_music.wav')
    fx_g = 10 ** ((TARGET - FX_UNDER - If0) / 20); mu_g = 10 ** ((TARGET - MUSIC_UNDER - Im0) / 20)
    gain = TARGET + 25.9 - 6.0                                            # raw voice is -25.9 LUFS; chain adds ~6 dB
    for it in range(6):
        v = voice_stem(tmp, gain)
        bed, share = protect(v, fx * fx_g + mu * mu_g)
        mix = v + bed
        wr(out, mix); I, TP = ff_loud(out)
        print(f'pass {it}: voice gain {gain:+.2f} dB -> mix {I} LUFS, true peak {TP} dBTP, bed held back {share * 100:.2f}% of the time', flush=True)
        if I is None or abs(I - TARGET) < 0.2: break
        gain += 1.6 * (TARGET - I)                                        # the limiter eats part of each step
    wr(tmp + '_voice.wav', v); wr(tmp + '_fx.wav', fx * fx_g); wr(tmp + '_music.wav', mu * mu_g)
    Iv, _ = ff_loud(tmp + '_voice.wav'); If, _ = ff_loud(tmp + '_fx.wav'); Im, _ = ff_loud(tmp + '_music.wav')
    print(f'stems: voice {Iv} LUFS, effects {If} LUFS, music {Im} LUFS', flush=True)
    os.remove(tmp + '_v.wav')
    json.dump(dict(mix_lufs=I, true_peak=TP, voice_lufs=Iv, fx_lufs=If, music_lufs=Im, voice_gain_db=gain,
                   bed_held_back_share=share), open(tmp + '_levels.json', 'w'), indent=1)
    print('wrote', out, round(DUR, 2), 's')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/bk_asm/mix.wav')
