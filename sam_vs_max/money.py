import math, sys, os, random, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
VW, VH, SS, FPS = 720, 1280, 2, 30
DUR = 49.24
def S(v): return v * SS
def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def eout(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def back(x):                                   # pop with a little overshoot
    x = max(0, min(1, x)); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
FB = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"; FSB = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
if not os.path.exists(FSB): FSB = "/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf"
_fc = {}
def font(p, sz):
    k = (p, max(1, int(sz)))
    if k not in _fc: _fc[k] = ImageFont.truetype(p, k[1])
    return _fc[k]
INK = (40, 32, 30); YEL = (255, 200, 40); GREEN_M = (70, 160, 90)

# ---------------- background ----------------
def make_bg():
    im = Image.new("RGB", (S(VW), S(VH)))
    a = np.zeros((S(VH), S(VW), 3), np.float32); t = np.linspace(0, 1, S(VH))[:, None]
    a[:] = (np.array([252, 243, 226]) * (1 - t) + np.array([246, 226, 196]) * t)[:, None, :]
    im = Image.fromarray(a.astype(np.uint8)); d = ImageDraw.Draw(im)
    pts = [(0, S(760))] + [(S(x), S(742 - 26 * math.sin(x / 120) - 12 * math.sin(x / 47))) for x in range(0, VW + 20, 20)] + [(S(VW), S(1000)), (0, S(1000))]
    d.polygon(pts, fill=(150, 196, 110))
    pts = [(0, S(800))] + [(S(x), S(790 - 16 * math.sin(x / 90 + 1.3))) for x in range(0, VW + 20, 20)] + [(S(VW), S(1000)), (0, S(1000))]
    d.polygon(pts, fill=(124, 178, 92))
    rnd = random.Random(3)
    for _ in range(60):
        x, y = rnd.uniform(0, VW), rnd.uniform(810, 990); d.line([(S(x), S(y)), (S(x + 3), S(y - 9))], fill=(104, 160, 76), width=S(2))
    d.rectangle([0, S(1000), S(VW), S(VH)], fill=(54, 38, 30))
    return im
BG = make_bg()

# ---------------- original flat characters ----------------
def person(d, x, y, shirt, hair_col, curly=False, mood="smile", old=False, arm=0.0, lying=0.0, look=0, sunglasses=False):
    """x,y = feet centre. arm: 0 rest .. 1 reaching forward"""
    skin = (240, 196, 160); pants = (60, 62, 80)
    hc = (x, y - 250); hr = 52
    def E(c, rx, ry, col, w=0, ol=INK): d.ellipse([S(c[0] - rx), S(c[1] - ry), S(c[0] + rx), S(c[1] + ry)], fill=col, outline=ol, width=S(w) if w else 0)
    def R(b, col, rad=12, w=3): d.rounded_rectangle([S(b[0]), S(b[1]), S(b[2]), S(b[3])], radius=S(rad), fill=col, outline=INK, width=S(w))
    # legs + shoes
    R((x - 34, y - 92, x - 6, y - 8), pants, 8); R((x + 6, y - 92, x + 34, y - 8), pants, 8)
    R((x - 44, y - 18, x - 2, y + 2), (50, 40, 36), 8); R((x + 2, y - 18, x + 44, y + 2), (50, 40, 36), 8)
    # arms
    for sgn in (-1, 1):
        ang = math.radians(12 + (70 * arm if sgn > 0 else 0))
        sx, sy = x + sgn * 52, y - 182; ex, ey = sx + sgn * math.sin(ang) * 70 * (1 if sgn > 0 else 1), sy + math.cos(ang) * 70
        if sgn > 0 and arm > 0: ex, ey = sx + math.sin(ang) * 72, sy + math.cos(ang) * 72 - 8 * arm
        d.line([(S(sx), S(sy)), (S(ex), S(ey))], fill=INK, width=S(26)); d.line([(S(sx), S(sy)), (S(ex), S(ey))], fill=shirt, width=S(20))
        E((ex, ey), 13, 13, skin, 3)
    # body
    R((x - 56, y - 200, x + 56, y - 82), shirt, 26)
    d.line([(S(x - 20), S(y - 192)), (S(x + 20), S(y - 192))], fill=tuple(int(c * 0.8) for c in shirt), width=S(4))
    # head
    hair = (200, 200, 205) if old else hair_col
    E(hc, hr, hr, skin, 3)
    if curly:
        for k in range(9):
            a = math.pi * (1.05 + k / 8 * 0.9); E((hc[0] + math.cos(a) * hr * 0.92, hc[1] + math.sin(a) * hr * 0.92), 17, 17, hair, 0)
        E((hc[0], hc[1] - hr * 0.6), hr * 0.8, hr * 0.42, hair, 0)
    else:
        d.chord([S(hc[0] - hr - 2), S(hc[1] - hr - 4), S(hc[0] + hr + 2), S(hc[1] + hr * 0.5)], 180, 360, fill=hair, outline=INK, width=S(3))
    ey_ = hc[1] + 4
    if sunglasses:
        R((hc[0] - 42, ey_ - 14, hc[0] - 6, ey_ + 10), (20, 20, 24), 8, 2); R((hc[0] + 6, ey_ - 14, hc[0] + 42, ey_ + 10), (20, 20, 24), 8, 2)
    else:
        for sx in (-1, 1):
            if mood == "shock": E((hc[0] + sx * 20 + look, ey_), 9, 11, (255, 255, 255), 2); E((hc[0] + sx * 20 + look, ey_), 4, 4, INK)
            else: E((hc[0] + sx * 20 + look, ey_), 6, 7, INK)
    if old: d.line([(S(hc[0] - 30), S(hc[1] - 22)), (S(hc[0] - 12), S(hc[1] - 18))], fill=(170, 150, 140), width=S(2))
    if mood == "smile": d.arc([S(hc[0] - 16), S(hc[1] + 10), S(hc[0] + 16), S(hc[1] + 30)], 20, 160, fill=INK, width=S(4))
    elif mood == "laugh": d.chord([S(hc[0] - 18), S(hc[1] + 10), S(hc[0] + 18), S(hc[1] + 38)], 0, 180, fill=(120, 40, 40), outline=INK, width=S(3))
    elif mood == "shock": E((hc[0], hc[1] + 28), 9, 12, (120, 40, 40), 3)
    else: d.line([(S(hc[0] - 12), S(hc[1] + 24)), (S(hc[0] + 12), S(hc[1] + 24))], fill=INK, width=S(4))
    E((hc[0] - 34, hc[1] + 20), 8, 5, (240, 160, 150), 0); E((hc[0] + 34, hc[1] + 20), 8, 5, (240, 160, 150), 0)

def char_layer(**kw):
    lay = Image.new("RGBA", (S(VW), S(VH)), (0, 0, 0, 0)); person(ImageDraw.Draw(lay), **kw); return lay
SAM = dict(shirt=(70, 160, 100), hair_col=(50, 36, 30)); MAX = dict(shirt=(236, 132, 52), hair_col=(120, 74, 40), curly=True)

# ---------------- props ----------------
def label(d, x, y, txt, bg=(40, 52, 90), fg=(255, 255, 255), sz=24):
    f = font(FB, S(sz)); w = d.textlength(txt, font=f)
    d.rounded_rectangle([S(x) - w / 2 - S(14), S(y - sz * 0.75), S(x) + w / 2 + S(14), S(y + sz * 0.75)], radius=S(12), fill=bg)
    d.text((S(x) - w / 2, S(y - sz * 0.62)), txt, font=f, fill=fg)
def popbox(im, x, y, txt, k, sz=44, fg=INK, bg=(255, 255, 255), col_last=None):
    if k <= 0: return
    sc = back(k); f = font(FB, S(sz) * sc)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1))); w = d0.textlength(txt, font=f); h = S(sz) * sc
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    pad = S(22) * sc
    d.rounded_rectangle([S(x) - w / 2 - pad, S(y) - h * 0.75 - pad * 0.6, S(x) + w / 2 + pad, S(y) + h * 0.75 + pad * 0.6], radius=S(18) * sc, fill=bg, outline=INK, width=max(1, int(S(4) * sc)))
    if col_last and "=" in txt:
        a_, b_ = txt.split("=", 1); a_ += "="; d.text((S(x) - w / 2, S(y) - h * 0.62), a_, font=f, fill=fg)
        d.text((S(x) - w / 2 + d.textlength(a_, font=f), S(y) - h * 0.62), b_, font=f, fill=col_last)
    else: d.text((S(x) - w / 2, S(y) - h * 0.62), txt, font=f, fill=fg)
    al = min(1, k * 4); a = np.asarray(lay).copy(); a[..., 3] = (a[..., 3] * al).astype(np.uint8); lay = Image.fromarray(a)
    im.paste(lay, (0, 0), lay)
def bill(d, x, y, rot=0, sc=1.0):
    w, h = 64 * sc, 34 * sc
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    c, s_ = math.cos(rot), math.sin(rot)
    P = [(S(x + px * c - py * s_), S(y + px * s_ + py * c)) for px, py in pts]
    d.polygon(P, fill=(120, 190, 110), outline=(50, 110, 50)); d.ellipse([S(x - 9 * sc), S(y - 9 * sc), S(x + 9 * sc), S(y + 9 * sc)], outline=(50, 110, 50), width=S(2))
def jar(d, x, y, fill, lid=True, tag=None):
    d.rounded_rectangle([S(x - 46), S(y - 110), S(x + 46), S(y)], radius=S(16), fill=(225, 238, 245), outline=INK, width=S(3))
    fh = 104 * max(0, min(1, fill))
    if fh > 2: d.rounded_rectangle([S(x - 40), S(y - 6 - fh), S(x + 40), S(y - 6)], radius=S(10), fill=(120, 190, 110))
    if lid: d.rounded_rectangle([S(x - 50), S(y - 124), S(x + 50), S(y - 106)], radius=S(6), fill=(200, 160, 70), outline=INK, width=S(3))
    if tag: label(d, x, y - 150, tag, bg=(200, 50, 50), sz=20)
def stack(d, x, base, h, w=78):
    n = int(h / 12)
    for i in range(n):
        yy = base - i * 12
        d.ellipse([S(x - w / 2), S(yy - 10), S(x + w / 2), S(yy + 6)], fill=(250, 196, 60), outline=(150, 100, 20), width=S(2))
def calendar(d, x, y, num, k=1.0):
    if k <= 0.02: return
    sc = max(0.05, back(k))
    w, h = 120 * sc, 120 * sc
    d.rounded_rectangle([S(x - w / 2), S(y - h / 2), S(x + w / 2), S(y + h / 2)], radius=S(14 * sc), fill=(255, 255, 255), outline=INK, width=S(3))
    d.rounded_rectangle([S(x - w / 2), S(y - h / 2), S(x + w / 2), S(y - h / 2 + 36 * sc)], radius=S(14 * sc), fill=(225, 60, 60))
    f = font(FB, S(22 * sc)); tw = d.textlength("AGE", font=f); d.text((S(x) - tw / 2, S(y - h / 2 + 6 * sc)), "AGE", font=f, fill=(255, 255, 255))
    f = font(FB, S(56 * sc)); tw = d.textlength(str(num), font=f); d.text((S(x) - tw / 2, S(y - 16 * sc)), str(num), font=f, fill=INK)
def bubble(d, x, y, txt, k):
    if k <= 0: return
    sc = back(k); f = font(FB, S(30 * sc)); w = d.textlength(txt, font=f)
    d.rounded_rectangle([S(x) - w / 2 - S(20), S(y - 34 * sc), S(x) + w / 2 + S(20), S(y + 30 * sc)], radius=S(24), fill=(255, 255, 255), outline=INK, width=S(3))
    d.polygon([(S(x - 10), S(y + 28 * sc)), (S(x + 14), S(y + 28 * sc)), (S(x - 18), S(y + 54 * sc))], fill=(255, 255, 255), outline=INK)
    d.text((S(x) - w / 2, S(y - 22 * sc)), txt, font=f, fill=INK)

# ---------------- timeline (voice pauses -> lines) ----------------
SUBS = [(0.0, 1.43, "Meet Sam and Max."),
        (1.69, 6.11, "They were both twenty years old, and they both thought they had all the time in the world."),
        (6.54, 9.90, "Sam started putting away $200 every single month."),
        (10.30, 12.61, "Max laughed and said, \"Eh, I'm young."),
        (12.95, 13.65, "I'll start later.\""),
        (14.08, 16.95, "When Sam turned thirty, he stopped saving completely."),
        (17.47, 20.41, "By then, he had put in $24,000."),
        (20.78, 23.96, "That same year, Max finally decided it was time to start."),
        (24.36, 27.73, "He saved $200 a month for thirty-five whole years."),
        (28.03, 29.90, "That's $84,000."),
        (30.32, 34.27, "At sixty-five, Max had about $459,000."),
        (34.61, 35.49, "Not bad, Max."),
        (35.88, 38.98, "But Sam, the guy who stopped saving thirty-five years earlier?"),
        (39.39, 41.69, "He had $596,000."),
        (42.20, 42.61, "Oops."),
        (43.04, 46.40, "Sam put in way less money, but he had way more time."),
        (46.78, 49.24, "So stop waiting for later, and start today.")]
KEY = {"sam", "max", "twenty", "thirty", "sixty-five", "thirty-five", "time", "later", "today", "oops", "young", "$200", "$24,000", "$84,000", "$459,000", "$596,000", "less", "more", "world", "stopped", "start", "start."}
SPOKEN = {"$200": 4, "$24,000": 5, "$84,000": 5, "$459,000": 7, "$596,000": 7}
CHUNKS = []
for a, b, txt in SUBS:
    words = txt.split(); wts = [SPOKEN.get(w.strip('.,?"'), len(w) + 3) for w in words]; tot = sum(wts); t = a
    times = []
    for w, wt in zip(words, wts): times.append(t); t += (b - a) * wt / tot
    i = 0
    while i < len(words):
        n = 3 if len(words) - i > 4 else (len(words) - i if len(words) - i <= 3 else 2)
        CHUNKS.append((times[i], words[i:i + n])); i += n
def caption(im, s):
    cur = None
    for k, (st, ws) in enumerate(CHUNKS):
        if st <= s: cur = (k, st, ws)
    if cur is None: return
    k, st, ws = cur
    nxt = CHUNKS[k + 1][0] if k + 1 < len(CHUNKS) else DUR
    if s > nxt + 0.05 or s - st > 2.2: return
    d = ImageDraw.Draw(im); pk = eout((s - st) / 0.12); f = font(FB, S(56) * (0.9 + 0.1 * pk))
    parts = [(w + " ", YEL if w.strip('.,?"!').lower() in KEY else (255, 255, 255)) for w in ws]
    tw = sum(d.textlength(p, font=f) for p, _ in parts) - d.textlength(" ", font=f)
    x = S(VW / 2) - tw / 2; y = S(1112)
    for p, c in parts:
        d.text((x, y), p, font=f, fill=c, stroke_width=S(3), stroke_fill=(30, 20, 16)); x += d.textlength(p, font=f)

def badge(im):
    d = ImageDraw.Draw(im); f = font(FB, S(22)); txt = "TIME MINDSET"; w = d.textlength(txt, font=f)
    x0 = S(VW / 2) - w / 2 - S(40)
    d.rounded_rectangle([x0, S(28), S(VW / 2) + w / 2 + S(18), S(72)], radius=S(22), fill=(40, 32, 30))
    cx, cy = x0 + S(24), S(50)                                           # tiny hourglass
    d.polygon([(cx - S(8), cy - S(11)), (cx + S(8), cy - S(11)), (cx, cy), (cx + S(8), cy + S(11)), (cx - S(8), cy + S(11)), (cx, cy)], fill=YEL)
    d.text((x0 + S(40), S(36)), txt, font=f, fill=(255, 255, 255))

# ---------------- scenes ----------------
GROUND = 900
def scene(s):
    im = BG.copy(); d = ImageDraw.Draw(im)
    bob = lambda ph: 3 * math.sin(s * 3 + ph)
    sx, mx = 220, 500
    old = s >= 30.1
    # ---- characters + props by beat ----
    if s < 6.3:                                                     # meet them, age 20
        calendar(d, 360, 330, 20, eout((s - 0.3) / 0.5))
        label(d, sx, 560, "SAM", bg=(40, 110, 70)); label(d, mx, 560, "MAX", bg=(200, 100, 30))
        if s > 3.5:                                                  # "all the time in the world": spinning clock
            k = back((s - 3.5) / 0.5); cx, cy, r = 360, 500, 40 * k
            d.ellipse([S(cx - r), S(cy - r), S(cx + r), S(cy + r)], fill=(255, 255, 255), outline=INK, width=S(3))
            a = s * 6; d.line([(S(cx), S(cy)), (S(cx + math.cos(a) * r * 0.8), S(cy + math.sin(a) * r * 0.8))], fill=INK, width=S(4))
        im.alpha_composite if False else None
        person(d, sx, GROUND + bob(0), **SAM, mood="smile"); person(d, mx, GROUND + bob(1), **MAX, mood="smile")
    elif s < 10.1:                                                   # Sam saves $200/month
        k = (s - 6.3); fill = min(0.35, k / 3.6 * 0.35)
        jar(d, 330, GROUND - 10, fill)
        person(d, sx, GROUND + bob(0), **SAM, mood="smile", arm=0.5 + 0.5 * math.sin(s * 6) ** 2)
        for i in range(3):
            ph = (k * 1.2 + i / 3) % 1.0; bill(d, 290 + 30 * ph, 640 + 190 * ph, rot=ph * 3)
        person(d, mx, GROUND + bob(1), **MAX, mood="smile")
        popbox(im, 360, 300, "$200 / MONTH", (s - 6.6) / 0.35, 46, col_last=None)
    elif s < 14.0:                                                   # Max: "I'll start later"
        jar(d, 300, GROUND - 10, 0.35)
        person(d, 160, GROUND + bob(0), **SAM, mood="smile")
        lay = char_layer(x=360, y=GROUND, **MAX, mood="laugh", sunglasses=True).rotate(70, center=(S(360), S(GROUND)), resample=Image.BICUBIC)
        im.paste(lay, (S(150), S(-40)), lay)
        bubble(d, 520, 520, "LATER..." if s > 12.9 else "EH, I'M YOUNG", (s - 10.6) / 0.3)
    elif s < 20.6:                                                   # Sam turns 30 and stops: $24,000
        calendar(d, 360, 300, 30, eout((s - 14.1) / 0.4))
        jar(d, 360, GROUND - 10, 0.55, tag="STOPPED" if s > 15.5 else None)
        person(d, sx - 40, GROUND + bob(0), **SAM, mood="smile")
        person(d, mx + 40, GROUND + bob(1), **MAX, mood="laugh", sunglasses=True)
        popbox(im, 360, 470, "$200 x 12 x 10 = $24,000", (s - 17.6) / 0.35, 34, col_last=(40, 140, 70))
    elif s < 24.2:                                                   # Max finally starts
        calendar(d, 360, 300, 30)
        jar(d, 180, GROUND - 10, 0.55, tag=None); jar(d, 560, GROUND - 10, 0.02)
        person(d, 120, GROUND + bob(0), **SAM, mood="smile")
        person(d, 440, GROUND + bob(1) - 20 * abs(math.sin(s * 5)) * (s < 21.8), **MAX, mood="smile", arm=0.6)
        label(d, 440, 560, "MAX STARTS", bg=(200, 100, 30))
    elif s < 30.1:                                                   # 35 years of saving: $84,000
        age = int(30 + 35 * ease((s - 24.3) / 3.4)); calendar(d, 360, 300, age)
        jar(d, 180, GROUND - 10, 0.55); jar(d, 560, GROUND - 10, 0.1 + 0.7 * ease((s - 24.3) / 3.4))
        person(d, 120, GROUND + bob(0), **SAM, mood="smile", old=age >= 55)
        person(d, 440, GROUND + bob(1), **MAX, mood="smile", arm=0.5 + 0.5 * math.sin(s * 7) ** 2, old=age >= 55)
        for i in range(3):
            ph = ((s - 24.3) * 1.5 + i / 3) % 1.0; bill(d, 520 + 20 * ph, 650 + 170 * ph, rot=ph * 3)
        popbox(im, 360, 470, "$200 x 12 x 35 = $84,000", (s - 28.0) / 0.35, 34, col_last=(40, 140, 70))
    else:                                                            # age 65 - the reveal
        if s < 43.0: calendar(d, 360, 250, 65)
        maxh = 290 * ease((s - 30.6) / 2.6); samh = 370 * ease((s - 39.4) / 2.0) if s > 39.4 else 0
        stack(d, 510, GROUND - 20, maxh); stack(d, 220, GROUND - 20, samh)
        if maxh > 30: label(d, 510, GROUND - 40 - maxh, "$459,000", bg=(200, 100, 30))
        if samh > 30: label(d, 220, GROUND - 40 - samh, "$596,000", bg=(40, 110, 70), sz=28)
        smood = "smile"; mmood = "shock" if s > 39.6 else "smile"
        person(d, 110, GROUND + bob(0), **SAM, mood=smood, old=True); person(d, 620, GROUND + bob(1), **MAX, mood=mmood, old=True)
        if 34.6 < s < 35.9: popbox(im, 560, 440, "NOT BAD", (s - 34.6) / 0.25, 36, bg=(255, 230, 120))
        if 35.9 < s < 39.3:
            f = font(FB, S(140)); w = d.textlength("?", font=f); d.text((S(220) - w / 2, S(560) - S(6 * math.sin(s * 5))), "?", font=f, fill=(40, 110, 70))
        if 42.2 < s < 43.1: popbox(im, 430, 520, "OOPS.", (s - 42.2) / 0.25, 54, bg=(255, 230, 120))
        if s > 43.0:                                                 # comparison card
            k = (s - 43.0) / 0.4
            popbox(im, 360, 330, "PUT IN:  $24K  vs  $84K", k, 30)
            popbox(im, 360, 405, "TIME:  45 yrs  vs  35 yrs", (s - 44.8) / 0.4, 30, bg=(255, 230, 120))
        if s > 46.8:
            popbox(im, 360, 215, "START TODAY", (s - 46.8) / 0.35, 60, fg=(255, 255, 255), bg=(40, 110, 70))
    badge(im)
    # gentle camera drift so it never feels frozen
    z = 1.0 + 0.03 * math.sin(s * 0.5) + 0.03
    w, h = S(VW) / z, S(1000) / z
    top = im.crop((int((S(VW) - w) / 2), int((S(1000) - h) / 2), int((S(VW) + w) / 2), int((S(1000) + h) / 2))).resize((S(VW), S(1000)), Image.BICUBIC)
    im.paste(top, (0, 0))
    caption(im, s)
    return im.resize((VW, VH), Image.LANCZOS)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        ts = [float(a) for a in sys.argv[2:]]; ims = [scene(t).resize((240, 427)) for t in ts]
        sh = Image.new("RGB", (240 * len(ims), 427))
        for i, im_ in enumerate(ims): sh.paste(im_, (240 * i, 0))
        sh.save("mchk.png"); sys.exit()
    os.makedirs("framesMoney", exist_ok=True); t0 = time.time(); done = 0
    for i in range(int(DUR * FPS)):
        fn = f"framesMoney/{i:04d}.jpg"
        if os.path.exists(fn): continue
        if time.time() - t0 > 235: break
        scene(i / FPS).save(fn, quality=92); done += 1
    print("rendered", done, "total", len(os.listdir("framesMoney")), "of", int(DUR * FPS))
