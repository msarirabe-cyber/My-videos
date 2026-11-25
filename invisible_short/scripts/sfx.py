"""Synthesized SFX track for the Invisible Statue (no music).
Writes sfx.wav (SFX only), voice.wav (voice only, padded to the video length)
and mix.wav (voice + SFX, voice loudest).
"""
import os, subprocess, numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 48000
END = 23.5
HERE = os.path.dirname(os.path.abspath(__file__))
VID = os.path.dirname(HERE)
rng = np.random.default_rng(3)


def bp(x, lo, hi, order=4):
    return sosfilt(butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'), x)


def lp(x, f, order=4):
    return sosfilt(butter(order, f, 'lowpass', fs=SR, output='sos'), x)


def hp(x, f, order=4):
    return sosfilt(butter(order, f, 'highpass', fs=SR, output='sos'), x)


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def noise(sec):
    return rng.standard_normal(int(sec * SR))


def gavel():
    n = int(0.7 * SR); t = np.arange(n) / SR
    knock = bp(noise(0.7), 150, 2500) * env(n, 0.001, 0.035)
    body = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) * g for f, d, g in ((190, 0.09, 1.0), (420, 0.05, 0.6), (780, 0.03, 0.4)))
    hall = lp(noise(0.7), 1500) * env(n, 0.01, 0.25) * 0.08
    return (knock * 1.2 + body * 0.9 + hall) * 0.9


def flick():
    n = int(0.09 * SR)
    return hp(noise(0.09), 2500) * env(n, 0.002, 0.018) * 0.35


def note_land():
    n = int(0.25 * SR)
    return bp(noise(0.25), 800, 6000) * env(n, 0.03, 0.07) * 0.25


def shimmer():
    n = int(1.6 * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for i, f in enumerate((1318.5, 1567.98, 1975.5, 2637.0)):   # E6 G6 B6 E7 arpeggio
        s = int(i * 0.09 * SR); tt = t[: n - s]
        y[s:] += (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * np.exp(-tt / 0.5) * 0.18
    y += hp(noise(1.6), 6000) * env(n, 0.2, 0.4) * 0.05
    return y


def paper(sec=0.45):
    n = int(sec * SR)
    am = np.clip(lp(np.abs(noise(sec)), 30) * 6, 0, 1)
    return bp(noise(sec), 1200, 9000) * am * env(n, 0.03, sec / 2) * 0.35


def whoosh(sec=0.6, lo=300, hi=2500, g=0.25):
    n = int(sec * SR); t = np.linspace(0, 1, n)
    shape = np.sin(np.pi * t) ** 2
    return bp(noise(sec), lo, hi) * shape * g


def step():
    n = int(0.18 * SR); t = np.arange(n) / SR
    return (lp(noise(0.18), 900) * env(n, 0.002, 0.03) + np.sin(2 * np.pi * 95 * t) * np.exp(-t / 0.04) * 0.5) * 0.35


def tape_zip(sec, retract=False):
    n = int(sec * SR); y = np.zeros(n)
    rate = np.linspace(25, 60, n) if not retract else np.linspace(80, 120, n)
    ph = np.cumsum(rate) / SR
    clicks = np.where(np.diff(np.floor(ph), prepend=0) > 0)[0]
    c = hp(noise(0.012), 3000) * env(int(0.012 * SR), 0.0005, 0.003)
    for i in clicks:
        y[i:i + len(c)] += c[: n - i] * 0.6
    y += bp(noise(sec), 2000, 7000) * 0.05
    if retract:
        snap = gavel()[: int(0.15 * SR)] * 0.25
        y[-len(snap):] += snap
    return y


def click():
    n = int(0.06 * SR); t = np.arange(n) / SR
    return (hp(noise(0.06), 2000) * env(n, 0.0005, 0.006) + np.sin(2 * np.pi * 2400 * t) * np.exp(-t / 0.01) * 0.3) * 0.5


def cricket(sec):
    n = int(sec * SR); t = np.arange(n) / SR
    car = np.sin(2 * np.pi * 4600 * t)
    pulses = (np.sin(2 * np.pi * 30 * t) > 0.2).astype(float)          # 30 Hz pulse train
    chirp = ((t % 0.9) < 0.22).astype(float)                           # chirps of 3-4 pulses
    return lp(car * pulses * chirp, 9000) * 0.06


def murmur(sec, level=0.05):
    n = int(sec * SR); y = np.zeros(n)
    for k in range(6):                                                   # a few distant voices
        f0 = rng.uniform(110, 220)
        am = np.clip(lp(noise(sec), 3) * 8 + 0.3, 0, 1)
        v = bp(noise(sec), f0 * 2, f0 * 9) * am
        y += v
    y = lp(y, 2200) / 6
    fade = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.6 * SR))
    return y * fade * level / (np.std(y) + 1e-9) * 0.3


def room(sec, level=0.004):
    n = int(sec * SR)
    return lp(noise(sec), 400) * level


def place(track, t, s, g=1.0):
    i = int(t * SR); j = min(len(track), i + len(s))
    if i < len(track): track[i:j] += s[: j - i] * g


def main():
    N = int(END * SR)
    sfx = np.zeros(N)
    place(sfx, 0.05, whoosh(0.35, 500, 4000, 0.18))                       # IDIOT pop
    for t in np.arange(0.95, 2.6, 0.16):                                 # counting flicks
        place(sfx, t + rng.uniform(-0.02, 0.02), flick())
    for t in (1.15, 1.45, 1.75, 2.05, 2.35):
        place(sfx, t + 0.38, note_land())
    place(sfx, 2.55, whoosh(0.8, 200, 1500, 0.10))                       # glide to the pedestal
    place(sfx, 3.0, shimmer(), 1.0)                                      # ta-da on the empty pedestal
    place(sfx, 4.55, murmur(9.6, 0.05))                                  # auction room murmur
    place(sfx, 4.6, whoosh(0.9, 150, 1200, 0.10))                        # crane up
    place(sfx, 8.85, murmur(1.6, 0.035))                                 # crowd leans in: "ooh" swell
    for t in np.arange(9.05, 9.85, 0.5):
        place(sfx, t, step())
    for t in (10.65, 11.05, 11.45):
        place(sfx, t, whoosh(0.3, 400, 3000, 0.10))                     # hand swishing through air
    for t in np.arange(12.25, 13.0, 0.5):
        place(sfx, t, step(), 0.8)
    place(sfx, 13.47, gavel(), 1.0)                                      # SOLD
    place(sfx, 14.28, paper(0.45))                                       # certificate handover
    place(sfx, 14.95, whoosh(0.4, 300, 2500, 0.12))                      # through the certificate
    place(sfx, 15.1, room(8.4))
    place(sfx, 15.8, tape_zip(0.7))
    place(sfx, 16.75, tape_zip(0.25, retract=True))
    place(sfx, 17.72, click())                                           # rope clipped on
    place(sfx, 17.95, cricket(2.6))                                      # silence... cricket
    peak = np.abs(sfx).max()
    if peak > 0.9: sfx *= 0.9 / peak
    # voice
    vtmp = os.path.join(VID, '_voice48.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(VID, 'invisible_voice.mp3'), '-ac', '1', '-ar', str(SR), vtmp], check=True)
    sr, v = wavfile.read(vtmp); os.remove(vtmp)
    v = v.astype(np.float32) / 32768.0
    voice = np.zeros(N); voice[: min(N, len(v))] = v[: N]
    # voice loudest: SFX kept ~10 dB under the voice peaks
    vr = np.sqrt(np.mean(voice[voice != 0] ** 2)); sr_ = np.sqrt(np.mean(sfx ** 2)) + 1e-9
    sfx *= min(1.0, (vr * 0.45) / sr_)
    mix = voice + sfx
    mix *= 0.95 / max(1e-6, np.abs(mix).max())
    out = os.path.join(VID, 'outputs'); os.makedirs(out, exist_ok=True)
    for name, x in (('invisible_sfx_only.wav', sfx), ('invisible_voice_only.wav', voice), ('invisible_mix.wav', mix)):
        st = np.stack([x, x], 1)
        wavfile.write(os.path.join(out, name), SR, (np.clip(st, -1, 1) * 32767).astype(np.int16))
    print('ok')


if __name__ == '__main__':
    main()
