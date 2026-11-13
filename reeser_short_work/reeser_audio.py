"""Mary Reeser Short sound: quiet room tone, hallway footsteps, doorknob sizzle, creaky door, soft eerie music bed;
voice (and the outro at 34.5 s) on top.  usage: python reeser_audio.py VOICE.mp3 OUTRO.mp3 OUT.wav [duration] [whip times]"""
import sys, subprocess, wave, math
import numpy as np

VOICE, OUTRO, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
DUR = float(sys.argv[4]) if len(sys.argv) > 4 else 42.2
WHIPS = [float(x) for x in sys.argv[5].split(',')] if len(sys.argv) > 5 and sys.argv[5] else []
OUTRO_AT = 34.5
SR = 44100; N = int(DUR * SR); t = np.arange(N) / SR
rng = np.random.default_rng(23)


def filt(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= ((f > lo) & (f < hi)); return np.fft.irfft(X, len(x))


def env(a, b, fade=0.4): return np.clip((t - a) / fade, 0, 1) * np.clip((b - t) / fade, 0, 1)


def put(buf, x, at, g=1.0):
    i0 = int(at * SR); L = min(len(x), N - i0)
    if L > 0 and i0 >= 0: buf[i0:i0 + L] += g * x[:L]


# room tone: very quiet low air + faint hum; outside (bird's-eye) a little brighter air; hallway slightly more reverberant
tone = filt(rng.normal(0, 1, N), 60, 500) * 0.6 + np.sin(2 * np.pi * 60 * t) * 0.04 + filt(rng.normal(0, 1, N), 1500, 5000) * 0.08
tone *= (1.0 + 0.8 * env(8.4, 10.7, 0.4))                         # outdoors: open air

sfx = np.zeros(N)
# hallway footsteps (heels on wood, 10.7 - 13.5) with a short slap-back
def step(at, g=0.3):
    L = int(0.18 * SR); tt = np.arange(L) / SR
    x = filt(rng.normal(0, 1, L), 300, 6000) * np.exp(-tt * 55) + np.sin(2 * np.pi * 140 * tt) * np.exp(-tt * 40) * 0.6
    put(sfx, x, at, g); put(sfx, x * 0.25, at + 0.045, g)
for k in np.arange(10.75, 13.55, 0.52): step(k + rng.uniform(-0.015, 0.015), 0.28)
# sizzle when her hand closes on the hot knob (14.5 -> 15.45), sharp hiss as she yanks back
L = int(1.1 * SR); tt = np.arange(L) / SR
siz = filt(rng.normal(0, 1, L), 2500, 11000) * (0.5 + 0.5 * (rng.random(L) > 0.97)) * np.clip(tt / 0.08, 0, 1) * np.clip((1.1 - tt) / 0.25, 0, 1)
put(sfx, siz, 14.45, 0.22)
# creaky door opening 16.55 - 17.4: slow stick-slip creak (pitched pulses) + latch click
put(sfx, filt(rng.normal(0, 1, int(0.03 * SR)), 1500, 8000) * np.exp(-np.arange(int(0.03 * SR)) / SR * 200), 16.5, 0.5)
L = int(0.95 * SR); tt = np.arange(L) / SR
f0 = 300 + 180 * np.sin(np.pi * tt / 0.95) + 30 * np.sin(2 * np.pi * 7 * tt)
pulses = (np.sin(2 * np.pi * np.cumsum(f0) / SR) > 0.93).astype(float)
creak = filt(pulses + 0.2 * rng.normal(0, 1, L), 200, 4000) * np.sin(np.pi * tt / 0.95) ** 0.6
put(sfx, creak, 16.55, 0.35)
# soft whooshes on the whip transitions
for w in WHIPS:
    L = int(0.35 * SR); tt = np.arange(L) / SR
    put(sfx, filt(rng.normal(0, 1, L), 500, 5000) * np.sin(np.pi * tt / 0.35) ** 2 * 0.25, w - 0.17)
# candle: faint flutter during G/H
put(sfx, filt(rng.normal(0, 1, int(11 * SR)), 80, 400) * 0.25 * (0.6 + 0.4 * np.sin(2 * np.pi * 3.3 * np.arange(int(11 * SR)) / SR) ** 2), 31.0, 0.6)

# music: soft eerie bed - slow detuned pad (A minor -> F) + sparse high glass notes
mus = np.zeros(N)
def pad(freqs, a0, a1, g=0.05):
    m = env(a0, a1, 1.2)
    for fq in freqs:
        for det in (-0.6, 0.0, 0.7):
            mus[:] += np.sin(2 * np.pi * (fq + det) * t + rng.uniform(0, 6)) * m * g / len(freqs)
pad([110.0, 130.8, 164.8], -1, 11.0); pad([87.3, 110.0, 130.8], 10.0, 24.5); pad([98.0, 116.5, 146.8], 23.5, 31.5); pad([110.0, 130.8, 155.6], 30.5, DUR + 2)
def glass(at, freq, g=0.03):
    L = 2.5; n = int(L * SR); tt = np.arange(n) / SR
    x = (np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(2 * np.pi * freq * 2.01 * tt)) * np.exp(-tt * 1.6) * np.clip(tt / 0.01, 0, 1)
    put(mus, x, at, g)
for k, (at, n) in enumerate(((0.3, 76), (2.4, 72), (4.6, 81), (7.0, 79), (9.1, 76), (16.9, 84), (19.2, 80), (21.8, 77), (24.6, 83), (27.9, 79), (31.2, 76), (33.6, 75), (36.4, 81), (38.8, 76))):
    glass(at, 440 * 2 ** ((n - 69) / 12), 0.028)
mus *= np.clip((DUR - t) / 1.4, 0, 1)


def norm(x, p): return x / (np.abs(x).max() + 1e-9) * p


bed = norm(tone, 0.05) + norm(sfx, 0.3) + norm(mus, 0.16)
st = np.stack([bed, bed], 1)
bedf = OUT.replace('.wav', '_bed.wav')
with wave.open(bedf, 'wb') as wv:
    wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
d_ms = int(OUTRO_AT * 1000)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', VOICE, '-i', OUTRO, '-i', bedf, '-filter_complex',
                f'[0:a]aresample=44100,pan=stereo|c0=c0|c1=c0[v0];[1:a]aresample=44100,pan=stereo|c0=c0|c1=c0,adelay={d_ms}|{d_ms}[v1];'
                f'[v0][v1]amix=inputs=2:duration=longest:normalize=0,apad=whole_dur={DUR},asplit=2[v][vs];[2:a]volume=0.9[b];'
                f'[b][vs]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=300[bd];'
                f'[v][bd]amix=inputs=2:duration=longest:normalize=0,atrim=0:{DUR},loudnorm=I=-14:TP=-1.5:LRA=11[o]',
                '-map', '[o]', '-ar', '44100', OUT], check=True)
print('AUDIO OK', OUT)
