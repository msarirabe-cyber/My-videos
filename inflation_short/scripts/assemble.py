"""Assemble frames (with cross-fades), burn word-timed captions, build voice/SFX tracks, encode.
usage: python3 assemble.py preview|final"""
import json, os, sys, subprocess, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
VID = '/home/user/My-videos/inflation_short'
W = VID + '/work'
FPS = 30
mode = sys.argv[1] if len(sys.argv) > 1 else 'preview'
# shot table: (frames dir, first, last) - consecutive shots cross-fade over XF frames centred on the cut
SHOTS = [('s01', 1, 87), ('s02', 88, 156), ('s03', 157, 237), ('s04', 238, 333), ('s05', 334, 384), ('s06', 385, 435),
         ('s07', 436, 486), ('s08', 487, 546), ('s09', 547, 594), ('s10', 595, 639), ('s11', 640, 690), ('s12', 691, 819),
         ('s13', 820, 888), ('s14', 889, 915), ('s15', 916, 969), ('s16', 970, 1011), ('s17a', 1012, 1062), ('s17b', 1063, 1134),
         ('s18', 1135, 1275)]
SRC = 'frames_' if mode == 'preview' else mode + '_'
if mode == 'preview':
    SHOTS = [('s01', 1, 87), ('s02', 88, 156), ('s03', 157, 180)]
CONTINUOUS = {('s03', 's04'), ('s04', 's05')}     # same camera move: plain cut is seamless
XF = 4
N = SHOTS[-1][2]
OUT = W + '/' + mode; os.makedirs(OUT, exist_ok=True)

# ---- captions: 2-3 words, word-timed
words = json.load(open(VID + '/words.json'))
groups = []; cur = []
for w in words:
    cur.append(w)
    end_sentence = w['w'][-1] in '.,!?'
    nxt_long = False
    if len(cur) == 3 or end_sentence or sum(len(x['w']) for x in cur) > 14:
        groups.append(cur); cur = []
if cur: groups.append(cur)
caps = []
for i, g in enumerate(groups):
    s = g[0]['s']; e = groups[i + 1][0]['s'] if i + 1 < len(groups) else g[-1]['e'] + 0.4
    e = min(e, g[-1]['e'] + 0.6)
    caps.append((s, e, ' '.join(x['w'] for x in g).upper().strip('.,')))
font = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf', 58)

def caption(im, t):
    txt = next((c for (s, e, c) in caps if s <= t < e), None)
    if not txt: return im
    d = ImageDraw.Draw(im)
    w_, h_ = im.size
    f_ = font
    for sz in (56, 52, 48, 44, 40, 36, 33, 30):
        f_ = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf', int(sz * w_ / 540))
        bb = d.textbbox((0, 0), txt, font=f_, stroke_width=int(6 * w_ / 540))
        if bb[2] - bb[0] < w_ - int(60 * w_ / 540): break
    x = (w_ - (bb[2] - bb[0])) / 2; y = h_ * 0.68
    d.text((x, y), txt, font=f_, fill=(255, 255, 255), stroke_width=int(6 * w_ / 540), stroke_fill=(0, 0, 0))
    return im

def frame(f):
    for k, (d, a, b) in enumerate(SHOTS):
        if a <= f <= b: break
    def get(dd, ff): return Image.open(f'{W}/{SRC}{dd}/f{ff:04d}.png').convert('RGB')
    im = get(d, f)
    # cross-fade into the next shot / out of the previous one
    half = XF // 2
    if k + 1 < len(SHOTS) and f > b - half and (d, SHOTS[k + 1][0]) not in CONTINUOUS:
        nd = SHOTS[k + 1][0]; t = (f - (b - half) ) / (XF + 1)
        im = Image.blend(im, get(nd, f), t)
    if k > 0 and f < a + half and (SHOTS[k - 1][0], d) not in CONTINUOUS:
        pd = SHOTS[k - 1][0]; t = (f - (a - half - 1)) / (XF + 1)
        im = Image.blend(get(pd, f), im, t)
    return im

for f in range(1, N + 1):
    im = frame(f)
    if mode == 'preview' and im.size != (540, 960): im = im.resize((540, 960))
    if mode == 'check':
        im.save(f'{OUT}/c{f:04d}.png'); continue
    im = caption(im, (f - 1) / FPS)
    im.save(f'{OUT}/c{f:04d}.png')

if mode == 'check':
    sys.exit(0)
# ---- audio: voice (no echo file as delivered) + synthesized SFX
SR = 48000
dur = N / FPS
def load_voice():
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', VID + '/inflation_voice.mp3', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'])
    v = np.frombuffer(raw, np.float32).copy()
    out = np.zeros(int(dur * SR) + SR); n = min(len(v), len(out)); out[:n] = v[:n]
    return out[:int(dur * SR)]
voice = load_voice()
sfx = np.zeros_like(voice)
rng = np.random.default_rng(7)
def add(sig, t, gain=1.0):
    i = int(t * SR); j = min(len(sfx), i + len(sig))
    if i < len(sfx): sfx[i:j] += sig[:j - i] * gain
def clink(f0=None):
    n = int(0.35 * SR); t = np.arange(n) / SR
    f0 = f0 or rng.uniform(2600, 3600)
    parts = [(1.0, 1.0), (2.76, 0.6), (5.4, 0.35), (8.93, 0.2)]
    s = sum(a * np.sin(2 * np.pi * f0 * r * t + rng.uniform(0, 6)) * np.exp(-t * (18 + 14 * r)) for r, a in parts)
    return s * 0.25
def whoosh(len_s=0.35):
    n = int(len_s * SR); x = rng.standard_normal(n)
    # band-pass-ish by differencing + smoothing, swelling envelope
    x = np.convolve(x, np.ones(12) / 12, 'same') - np.convolve(x, np.ones(80) / 80, 'same')
    env = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return x * env * 0.5
def thud(len_s=0.12):
    n = int(len_s * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 110 * t) * np.exp(-t * 40) + 0.3 * rng.standard_normal(n) * np.exp(-t * 90)) * 0.35
def crackle(len_s=0.4, density=180):
    n = int(len_s * SR); x = np.zeros(n)
    for _ in range(int(density * len_s)):
        i = rng.integers(0, n - 200); x[i:i + 60] += rng.standard_normal(60) * np.exp(-np.arange(60) / 12) * rng.uniform(0.2, 1)
    return x * 0.18
def rub(len_s=1.0):
    n = int(len_s * SR); x = rng.standard_normal(n)
    x = np.convolve(x, np.ones(30) / 30, 'same')
    env = 0.5 + 0.5 * np.sin(2 * np.pi * 3.2 * np.arange(n) / SR)
    return x * env * 0.25
# shot 1: the throw (release frame 21) and the catches (5 coins each, staggered)
add(whoosh(), 19 / FPS, 0.8)
for fa in (36, 39, 42, 45):
    for k in range(5):
        add(clink(), (fa + k // 2) / FPS + rng.uniform(0, 0.03), 0.8)
# shot 2: coin settles on the counter, roll set down, roll picked up (crust)
add(clink(3000) * 0.6, 89 / FPS, 0.6)
add(thud(), 129 / FPS, 0.8); add(crackle(0.25), 129 / FPS, 0.6)
add(crackle(0.45), 146 / FPS, 0.9)
# shot 3: hands rubbing over the gold, coins shimmering
add(rub(1.2), 158 / FPS, 0.6)
for k in range(4): add(clink(rng.uniform(3200, 4200)) * 0.4, (160 + k * 6) / FPS, 0.5)

def noise_band(len_s, lo=40, hi=200, env=None):
    n = int(len_s * SR); x = rng.standard_normal(n)
    x = np.convolve(x, np.ones(hi) / hi, 'same') - np.convolve(x, np.ones(lo * 10) / (lo * 10), 'same')
    e = np.ones(n) if env is None else env(np.linspace(0, 1, n))
    return x * e
def hiss(len_s):          # molten metal pour / sizzle
    return noise_band(len_s, 2, 6, lambda t: np.sin(np.pi * t) ** 0.5) * 0.25
def clunk():              # wooden coin press stamp
    n = int(0.25 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 70 * t) * np.exp(-t * 25) + 0.5 * rng.standard_normal(n) * np.exp(-t * 60)) * 0.5
def crowd(len_s):         # cheering crowd (layered voices = band noise with swells)
    n = int(len_s * SR); t = np.arange(n) / SR
    x = sum(noise_band(len_s, 3, 12) * (0.6 + 0.4 * np.sin(2 * np.pi * rng.uniform(0.5, 2) * t + rng.uniform(0, 6))) for _ in range(4))
    return x * np.minimum(1, np.minimum(t / 0.3, (len_s - t) / 0.4)) * 0.22
def rumble(len_s):        # printing press
    n = int(len_s * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 55 * t) * 0.4 + np.sign(np.sin(2 * np.pi * 9 * t)) * 0.15 * np.exp(-((t * 9) % 1) * 6) + noise_band(len_s, 20, 60) * 0.3
    return x * np.minimum(1, np.minimum(t / 0.2, (len_s - t) / 0.3)) * 0.4
def flutter(len_s=0.3):   # paper
    return noise_band(len_s, 1, 3, lambda t: np.sin(np.pi * t) * (0.5 + 0.5 * np.sin(60 * t))) * 0.2
def creak(len_s=0.7):     # mattress springs
    n = int(len_s * SR); t = np.arange(n) / SR
    f = 380 + 120 * np.sin(2 * np.pi * 1.3 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 23 * t))) * np.sin(np.pi * t / len_s) * 0.12
def bell():               # little shop bell
    n = int(1.0 * SR); t = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in ((1850, 1, 4), (3700, .4, 6), (5100, .2, 9))) * 0.18
if mode == 'final':
    T = lambda f: f / FPS
    for k in range(4): add(clunk(), T(201 + 12 * k), 0.9); add(clink(4000) * 0.5, T(213 + 12 * k), 0.6)   # press stamps + coin onto heap
    add(hiss(0.8), T(298), 0.9); add(hiss(0.8), T(850), 0.9)                                             # grey metal poured in
    for k in range(18): add(clink(), T(345 + k * 1.6), 0.5)                                              # second pile pours in
    add(crowd(1.8), T(386), 1.0)                                                                         # everyone cheers
    add(bell(), T(437), 0.6)                                                                             # bakery
    add(clink(4200) * 0.5, T(466), 0.7)                                                                  # bite on the coin
    for i in range(2):
        for k in range(10): add(clink(), T(F0 + 8 + 2 * k + 6 * i + 6) if (F0 := 483) else 0, 0.6)       # coins dropping on the counter
    add(clink(3100), T(570), 0.8)                                                                        # second coin lands
    for k in range(26): add(clink(rng.uniform(3500, 4500)) * 0.2, T(766 + int(k * 1.8)), 0.4)            # stack sinking
    add(rumble(1.0), T(889), 1.0)
    for k in range(6): add(flutter(), T(890 + 3 * k), 0.8)
    add(creak(0.9), T(924), 0.9)
    add(clink(2400) * 0.8, T(1050), 0.7)                                                                 # gold bars
    add(clink(5000), T(1144), 0.7); add(clink(4600), T(1170), 0.8)                                       # coin flip + catch
def write_wav(path, x):
    x = np.clip(x, -1, 1); pcm = (x * 32767).astype('<i2')
    import wave
    with wave.open(path, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
pk = np.abs(voice).max() or 1
voice_n = voice / pk * 0.9
sfx_n = sfx / (np.abs(sfx).max() or 1) * 0.35        # voice always loudest
write_wav(OUT + '/voice.wav', voice_n); write_wav(OUT + '/sfx.wav', sfx_n); write_wav(OUT + '/mix.wav', voice_n + sfx_n)
if mode == 'final':
    import shutil
    O2 = VID + '/outputs'; os.makedirs(O2, exist_ok=True)
    shutil.copy(OUT + '/voice.wav', O2 + '/inflation_voice_only.wav'); shutil.copy(OUT + '/sfx.wav', O2 + '/inflation_sfx_only.wav')
res = '540x960' if mode == 'preview' else '1080x1920'
vf = [] if mode == 'preview' else ['-vf', 'scale=1080:1920:flags=lanczos']
subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', OUT + '/c%04d.png', '-i', OUT + '/mix.wav'] + vf +
                      ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-c:a', 'aac', '-b:a', '192k', '-shortest', OUT + '/out.mp4'])
if mode == 'final':
    shutil.copy(OUT + '/out.mp4', VID + '/outputs/inflation_final_1080x1920.mp4')
print('OK', OUT + '/out.mp4', caps[:6])
