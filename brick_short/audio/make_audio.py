#!/usr/bin/env python3
"""brick_short audio: voice (loudest) + synthesized SFX (numpy only, nothing licensed) + low plucked-strings heist bed.
Times = Whisper word times (brick_words.json) and the shot frames in scripts/shots.py.
usage: python3 make_audio.py [duration_s] -> brick_mix.wav"""
import os, sys, subprocess, wave, json
import numpy as np
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__)); VID = os.path.join(HERE, '..')
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 440 / 24
N = int(SR * DUR); rng = np.random.default_rng(7)
W = json.load(open(os.path.join(VID, 'brick_words.json')))
def word(w, k=0):
    return [x for x in W if x['w'].strip('.,').lower() == w][k]['s']
def load_voice():
    vf = os.environ.get('VOICE', os.path.join(VID, 'brick_voice.mp3'))
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', vf, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64); out = np.zeros((N, 2)); n = min(N, len(v)); out[:n] = v[:n]; return out
def t(d): return np.arange(int(d * SR)) / SR
def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); m = np.ones_like(f)
    if lo > 0: m *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4)
    if hi: m *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * m, len(x))
def fade(x, a=0.01, r=0.03):
    x = x.copy(); n = len(x); ai = min(int(a * SR), n // 2); ri = min(int(r * SR), n // 2)
    if ai: x[:ai] *= np.linspace(0, 1, ai)
    if ri: x[-ri:] *= np.linspace(1, 0, ri)
    return x
def glide(f0, f1, d, shape=np.sin):
    tt = t(d); f = f0 * (f1 / f0) ** (tt / d); ph = 2 * np.pi * np.cumsum(f) / SR; return shape(ph)
def noise(d): return rng.standard_normal(int(d * SR))
SFX = np.zeros((N, 2)); MUS = np.zeros((N, 2))
def put(buf, x, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    x = x[:N - i]
    buf[i:i + len(x), 0] += x * gain * (1 - max(0, pan)); buf[i:i + len(x), 1] += x * gain * (1 + min(0, pan))
FPS = 24
def ft(f): return (f - 1) / FPS

def step(soft=1.0):
    """footstep on pavement: heel tap + scuff"""
    a = fade(band(noise(0.05), 300, 3500) * np.exp(-t(0.05) * 70), 0.0005, 0.02)
    b = fade(band(noise(0.09), 1500, 6000) * np.exp(-t(0.09) * 35), 0.002, 0.03) * 0.35
    out = np.zeros(int(0.12 * SR)); out[:len(a)] += a; out[int(0.02 * SR):int(0.02 * SR) + len(b)] += b
    return out * soft
def grunt(d=0.32, f0=120):
    """effort grunt: low voiced buzz through two formants"""
    tt = t(d); f = f0 * (1 + 0.08 * np.sin(2 * np.pi * 3 * tt)); ph = 2 * np.pi * np.cumsum(f) / SR
    src = np.sign(np.sin(ph)) * 0.5 + 0.3 * noise(d) * 0.3
    v = band(src, 300, 900) + 0.5 * band(src, 1000, 1600)
    env = np.minimum(tt / 0.04, 1) * np.exp(-np.maximum(tt - 0.12, 0) * 7)
    return fade(v * env, 0.01, 0.06)
def pluck(freq, d=0.45, bright=0.5):
    """Karplus-Strong plucked string (pizzicato)"""
    n = int(d * SR); p = max(2, int(SR / freq)); buf = rng.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]; buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * (0.994 - 0.01 * (1 - bright))
    return fade(out, 0.001, 0.05)

# --- footsteps: shot 1 slow sneaky walk (both robbers, ~1.2 steps/s each), shot 2 carry shuffle, shot 4 walk to the brick
for k, ts in enumerate(np.arange(0.25, 3.3, 0.83)):
    put(SFX, step(0.8), ts, 0.07, -0.2); put(SFX, step(0.7), ts + 0.37, 0.06, 0.2)
for ts in np.arange(3.6, 5.5, 0.55): put(SFX, step(1.0), ts, 0.08)
for ts in np.arange(7.95, 9.1, 0.5): put(SFX, step(0.9), ts, 0.07)
for ts in np.arange(9.8, 10.4, 0.5): put(SFX, step(0.9), ts, 0.06)
# --- effort grunts lifting him (shot 2) and the brick (shot 4)
put(SFX, grunt(0.35, 115), 3.48, 0.10); put(SFX, grunt(0.25, 125), 4.75, 0.06)
put(SFX, grunt(0.3, 120), 9.25, 0.08)
# --- his heels scraping on the pavement while R1 walks him (tipped back, shot 2)
ds_ = 1.75; sc_ = band(noise(ds_), 250, 2200) * (0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 1.1 * t(ds_))))
put(SFX, fade(sc_, 0.15, 0.25), 3.62, 0.05)
# --- stiff "creak" as he's tipped upright again (lands f130)
tc = ft(126); cr = glide(260, 150, 0.4, lambda p: np.sign(np.sin(p)) * 0.6 + np.sin(p * 2.01) * 0.4)
am = 0.6 + 0.4 * (np.sin(2 * np.pi * 32 * t(0.4)) > 0)
put(SFX, fade(band(cr * am, 200, 2500), 0.02, 0.1), tc, 0.10)
# --- tape-measure zip on "three" (blade slides out) + click
tz = word('3') + 0.03; dz = 0.32
zp = band(noise(dz), 2000, 9000) * (0.5 + 0.5 * (np.sin(2 * np.pi * 90 * t(dz)) > 0)) * np.linspace(1, 0.6, int(dz * SR))
put(SFX, fade(zp, 0.005, 0.04), tz, 0.07)
put(SFX, fade(band(noise(0.015), 2500, 9000), 0.0005, 0.008), tz + dz, 0.12)
# --- heavy brick thud in the hands (grab ~9.15 s) + scrape off the pavement
tb = 9.17
put(SFX, fade(band(noise(0.08), 400, 4000) * np.exp(-t(0.08) * 30), 0.001, 0.03), tb - 0.03, 0.10)
put(SFX, fade(glide(110, 60, 0.18) * np.exp(-t(0.18) * 20), 0.001, 0.04), tb + 0.05, 0.28)
# --- whoosh for the throw (release 11.30, slow-mo flight to 12.6)
tw = 11.22; dw = 1.3
wh = band(noise(dw), 250, 2200) * np.sin(np.pi * np.clip(t(dw) / dw, 0, 1)) ** 1.5
put(SFX, fade(wh, 0.05, 0.1), tw, 0.13)
# --- cartoon BONK on impact (hard cut at 12.6)
ti = ft(304)
bonk = glide(520, 170, 0.35) * np.exp(-t(0.35) * 9) + 0.6 * glide(780, 260, 0.35) * np.exp(-t(0.35) * 12)
put(SFX, fade(bonk, 0.001, 0.05), ti, 0.45)
put(SFX, fade(band(noise(0.04), 200, 3000) * np.exp(-t(0.04) * 60), 0.0005, 0.02), ti, 0.25)
# --- big glass SHATTER (slow motion: pitched down at first, then the shards rain and tinkle onto the floor)
ds = 2.6; tt = t(ds)
crack = band(noise(0.12), 1500, 12000) * np.exp(-t(0.12) * 25)
put(SFX, fade(crack, 0.0005, 0.03), ti + 0.02, 0.5)
body = band(noise(ds), 900, 9000) * (np.exp(-tt * 1.6) * 0.8 + 0.2 * np.exp(-tt * 0.5))
put(SFX, fade(body, 0.002, 0.3), ti + 0.03, 0.18)
for k in range(70):          # individual shard tinkles, denser when they land
    tk = ti + 0.1 + (rng.random() ** 0.6) * 2.3; f = rng.uniform(2500, 7000)
    put(SFX, fade(np.sin(2 * np.pi * f * t(0.12)) * np.exp(-t(0.12) * rng.uniform(30, 60)), 0.0005, 0.02), tk, rng.uniform(0.01, 0.035), rng.uniform(-0.6, 0.6))
# --- tooth "tink" on the floor (lands ~14.6 s)
for k, (dt_, g) in enumerate(((0.0, 0.10), (0.11, 0.05), (0.19, 0.025))):
    put(SFX, fade(np.sin(2 * np.pi * 4200 * t(0.09)) * np.exp(-t(0.09) * 45), 0.0005, 0.02), 14.62 + dt_, g, 0.3)
# --- cartoon birds tweeting (from 13.9 s to the end)
for k, ts in enumerate(np.arange(13.95, DUR - 0.3, 0.42)):
    f0 = rng.uniform(2600, 3600); d = 0.11
    tw_ = glide(f0, f0 * 1.45, d) * np.exp(-t(d) * 12)
    put(SFX, fade(tw_, 0.004, 0.03), ts + rng.uniform(-0.05, 0.05), 0.045, rng.uniform(-0.5, 0.5))
    if k % 2: put(SFX, fade(glide(f0 * 1.3, f0, 0.07) * np.exp(-t(0.07) * 18), 0.003, 0.02), ts + 0.15, 0.03)

# --- sneaky heist bed: plucked bass walk + staccato off-beat plucks, 112 bpm, A minor, low
bpm = 112; beat = 60 / bpm
bass = [110.0, 130.81, 146.83, 155.56, 164.81, 155.56, 146.83, 130.81]
hi = [440.0, 523.25, 493.88, 523.25]
for i, tb_ in enumerate(np.arange(0.0, DUR, beat)):
    put(MUS, pluck(bass[i % 8] / 2 * 2, 0.5, 0.35), tb_, 0.30)
    if i % 2 == 1: put(MUS, pluck(hi[(i // 2) % 4], 0.25, 0.7), tb_ + beat * 0.5, 0.10)
# stop the bed for the impact (comic "freeze"), back in softly for the punchline
mt = np.arange(N) / SR
gate = np.clip(1 - ((mt > ti - 0.05) & (mt < ti + 1.6)), 0, 1).astype(float)
gate = np.convolve(gate, np.ones(int(0.08 * SR)) / int(0.08 * SR), 'same')
MUS *= gate[:, None]

V = load_voice()
# duck music under the voice
venv = np.abs(V).mean(1); k = int(0.15 * SR); venv = np.convolve(venv, np.ones(k) / k, 'same')
duck = 1 - float(os.environ.get('DUCK', '0.55')) * np.clip(venv / (venv.max() * 0.25), 0, 1)
VG = float(os.environ.get('VOICE_GAIN', '1.0'))
mix = V * VG + SFX * 0.9 + MUS * 0.12 * duck[:, None]
mix /= max(1.0, np.abs(mix).max() / 0.95)
out = os.path.join(HERE, 'brick_mix.wav')
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes())
print('wrote', out, round(DUR, 2), 's')
