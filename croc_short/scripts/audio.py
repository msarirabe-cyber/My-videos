"""SFX + music bed (synthesised with numpy), mixed under the owner's voice.
Times are on the 1.0x timeline (the final is sped up 1.1x afterwards).
out: croc_short/audio/croc_mix.wav (DUR s, 44.1k stereo)"""
import json, os, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SR = 44100; DUR = 16.2; N = int(SR * DUR)
rng = np.random.default_rng(7)
W = json.load(open(os.path.join(ROOT, 'croc_words.json')))
def ws(w): return [x for x in W if x['word'].strip(',.!?').lower() == w][0]['start']

def fconv(x, k):
    n = len(x) + len(k) - 1; m = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(k, m), m)[:len(x)]
def lp(x, fc, taps=511):
    t = np.arange(taps) - taps // 2; k = np.sinc(2 * fc / SR * t) * np.hanning(taps); return fconv(x, k / k.sum())
def bp(x, lo, hi): return lp(x, hi) - lp(x, lo)
def env(n, a, d):  # attack / exp decay (seconds)
    t = np.arange(n) / SR; return np.minimum(t / max(a, 1e-4), 1) * np.exp(-t / d)
def noise(sec): return rng.standard_normal(int(SR * sec))

L = np.zeros(N); R = np.zeros(N)
def put(sig, t, g=1.0, pan=0.0):
    i = int(t * SR); sig = sig[:max(0, N - i)]
    L[i:i + len(sig)] += sig * g * (1 - pan) ** 0.5 * 0.7071 * 1.414 / 1.414
    R[i:i + len(sig)] += sig * g * (1 + pan) ** 0.5 * 0.7071 * 1.414 / 1.414

def thud(d=0.35, f=70):
    n = int(SR * d); t = np.arange(n) / SR
    body = np.sin(2 * np.pi * (f + 60 * np.exp(-t * 30)) * t) * env(n, 0.002, d / 4)
    slap = bp(noise(d), 300, 2500) * env(n, 0.001, 0.025)
    return body * 0.9 + slap * 0.5
def step():
    n = int(SR * 0.18); return bp(noise(0.18), 120, 1800) * env(n, 0.003, 0.03) * 0.6 + thud(0.18, 55) * 0.35
def whoosh(d=0.7):
    n = int(SR * d); x = noise(d); t = np.linspace(0, 1, n)
    a = lp(x, 900) - lp(x, 250); return a * np.sin(np.pi * t) ** 2 * 1.4
def growl(d=1.2, f=55):
    n = int(SR * d); t = np.arange(n) / SR
    am = 0.6 + 0.4 * np.sin(2 * np.pi * 23 * t + rng.random())
    tone = sum(np.sin(2 * np.pi * f * h * t + rng.random() * 6) / h for h in range(1, 7))
    g = lp(tone * am + 0.6 * lp(noise(d), 600), 900)
    return g * np.sin(np.pi * np.linspace(0, 1, n)) ** 0.6
def hiss(d=0.9):
    n = int(SR * d); return bp(noise(d), 2500, 9000) * np.sin(np.pi * np.linspace(0, 1, n)) ** 0.5
def splash(d=1.2):
    n = int(SR * d); x = noise(d)
    e = env(n, 0.005, d / 3); bub = np.zeros(n)
    for _ in range(30):
        i = rng.integers(0, n // 2); m = int(SR * 0.04); f = rng.uniform(400, 1200); tt = np.arange(m) / SR
        bub[i:i + m] += np.sin(2 * np.pi * f * (1 + 3 * tt) * tt) * env(m, 0.001, 0.012)[:len(bub[i:i + m])]
    return bp(x, 200, 6000) * e + 0.3 * bub + lp(x, 200) * e * 0.8
def slosh(d=0.5):
    n = int(SR * d); return bp(noise(d), 150, 1500) * np.sin(np.pi * np.linspace(0, 1, n)) ** 2 * 0.7
def jingle(d=0.5):
    n = int(SR * d); t = np.arange(n) / SR; y = np.zeros(n)
    for _ in range(9):
        i = rng.integers(0, n // 2); f = rng.uniform(3000, 7500); m = n - i
        y[i:] += np.sin(2 * np.pi * f * t[:m]) * np.exp(-t[:m] * rng.uniform(25, 45)) * env(m, 0.0005, 1)
    return y * 0.5
def stab():
    n = int(SR * 0.3); return thud(0.3, 95) * 0.8 + bp(noise(0.3), 800, 4000) * env(n, 0.001, 0.02) * 0.7

T_BODY, T_MAD, T_SHARP, T_KEYS = ws('body'), ws('mad'), ws('sharp'), ws('keys')
T_GOUGE, T_EYES, T_ONLY, T_THICK, T_SKIN, T_WELCOME = ws('gouge'), ws('eyes'), ws('only'), ws('thick'), ws('skin'), ws('welcome')
T_PUNCT = T_EYES + 0.05; T_REL = T_PUNCT + 0.25

# beat 1: kid kicking in the jaws, croc shaking, mom running in
put(growl(1.6, 48), 0.0, 0.55, -0.2)
for t in np.arange(0.05, 2.6, 0.38): put(slosh(0.35), t + rng.uniform(0, .08), 0.25, -0.3)
for t in np.arange(0.15, 1.65, 0.29): put(step(), t, 0.7, 0.3)
# pounding the body + the croc gets mad
for t in (1.69, 2.07, 2.32, 2.86, 3.46, 4.10, 4.45, 5.08):
    put(thud(0.35, 65), t, 0.9, 0.15)
put(growl(1.8, 42), T_BODY + 0.3, 0.8); put(hiss(0.8), T_MAD - 0.2, 0.35)
for t in np.arange(T_BODY + 0.4, T_SHARP, 0.45): put(splash(0.5), t + rng.uniform(0, .1), 0.25, -0.5)
# keys out of the pocket
put(jingle(0.6), 6.0, 0.5, 0.2); put(jingle(0.4), T_KEYS + 0.1, 0.45, 0.2)
# the stab, croc hiss + lets go
put(stab(), T_PUNCT - 0.02, 1.0); put(hiss(1.1), T_PUNCT + 0.05, 0.55); put(growl(0.9, 70), T_PUNCT + 0.08, 0.5)
put(thud(0.25, 80), T_REL + 0.45, 0.45, 0.2)              # kid drops on the mud
# keys let go as she hugs him: short fall, soft clink on the mud (fall ~0.2 s)
import json as _js, os as _os
EV = _js.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', 'events.json')))   # written by anim.py: real event times
put(jingle(0.25), EV['keys_land'], 0.35, 0.15); put(thud(0.12, 140), EV['keys_land'], 0.2, 0.15)
_sp = sorted(EV.get('splash', []))
for k_, t_ in enumerate(_sp[:4]): put(splash(1.6 if k_ == 0 else 1.0), t_, 0.6 if k_ == 0 else 0.35, -0.4)
# camera glides
for t in (1.15, T_BODY - 0.25, T_SHARP - 0.2, T_GOUGE - 0.05, T_ONLY - 0.15, T_THICK - 0.2, T_WELCOME - 0.1):
    put(whoosh(0.7), t, 0.22)
# ambience: river + jungle air
amb = lp(noise(DUR), 500) * 0.04 + bp(noise(DUR), 3000, 8000) * 0.006
L[:len(amb)] += amb; R[:len(amb)] += np.roll(amb, 900)

# music: tense low pulse (A minor), warm resolve at "welcome"
t = np.arange(N) / SR
warm = np.clip((t - (T_WELCOME - 0.3)) / 0.6, 0, 1)
pulse = np.zeros(N)
bpm = 128; beat = 60 / bpm
for k, tb in enumerate(np.arange(0, DUR, beat)):
    f = 55.0 if (k // 8) % 2 == 0 else 49.0 * 1.0
    n = int(SR * beat * 0.9); tt = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * 2 * f * tt)) * env(n, 0.004, 0.12)
    i = int(tb * SR); pulse[i:i + n] += s[:max(0, N - i)]
pad_t = sum(np.sin(2 * np.pi * f * t) for f in (110, 130.81, 164.81)) / 3
pad_w = sum(np.sin(2 * np.pi * f * t) for f in (130.81, 164.81, 196.0, 261.63)) / 4
music = pulse * 0.22 * (1 - warm) + lp(pad_t, 1200) * 0.06 * (1 - warm) + pad_w * 0.09 * warm
music *= np.minimum(t / 0.3, 1) * np.clip((DUR - t) / 0.8, 0, 1)
L += music; R += music

fx = np.stack([L, R], 1); fx /= np.abs(fx).max() / 0.9
fxp = os.path.join(ROOT, 'audio', 'fx_music.wav')
import wave
with wave.open(fxp, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((fx * 32767).astype('<i2').tobytes())
voice = os.path.join(ROOT, 'audio', 'croc_voice.mp3'); out = os.path.join(ROOT, 'audio', 'croc_mix.wav')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', voice, '-i', fxp, '-filter_complex',
    '[0:a]aresample=44100,pan=stereo|c0=c0|c1=c0,volume=1.0,apad[v];[1:a]volume=0.17[b];'
    '[v][b]amix=inputs=2:duration=longest:normalize=0,atrim=0:%.2f[o]' % DUR, '-map', '[o]', out], check=True)
print('wrote', out)
