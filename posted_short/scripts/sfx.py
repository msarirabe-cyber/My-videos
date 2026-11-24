"""synthesised sound effects (no samples needed) -> work/sfx.wav, timed to the shot list"""
import numpy as np, wave, sys
SR = 48000; DUR = 26.7
out = np.zeros((int(SR * DUR), 2))
rng = np.random.default_rng(1)
def add(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR); n = min(len(sig), len(out) - i)
    l, r = np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2)
    out[i:i + n, 0] += sig[:n] * gain * l * 1.41; out[i:i + n, 1] += sig[:n] * gain * r * 1.41
def env(n, a=0.002, d=0.2):
    t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def tone(f, dur, d=0.4, harm=((1, 1),)):
    n = int(dur * SR); t = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * k * t) for k, a in harm) * env(n, 0.003, d)
def noise(dur): return rng.standard_normal(int(dur * SR))
def lp(x, a):   # one-pole low-pass, a in 0..1 (smaller = darker)
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s += a * (x[i] - s); y[i] = s
    return y
def hp(x, a): return x - lp(x, a)
def bp(x, lo, hi): return hp(lp(x, hi), lo)
bell_h = ((1, 1), (2.76, 0.4), (5.4, 0.2))
# store door bell (ding-dong) at the very start
add(tone(1320, 1.2, 0.5, bell_h), 0.02, 0.22); add(tone(1050, 1.4, 0.6, bell_h), 0.32, 0.22)
# grabbing + stuffing in the bag (crinkly packets, cans clinking)
for t in np.arange(0.62, 1.8, 0.16):
    c = bp(noise(0.12), 0.05, 0.6) * env(int(0.12 * SR), 0.005, 0.04); add(c, t + rng.uniform(0, 0.04), 0.35, rng.uniform(-0.4, 0.4))
for t in (0.85, 1.25, 1.6):
    add(tone(2900 + rng.uniform(-200, 200), 0.25, 0.06, ((1, 1), (2.3, 0.5))), t, 0.08)
# packets settling in the bag (shot 3)
for t in np.arange(1.9, 2.6, 0.2):
    add(bp(noise(0.15), 0.03, 0.4) * env(int(0.15 * SR), 0.01, 0.05), t, 0.18)
# footsteps on the porch boards (shot 4), heel strikes every ~0.5 s
for t in np.arange(4.65, 5.75, 0.5):
    s = lp(noise(0.12), 0.08) * env(int(0.12 * SR), 0.002, 0.03) + tone(110, 0.12, 0.03) * 0.6
    add(s, t, 0.6)
# front door shut behind him
add(lp(noise(0.35), 0.05) * env(int(0.35 * SR), 0.002, 0.08) + tone(70, 0.35, 0.1) * 0.8, 5.95, 0.8)
# phone camera "record" beep
add(tone(1760, 0.12, 0.08), 7.55, 0.18); add(tone(2350, 0.14, 0.09), 7.68, 0.18)
# post tap + upload whoosh
add(hp(noise(0.02), 0.5) * env(int(0.02 * SR), 0.001, 0.005), 10.95, 0.25)
n = int(0.7 * SR); w = noise(0.7); tt = np.arange(n) / n
wh = np.concatenate([lp(w[i:i + 2400], 0.02 + 0.5 * tt[i]) for i in range(0, n, 2400)])[:n] * np.sin(np.pi * tt) ** 2
add(wh, 11.05, 0.6, 0.3)
# like: mouse click + pop
add(hp(noise(0.015), 0.6) * env(int(0.015 * SR), 0.0005, 0.004), 13.66, 0.3)
f = np.linspace(500, 1400, int(0.09 * SR)); add(np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(f), 0.002, 0.04), 13.7, 0.3)
# subscribe click
add(hp(noise(0.015), 0.6) * env(int(0.015 * SR), 0.0005, 0.004), 14.6, 0.32)
add(tone(900, 0.08, 0.02), 14.62, 0.12)
# three knocks on the wooden door
for t in (16.28, 16.56, 16.84):
    k = lp(noise(0.15), 0.12) * env(int(0.15 * SR), 0.001, 0.03) + tone(180, 0.15, 0.04, ((1, 1), (2.1, 0.4))) * 0.7
    add(k, t, 0.9)
# handcuff ratchet click
for i, t in enumerate(np.arange(17.75, 18.05, 0.045)):
    add(hp(noise(0.01), 0.7) * env(int(0.01 * SR), 0.0003, 0.003) + tone(3200, 0.01, 0.004) * 0.5, t, 0.35)
add(tone(2500, 0.25, 0.06, ((1, 1), (1.5, 0.5))), 18.1, 0.2)
# police radio: chirp + squelch + garbled band-limited chatter
add(tone(1900, 0.08, 0.03), 19.05, 0.15)
chat = bp(noise(1.3), 0.06, 0.35) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 5.5 * np.arange(int(1.3 * SR)) / SR)))
add(chat * env(len(chat), 0.01, 2.0), 19.15, 0.07, -0.3)
add(bp(noise(0.12), 0.1, 0.6) * env(int(0.12 * SR), 0.001, 0.08), 20.5, 0.12, -0.3)
# car door shut + engine starting and driving away
add(lp(noise(0.3), 0.06) * env(int(0.3 * SR), 0.002, 0.07) + tone(60, 0.3, 0.1), 20.9, 0.5)
n = int((26.7 - 21.6) * SR); t = np.arange(n) / SR
fr = 38 + 14 * np.clip(t / 2.0, 0, 1)
eng = np.sin(2 * np.pi * np.cumsum(fr) / SR) + 0.5 * np.sin(2 * np.pi * 2 * np.cumsum(fr) / SR) + 0.3 * lp(noise(n / SR), 0.05)
vol = np.minimum(1, t / 0.4) * np.exp(-np.maximum(0, t - 1.5) / 2.2)
add(eng * vol, 21.6, 0.25)
out /= max(1.0, np.abs(out).max() / 0.9)
path = sys.argv[1]
with wave.open(path, 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes((np.clip(out, -1, 1) * 32767).astype('<i2').tobytes())
print('ok', path)
