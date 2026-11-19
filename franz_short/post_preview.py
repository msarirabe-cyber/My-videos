"""Overlays (word-timed captions, pop-ups, arrow) + synthesized sound + encode.
usage: post_preview.py <render_dir> <out.mp4> [n_frames]"""
import sys, os, json, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RD, OUTMP4 = sys.argv[1], sys.argv[2]
NF = int(sys.argv[3]) if len(sys.argv) > 3 else 180
FPS = 30; SR = 44100
W = json.load(open("/home/user/franz_work/words.json"))["words"]
FIX = {"Reichel": "Reichelt"}            # Whisper spelling fixes for the captions
for w in W:
    core = w["w"].strip(".,!?")
    if core in FIX: w["w"] = w["w"].replace(core, FIX[core])
PROJ = json.load(open(f"{RD}/proj.json"))
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
os.makedirs(f"{RD}/comp", exist_ok=True)

# ------------------------------------------------------------ captions: 2-3 words per group, words appear as spoken
GROUPS = []
cur = []
for i, w in enumerate(W):
    cur.append(w)
    ends = w["w"][-1] in ".!?,"
    nxt = W[i + 1] if i + 1 < len(W) else None
    nxt_ends = nxt is not None and nxt["w"][-1] in ".!?," and nxt["s"] - w["e"] < 0.35
    if ends or (len(cur) == 2 and not nxt_ends) or len(cur) == 3:
        GROUPS.append(cur); cur = []
if cur: GROUPS.append(cur)

def caption_at(t):
    for gi, g in enumerate(GROUPS):
        g_end = GROUPS[gi + 1][0]["s"] if gi + 1 < len(GROUPS) else g[-1]["e"] + 0.6
        g_end = min(g_end, g[-1]["e"] + 0.2)
        if g[0]["s"] <= t < g_end:
            return [(w["w"].upper(), t >= w["s"]) for w in g]
    return None

# ------------------------------------------------------------ pop-ups (frame windows from Whisper times)
def F(t): return int(round(t * FPS))
def wt(word, n=0):
    hits = [w for w in W if w["w"].lower().strip(".,!?") == word]
    return hits[n]["s"]
POPS = [
    dict(text="IDIOT", f0=F(wt("idiot")), f1=F(2.2), col=(255, 214, 0), arrow=True, pos=(0.5, 0.20), size=118),
    dict(text="DIED", f0=F(wt("died")), f1=F(3.65), col=(235, 40, 40), arrow=False, pos=(0.5, 0.22), size=150),
    dict(text="1912", f0=F(wt("1912")), f1=NF, col=(255, 255, 255), arrow=False, pos=(0.5, 0.24), size=170, box=(20, 20, 20)),
]

def pop_scale(k):        # overshoot pop: 0 -> 1.25 -> 1.0 over ~7 frames
    if k < 0: return 0
    if k < 4: return 1.25 * (k + 1) / 4
    if k < 8: return 1.25 - 0.25 * (k - 3) / 4
    return 1.0

def draw_text_center(img, text, cx, cy, size, fill, stroke=8, box=None, rot=0):
    f = ImageFont.truetype(FONT, size)
    tmp = Image.new("RGBA", (int(size * len(text) * 0.9) + 80, int(size * 1.6)), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    bb = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    ox, oy = (tmp.width - tw) // 2 - bb[0], (tmp.height - th) // 2 - bb[1]
    if box:
        d.rounded_rectangle((ox + bb[0] - 22, oy + bb[1] - 14, ox + bb[2] + 22, oy + bb[3] + 14), radius=18, fill=(*box, 235))
    d.text((ox, oy), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    if rot: tmp = tmp.rotate(rot, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(tmp, (int(cx - tmp.width / 2), int(cy - tmp.height / 2)))
    return tw, th

def arrow(d, a, b, col, width=10):
    d.line([a, b], fill=(0, 0, 0), width=width + 8); d.line([a, b], fill=col, width=width)
    ang = math.atan2(b[1] - a[1], b[0] - a[0]); L = 34
    p1 = (b[0] - L * math.cos(ang - 0.45), b[1] - L * math.sin(ang - 0.45))
    p2 = (b[0] - L * math.cos(ang + 0.45), b[1] - L * math.sin(ang + 0.45))
    d.polygon([b, p1, p2], fill=col, outline=(0, 0, 0))

for f in range(NF):
    src = f"{RD}/frames/{f:04d}.png"
    img = Image.open(src).convert("RGBA").resize((1080, 1920), Image.LANCZOS)
    Wd, Ht = img.size; t = f / FPS
    for p in POPS:
        if p["f0"] <= f < p["f1"]:
            s = pop_scale(f - p["f0"])
            cx, cy = p["pos"][0] * Wd, p["pos"][1] * Ht
            wob = 4 * math.sin((f - p["f0"]) * 0.5) if f - p["f0"] > 8 else 0
            draw_text_center(img, p["text"], cx, cy, max(1, int(p["size"] * s)), p["col"] + (255,), stroke=10, box=p.get("box"), rot=wob)
            if p.get("arrow") and s >= 1.0:
                pr = PROJ.get(str(f))
                if pr and 0 < pr["head"][0] < 1 and 0 < pr["head"][1] < 1 and pr["head"][2] > 0:
                    hx, hy = pr["head"][0] * Wd, (1 - pr["head"][1]) * Ht
                    a = (cx, cy + p["size"] * 0.6); v = (hx - a[0], hy - a[1]); L = math.hypot(*v)
                    b = (hx - v[0] / L * 70, hy - v[1] / L * 70) if L > 120 else (hx, hy - 60)
                    arrow(ImageDraw.Draw(img), a, b, p["col"] + (255,))
    cap = caption_at(t)
    if cap:
        f_ = ImageFont.truetype(FONT, 92); d = ImageDraw.Draw(img)
        words = [w for w, on in cap]; full = " ".join(words)
        bb = d.textbbox((0, 0), full, font=f_, stroke_width=9); x = (Wd - (bb[2] - bb[0])) / 2; y = Ht * 0.70
        for w, on in cap:
            if on: d.text((x, y), w, font=f_, fill=(255, 255, 255, 255), stroke_width=9, stroke_fill=(0, 0, 0))
            x += d.textbbox((0, 0), w + " ", font=f_, stroke_width=9)[2]
    img.convert("RGB").save(f"{RD}/comp/{f:04d}.png")

# ------------------------------------------------------------ sound (synthesized; voice loudest)
dur = NF / FPS; n = int(dur * SR); rng = np.random.default_rng(3)
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "/home/user/franz_work/assets/franz_voice.mp3", "-t", str(dur), "-ac", "1", "-ar", str(SR),
                      "-f", "f32le", "-"], capture_output=True).stdout
voice = np.frombuffer(raw, np.float32).copy(); voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]

def lp(x, a):   # one-pole low-pass
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc += a * (x[i] - acc); y[i] = acc
    return y

def band_noise(sec, a_lo, a_hi):
    m = int(sec * SR); x = rng.standard_normal(m).astype(np.float32)
    return lp(x, a_hi) - lp(x, a_lo)

def whoosh(t0, sec, gain):
    m = int(sec * SR); x = rng.standard_normal(m).astype(np.float32)
    # sweep: filter opens then closes
    env = np.sin(np.linspace(0, math.pi, m)) ** 1.5
    a = 0.02 + 0.25 * np.sin(np.linspace(0, math.pi, m))
    y = np.empty(m, np.float32); acc = 0.0
    for i in range(m): acc += a[i] * (x[i] - acc); y[i] = acc
    out = np.zeros(n, np.float32); i0 = int(t0 * SR); out[i0:i0 + m] = (y * env * gain)[: max(0, min(m, n - i0))]
    return out

sfx = np.zeros(n, np.float32)
sfx += whoosh(0.0, 0.55, 0.9)                   # the dive
sfx += whoosh(0.38, 0.25, 0.5)                  # whip onto Franz
sfx += whoosh(3.6, 0.35, 0.8)                   # whip-pan into Paris
wind = band_noise(dur, 0.002, 0.03); wind = wind / (np.abs(wind).max() + 1e-6)
gust = 0.6 + 0.4 * np.sin(np.linspace(0, dur * 2.1, n)) * np.sin(np.linspace(0, dur * 0.7, n))
tt = np.arange(n) / SR
wind_env = np.clip((3.75 - tt) / 0.2, 0, 1)    # wind at the top of the tower (scene A)
sfx += wind * gust * wind_env * 0.22
rush = band_noise(dur, 0.01, 0.2); rush = rush / (np.abs(rush).max() + 1e-6)
rush_env = np.clip((tt - 2.5) / 0.6, 0, 1) * np.clip((3.65 - tt) / 0.05, 0, 1)
sfx += rush * rush_env * 0.35                   # rushing air as he falls

# light, playful musette accordion waltz (D major, 3/4, 150 bpm)
beat = 60 / 150
def reed(freq, sec, vol):
    m = int(sec * SR); t_ = np.arange(m) / SR; y = np.zeros(m)
    for det in (0.0, +2.6, -1.9):              # musette: three slightly detuned reeds
        ph = 2 * np.pi * (freq * (1 + det / 440)) * t_ + 0.004 * np.sin(2 * np.pi * 5.5 * t_)
        y += sum(np.sin(k * ph) / k ** 1.3 for k in range(1, 7))
    env = np.minimum(1, t_ / 0.02) * np.minimum(1, (sec - t_) / 0.05).clip(0)
    return (y * env * vol / 3).astype(np.float32)
def hz(note): return 440 * 2 ** ((note - 69) / 12)
mel = [74, 78, 81, 78, 76, 74, 73, 76, 79, 76, 74, 73, 74, 78, 81, 86, 85, 83, 81, 79, 78, 76, 74, 74]
bass = [50, 45, 50, 45, 45, 50, 45, 50]
music = np.zeros(n, np.float32)
t = 0.0; i = 0
while t < dur:
    note = mel[i % len(mel)]; ln = beat * (2 if i % 6 == 5 else 1)
    s = reed(hz(note), ln * 0.95, 0.5); a = int(t * SR); music[a:a + len(s)] += s[: max(0, n - a)]
    t += ln; i += 1
for bar in range(int(dur / (3 * beat)) + 1):
    b = bass[bar % len(bass)]
    for k, (nn, v) in enumerate(((b, 0.6), (b + 16, 0.35), (b + 19, 0.35))):
        tt0 = (bar * 3 + k) * beat
        if tt0 >= dur: break
        s = reed(hz(nn), beat * 0.6, v); a = int(tt0 * SR); music[a:a + len(s)] += s[: max(0, n - a)]
music = music / (np.abs(music).max() + 1e-6)

mix = voice * 1.0 + sfx * 0.55 + music * 0.12
fade = np.clip((dur - tt) / 0.15, 0, 1); mix *= fade
mix = mix / max(1.0, np.abs(mix).max() / 0.97)
with wave.open(f"{RD}/mix.wav", "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((mix * 32767).astype(np.int16).tobytes())

subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{RD}/comp/%04d.png", "-i", f"{RD}/mix.wav",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
                "-shortest", "-movflags", "+faststart", OUTMP4], check=True)
print("WROTE", OUTMP4)
