"""mirror_short sound: voice (1.2x, loud + clear) + SFX for every action + a dark ambient bed, all synthesized in numpy.
usage: python3 make_audio.py OUT_WAV"""
import sys, os, subprocess, re, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; T = '/tmp/claude-0/x/mir/aud'; os.makedirs(T, exist_ok=True)
SR = 44100; DUR = 14.5; n = int(SR * DUR); rng = np.random.default_rng(3)
def rd(p):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(r, np.float32).copy()
def wr(p, a):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', p], input=a.astype(np.float32).tobytes(), check=True)
# voice: 1.2x (pitch kept), clear + loud (owner: louder and clearer)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(HERE, 'voice_raw.mp3'), '-af',
                'atempo=1.2,highpass=f=90:poles=2,equalizer=f=280:t=q:w=1:g=-3,equalizer=f=3200:t=q:w=1.4:g=4,'
                'acompressor=threshold=-24dB:ratio=4:attack=4:release=70:makeup=6,alimiter=limit=0.9,loudnorm=I=-10:TP=-1.0:LRA=5',
                '-ar', str(SR), '-ac', '1', T + '/voice.wav'], check=True)
V = rd(T + '/voice.wav'); VO = np.zeros(n); VO[:min(n, len(V))] = V[:n]
t = np.arange(n) / SR
def env(a, b, att=0.01, rel=0.1):
    e = np.zeros(n); i0, i1 = int(a * SR), int(b * SR); L = i1 - i0
    if L <= 0: return e
    x = np.arange(L) / SR; e[i0:i1] = np.minimum(1, x / max(att, 1e-4)) * np.minimum(1, (b - a - x) / max(rel, 1e-4)); return e
def noise(): return rng.standard_normal(n)
def lp(x, k):                                       # simple one-pole smoothing (k 0..1, smaller = darker)
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc += k * (x[i] - acc); y[i] = acc
    return y
def bp(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < lo) | (f > hi)] = 0; return np.fft.irfft(X, len(x))
SFX = np.zeros(n)
# camera rush in (0-1.0 s): filtered noise whoosh
w = bp(noise(), 200, 2500) * env(0.0, 1.0, 0.05, 0.6) * (0.5 + 0.5 * np.sin(np.pi * np.clip(t / 1.0, 0, 1))); SFX += 0.35 * w
# bulb buzz (whole video, soft) + flicker crackle at ~2.0 s
buzz = (np.sin(2 * np.pi * 120 * t) + 0.4 * np.sin(2 * np.pi * 240 * t) + 0.2 * np.sign(np.sin(2 * np.pi * 120 * t))) * 0.02
SFX += buzz * (0.6 + 0.4 * env(1.2, 2.6, 0.2, 0.3))
for c in (1.55, 1.6, 1.66, 1.7):
    SFX += 0.5 * bp(noise(), 1500, 8000) * env(c, c + 0.025, 0.001, 0.02)
# clock: ticks accelerating while the hands spin (2.35-3.5 s)
tk = 2.35; dt = 0.11
while tk < 3.5:
    i = int(tk * SR); L = int(0.012 * SR); x = np.arange(L) / SR
    SFX[i:i + L] += 0.45 * np.sin(2 * np.pi * 3200 * x) * np.exp(-x * 400); tk += dt; dt = max(0.035, dt * 0.88)
# creepy swell into the strange faces (3.5-5.1): rising detuned drone + breathy noise
f0 = 110 + 60 * np.clip((t - 3.5) / 1.6, 0, 1)
dr = (np.sin(2 * np.pi * np.cumsum(f0) / SR) + np.sin(2 * np.pi * np.cumsum(f0 * 1.06) / SR)) * 0.5
SFX += 0.22 * dr * env(3.5, 5.15, 0.6, 0.05) + 0.12 * bp(noise(), 400, 3000) * env(3.6, 5.15, 0.8, 0.05)
# sting on the flinch (5.15): low boom + dissonant stab
x = np.clip(t - 5.15, 0, None); on = (t >= 5.15)
SFX += on * (0.7 * np.sin(2 * np.pi * 55 * x) * np.exp(-x * 4) + 0.25 * (np.sin(2 * np.pi * 466 * x) + np.sin(2 * np.pi * 494 * x)) * np.exp(-x * 6))
# dive into the head (6.6-7.4): whoosh, then a muffled heartbeat inside the skull (7.4-8.4)
SFX += 0.4 * bp(noise(), 150, 1800) * env(6.6, 7.45, 0.3, 0.25)
for hb in (7.45, 7.85, 8.25):
    for d_ in (0.0, 0.16):
        x = np.clip(t - hb - d_, 0, None); SFX += (t >= hb + d_) * 0.6 * np.sin(2 * np.pi * 48 * x) * np.exp(-x * 18)
# nerves dimming: descending "power down" tone (7.4-8.2)
f1 = 900 - 650 * np.clip((t - 7.4) / 0.8, 0, 1)
SFX += 0.12 * np.sin(2 * np.pi * np.cumsum(f1) / SR) * env(7.4, 8.25, 0.05, 0.3)
# out of the head (8.45-8.95): reverse-ish whoosh
SFX += 0.35 * bp(noise(), 300, 3000) * env(8.45, 8.95, 0.35, 0.08)
# ugly face warp (9.45-9.8): cartoon rubber stretch (rising wobble)
f2 = 140 + 260 * np.clip((t - 9.45) / 0.35, 0, 1) + 30 * np.sin(2 * np.pi * 18 * t)
SFX += 0.3 * np.sin(2 * np.pi * np.cumsum(f2) / SR) * env(9.45, 9.85, 0.02, 0.12)
# dissolving features (10.65 / 11.05 / 11.45): grainy crumble trickles
for c in (10.65, 11.05, 11.45):
    g = bp(noise(), 2000, 9000) * (rng.random(n) < 0.08)
    SFX += 0.6 * g * env(c, c + 0.45, 0.02, 0.25)
# wrong features filling in (12.0-13.3): wet squelch + rising whine
SFX += 0.18 * bp(noise(), 120, 700) * env(12.0, 13.3, 0.1, 0.2) * (0.5 + 0.5 * np.sin(2 * np.pi * 5 * t))
f3 = 300 + 500 * np.clip((t - 12.0) / 1.3, 0, 1); SFX += 0.07 * np.sin(2 * np.pi * np.cumsum(f3) / SR) * env(12.0, 13.35, 0.2, 0.05)
# ending: creepy music-box sting + low drone fade (13.3-14.5)
for k, (c, fq) in enumerate(((13.35, 1046), (13.6, 988), (13.85, 932), (14.1, 880))):
    x = np.clip(t - c, 0, None); SFX += (t >= c) * 0.2 * np.sin(2 * np.pi * fq * x) * np.exp(-x * 5)
# music bed: dark ambient pad (low detuned sines, slow swell), whole video
pad = sum(np.sin(2 * np.pi * fq * t + ph) for fq, ph in ((55, 0), (55.4, 1), (82.4, 2), (110.3, 3))) / 4
MUS = pad * (0.6 + 0.4 * np.sin(2 * np.pi * 0.15 * t)) * env(0, DUR, 1.0, 1.0)
def rms_db(x, a, b): s = x[int(a * SR):int(b * SR)]; return 20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-9)
vdb = rms_db(VO, 0.2, 13.2)
SFX *= 10 ** ((vdb - 16 - rms_db(SFX, 0.0, 14.5)) / 20)
MUS *= 10 ** ((vdb - 28 - rms_db(MUS, 0.0, 14.5)) / 20)
MIX = VO + SFX + MUS
wr(T + '/premix.wav', MIX / (np.abs(MIX).max() + 1e-9) * 0.95)
def lufs(p):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-i', p, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1])
g = -6.5 - lufs(T + '/premix.wav')
for _ in range(8):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', T + '/premix.wav', '-af',
                    'acompressor=threshold=-26dB:ratio=5:attack=4:release=80:makeup=1,volume=%.2fdB,alimiter=limit=0.944:attack=2:release=50:level=false' % g,
                    '-ar', '44100', '-ac', '2', OUT], check=True)
    li = lufs(OUT); print('loudness %.1f LUFS' % li)
    if abs(li + 6.5) < 0.4: break
    g += -6.5 - li
print('wrote', OUT, 'voice ends', round(len(V) / SR, 2))
# owner 2026-12-10 "Louder": final push to about -6 LUFS
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', OUT, '-af', 'volume=1.5dB,alimiter=limit=0.8:attack=3:release=50:level=false',
                '-ar', '44100', '-ac', '2', OUT + '.tmp.wav'], check=True); os.replace(OUT + '.tmp.wav', OUT)
print('final loudness %.1f LUFS' % lufs(OUT))
