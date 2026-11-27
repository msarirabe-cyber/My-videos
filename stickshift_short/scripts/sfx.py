"""Synthesized sound effects (no downloads) + mix with the voice -> sfx_mix.wav
Events in seconds follow the shots: door slams, engine revs, gear grinding, lurch +
stall cough, running feet. Voice stays loudest."""
import numpy as np, subprocess, os, wave
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, '..')
rng = np.random.default_rng(7)
DUR = 17.4
out = np.zeros(int(DUR * SR))


def env(n, a=0.002, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)


def lp(x, k):
    """one-pole low-pass, k in (0,1]"""
    y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x):
        s += k * (v - s); y[i] = s
    return y


def add(t, x, g=1.0):
    i = int(t * SR); j = min(len(out), i + len(x))
    if i < len(out): out[i:j] += x[:j - i] * g


def slam(t, g=0.9):
    n = int(0.45 * SR); tt = np.arange(n) / SR
    thump = np.sin(2 * np.pi * 62 * tt) * env(n, 0.001, 0.07) + 0.6 * np.sin(2 * np.pi * 110 * tt) * env(n, 0.001, 0.05)
    click = lp(rng.standard_normal(n), 0.35) * env(n, 0.0005, 0.012)
    rattle = lp(rng.standard_normal(n), 0.08) * env(n, 0.01, 0.12) * 0.4
    add(t, (thump + click * 1.5 + rattle), g)


def engine(t0, t1, rpm_fn, g=0.5):
    n = int((t1 - t0) * SR); tt = np.arange(n) / SR
    rpm = rpm_fn(tt)
    f = rpm / 60 * 4 / 2      # V8 firing frequency
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(ph * h + h) / h for h in range(1, 9))
    x += 0.5 * lp(rng.standard_normal(n), 0.05) * (rpm / 4000)
    x = np.tanh(x * 1.2)
    fade = np.minimum(1, np.minimum(tt / 0.05, (tt[-1] - tt) / 0.08))
    add(t0, x * fade * (0.4 + rpm / 6000), g)


def grind(t, d=0.35, g=0.35):
    n = int(d * SR); tt = np.arange(n) / SR
    x = rng.standard_normal(n)
    for fr in (1830, 2470, 3320):
        x = x + 0.8 * np.sin(2 * np.pi * fr * tt + 6 * np.sin(2 * np.pi * 37 * tt))
    x = x * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 43 * tt))) * env(n, 0.01, d * 0.6)
    add(t, x * 0.35, g)


def cough(t, g=0.6):
    for k, dt in enumerate((0.0, 0.11, 0.25, 0.33)):
        n = int(0.09 * SR)
        x = lp(rng.standard_normal(n), 0.06) * env(n, 0.002, 0.03) * 4 + np.sin(2 * np.pi * 48 * np.arange(n) / SR) * env(n, 0.001, 0.05)
        add(t + dt, x, g * (1 - k * 0.2))


def step(t, g=0.35):
    n = int(0.12 * SR)
    x = lp(rng.standard_normal(n), 0.25) * env(n, 0.001, 0.025) + 0.5 * np.sin(2 * np.pi * 90 * np.arange(n) / SR) * env(n, 0.001, 0.03)
    add(t, x, g)


# s3: running feet to the car, doors open, slams
for k, t0 in ((0, 4.07), (1, 4.12), (2, 4.18)):
    for i in range(5): step(t0 + i * 0.16 + k * 0.03, 0.25)
slam(5.00); slam(5.12, 0.8); slam(5.20, 0.7)
# s4: clutch press creak (soft), hand on knob
add(5.78, lp(rng.standard_normal(int(0.2 * SR)), 0.03) * env(int(0.2 * SR), 0.03, 0.08) * 0.6)
# s5: engine revving + gear grinding, lurch, stall
engine(7.05, 8.66, lambda tt: 1500 + 2600 * np.abs(np.sin(tt * np.pi * 1.6)) * np.minimum(tt / 0.3, 1), 0.45)
for tg in (7.25, 7.66, 8.08): grind(tg)
cough(8.30, 0.7); cough(8.62, 0.6)
# s6: jerk, stall cough + exhaust pop
engine(8.87, 9.30, lambda tt: 1800 - 1500 * tt / 0.43, 0.4)
cough(9.02, 0.8)
# s8: doors fly open (latch clacks) and running feet away
for t in (12.36, 12.42, 12.46):
    add(t, lp(rng.standard_normal(int(0.08 * SR)), 0.4) * env(int(0.08 * SR), 0.0005, 0.02) * 1.2)
for k in range(3):
    for i in range(int((16.8 - 12.7) / 0.17)):
        tt = 12.7 + k * 0.06 + i * 0.17
        step(tt, 0.3 * max(0.05, 1 - (tt - 12.7) / 4.5))
peak = np.abs(out).max(); out = out / peak * 0.5
pcm = (out * 32767).astype(np.int16)
w = wave.open(os.path.join(D, 'sfx.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes()); w.close()
# voice loudest: voice at 0 dB, sfx at -9 dB
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(D, 'stickshift_voice.mp3'), '-i', os.path.join(D, 'sfx.wav'),
                '-filter_complex', '[0:a]aresample=48000,apad=whole_dur=17.4[v];[1:a]volume=0.42[s];[v][s]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[m]',
                '-map', '[m]', '-t', '17.4', '-ac', '2', os.path.join(D, 'mix.wav')], check=True)
print('ok')
