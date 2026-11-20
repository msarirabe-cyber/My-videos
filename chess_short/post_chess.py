"""Post for 'The King's Chessboard': word-timed captions (the ONLY text on screen), synthesized sound
design + royal music bed under the voice (voice loudest), upscale to 1080x1920, encode.
usage: post_chess.py <quality dir> <out.mp4> [last_frame]"""
import sys, os, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, "/home/user/chess_work")
import lib_c_shot as S

RD, OUT = sys.argv[1], sys.argv[2]
NF = int(sys.argv[3]) if len(sys.argv) > 3 else S.NF
FPS = 30; SR = 44100; W_, H_ = 1080, 1920
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
VOICE = "/home/user/chess_work/chess_voice_room.mp3"
F, tw = S.F, S.tw
os.makedirs(f"{RD}/comp", exist_ok=True)

# ------------------------------------------------------------ captions: 2-3 words, word by word
W = [dict(w) for w in S.WORDS]
GOLD_WORDS = {"one", "two", "four", "ten", "twenty", "thirty", "fifty", "thousand", "hundred", "dollars", "percent",
              "money", "rich", "reward", "rice", "spoonful", "sack", "truck", "doubling", "compound", "interest"}
GROUPS = []; cur = []
for i, w in enumerate(W):
    cur.append(w); ends = w["w"][-1] in ".!?,"
    nxt = W[i + 1] if i + 1 < len(W) else None
    nxt_ends = nxt is not None and nxt["w"][-1] in ".!?," and nxt["s"] - w["e"] < 0.35
    if ends or (len(cur) == 2 and not nxt_ends) or len(cur) == 3: GROUPS.append(cur); cur = []
if cur: GROUPS.append(cur)


def caption_at(t):
    for gi, g in enumerate(GROUPS):
        g_end = GROUPS[gi + 1][0]["s"] if gi + 1 < len(GROUPS) else g[-1]["e"] + 0.6
        g_end = min(g_end, g[-1]["e"] + 0.25)
        if g[0]["s"] - 0.02 <= t < g_end:
            return [(w["w"].upper().strip(","), t >= w["s"] - 0.02, w["w"].lower().strip(".,!?'") in GOLD_WORDS) for w in g]
    return None


fnt = ImageFont.truetype(FONT, 96)
for f in range(NF):
    src = f"{RD}/frames/{f:04d}.png"
    if not os.path.exists(src): continue
    img = Image.open(src).convert("RGB").resize((W_, H_), Image.LANCZOS)
    cap = caption_at(f / FPS)
    if cap:
        d = ImageDraw.Draw(img)
        full = " ".join(w for w, on, g in cap); bb = d.textbbox((0, 0), full, font=fnt, stroke_width=10)
        x = (W_ - (bb[2] - bb[0])) / 2; y = H_ * 0.68
        for w, on, g in cap:
            if on: d.text((x, y), w, font=fnt, fill=(255, 205, 50) if g else (255, 255, 255), stroke_width=10, stroke_fill=(0, 0, 0))
            x += d.textbbox((0, 0), w + " ", font=fnt, stroke_width=10)[2]
    img.save(f"{RD}/comp/{f:04d}.png")
    if f % 100 == 0: print("COMP", f, flush=True)

# ------------------------------------------------------------ sound
dur = NF / FPS; n = int(dur * SR); tt = np.arange(n) / SR
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", VOICE, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
voice = np.frombuffer(raw, np.float32).copy()
voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]


def sweep_noise(sec, f_path, bw_oct=1.0, seed=0):
    m = int(sec * SR); r = np.random.default_rng(seed); x = r.standard_normal(m + 4096).astype(np.float32)
    hop = 512; win = np.hanning(2048).astype(np.float32); y = np.zeros(m + 4096, np.float32); freqs = np.fft.rfftfreq(2048, 1 / SR)
    for st in range(0, m, hop):
        fc = f_path(st / m); mask = np.exp(-0.5 * (np.log2(np.maximum(freqs, 1) / fc) / (bw_oct / 2)) ** 2)
        y[st:st + 2048] += np.fft.irfft(np.fft.rfft(x[st:st + 2048] * win) * mask, 2048).astype(np.float32) * win
    y = y[:m]; return y / (np.abs(y).max() + 1e-6)


def env(m, a, r):
    t_ = np.linspace(0, 1, m); return (np.minimum(1, t_ / max(a, 1e-3)) * np.minimum(1, (1 - t_) / max(r, 1e-3))).clip(0).astype(np.float32)


def place(sig, t0, g):
    o = np.zeros(n, np.float32); i0 = int(t0 * SR)
    if i0 >= n: return o
    m = max(0, min(len(sig), n - i0)); o[i0:i0 + m] = sig[:m] * g; return o


def fr(f): return f / FPS


def tone(freq, sec, harm=6, decay=6.0, bright=1.2):
    m = int(sec * SR); t_ = np.arange(m) / SR
    y = sum(np.sin(2 * np.pi * freq * k * t_) * np.exp(-decay * k ** 0.5 * t_) / k ** bright for k in range(1, harm + 1))
    return (y * env(m, 0.003, 0.05)).astype(np.float32)


sfx = np.zeros(n, np.float32)
# dive whoosh from frame 1 + whip pans + cut swishes
dv = sweep_noise(1.2, lambda u: 300 * (3000 / 300) ** min(1, u / 0.7) if u < 0.7 else 3000 * (600 / 3000) ** ((u - 0.7) / 0.3), 1.2, 1)
sfx += place(dv * env(len(dv), 0.02, 0.35), 0.0, 1.0)
wh = sweep_noise(0.35, lambda u: 900 + 3200 * math.sin(math.pi * u), 0.9, 2); sfx += place(wh * env(len(wh), 0.2, 0.5), fr(42), 0.8)
for k, (a, b) in enumerate(S.SHOTS.values()):
    if a in (0, 42): continue
    sw = sweep_noise(0.22, lambda u: 1500 + 2500 * math.sin(math.pi * u), 0.9, 10 + k); sfx += place(sw * env(len(sw), 0.2, 0.5), max(0, fr(a) - 0.08), 0.5)
# piece set down: wooden tock
def mix2(a, b):
    m = max(len(a), len(b)); return np.pad(a, (0, m - len(a))) + np.pad(b, (0, m - len(b)))
tock = mix2(tone(820, 0.12, 4, 40, 1.5), sweep_noise(0.05, lambda u: 2500, 1.0, 3) * env(int(0.05 * SR), 0.01, 0.9) * 0.3)
sfx += place(tock, fr(F(0.93)), 0.9)
# applause during the clapping (claps of the king + a soft court applause)
c0, c1 = tw("loved") - 0.13, tw("game", end=True) + 0.25
clap = sweep_noise(0.06, lambda u: 1800, 1.6, 4) * env(int(0.06 * SR), 0.005, 0.85)
k = 0
while c0 + k / 3.2 < c1: sfx += place(clap, c0 + k / 3.2, 1.0); k += 1
rng = np.random.default_rng(5); crowd = np.zeros(n, np.float32)
for j in range(140):
    t0 = c0 + rng.uniform(0, c1 - c0 + 0.6); crowd += place(clap, t0, rng.uniform(0.15, 0.4))
sfx += crowd
# gold shimmer when the treasure appears ("any reward")
for j in range(18):
    sfx += place(tone(2400 + 300 * (j % 5), 0.25, 3, 14, 1.0), tw("any") + j * 0.035, 0.18)

# ------------------------------------------------------------ later scenes (only those inside the rendered range matter)
wn = S.wn; SH_ = S.SHOTS
tink = tone(3800, 0.09, 3, 30, 1.0)
for t0 in (wn("one", 7.42), wn("two", 9.7), wn("two", 9.7) + 0.05, wn("four", 10.7), wn("four", 10.7) + 0.04, wn("four", 10.7) + 0.08):
    sfx += place(tink, t0, 0.7)
for j in range(12): sfx += place(tink, wn("doubling", 11.7) - 0.2 + j * 0.035, 0.35)
# king's laugh: voiced 'ha ha ha' bursts
for j in range(5):
    m = int(0.16 * SR); t_ = np.arange(m) / SR
    n1 = sweep_noise(0.16, lambda u: 900, 1.5, 70 + j); n2 = sweep_noise(0.16, lambda u: 1200, 1.2, 80 + j); m = min(m, len(n1), len(n2)); t_ = t_[:m]
    hah = (sum(np.sin(2 * np.pi * 140 * k * t_) / k for k in range(1, 10)) * n1[:m] * 0.6 + n2[:m] * 0.4) * env(m, 0.02, 0.5)
    sfx += place(hah.astype(np.float32), fr(SH_["D1"][0]) + 0.1 + j * 0.2, 0.5)
# spoon clink, sack drag + thud
sfx += place(tone(2600, 0.25, 4, 12, 1.0), wn("spoonful", 17.24), 0.5)
drag = sweep_noise(fr(SH_["E2"][1]) - wn("big", 18.92), lambda u: 380, 1.6, 90); sfx += place(drag * env(len(drag), 0.1, 0.2), wn("big", 18.92), 0.5)
sfx += place(sweep_noise(0.3, lambda u: 110, 1.5, 91) * env(int(0.3 * SR), 0.01, 0.8), wn("sack", 19.12) + 0.1, 0.9)
# truck: reverse beeps, engine, avalanche of rice
for j in range(4): sfx += place(tone(1050, 0.22, 2, 1, 2.0) * env(int(0.22 * SR), 0.01, 0.1), fr(SH_["E3"][0]) + j * 0.45, 0.45)
eng = sweep_noise(fr(SH_["E3"][1] - SH_["E3"][0]), lambda u: 90 + 30 * u, 1.0, 92); sfx += place(eng * env(len(eng), 0.1, 0.1), fr(SH_["E3"][0]), 0.6)
av = sweep_noise(1.2, lambda u: 2500 - 1000 * u, 2.0, 93); sfx += place(av * env(len(av), 0.1, 0.3), wn("truck", 20.96) + 0.3, 0.8)
# flood rush, world whoosh
fl = sweep_noise(fr(SH_["F4"][0] - SH_["F2"][0]), lambda u: 600 + 1400 * u, 2.2, 94); sfx += place(fl * env(len(fl), 0.05, 0.3), fr(SH_["F2"][0]), 0.9)
# coins: clinks for the transformation and multiplication
clink = mix2(tone(5200, 0.12, 3, 25, 1.0), tone(7600, 0.08, 2, 40, 1.0) * 0.5)
rng2 = np.random.default_rng(9)
for j in range(24): sfx += place(clink, fr(SH_["G1"][0]) + 0.25 + j * 0.05 + rng2.uniform(0, 0.03), 0.3)
sfx += place(clink, wn("makes", 28.28) + 0.07, 0.8)
for t0 in (wn("that", 29.36), wn("money", 29.6), wn("makes", 29.82), wn("money", 30.04), wn("too", 30.24)):
    for j in range(6): sfx += place(clink, t0 + j * 0.03, 0.35)
# note drop into the jar, page flips, cha-ching
sfx += place(sweep_noise(0.15, lambda u: 900, 1.5, 95) * env(int(0.15 * SR), 0.01, 0.6), wn("dollars", 31.42), 0.6)
flip = sweep_noise(0.05, lambda u: 2200, 1.5, 96) * env(int(0.05 * SR), 0.05, 0.6)
for j in range(36): sfx += place(flip, fr(SH_["H2"][0]) - 0.05 + j * fr(SH_["H2"][1] - SH_["H2"][0] + 4) / 36, 0.45)
cha = np.concatenate([tone(1800, 0.08, 4, 20, 1.0), tone(2700, 0.5, 5, 6, 1.0)]).astype(np.float32); sfx += place(cha, wn("over", 34.54), 0.6)
# hourglass ticking
for j in range(int((S.NF / FPS - fr(SH_["I2"][0])) / 0.5)): sfx += place(tone(2000, 0.04, 2, 60, 1.0), fr(SH_["I2"][0]) + j * 0.5, 0.25)

# ------------------------------------------------------------ royal music bed (drone + plucked melody + hand drum)
bpm = 104; beat = 60 / bpm
def hz(note): return 440 * 2 ** ((note - 69) / 12)
music = np.zeros(n, np.float32)
drone = sum(np.sin(2 * np.pi * hz(nn) * tt * (1 + 0.0007 * k)) / (1 + k) for k, nn in enumerate((50, 57, 62, 69))) * 0.25
music += drone.astype(np.float32) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.25 * tt)).astype(np.float32)
scale = [62, 64, 66, 67, 69, 71, 73, 74]
mel = [0, 2, 4, 4, 5, 4, 2, 1, 2, 4, 7, 6, 4, 5, 4, 2, 0, 1, 2, 4, 2, 1, 0, 0]
t = 0.0; i = 0
while t < dur:
    ln = beat / 2 * (2 if i % 8 == 7 else 1)
    s_ = tone(hz(scale[mel[i % len(mel)]] + 12), ln * 1.6, 7, 5.0, 1.0) * 0.5
    music += place(s_, t, 1.0); t += ln; i += 1
dha = mix2(tone(95, 0.35, 3, 9, 1.5), 0.3 * sweep_noise(0.06, lambda u: 300, 1.0, 6) * env(int(0.06 * SR), 0.01, 0.9)).astype(np.float32)
na = mix2(sweep_noise(0.08, lambda u: 3200, 0.8, 7) * env(int(0.08 * SR), 0.005, 0.9) * 0.5, tone(640, 0.08, 2, 30, 1)).astype(np.float32)
pattern = [(0, dha, 1.0), (0.5, na, 0.6), (1.0, na, 0.5), (1.5, dha, 0.8), (2.0, dha, 0.9), (2.5, na, 0.6), (3.0, na, 0.7), (3.5, na, 0.4)]
for bar in range(int(dur / (4 * beat)) + 1):
    for off, s_, g in pattern:
        music += place(s_, (bar * 4 + off) * beat, g * 0.9)
music /= np.abs(music).max() + 1e-6


def follow(x, att=0.005, rel=0.12):
    a1 = math.exp(-1 / (att * SR)); a2 = math.exp(-1 / (rel * SR)); e = np.empty_like(x); acc = 0.0; ax = np.abs(x)
    for i_ in range(len(x)):
        c = a1 if ax[i_] > acc else a2; acc = c * acc + (1 - c) * ax[i_]; e[i_] = acc
    return e


venv = follow(voice); thr = 0.05
gain = np.where(venv > thr, (thr * (venv / thr) ** (1 / 3.0)) / np.maximum(venv, 1e-9), 1.0).astype(np.float32)
voice_c = voice * gain * 2.0
duck = 1.0 - 0.6 * np.clip(follow(voice, 0.01, 0.35) / 0.03, 0, 1).astype(np.float32)
mix = voice_c + (sfx * 0.30 + music * 0.16) * duck
mix *= np.clip((dur - tt) / 0.4, 0, 1)
mix /= max(1.0, np.abs(mix).max() / 0.97)
with wave.open(f"{RD}/mix.wav", "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((mix * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{RD}/comp/%04d.png", "-i", f"{RD}/mix.wav",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
                "-af", "loudnorm=I=-14:TP=-1.0:LRA=9", "-ar", "44100", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT], check=True)
print("WROTE", OUT)
