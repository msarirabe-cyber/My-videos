"""Sound for the soldier Short: night-jungle ambience, slow dark music bed, SFX; mixed under the voice.
usage: python audio.py VOICE.mp3 OUT.wav [duration] [cuts comma list of whip times]"""
import sys, subprocess, wave, math
import numpy as np

VOICE, OUT = sys.argv[1], sys.argv[2]
DUR = float(sys.argv[3]) if len(sys.argv) > 3 else 35.7
WHIPS = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 and sys.argv[4] else []
SR = 44100; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(7)


def lp(x, a):            # one-pole low-pass (a: 0..1, higher = brighter)
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc); y[i] = acc
    return y


def lp_fast(x, cutoff):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / cutoff) ** 4); return np.fft.irfft(X, len(x))


def bp_fast(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= ((f > lo) & (f < hi)); return np.fft.irfft(X, len(x))


def env(a, b, fade=0.4):
    e = np.clip((t - a) / fade, 0, 1) * np.clip((b - t) / fade, 0, 1); return e


# ---------- ambience: crickets + frogs everywhere at night, surf on the beach shots, room tone in the bookshop
amb = np.zeros(N)
for k, f0 in enumerate((4300, 5100, 3900)):
    rate = 18 + 6 * k; chirp = (np.sin(2 * np.pi * rate * t + k) > 0.6).astype(float)
    gate = (np.sin(2 * np.pi * (0.4 + 0.13 * k) * t + k * 2) > -0.2).astype(float)
    amb += 0.05 * np.sin(2 * np.pi * f0 * t) * lp_fast(chirp * gate, 300)
for c in rng.uniform(0, DUR, int(DUR * 0.8)):
    i0 = int(c * SR); L = int(0.18 * SR)
    if i0 + L >= N: continue
    tt = np.arange(L) / SR; f = 180 + 60 * rng.random()
    amb[i0:i0 + L] += 0.05 * np.sign(np.sin(2 * np.pi * f * tt)) * np.sin(np.pi * tt / 0.18) * (np.sin(2 * np.pi * 22 * tt) > 0)
surf = lp_fast(rng.normal(0, 1, N), 900) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.13 * t) ** 2) * 0.35
amb += surf * env(-1, 5.2, 0.6)
night = 1 - env(26.3, 29.3, 0.3)                   # bookshop interior: no jungle
amb = amb * night + lp_fast(rng.normal(0, 1, N), 300) * 0.03 * env(26.3, 29.3, 0.3)
rain = bp_fast(rng.normal(0, 1, N), 1500, 9000) * 0.25 * env(17.0, 19.6, 0.3)

# ---------- music: slow dark pad in D minor, swelling; low pulse; resolve at dawn
mus = np.zeros(N)
def pad(freqs, a, b, amp):
    e = env(a, b, 1.2)
    for f in freqs:
        for det in (-0.6, 0.0, 0.7):
            mus[:] += amp * e * np.sin(2 * np.pi * (f + det) * t + rng.uniform(0, 6))
chords = [(0, 8, (73.4, 110, 174.6, 220)), (7.5, 15.8, (65.4, 98, 155.6, 196)), (15.5, 22.5, (58.3, 87.3, 146.8, 174.6)),
          (22.2, 29.5, (65.4, 98, 164.8, 196)), (29.2, DUR + 1, (73.4, 110, 185, 220))]
for a, b, fs in chords: pad(fs, a, b, 0.018)
pulse = np.sin(2 * np.pi * 36.7 * t) * np.exp(-((t % 2.0)) * 3.5) * 0.12 * env(0, 26.3, 1) * (1 - env(10.7, 13.7, 0.3) * 0.6)
mus += pulse
mus = lp_fast(mus, 2500) * (0.7 + 0.3 * np.clip(t / 30, 0, 1))
mus *= np.clip((DUR - t) / 1.5, 0, 1)

# ---------- sfx
sfx = np.zeros(N)
def add(x, at, g=1.0):
    i0 = int(at * SR); L = min(len(x), N - i0)
    if L > 0 and i0 >= 0: sfx[i0:i0 + L] += g * x[:L]
L = int(0.9 * SR); tt = np.arange(L) / SR
add(lp_fast(rng.normal(0, 1, L), 2500) * np.exp(-tt * 5) * 0.9 + lp_fast(rng.normal(0, 1, L), 6000) * np.exp(-tt * 9) * 0.3, 0.86)   # splash
for w in WHIPS:                                                                                                                         # whooshes
    L = int(0.35 * SR); tt = np.arange(L) / SR
    add(bp_fast(rng.normal(0, 1, L), 600, 5000) * np.sin(np.pi * tt / 0.35) ** 2 * 0.35, w - 0.17)
L = int(3.4 * SR); tt = np.arange(L) / SR                                                                                               # plane roar
dop = 1 + 0.12 * np.tanh((1.5 - tt) * 2)
ph = 2 * np.cumsum(np.pi * 92 * dop) / SR
eng = (np.sign(np.sin(ph)) * 0.5 + np.sin(2 * ph) * 0.3 + lp_fast(rng.normal(0, 1, L), 1500) * 0.8)
add(lp_fast(eng, 3000) * np.exp(-((tt - 1.5) / 0.9) ** 2) * 0.55, 10.6)
L = int(1.2 * SR); tt = np.arange(L) / SR
add(lp_fast(rng.normal(0, 1, L), 1200) * np.exp(-tt * 4) * 0.12, 21.9)                                                                  # leaves push
add(np.sin(2 * np.pi * 900 * tt) * np.exp(-tt * 30) * 0.05, 12.1)


def norm(x, peak): return x / (np.abs(x).max() + 1e-9) * peak


bed = norm(amb, 0.10) + norm(mus, 0.16) + norm(rain, 0.07) * (rain.any()) + norm(sfx, 0.35)
st = np.stack([bed, bed], 1)
wave_out = OUT.replace('.wav', '_bed.wav')
with wave.open(wave_out, 'wb') as wv:
    wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
# voice on top, bed ducked under it, loudness-normalised
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', VOICE, '-i', wave_out, '-filter_complex',
                f'[0:a]aresample=44100,pan=stereo|c0=c0|c1=c0,apad=whole_dur={DUR},volume=1.0,asplit=2[v][vs];[1:a]volume=0.9[b];'
                f'[b][vs]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=300[bd];'
                f'[v][bd]amix=inputs=2:duration=longest:normalize=0,atrim=0:{DUR},loudnorm=I=-14:TP=-1.5:LRA=11[o]',
                '-map', '[o]', '-ar', '44100', OUT], check=True)
print('AUDIO OK', OUT)
