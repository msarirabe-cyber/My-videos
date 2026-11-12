"""Keith Short sound: winter wind, snow-crunch footsteps, faint searchers calling, quirky-creepy music box bed; voice on top.
usage: python keith_audio.py VOICE.mp3 OUT.wav [duration] [whip times]"""
import sys, subprocess, wave, math
import numpy as np

VOICE, OUT = sys.argv[1], sys.argv[2]
DUR = float(sys.argv[3]) if len(sys.argv) > 3 else 39.7
WHIPS = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 and sys.argv[4] else []
SR = 44100; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(11)


def filt(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= ((f > lo) & (f < hi)); return np.fft.irfft(X, len(x))


def env(a, b, fade=0.4): return np.clip((t - a) / fade, 0, 1) * np.clip((b - t) / fade, 0, 1)


def put(buf, x, at, g=1.0):
    i0 = int(at * SR); L = min(len(x), N - i0)
    if L > 0 and i0 >= 0: buf[i0:i0 + L] += g * x[:L]


# wind: band-passed noise with slow gusts (stronger at night / on the hill)
wind = filt(rng.normal(0, 1, N), 80, 900) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.07 * t + 1) ** 2) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.23 * t) ** 2)
wind += filt(rng.normal(0, 1, N), 1200, 4000) * 0.08 * (np.sin(2 * np.pi * 0.11 * t) ** 4)
wind *= 1 - 0.75 * env(30.1, 32.9, 0.3)
wind *= 1 - 0.6 * env(4.4, 14.4, 0.3)                         # calm sunny ranch: just a light breeze                       # indoors (kitchen newspaper): almost no wind

# snow crunch footsteps
sfx = np.zeros(N)
def crunch(at, g=1.0, L=0.12):
    n = int(L * SR); tt = np.arange(n) / SR
    x = filt(rng.normal(0, 1, n), 600, 7000) * np.exp(-tt * 28) * (1 + 0.6 * np.sign(np.sin(2 * np.pi * 230 * tt + rng.uniform(0, 6))))
    put(sfx, x, at, g)
def rustle(at, g=1.0, L=0.09):                                                                       # soft grass step
    n = int(L * SR); tt = np.arange(n) / SR
    put(sfx, filt(rng.normal(0, 1, n), 250, 2600) * np.exp(-tt * 40), at, g)
for k in np.arange(4.5, 12.8, 1 / 3.6): rustle(k + rng.uniform(-0.02, 0.02), 0.06)                   # toddler steps in the ranch grass
def chirp(at, g=0.05):                                                                               # songbird: the sunny ranch, far from the snow
    n = int(0.11 * SR); tt = np.arange(n) / SR; f = 3600 + 1400 * np.sin(np.pi * tt / tt[-1]) * rng.uniform(0.6, 1.2)
    put(sfx, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / tt[-1]) ** 2, at, g)
for k in (4.9, 5.05, 6.8, 7.0, 7.15, 9.4, 9.55, 11.2, 11.36, 12.9, 13.05): chirp(k + rng.uniform(-0.03, 0.03), rng.uniform(0.03, 0.06))
for k in np.arange(14.6, 17.3, 0.42): crunch(k, 0.1)                                                 # searchers fanning out
for k in np.arange(21.9, 23.9, 0.5): crunch(k, 0.12)                                                 # night search
for k in np.arange(24.0, 25.4, 0.48): crunch(k, 0.2)                                                 # father leads the party
for k in np.arange(25.4, 27.0, 0.27): crunch(k, 0.32)                                                # father sprints
crunch(28.7, 0.3, 0.25)                                                                              # kneels in the snow


# searchers calling "Keith!" faintly (formant voice + echo)
def call(at, f0=170, g=0.08):
    L = 0.55; n = int(L * SR); tt = np.arange(n) / SR
    f = f0 * (1.15 - 0.25 * tt / L)
    ph = 2 * np.pi * np.cumsum(f) / SR
    src = sum(np.sin(k * ph) / k for k in range(1, 18))
    vow = filt(src, 200, 340) * 1.0 + filt(src, 2100, 2500) * 0.5 + filt(src, 2900, 3300) * 0.25     # "ee"
    e = np.clip(tt / 0.04, 0, 1) * np.clip((L - tt) / 0.15, 0, 1)
    x = vow * e
    ir = np.exp(-np.arange(int(0.9 * SR)) / SR * 5) * rng.normal(0, 1, int(0.9 * SR)) * 0.25        # distant / reverberant
    x = np.convolve(x, ir)[: n + int(0.9 * SR)]
    put(sfx, filt(x, 150, 3500), at, g)
for at, f0 in ((14.9, 175), (15.9, 150), (16.7, 190), (22.0, 160), (22.9, 185), (23.5, 145)): call(at, f0)

# whooshes on the whip transitions
for w in WHIPS:
    L = int(0.35 * SR); tt = np.arange(L) / SR
    put(sfx, filt(rng.normal(0, 1, L), 600, 5000) * np.sin(np.pi * tt / 0.35) ** 2 * 0.3, w - 0.17)

# music: quirky-creepy music box in D minor over a low drone
mus = np.zeros(N)
def mbox(at, freq, g=0.05):
    L = 1.6; n = int(L * SR); tt = np.arange(n) / SR
    x = (np.sin(2 * np.pi * freq * tt) + 0.35 * np.sin(2 * np.pi * freq * 2.76 * tt) * np.exp(-tt * 6) + 0.15 * np.sin(2 * np.pi * freq * 5.4 * tt) * np.exp(-tt * 9))
    put(mus, x * np.exp(-tt * 2.8) * np.clip(tt / 0.003, 0, 1), at, g)
mel = [74, 77, 81, 80, 77, 74, 73, 77, 74, 77, 81, 82, 81, 77, 76, 73]       # with a few chromatic, slightly wrong notes
beat = 0.42; tt0 = 0.2; i = 0
while tt0 < DUR - 2.0:
    if not (30.1 < tt0 < 32.9 and i % 2):                                      # thin out in the kitchen
        m = mel[i % len(mel)] + (-12 if 17.4 < tt0 < 24.0 else 0)              # darker octave at night
        mbox(tt0, 440 * 2 ** ((m - 69) / 12), 0.045 if tt0 < 35.8 else 0.03)
    tt0 += beat * (1.0 if i % 4 != 3 else 1.5); i += 1
drone = (np.sin(2 * np.pi * 73.4 * t) + 0.5 * np.sin(2 * np.pi * 110.0 * t + 1) + 0.3 * np.sin(2 * np.pi * 77.8 * t)) * 0.05
drone *= (0.4 + 0.6 * env(14.0, 30.1, 1.5) + 0.5 * env(35.8, DUR + 1, 1.0))
mus += drone
mus += filt(rng.normal(0, 1, N), 2000, 6000) * 0.012 * env(28.6, 30.3, 0.3)     # shimmer on "still alive"
mus *= np.clip((DUR - t) / 1.6, 0, 1)


def norm(x, p): return x / (np.abs(x).max() + 1e-9) * p


bed = norm(wind, 0.10) + norm(sfx, 0.32) + norm(mus, 0.17)
st = np.stack([bed, bed], 1)
bedf = OUT.replace('.wav', '_bed.wav')
with wave.open(bedf, 'wb') as wv:
    wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', VOICE, '-i', bedf, '-filter_complex',
                f'[0:a]aresample=44100,pan=stereo|c0=c0|c1=c0,apad=whole_dur={DUR},asplit=2[v][vs];[1:a]volume=0.9[b];'
                f'[b][vs]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=300[bd];'
                f'[v][bd]amix=inputs=2:duration=longest:normalize=0,atrim=0:{DUR},loudnorm=I=-14:TP=-1.5:LRA=11[o]',
                '-map', '[o]', '-ar', '44100', OUT], check=True)
print('AUDIO OK', OUT)
