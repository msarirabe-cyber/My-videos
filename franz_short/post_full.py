"""Full video post: overlays (word-timed captions, pop-ups, arrows, permit, height line, film look, white flash),
synthesized sound design under the voice, upscale and encode.
usage: post_full.py <quality dir (full/final)> <out.mp4> [--no-upscale]"""
import sys, os, json, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
sys.path.insert(0, "/home/user/franz_work")
import lib_shot as S

RD, OUT = sys.argv[1], sys.argv[2]
FPS = 30; SR = 44100; NF = S.NF; W_, H_ = 1080, 1920
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
os.makedirs(f"{RD}/comp", exist_ok=True)
DATA = {}
for fn in os.listdir(f"{RD}/data"):
    if fn.endswith(".json") and not fn.startswith("check_"):
        DATA.update({int(k): v for k, v in json.load(open(f"{RD}/data/{fn}")).items()})
W = [dict(w) for w in S.WORDS]
for w in W:
    if w["w"].strip(".,!?") == "Reichel": w["w"] = w["w"].replace("Reichel", "Reichelt")
F = S.F; tw = S.tw

# ------------------------------------------------------------ captions: 2-3 words, appearing word by word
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
        g_end = min(g_end, g[-1]["e"] + 0.2)
        if g[0]["s"] <= t < g_end: return [(w["w"].upper(), t >= w["s"]) for w in g]
    return None

# ------------------------------------------------------------ pop-ups
def imp(k):
    d = DATA.get(S.SHOTS["C"][0] + 10, {}).get("imp") or [369, 398]
    return d[k]
POPS = [
    dict(text="IDIOT", f0=F(tw("idiot")), f1=F(2.2), col=(255, 214, 0), pos=(0.5, 0.18), size=118, arrow="head"),
    dict(text="DIED", f0=F(tw("died")), f1=S.SHOTS["A"][1], col=(235, 40, 40), pos=(0.5, 0.2), size=150),
    dict(text="1912", f0=F(tw("1912")), f1=S.SHOTS["B1"][1], col=(255, 255, 255), pos=(0.5, 0.22), size=170, box=(20, 20, 20)),
    dict(text="FRANZ REICHELT", f0=F(tw("franz")), f1=S.SHOTS["B2"][1], col=(255, 255, 255), pos=(0.5, 0.16), size=86, box=(150, 25, 25), arrow="FranzN"),
    dict(text="PARACHUTE SUIT", f0=F(tw("parachute")), f1=S.SHOTS["B3"][1], col=(255, 214, 0), pos=(0.5, 0.15), size=92),
    dict(text="CRASH!", f0=0, f1=0, col=(255, 120, 20), pos=(0.5, 0.3), size=160, key="crash1"),
    dict(text="CRASH!", f0=0, f1=0, col=(255, 60, 20), pos=(0.5, 0.36), size=170, key="crash2"),
    dict(text="NOT HIGH ENOUGH", f0=F(tw("high")) - 2, f1=S.SHOTS["D"][1], col=(255, 214, 0), pos=(0.5, 0.17), size=84),
    dict(text="APPROVED", f0=F(tw("permission")), f1=S.SHOTS["E1"][1], col=(200, 20, 20), pos=(0.5, 0.42), size=120, permit=True),
    dict(text="DUMMY ✓", f0=F(tw("dummy")), f1=S.SHOTS["E2"][1], col=(90, 230, 90), pos=(0.5, 0.2), size=120, arrow="dummy"),
    dict(text="WAIT...", f0=F(tw("showed")), f1=S.SHOTS["F"][0] + 30, col=(255, 255, 255), pos=(0.5, 0.2), size=140, box=(20, 20, 20)),
    dict(text="FAIL", f0=F(tw("wrapped")), f1=S.SHOTS["I1"][1], col=(235, 40, 40), pos=(0.5, 0.2), size=170, box=(255, 255, 255)),
    dict(text="6 INCHES", f0=F(tw("6")), f1=S.SHOTS["J2"][1], col=(255, 255, 255), pos=(0.5, 0.2), size=130, box=(20, 20, 20)),
    dict(text="“GENIUS”", f0=F(tw("genius")), f1=F(tw("instantly")) + 4, col=(255, 214, 0), pos=(0.5, 0.2), size=150),
    dict(text="RIP 1912", f0=F(tw("instantly")) + 4, f1=NF, col=(255, 255, 255), pos=(0.5, 0.22), size=150, box=(30, 30, 30)),
]
for p in POPS:
    if p.get("key") == "crash1": p["f0"] = imp(0); p["f1"] = imp(0) + 24
    if p.get("key") == "crash2": p["f0"] = imp(1); p["f1"] = min(S.SHOTS["C"][1], imp(1) + 24)

def pop_scale(k):
    if k < 0: return 0
    if k < 4: return 1.25 * (k + 1) / 4
    if k < 8: return 1.25 - 0.25 * (k - 3) / 4
    return 1.0

def text_img(text, size, fill, stroke=10, box=None):
    f = ImageFont.truetype(FONT, size)
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = d0.textbbox((0, 0), text, font=f, stroke_width=stroke)
    tw_, th_ = bb[2] - bb[0], bb[3] - bb[1]
    im = Image.new("RGBA", (tw_ + 80, th_ + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ox, oy = 40 - bb[0], 30 - bb[1]
    if box: d.rounded_rectangle((ox + bb[0] - 24, oy + bb[1] - 14, ox + bb[2] + 24, oy + bb[3] + 14), radius=18, fill=(*box, 235))
    d.text((ox, oy), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    return im

def paste_center(img, im, cx, cy):
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def arrow(d, a, b, col, width=10):
    d.line([a, b], fill=(0, 0, 0), width=width + 8); d.line([a, b], fill=col, width=width)
    ang = math.atan2(b[1] - a[1], b[0] - a[0]); L = 36
    p1 = (b[0] - L * math.cos(ang - 0.45), b[1] - L * math.sin(ang - 0.45)); p2 = (b[0] - L * math.cos(ang + 0.45), b[1] - L * math.sin(ang + 0.45))
    d.polygon([b, p1, p2], fill=col, outline=(0, 0, 0))

def permit_img(scale):
    """A 1912 stamped permit: paper with lines of text and a red APPROVED stamp."""
    w, h = int(560 * scale), int(700 * scale)
    if w < 10: return None
    im = Image.new("RGBA", (w, h), (236, 226, 196, 255)); d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", max(8, int(34 * scale)))
    f2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", max(6, int(20 * scale)))
    d.text((int(40 * scale), int(36 * scale)), "PRÉFECTURE DE POLICE", font=f1, fill=(40, 30, 20))
    d.text((int(40 * scale), int(90 * scale)), "AUTORISATION — Tour Eiffel", font=f2, fill=(40, 30, 20))
    for k in range(9):
        y = int((150 + k * 42) * scale); d.line((int(40 * scale), y, int((520 - (k % 3) * 60) * scale), y), fill=(120, 105, 80), width=max(1, int(3 * scale)))
    st = text_img("APPROVED", max(10, int(96 * scale)), (200, 20, 20, 235), stroke=0)
    st = st.rotate(-14, expand=True, resample=Image.BICUBIC)
    im.alpha_composite(st, (int(w / 2 - st.width / 2), int(h * 0.62 - st.height / 2)))
    d.rectangle((0, 0, w - 1, h - 1), outline=(90, 70, 40), width=max(1, int(4 * scale)))
    return im

def film_look(img, f):
    """Old film through the camera's lens: sepia, grain, flicker, vignette, scratches, round gate."""
    rgb = img.convert("L"); rgb = ImageOps.colorize(rgb, (25, 18, 10), (245, 225, 190)).convert("RGBA")
    a = np.array(rgb).astype(np.float32)
    rng = np.random.default_rng(f); a[..., :3] += rng.normal(0, 18, a[..., :3].shape)
    a[..., :3] *= 0.9 + 0.12 * math.sin(f * 2.3)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]; cx, cy = a.shape[1] / 2, a.shape[0] / 2
    r = np.sqrt(((xx - cx) / (a.shape[1] * 0.55)) ** 2 + ((yy - cy) / (a.shape[0] * 0.48)) ** 2)
    a[..., :3] *= np.clip(1.25 - r * r, 0, 1)[..., None]
    for k in range(2):
        x = int((math.sin(f * 0.7 + k * 3) * 0.4 + 0.5) * a.shape[1]); a[:, x:x + 2, :3] *= 1.4
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")

GH = S.SHOTS["G1"]; I2 = S.SHOTS["I2"]; I3 = S.SHOTS["I3"]
for f in range(NF):
    src = f"{RD}/frames/{f:04d}.png"
    img = Image.open(src).convert("RGBA").resize((W_, H_), Image.LANCZOS)
    dd = DATA.get(f, {}); t = f / FPS
    if dd.get("film"): img = film_look(img, f)
    if I2[0] <= f < I2[1] and "line_top" in dd:            # height line from the platform to the ground
        a = (dd["line_top"][0] * W_, (1 - dd["line_top"][1]) * H_); b = (dd["line_bot"][0] * W_, (1 - dd["line_bot"][1]) * H_)
        k = min(1.0, (f - I2[0]) / 10.0); b2 = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
        dr = ImageDraw.Draw(img)
        for p_ in (a, b2): dr.line((p_[0] - 34, p_[1], p_[0] + 34, p_[1]), fill=(255, 214, 0, 255), width=8)
        dr.line((a, b2), fill=(0, 0, 0, 255), width=16); dr.line((a, b2), fill=(255, 214, 0, 255), width=8)
        if k >= 1:
            lab = text_img("187 FT", 120, (255, 214, 0, 255))
            paste_center(img, lab, (a[0] + b[0]) / 2 + 210, (a[1] + b[1]) / 2)
    for p in POPS:
        if not (p["f0"] <= f < p["f1"]): continue
        s = pop_scale(f - p["f0"]); cx, cy = p["pos"][0] * W_, p["pos"][1] * H_
        if p.get("permit"):
            pm = permit_img(0.85 * s)
            if pm: paste_center(img, pm.rotate(4, expand=True, resample=Image.BICUBIC), cx, cy)
            continue
        if s <= 0: continue
        im = text_img(p["text"], max(8, int(p["size"] * s)), p["col"] + (255,), box=p.get("box"))
        wob = 4 * math.sin((f - p["f0"]) * 0.5) if f - p["f0"] > 8 else 0
        paste_center(img, im.rotate(wob, expand=True, resample=Image.BICUBIC) if wob else im, cx, cy)
        if p.get("arrow") and s >= 1.0:
            tgt = dd.get(p["arrow"])
            if tgt and 0 < tgt[0] < 1 and 0 < tgt[1] < 1 and tgt[2] > 0:
                hx, hy = tgt[0] * W_, (1 - tgt[1]) * H_; a = (cx, cy + p["size"] * 0.6); v = (hx - a[0], hy - a[1]); L = math.hypot(*v)
                if L > 140: arrow(ImageDraw.Draw(img), a, (hx - v[0] / L * 70, hy - v[1] / L * 70), p["col"] + (255,))
    cap = caption_at(t)
    if cap:
        fnt = ImageFont.truetype(FONT, 92); d = ImageDraw.Draw(img)
        full = " ".join(w for w, on in cap); bb = d.textbbox((0, 0), full, font=fnt, stroke_width=9)
        x = (W_ - (bb[2] - bb[0])) / 2; y = H_ * 0.70
        for w, on in cap:
            if on: d.text((x, y), w, font=fnt, fill=(255, 255, 255, 255), stroke_width=9, stroke_fill=(0, 0, 0))
            x += d.textbbox((0, 0), w + " ", font=fnt, stroke_width=9)[2]
    if I3[1] - 6 <= f < I3[1]:                            # white flash cut before the impact
        k = (f - (I3[1] - 6) + 1) / 6.0
        img = Image.blend(img, Image.new("RGBA", img.size, (255, 255, 255, 255)), min(1.0, k * k))
    if I3[1] <= f < I3[1] + 3:
        img = Image.blend(img, Image.new("RGBA", img.size, (255, 255, 255, 255)), 1 - (f - I3[1] + 1) / 4)
    img.convert("RGB").save(f"{RD}/comp/{f:04d}.png")
    if f % 100 == 0: print("COMP", f, flush=True)

# ------------------------------------------------------------ sound design (synthesized), voice loudest
dur = NF / FPS; n = int(dur * SR); rng = np.random.default_rng(3); tt = np.arange(n) / SR
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "/home/user/franz_work/assets/franz_voice.mp3", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                     capture_output=True).stdout
voice = np.frombuffer(raw, np.float32).copy()[int(S.LEAD * SR):]
voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]; voice[:132] *= np.linspace(0, 1, 132)

def sweep_noise(sec, f_path, bw_oct=1.0, seed=0):
    m = int(sec * SR); r = np.random.default_rng(seed); x = r.standard_normal(m + 4096).astype(np.float32)
    hop = 512; win = np.hanning(2048).astype(np.float32); y = np.zeros(m + 4096, np.float32); freqs = np.fft.rfftfreq(2048, 1 / SR)
    for st in range(0, m, hop):
        fc = f_path(st / m); mask = np.exp(-0.5 * (np.log2(np.maximum(freqs, 1) / fc) / (bw_oct / 2)) ** 2)
        y[st:st + 2048] += np.fft.irfft(np.fft.rfft(x[st:st + 2048] * win) * mask, 2048).astype(np.float32) * win
    y = y[:m]; return y / (np.abs(y).max() + 1e-6)
def env(m, a, r): t_ = np.linspace(0, 1, m); return (np.minimum(1, t_ / max(a, 1e-3)) * np.minimum(1, (1 - t_) / max(r, 1e-3))).clip(0).astype(np.float32)
def place(sig, t0, g):
    o = np.zeros(n, np.float32); i0 = int(t0 * SR); m = max(0, min(len(sig), n - i0)); o[i0:i0 + m] = sig[:m] * g; return o
def fr(f): return f / FPS
def band(t0, t1): return ((tt >= t0) & (tt < t1)).astype(np.float32)

sfx = np.zeros(n, np.float32)
# A: dive whoosh, whips, wind at the top
dv = sweep_noise(0.62, lambda u: 300 * (3500 / 300) ** min(1, u / 0.65) if u < 0.65 else 3500 * (700 / 3500) ** ((u - 0.65) / 0.35), 1.2, 1)
sfx += place(dv * env(len(dv), 0.04, 0.35), 0.0, 1.0)
for k, f0 in enumerate([12, S.SHOTS["A"][1], S.SHOTS["B1"][1], S.SHOTS["B3"][0], S.SHOTS["C"][0], S.SHOTS["E2"][0], S.SHOTS["F"][0] + 22,
                        S.SHOTS["G1"][0], S.SHOTS["I1"][0], S.SHOTS["J1"][0], S.SHOTS["K"][0]]):
    wp = sweep_noise(0.28, lambda u: 1000 + 3500 * math.sin(math.pi * u), 0.9, 10 + k)
    sfx += place(wp * env(len(wp), 0.2, 0.5), max(0, fr(f0) - 0.08), 0.7)
wind = sweep_noise(dur, lambda u: 650 + 250 * math.sin(u * 40) + 150 * math.sin(u * 17), 1.6, 4)
whistle = sweep_noise(dur, lambda u: 1100 + 180 * math.sin(u * 25), 0.12, 5)
gust = (0.65 + 0.35 * np.sin(2 * np.pi * 0.7 * tt) * np.sin(2 * np.pi * 0.23 * tt + 1)).astype(np.float32)
top = band(0, fr(S.SHOTS["A"][1])) + band(fr(S.SHOTS["G1"][0]), fr(S.SHOTS["I1"][0])) + band(fr(S.SHOTS["I3"][0]), fr(S.SHOTS["I3"][1])) + band(fr(S.SHOTS["K"][0]), dur)
sfx += (wind * 0.45 + whistle * 0.12) * gust * np.convolve(top, np.ones(2000) / 2000, mode="same").astype(np.float32)
# B2: sewing machine (needle clatter ~8/s + treadle thump + motor whirr)
b0, b1 = fr(S.SHOTS["B2"][0]), fr(S.SHOTS["B2"][1])
click = sweep_noise(0.025, lambda u: 3000, 1.0, 7) * env(int(0.025 * SR), 0.05, 0.6)
for k in range(int((b1 - b0) * 8)): sfx += place(click, b0 + k / 8, 0.55)
thump = sweep_noise(0.08, lambda u: 160, 1.0, 8) * env(int(0.08 * SR), 0.1, 0.8)
for k in range(int((b1 - b0) * 1.6)): sfx += place(thump, b0 + k / 1.6, 0.5)
# C: dummy crashes (thud + wooden crack + scatter)
for k, fi in enumerate((imp(0), imp(1))):
    th = sweep_noise(0.25, lambda u: 120 + 80 * (1 - u), 1.5, 20 + k) * env(int(0.25 * SR), 0.02, 0.9)
    cr = sweep_noise(0.18, lambda u: 2500, 2.0, 30 + k) * env(int(0.18 * SR), 0.01, 0.9)
    sfx += place(th, fr(fi), 1.0) + place(cr, fr(fi) + 0.01, 0.8)
    for j in range(5): sfx += place(click, fr(fi) + 0.08 + j * 0.06, 0.4)
# E1: stamp thunk
st = sweep_noise(0.16, lambda u: 220, 1.4, 40) * env(int(0.16 * SR), 0.01, 0.9); sfx += place(st, fr(F(tw("permission"))) + 0.12, 1.0)
# G1: film camera clicking (~18 clicks/s while cranking)
g0, g1 = fr(S.SHOTS["G1"][0]), fr(S.SHOTS["G2"][0] + 10)
for k in range(int((g1 - g0) * 18)): sfx += place(click, g0 + k / 18, 0.45)
# H, I: fluttering cloth + rushing wind
h0, h1 = fr(S.SHOTS["H"][0] + 20), fr(S.SHOTS["I3"][1])
flut = sweep_noise(h1 - h0, lambda u: 500 + 200 * u, 1.5, 50) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 14 * np.arange(int((h1 - h0) * SR)) / SR))).astype(np.float32)
rush = sweep_noise(h1 - h0, lambda u: 900 + 900 * u, 2.0, 51)
sfx += place(flut * env(len(flut), 0.05, 0.02) * 0.5 + rush * env(len(rush), 0.1, 0.02) * 0.6, h0, 1.0)
# J: crowd gasp (breathy 'haaa' formants) right after the cut
j0 = fr(S.SHOTS["J1"][0]) + 0.1
gasp = sum(sweep_noise(0.9, lambda u, fc=fc: fc * (1 + 0.1 * u), 0.35, 60 + i) for i, fc in enumerate((700, 1150, 2600))) / 3
sfx += place(gasp * env(len(gasp), 0.08, 0.6), j0, 1.2)
# K: sad trombone after 'genius' (wah wah wah waaah)
def tromb(freq, sec, vib=0.0):
    m = int(sec * SR); t_ = np.arange(m) / SR
    ph = 2 * np.pi * np.cumsum(freq * (1 + vib * np.sin(2 * np.pi * 6 * t_))) / SR
    y = sum(np.sin(k * ph) / k ** 0.9 for k in range(1, 9)) * env(m, 0.06, 0.25)
    return y.astype(np.float32)
k0 = fr(F(tw("genius", end=True))) + 0.15
for i, (fq, ln) in enumerate(((311, 0.38), (294, 0.38), (277, 0.38))): sfx += place(tromb(fq, ln), k0 + i * 0.42, 0.25)
sfx += place(tromb(262, 1.3, vib=0.025), k0 + 1.26, 0.25)

# light old-timey musette accordion waltz under everything
beat = 60 / 150
def reed(freq, sec, vol):
    m = int(sec * SR); t_ = np.arange(m) / SR; y = np.zeros(m)
    for det in (0.0, +2.6, -1.9):
        ph = 2 * np.pi * (freq * (1 + det / 440)) * t_ + 0.004 * np.sin(2 * np.pi * 5.5 * t_)
        y += sum(np.sin(k * ph) / k ** 1.3 for k in range(1, 7))
    return (y * env(m, 0.03, 0.08) * vol / 3).astype(np.float32)
def hz(note): return 440 * 2 ** ((note - 69) / 12)
mel = [74, 78, 81, 78, 76, 74, 73, 76, 79, 76, 74, 73, 74, 78, 81, 86, 85, 83, 81, 79, 78, 76, 74, 74]
bass = [50, 45, 50, 45, 45, 50, 45, 50]
music = np.zeros(n, np.float32); t = 0.0; i = 0
while t < dur:
    ln = beat * (2 if i % 6 == 5 else 1); s_ = reed(hz(mel[i % len(mel)]), ln * 0.95, 0.5); a = int(t * SR); music[a:a + len(s_)] += s_[:max(0, n - a)]
    t += ln; i += 1
for bar in range(int(dur / (3 * beat)) + 1):
    b = bass[bar % len(bass)]
    for k, (nn, v) in enumerate(((b, 0.6), (b + 16, 0.35), (b + 19, 0.35))):
        t0 = (bar * 3 + k) * beat
        if t0 >= dur: break
        s_ = reed(hz(nn), beat * 0.6, v); a = int(t0 * SR); music[a:a + len(s_)] += s_[:max(0, n - a)]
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
mix = voice_c + (sfx * 0.32 + music * 0.17) * duck
mix *= np.clip((dur - tt) / 0.4, 0, 1)
mix /= max(1.0, np.abs(mix).max() / 0.97)
with wave.open(f"{RD}/mix.wav", "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((mix * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{RD}/comp/%04d.png", "-i", f"{RD}/mix.wav",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
                "-af", "loudnorm=I=-14:TP=-1.0:LRA=9", "-ar", "44100", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT], check=True)
print("WROTE", OUT)
