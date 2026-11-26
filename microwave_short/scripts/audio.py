"""Sound for the microwave short: synthesized SFX (made in code, no third-party sounds),
voice cut to 0-10.5 s (the owner adds the subscribe ending), no music.
Writes build/voice.wav, build/sfx.wav, build/mix.wav (11.2 s, 48 kHz)."""
import numpy as np, subprocess, os, wave

VID = '/home/user/My-videos/microwave_short'
SR = 48000
DUR = 11.2
rng = np.random.default_rng(3)
FPS = 30
def T(frame):
    return (frame - 1) / FPS


def env(n, a=0.002, d=0.1, sr=SR):
    t = np.arange(n) / sr
    return np.minimum(1, t / a) * np.exp(-t / d)


def noise(n):
    return rng.standard_normal(n)


def lowpass(x, fc):
    # one-pole, run twice
    a = np.exp(-2 * np.pi * fc / SR)
    for _ in range(2):
        y = np.empty_like(x); s = 0.0
        for i, v in enumerate(x):
            s = (1 - a) * v + a * s; y[i] = s
        x = y
    return x


def highpass(x, fc):
    return x - lowpass(x, fc)


def bandpass(x, lo, hi):
    return lowpass(highpass(x, lo), hi)


def add(buf, t, x, gain=1.0):
    i = int(t * SR)
    j = min(len(buf), i + len(x))
    if i < len(buf):
        buf[i:j] += x[:j - i] * gain


def click(n_ms=25, fc=3500):
    n = int(SR * n_ms / 1000)
    return bandpass(noise(n), fc * 0.4, fc) * env(n, 0.0005, 0.006)


def tone(freq, dur, a=0.003, r=0.02):
    n = int(SR * dur); t = np.arange(n) / SR
    e = np.minimum(1, t / a) * np.minimum(1, (dur - t) / r)
    return np.sin(2 * np.pi * freq * t) * e


def clunk():
    n = int(SR * 0.35); t = np.arange(n) / SR
    body = np.sin(2 * np.pi * 95 * t) * np.exp(-t / 0.06) + 0.5 * np.sin(2 * np.pi * 180 * t) * np.exp(-t / 0.04)
    latch = bandpass(noise(n), 1500, 5000) * env(n, 0.0005, 0.01)
    return body * 0.8 + latch * 0.6


def hum(dur):
    n = int(SR * dur); t = np.arange(n) / SR
    x = 0.6 * np.sin(2 * np.pi * 120 * t) + 0.3 * np.sin(2 * np.pi * 240 * t) + 0.15 * np.sin(2 * np.pi * 60 * t)
    fan = lowpass(noise(n), 900) * 0.6
    e = np.minimum(1, t / 0.15)
    return (x + fan) * e


def crackle(dur, density=180):
    n = int(SR * dur); x = np.zeros(n)
    k = int(density * dur)
    for p in rng.integers(0, n - 2000, k):
        L = int(rng.integers(80, 900))
        x[p:p + L] += bandpass(noise(L), 1500, 9000) * env(L, 0.0002, 0.002 + rng.random() * 0.004) * rng.uniform(0.3, 1.0)
    t = np.arange(n) / SR
    return x * (0.4 + 0.6 * t / dur)


def boom():
    n = int(SR * 1.6); t = np.arange(n) / SR
    f = 30 + 60 * np.exp(-t / 0.08)
    thump = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.35)
    crack = bandpass(noise(n), 200, 6000) * env(n, 0.0005, 0.12)
    rumble = lowpass(noise(n), 160) * np.exp(-t / 0.6) * 3.0
    return thump * 1.0 + crack * 0.9 + rumble * 0.6


def hiss(dur, tau=1.2):
    n = int(SR * dur); t = np.arange(n) / SR
    return bandpass(noise(n), 2500, 9000) * np.minimum(1, t / 0.05) * np.exp(-t / tau)


def cough():
    out = []
    for k, (d, g) in enumerate(((0.16, 1.0), (0.11, 0.6))):
        n = int(SR * d); t = np.arange(n) / SR
        burst = bandpass(noise(n), 300, 2500) * env(n, 0.004, d / 3)
        voiced = np.sin(2 * np.pi * (150 - 40 * t / d) * t) * env(n, 0.004, d / 3)
        out.append((burst * 0.9 + voiced * 0.35) * g)
        out.append(np.zeros(int(SR * 0.05)))
    return np.concatenate(out)


def whoosh_pop():
    n = int(SR * 0.45); t = np.arange(n) / SR
    sweep = bandpass(noise(n), 400, 4000) * np.sin(np.pi * t / t[-1]) ** 2 * 0.5
    pop = tone(880, 0.09) * 0.6
    x = sweep.copy(); x[int(SR * 0.3):int(SR * 0.3) + len(pop)] += pop
    return x


def shuffle():
    n = int(SR * 0.25)
    return lowpass(noise(n), 1200) * env(n, 0.01, 0.06)


def read_voice():
    out = os.path.join(VID, 'build', 'voice_raw.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(VID, 'microwave_voice.mp3'), '-ac', '1', '-ar', str(SR), out], check=True)
    with wave.open(out) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return x


def write(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def main():
    n = int(SR * DUR)
    sfx = np.zeros(n)
    # shot 1: a mouse click (the reel starts playing)
    add(sfx, 0.12, click(20, 4000), 0.35)
    # shot 2: reel sound (whoosh + pop) on the cut
    add(sfx, T(62) - 0.05, whoosh_pop(), 0.18)
    # shot 3: he shuffles in, grabs the handle, the door shuts
    add(sfx, T(127), shuffle(), 0.25); add(sfx, T(140), shuffle(), 0.2)
    add(sfx, T(158), click(30, 2500), 0.3)
    add(sfx, T(178), clunk(), 0.7)
    # shot 4: button press, beep beep, hum starts
    add(sfx, T(205), click(18, 3000), 0.55)
    add(sfx, T(207), tone(1050, 0.11), 0.22); add(sfx, T(207) + 0.18, tone(1050, 0.11), 0.22)
    add(sfx, T(208), hum(T(241) - T(208)), 0.12)
    # shot 5: sparks crackle, BOOM, smoke hiss
    add(sfx, T(230), crackle(T(241) - T(230)), 0.5)
    add(sfx, T(241), boom(), 0.9)
    add(sfx, T(242), hiss(3.0, 1.0), 0.18)
    # shot 6: smoke still hissing quietly, one cough
    add(sfx, T(266), hiss(DUR - T(266), 2.5), 0.06)
    add(sfx, T(311) - 0.02, cough(), 0.45)
    sfx = sfx / max(1e-6, np.abs(sfx).max()) * 0.6
    # voice: 0-10.5 s only (Whisper: "phone." ends 10.22, "Subscribe" starts 10.56)
    v = read_voice()
    cut = int(SR * 10.5)
    v = v[:cut]
    v[-int(SR * 0.05):] *= np.linspace(1, 0, int(SR * 0.05))
    voice = np.zeros(n); voice[:len(v)] = v
    vpk = np.abs(voice).max()
    voice = voice / vpk * 0.9
    mix = voice + sfx * 0.55          # voice always loudest
    mix = mix / max(1.0, np.abs(mix).max() / 0.98)
    os.makedirs(os.path.join(VID, 'build'), exist_ok=True)
    write(os.path.join(VID, 'build', 'voice.wav'), voice)
    write(os.path.join(VID, 'build', 'sfx.wav'), sfx * 0.55)
    write(os.path.join(VID, 'build', 'mix.wav'), mix)
    print('audio written')


if __name__ == '__main__':
    main()
