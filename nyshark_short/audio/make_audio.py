#!/usr/bin/env python3
"""nyshark audio: synthesized SFX + light quirky 'fun facts' music bed (numpy only, nothing licensed), then the same
retro PS1 pass as the voice (retro.sh chain, without loudnorm), mixed under nyshark_voice_final.wav (voice loudest).
usage: python3 make_audio.py OUT_WAV [DURATION]"""
import sys, os, subprocess, wave
import numpy as np
SR = 44100; FPS = 24
OUT = sys.argv[1]; DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 267 / FPS
HERE = os.path.dirname(os.path.abspath(__file__)); N = int(SR * DUR); rng = np.random.default_rng(5)
SHIFT = 6   # owner 2026-12-09 'everything happens too late': picture (and its sounds) run 6 frames ahead of the voice
def ft(f): return (f - 1 - SHIFT) / FPS
def t(d): return np.arange(int(d * SR)) / SR
def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); m = np.ones_like(f)
    if lo > 0: m *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4)
    if hi: m *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * m, len(x))
def noise(d, lo, hi): return band(rng.standard_normal(int(d * SR)), lo, hi)
def env(d, a, r):
    x = t(d); e = np.minimum(1, x / max(a, 1e-4)) * np.minimum(1, (d - x) / max(r, 1e-4)); return np.clip(e, 0, 1)
SFX = np.zeros(N); MUS = np.zeros(N); END = np.zeros(N); GUN = np.zeros(N)
def put(buf, x, at, g=1.0):
    i = int(at * SR)
    if i >= N: return
    if i < 0: x = x[-i:]; i = 0
    x = x[:N - i]; buf[i:i + len(x)] += x * g
def norm(x): return x / (np.abs(x).max() + 1e-9)
# ---- shot 1: city street (0 - 3.25 s)
S1 = ft(79)
city = noise(S1, 60, 900) * 0.5 + noise(S1, 300, 3000) * 0.12
city *= env(S1, 0.05, 0.02)
for k in range(3):   # distant horns
    at = rng.uniform(0.3, 2.6); d = 0.25; x = t(d); f0 = rng.uniform(380, 520)
    put(SFX, (np.sign(np.sin(2 * np.pi * f0 * x)) * 0.5 + np.sin(2 * np.pi * f0 * 1.26 * x)) * env(d, 0.02, 0.08) * 0.05, at)
put(SFX, norm(city), 0, 0.16)
d = 1.4; x = t(d); put(SFX, noise(d, 100, 1800) * np.sin(np.pi * x / d) ** 2 * 0.6, 0.15, 0.25)          # taxi passing
def snap(at, g):                                    # nasty teeth snap: hard click + enamel clack + short crunch
    d = 0.18; x = t(d)
    put(SFX, (noise(d, 1500, 9000) * np.exp(-x * 90) + np.sin(2 * np.pi * 2300 * x) * np.exp(-x * 70) * 0.6 + np.sin(2 * np.pi * 160 * x) * np.exp(-x * 40)), at, g)
snap(ft(60), 0.9)
# ---- underwater ambience (shots 2 + 4)
def underwater(a, b):
    d = b - a; x = t(d)
    amb = noise(d, 30, 400) * (1 + 0.3 * np.sin(2 * np.pi * 0.7 * x)) + noise(d, 800, 2500) * 0.05
    put(SFX, norm(amb) * env(d, 0.03, 0.03), a, 0.3)
    for k in range(6):   # bubbles
        bd = 0.06; bx = t(bd); f0 = rng.uniform(600, 1400)
        put(SFX, np.sin(2 * np.pi * (f0 + 3000 * bx) * bx) * np.exp(-bx * 50), a + rng.uniform(0, d - 0.1), 0.06)
def whoosh(at, d, g, lo=40, hi=700):
    x = t(d); s = noise(d, lo, hi) * (x / d) ** 1.5 * np.exp(-np.maximum(0, x - d * 0.75) * 20)
    sub = np.sin(2 * np.pi * (35 + 40 * x / d) * x) * (x / d)
    put(SFX, norm(s) + sub * 0.6, at, g)
underwater(ft(79), ft(102)); whoosh(ft(79), 0.62, 0.55)
d = 0.22; x = t(d); put(SFX, (noise(d, 200, 3000) * np.exp(-x * 30) + np.sin(2 * np.pi * 90 * x) * np.exp(-x * 25)), ft(99), 0.55)   # jaws chomp
underwater(ft(160), ft(187)); whoosh(ft(160), 0.55, 0.55, 60, 900)
# ---- shot 3: riverbank, slimy squish + creepy sting
S3a, S3b = ft(102), ft(160); d = S3b - S3a; x = t(d)
put(SFX, norm(noise(d, 400, 4000) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 3.1 * x)))) * env(d, 0.05, 0.05), S3a, 0.07)   # trickle
def squish(at, g):
    d = 0.32; x = t(d); s = noise(d, 300, 2500) * np.exp(-((x - 0.12) / 0.07) ** 2) * (1 + np.sin(2 * np.pi * 37 * x))
    s += np.sin(2 * np.pi * (300 - 500 * x) * x) * np.exp(-((x - 0.15) / 0.06) ** 2) * 0.5
    put(SFX, norm(s), at, g)
squish(ft(112), 0.35); squish(ft(140), 0.3)
d = 2.2; x = t(d)
sting = (np.sin(2 * np.pi * 55 * x) + 0.7 * np.sin(2 * np.pi * 58.3 * x) + 0.35 * np.sin(2 * np.pi * 233 * x * (1 + 0.004 * np.sin(2 * np.pi * 5 * x))) + 0.25 * np.sin(2 * np.pi * 247 * x))
sting *= np.minimum(1, x / 0.6) * np.minimum(1, (d - x) / 0.25)
put(SFX, norm(sting), ft(118), 0.38)
# ---- shots 5-6: ocean waves (to the end)
S5 = ft(187); d = DUR - S5; x = t(d)
waves = noise(d, 100, 2500) * (0.55 + 0.45 * np.sin(2 * np.pi * x / 2.2) ** 2)
put(SFX, norm(waves) * env(d, 0.04, 0.02), S5, 0.16)
def pop(at, g):                                    # subscribe button pop
    d = 0.14; x = t(d); s = np.sin(2 * np.pi * (520 + 1600 * x / d) * x) * np.exp(-x * 30) + noise(d, 2000, 8000) * np.exp(-x * 120) * 0.4
    put(SFX, s, at, g)
pop(ft(215), 0.5)
# --- shot 3: the snail's rifle (owner 2026-12-09 "make it shoot a lot"): one retro gunshot per round + casing tinkles
SHOTS3 = [f for f in range(108, 158, 2) if not (124 <= f < 128 or 142 <= f < 145)]
for n_, f in enumerate(SHOTS3):
    d = 0.16; x = t(d)
    crack = noise(d, 900, 6000) * np.exp(-x * 60)
    body = noise(d, 120, 1500) * np.exp(-x * 22)
    thump = np.sin(2 * np.pi * (110 * np.exp(-x * 12) + 45) * x) * np.exp(-x * 18)
    put(GUN, crack * 0.8 + body * 0.9 + thump * 1.1, ft(f), rng.uniform(0.85, 1.0))
    d = 0.05; x = t(d); fq = rng.uniform(3500, 5200)                         # brass casing hits the rock
    put(GUN, np.sin(2 * np.pi * fq * x) * np.exp(-x * 70) * 0.25, ft(f + 6) + rng.uniform(0, 0.03))
def blip(at, g):                                   # retro title pop: square-wave arpeggio (chiptune)
    for k, st in enumerate((0, 4, 7, 12)):
        d = 0.045; x = t(d); fq = 660 * 2 ** (st / 12)
        put(SFX, np.sign(np.sin(2 * np.pi * fq * x)) * env(d, 0.002, 0.01), at + k * 0.04, g)
blip(ft(43), 0.22); blip(ft(86), 0.22); blip(ft(175), 0.22)   # NEW YORKER / SHARK / SHARK titles
# ---- the last second: scary + gory SOUNDS ONLY (owner override) -> END bus
_SFX_main = SFX; SFX = END
FB = ft(229); FG = ft(247)
d = 1.6; x = t(d)                                  # horror bass hit + sub drop
put(SFX, norm(np.sin(2 * np.pi * (70 * np.exp(-x * 1.6) + 22) * x) * np.exp(-x * 1.4) + noise(d, 30, 200) * np.exp(-x * 6) * 0.6), FB, 1.0)
def splash(at, d, g, lo=200, hi=6000):
    x = t(d); s = noise(d, lo, hi) * np.exp(-x * (3.0 / d)) * np.minimum(1, x / 0.01) + noise(d, 60, 400) * np.exp(-x * 8) * 0.8
    for k in range(int(30 * d)):                   # droplets
        bd = 0.05; bx = t(bd); f0 = rng.uniform(900, 2600)
        put(SFX, np.sin(2 * np.pi * f0 * bx) * np.exp(-bx * 60) * 0.15 * g, at + rng.uniform(0.05, d * 0.9))
    put(SFX, norm(s), at, g)
splash(FB, 0.9, 0.65)
d = FG - ft(243) + 0.02; x = t(d)                   # short muffled scream, cut off by the jaws
f0 = 420 + 160 * np.minimum(1, x / 0.08)
scr = np.sign(np.sin(2 * np.pi * f0 * x)) * 0.5 + np.sin(2 * np.pi * f0 * 2 * x) * 0.3 + noise(d, 500, 2500) * 0.2
scr = band(scr * (0.7 + 0.3 * np.sin(2 * np.pi * 7 * x)), 250, 1600) * np.minimum(1, x / 0.02)
put(SFX, norm(scr), ft(243), 0.42)
d = 0.5; x = t(d)                                  # jaws slam: heavy wet CRUNCH + bone crack
crunch = noise(d, 150, 5000) * np.exp(-x * 9) * (1 + 0.8 * np.sign(np.sin(2 * np.pi * 43 * x))) + np.sin(2 * np.pi * 65 * x) * np.exp(-x * 12) * 1.5
for k in range(5):
    ct = rng.uniform(0.0, 0.12); cd = 0.03; cx = t(cd)
    put(SFX, noise(cd, 2500, 10000) * np.exp(-cx * 150) * 1.2, FG + ct)
put(SFX, norm(crunch), FG, 1.0)
d = 0.75; x = t(d)                                 # wet squelching / chewing
chew = np.zeros(len(x))
for k in range(4):
    c = 0.05 + k * 0.17; chew += noise(d, 200, 2200) * np.exp(-((x - c) / 0.05) ** 2) * (1 + np.sin(2 * np.pi * 29 * x))
put(SFX, norm(chew), FG + 0.08, 0.5)
d = DUR - FG; x = t(d)                             # low growl / rumble to the end
gr = band(noise(d, 25, 160) * (1 + 0.6 * np.sin(2 * np.pi * 9 * x)), 25, 200) + np.sin(2 * np.pi * 48 * x) * 0.4
put(SFX, norm(gr) * np.minimum(1, x / 0.1), FG + 0.02, 0.55)
splash(ft(249), 0.35, 0.25, 600, 7000)            # button plop
splash(ft(250), DUR - ft(250), 0.9)               # shark crashes down, splash settling to the last frame
SFX = _SFX_main
# ---- music bed: light quirky pizzicato/marimba, low; cuts out dead on the breach
bpm = 118; beat = 60 / bpm
notes = [0, 4, 7, 12, 7, 4, 2, 5, 9, 5, 2, 7, 11, 7, 4, 0]
for i in range(int(FB / (beat / 2))):
    at = i * beat / 2; n = notes[i % len(notes)]; f0 = 392 * 2 ** (n / 12); d = 0.22; x = t(d)
    tone = (np.sin(2 * np.pi * f0 * x) + 0.4 * np.sin(2 * np.pi * f0 * 4 * x) * np.exp(-x * 40)) * np.exp(-x * 14)
    put(MUS, tone, at, 0.5)
    if i % 2 == 0:
        bx = t(0.3); put(MUS, np.sin(2 * np.pi * (98 * 2 ** ([0, 0, 5, 7][(i // 4) % 4] / 12)) * bx) * np.exp(-bx * 9), at, 0.6)
MUS[int(FB * SR):] = 0.0
def wr(p, x):
    x = np.clip(x, -1, 1); w = wave.open(p, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x * 32000).astype(np.int16).tobytes()); w.close()
def rd(p):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(r, np.float32).copy(); y = np.zeros(N); y[:min(N, len(x))] = x[:N]; return y
def rms_db(x, a, b): i, j = int(a * SR), int(b * SR); return 20 * np.log10(np.sqrt(np.mean(x[i:j] ** 2)) + 1e-12)
T = '/tmp/claude-0/x/aud'; os.makedirs(T, exist_ok=True)
CH = ("aformat=channel_layouts=mono,aresample=7000,aresample=44100,acrusher=bits=5:mix=0.8:mode=lin:aa=0,highpass=f=180:poles=2,"
      "lowpass=f=3400:poles=2,lowpass=f=3200:poles=2,lowpass=f=3200:poles=2,lowpass=f=3200:poles=2,treble=g=-6:f=3000,bass=g=3:f=150,"
      "vibrato=f=0.7:d=0.025,aecho=0.8:0.55:35|60:0.18|0.10")
B = {}
for k, x in (('sfx', SFX), ('end', END), ('mus', MUS), ('gun', GUN)):
    wr(T + '/%s.wav' % k, x / (np.abs(x).max() + 1e-9) * 0.9)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', T + '/%s.wav' % k, '-af', CH, T + '/%s_retro.wav' % k], check=True)
    B[k] = rd(T + '/%s_retro.wav' % k)
VO = rd(os.path.join(HERE, '..', 'nyshark_voice_final.wav'))
vdb = rms_db(VO, 0.2, 9.4)
# targets (relative to the voice's speech level): sfx/ambience -10 dB, music bed -17 dB, the gory last second +1 dB
B['sfx'] *= 10 ** ((vdb - 22 - rms_db(B['sfx'], 0.1, 9.4)) / 20)   # voice louder/clearer (owner 2026-12-09)
B['mus'] *= 10 ** ((vdb - 32 - rms_db(B['mus'], 0.1, ft(229))) / 20)
B['end'] *= 10 ** ((vdb - 1 - rms_db(B['end'], ft(229), DUR)) / 20)
# bass hit / sub-drop: the retro high-pass removes it, so add a crushed low layer back (felt, not heard as hi-fi)
x = t(1.6); sub = np.sin(2 * np.pi * (70 * np.exp(-x * 1.6) + 22) * x) * np.exp(-x * 1.4); sub = np.round(sub * 15) / 15
put(B['end'], sub, ft(229), 10 ** ((vdb + 2) / 20) * 1.4)
B['gun'] *= 10 ** ((vdb - 19 - rms_db(B['gun'], ft(108), ft(158))) / 20)   # gunfire under the voice
MIX = VO + B['sfx'] + B['mus'] + B['end'] + B['gun']
for a, b in ((0.2, 2.4), (4.3, 6.5), (7.8, 9.4)):
    print('speech %.1f-%.1f voice %.1f sfx %.1f mus %.1f' % (a, b, rms_db(VO, a, b), rms_db(B['sfx'], a, b), rms_db(B['mus'], a, b)))
print('end voice-level %.1f end %.1f' % (vdb, rms_db(B['end'], ft(229), DUR)))
wr(T + '/premix.wav', MIX / (np.abs(MIX).max() + 1e-9) * 0.95)
# owner 2026-12-09 "much louder": gain + brick-wall limiter to about -9 LUFS integrated, peaks at -1 dBFS (2 passes)
import re
def lufs(p):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-i', p, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1])
g = -8.0 - lufs(T + '/premix.wav')
for _ in range(6):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', T + '/premix.wav', '-af',
                    'acompressor=threshold=-20dB:ratio=3:attack=5:release=90:makeup=1,volume=%.2fdB,alimiter=limit=0.891:attack=2:release=50:level=false' % g, '-ar', '44100', '-ac', '2', OUT], check=True)
    li = lufs(OUT); print('loudness %.1f LUFS (gain %.1f dB)' % (li, g))
    if abs(li + 8.0) < 0.4: break
    g += -8.0 - li
print('wrote', OUT)
