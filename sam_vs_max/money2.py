import math, sys, os, random, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import money as M
from money import S, ease, eout, back, font, FB, INK, YEL, label, popbox, bill, calendar, bubble, badge, caption
VW, VH, SS, FPS, DUR = 720, 1280, 2, 30, 49.24
TOP = 1000                                   # picture area above the caption bar
rnd = random.Random(9)
def lerp(a, b, k): return a + (b - a) * k
def mix(c1, c2, k): return tuple(int(lerp(a, b, k)) for a, b in zip(c1, c2))

# ================= characters with real poses =================
SKIN = (240, 196, 160); PANTS = (60, 62, 80); SHOE = (50, 40, 36)
SAM = dict(shirt=(70, 160, 100), hair=(50, 36, 30), curly=False)
MAX = dict(shirt=(236, 132, 52), hair=(120, 74, 40), curly=True)
def guy(d, x, y, who, mood="smile", la=10, ra=10, lfa=0, rfa=0, ll=0, rl=0, old=False, sunglasses=False, hat=False, look=0, sc=1.0, blink=False):
    shirt, hair_c, curly = who["shirt"], (205, 205, 210) if old else who["hair"], who["curly"]
    def P(px, py): return (S(x + px * sc), S(y + py * sc))
    def E(cx, cy, rx, ry, col, w=3):
        (a, b), (c, e) = P(cx - rx, cy - ry), P(cx + rx, cy + ry); d.ellipse([a, b, c, e], fill=col, outline=INK if w else None, width=max(1, int(S(w) * sc)) if w else 0)
    def limb(px, py, ang, fang, L1, L2, col, wid):
        a1 = math.radians(ang); kx, ky = px + math.sin(a1) * L1, py + math.cos(a1) * L1
        a2 = math.radians(ang + fang); ex, ey = kx + math.sin(a2) * L2, ky + math.cos(a2) * L2
        for c_, w_ in ((INK, wid + 6), (col, wid)):
            d.line([P(px, py), P(kx, ky), P(ex, ey)], fill=c_, width=max(1, int(S(w_) * sc)), joint="curve")
            for qx, qy in ((px, py), (kx, ky)): E(qx, qy, w_ / 2, w_ / 2, c_, 0)
        return ex, ey
    # legs (hip at y-92)
    for sgn, ang in ((-1, ll), (1, rl)):
        fx, fy = limb(sgn * 18, -92, -ang * sgn * 0 + ang, 0, 44, 42, PANTS, 26)
        (a, b), (c, e) = P(fx - 22 + 6, fy - 10), P(fx + 22 + 6, fy + 8); d.rounded_rectangle([a, b, c, e], radius=int(S(8) * sc), fill=SHOE, outline=INK, width=max(1, int(S(3) * sc)))
    # arms (shoulder at y-182)
    hands = []
    for sgn, ang, fa in ((-1, la, lfa), (1, ra, rfa)):
        hx, hy = limb(sgn * 50, -180, ang * sgn, fa * sgn, 40, 38, shirt, 20); E(hx, hy, 13, 13, SKIN); hands.append((hx, hy))
    # body
    (a, b), (c, e) = P(-56, -202), P(56, -82); d.rounded_rectangle([a, b, c, e], radius=int(S(26) * sc), fill=shirt, outline=INK, width=max(1, int(S(3) * sc)))
    # head
    hx, hy, hr = 0, -252, 52
    E(hx, hy, hr, hr, SKIN)
    if curly:
        for k in range(9):
            an = math.pi * (1.05 + k / 8 * 0.9); E(hx + math.cos(an) * hr * 0.92, hy + math.sin(an) * hr * 0.92, 17, 17, hair_c, 0)
        E(hx, hy - hr * 0.6, hr * 0.8, hr * 0.42, hair_c, 0)
    else:
        (a, b), (c, e) = P(hx - hr - 2, hy - hr - 4), P(hx + hr + 2, hy + hr * 0.5); d.chord([a, b, c, e], 180, 360, fill=hair_c, outline=INK, width=max(1, int(S(3) * sc)))
    ey = hy + 4
    if sunglasses:
        for sx in (-1, 1):
            (a, b), (c, e) = P(hx + sx * 24 - 18, ey - 13), P(hx + sx * 24 + 18, ey + 10); d.rounded_rectangle([a, b, c, e], radius=int(S(8) * sc), fill=(20, 20, 24))
        d.line([P(hx - 6, ey - 4), P(hx + 6, ey - 4)], fill=(20, 20, 24), width=max(1, int(S(4) * sc)))
    else:
        for sx in (-1, 1):
            if blink: d.line([P(hx + sx * 20 - 7 + look, ey), P(hx + sx * 20 + 7 + look, ey)], fill=INK, width=max(1, int(S(4) * sc)))
            elif mood == "shock": E(hx + sx * 20, ey, 11, 13, (255, 255, 255), 2); E(hx + sx * 20, ey, 4, 4, INK, 0)
            else: E(hx + sx * 20 + look, ey, 6, 7, INK, 0)
    if mood == "shock":
        d.line([P(hx - 32, ey - 26), P(hx - 10, ey - 32)], fill=INK, width=max(1, int(S(4) * sc))); d.line([P(hx + 10, ey - 32), P(hx + 32, ey - 26)], fill=INK, width=max(1, int(S(4) * sc)))
        E(hx, hy + 30, 11, 16, (120, 40, 40))
    elif mood == "laugh":
        (a, b), (c, e) = P(hx - 18, hy + 10), P(hx + 18, hy + 38); d.chord([a, b, c, e], 0, 180, fill=(120, 40, 40), outline=INK, width=max(1, int(S(3) * sc)))
    elif mood == "blow": E(hx, hy + 26, 7, 7, (120, 40, 40))
    else:
        (a, b), (c, e) = P(hx - 16, hy + 10), P(hx + 16, hy + 30); d.arc([a, b, c, e], 20, 160, fill=INK, width=max(1, int(S(4) * sc)))
    E(hx - 34, hy + 20, 8, 5, (240, 160, 150), 0); E(hx + 34, hy + 20, 8, 5, (240, 160, 150), 0)
    if old: d.line([P(hx - 30, hy - 22), P(hx - 12, hy - 18)], fill=(170, 150, 140), width=max(1, int(S(2) * sc)))
    if hat:
        d.polygon([P(hx - 26, hy - 44), P(hx + 26, hy - 44), P(hx + 4, hy - 112)], fill=(230, 70, 120), outline=INK)
        E(hx + 4, hy - 114, 9, 9, YEL, 2)
    return hands
def walk(t, speed=2.2, amp=26):
    p = math.sin(t * speed * 2 * math.pi); return dict(ll=amp * p, rl=-amp * p, la=12 - amp * 0.8 * p, ra=12 + amp * 0.8 * p)
def bobv(t, ph=0): return 3 * math.sin(t * 3 + ph)
def blinking(t, ph=0): return (t * 0.7 + ph) % 3.2 < 0.12

# ================= backgrounds =================
def grad(top, bot):
    a = np.zeros((S(VH), S(VW), 3), np.float32); t = np.linspace(0, 1, S(TOP))[:, None]
    a[:S(TOP)] = (np.array(top) * (1 - t) + np.array(bot) * t)[:, None, :]
    return Image.fromarray(a.astype(np.uint8))
def hills(d, y0=760, c1=(150, 196, 110), c2=(124, 178, 92)):
    d.polygon([(0, S(y0))] + [(S(x), S(y0 - 18 - 26 * math.sin(x / 120) - 12 * math.sin(x / 47))) for x in range(0, VW + 20, 20)] + [(S(VW), S(TOP)), (0, S(TOP))], fill=c1)
    d.polygon([(0, S(y0 + 40))] + [(S(x), S(y0 + 30 - 16 * math.sin(x / 90 + 1.3))) for x in range(0, VW + 20, 20)] + [(S(VW), S(TOP)), (0, S(TOP))], fill=c2)
def bar(im):
    ImageDraw.Draw(im).rectangle([0, S(TOP), S(VW), S(VH)], fill=(54, 38, 30))
def bg_park():
    im = grad((190, 226, 250), (252, 243, 226)); d = ImageDraw.Draw(im); hills(d)
    for x in (90, 640):
        d.rectangle([S(x - 10), S(560), S(x + 10), S(760)], fill=(120, 84, 52)); d.ellipse([S(x - 70), S(430), S(x + 70), S(590)], fill=(96, 160, 80), outline=INK, width=S(3))
    d.ellipse([S(520), S(90), S(610), S(180)], fill=(255, 220, 90)); bar(im); return im
def bg_room(wall=(246, 222, 200), floor=(196, 150, 110)):
    im = grad(wall, mix(wall, (0, 0, 0), 0.06)); d = ImageDraw.Draw(im)
    d.rectangle([0, S(760), S(VW), S(TOP)], fill=floor)
    for x in range(0, VW, 90): d.line([(S(x), S(760)), (S(x - 40), S(TOP))], fill=mix(floor, (0, 0, 0), 0.12), width=S(3))
    d.rectangle([0, S(752), S(VW), S(762)], fill=(255, 255, 255))
    d.rounded_rectangle([S(460), S(200), S(660), S(380)], radius=S(10), fill=(200, 230, 250), outline=INK, width=S(4))
    d.line([(S(560), S(200)), (S(560), S(380))], fill=INK, width=S(4)); d.line([(S(460), S(290)), (S(660), S(290))], fill=INK, width=S(4))
    bar(im); return im
def bg_beach():
    im = grad((120, 200, 245), (230, 245, 255)); d = ImageDraw.Draw(im)
    d.ellipse([S(80), S(90), S(190), S(200)], fill=(255, 215, 80))
    d.rectangle([0, S(560), S(VW), S(700)], fill=(60, 150, 210))
    for k in range(6): d.arc([S(k * 130 - 40), S(600), S(k * 130 + 60), S(640)], 200, 340, fill=(220, 240, 255), width=S(3))
    d.rectangle([0, S(690), S(VW), S(TOP)], fill=(246, 222, 160))
    d.line([(S(620), S(780)), (S(600), S(380))], fill=(140, 100, 60), width=S(20))
    for a in range(5):
        an = math.radians(200 + a * 35); d.line([(S(600), S(380)), (S(600 + math.cos(an) * 140), S(380 + math.sin(an) * 70 + 40))], fill=(70, 150, 70), width=S(18))
    bar(im); return im
def bg_stage():
    im = grad((26, 22, 34), (40, 34, 50)); d = ImageDraw.Draw(im)
    d.rectangle([0, S(780), S(VW), S(TOP)], fill=(60, 48, 54)); bar(im); return im
def bg_chart():
    im = grad((252, 246, 234), (246, 236, 214)); d = ImageDraw.Draw(im)
    for y in range(200, 900, 70): d.line([(S(60), S(y)), (S(VW - 60), S(y))], fill=(230, 220, 200), width=S(2))
    d.line([(S(60), S(880)), (S(VW - 60), S(880))], fill=INK, width=S(4)); bar(im); return im
BGS = {"park": bg_park(), "room": bg_room(), "bedroom": bg_room((214, 228, 246), (170, 130, 100)), "beach": bg_beach(), "stage": bg_stage(), "chart": bg_chart()}

# ================= props =================
def cake(d, x, y, num, lit=True, t=0):
    d.rounded_rectangle([S(x - 80), S(y - 70), S(x + 80), S(y)], radius=S(14), fill=(250, 200, 220), outline=INK, width=S(3))
    d.rounded_rectangle([S(x - 80), S(y - 70), S(x + 80), S(y - 50)], radius=S(10), fill=(255, 255, 255), outline=INK, width=S(3))
    d.rounded_rectangle([S(x - 96), S(y - 6), S(x + 96), S(y + 8)], radius=S(6), fill=(220, 220, 230), outline=INK, width=S(3))
    f = font(FB, S(34)); w = d.textlength(str(num), font=f); d.text((S(x) - w / 2, S(y - 46)), str(num), font=f, fill=(200, 60, 100))
    for k in (-30, 30):
        d.rectangle([S(x + k - 5), S(y - 110), S(x + k + 5), S(y - 70)], fill=(120, 170, 240), outline=INK)
        if lit:
            fl = 1 + 0.2 * math.sin(t * 20 + k); d.ellipse([S(x + k - 7 * fl), S(y - 132), S(x + k + 7 * fl), S(y - 110)], fill=(255, 180, 40))
def piggy(d, x, y, sc=1.0, sq=0.0, lock=False):
    w, h = 110 * sc * (1 + 0.1 * sq), 80 * sc * (1 - 0.12 * sq)
    for lx in (-0.5, 0.35): d.rounded_rectangle([S(x + lx * w - 10), S(y - 20), S(x + lx * w + 10), S(y)], radius=S(4), fill=(240, 150, 170), outline=INK, width=S(3))
    d.ellipse([S(x - w / 2), S(y - 14 - h), S(x + w / 2), S(y - 14)], fill=(250, 170, 190), outline=INK, width=S(3))
    d.ellipse([S(x + w / 2 - 22), S(y - 14 - h * 0.62), S(x + w / 2 + 12), S(y - 14 - h * 0.28)], fill=(240, 140, 160), outline=INK, width=S(3))
    d.ellipse([S(x + w * 0.18), S(y - 14 - h * 0.72), S(x + w * 0.18 + 10), S(y - 14 - h * 0.6)], fill=INK)
    d.rounded_rectangle([S(x - 16), S(y - 14 - h - 2), S(x + 16), S(y - 14 - h + 6)], radius=S(3), fill=INK)
    if lock:
        d.rounded_rectangle([S(x - 26), S(y - 14 - h * 0.6), S(x + 26), S(y - 14 - h * 0.6 + 40)], radius=S(6), fill=(200, 160, 60), outline=INK, width=S(3))
        d.arc([S(x - 16), S(y - 14 - h * 0.6 - 28), S(x + 16), S(y - 14 - h * 0.6 + 6)], 180, 360, fill=INK, width=S(5))
def coin(d, x, y, r=16):
    d.ellipse([S(x - r), S(y - r), S(x + r), S(y + r)], fill=(250, 196, 60), outline=(150, 100, 20), width=S(2))
    f = font(FB, S(r)); w = d.textlength("$", font=f); d.text((S(x) - w / 2, S(y - r * 0.62)), "$", font=f, fill=(150, 100, 20))
def tower(d, x, base, h, w=90):
    n = int(h / 12)
    for i in range(n):
        yy = base - i * 12; d.ellipse([S(x - w / 2), S(yy - 10), S(x + w / 2), S(yy + 6)], fill=(250, 196, 60), outline=(150, 100, 20), width=S(2))
def money_txt(v): return "$" + f"{int(v):,}"
def bulb(d, x, y, k):
    if k <= 0: return
    sc = back(k)
    for a in range(8):
        an = a * math.pi / 4; d.line([(S(x + math.cos(an) * 46 * sc), S(y + math.sin(an) * 46 * sc)), (S(x + math.cos(an) * 64 * sc), S(y + math.sin(an) * 64 * sc))], fill=YEL, width=S(5))
    d.ellipse([S(x - 30 * sc), S(y - 34 * sc), S(x + 30 * sc), S(y + 26 * sc)], fill=(255, 230, 100), outline=INK, width=S(3))
    d.rounded_rectangle([S(x - 14 * sc), S(y + 22 * sc), S(x + 14 * sc), S(y + 40 * sc)], radius=S(3), fill=(160, 160, 170), outline=INK, width=S(2))
def rocker(d, x, y, ang):
    c, s_ = math.cos(ang), math.sin(ang)
    def R(px, py): return (S(x + px * c - py * s_), S(y + px * s_ + py * c))
    d.arc([S(x - 110), S(y - 40), S(x + 110), S(y + 40)], 10, 170, fill=(130, 84, 50), width=S(10))
    d.line([R(-70, -10), R(-70, -250)], fill=(130, 84, 50), width=S(14)); d.line([R(-70, -100), R(70, -100)], fill=(130, 84, 50), width=S(16))

# ================= scenes =================
def scene_img(s):
    """returns (picture image SS, zoom, cx, cy, shake)"""
    if s < 1.6:                                                    # 1 meet: they run in from both sides
        lt = s; im = BGS["park"].copy(); d = ImageDraw.Draw(im)
        k = eout(lt / 0.9)
        wk = walk(lt, 2.6, 30) if lt < 0.9 else dict()
        guy(d, lerp(-120, 220, k), 900 + bobv(lt), SAM, **wk, blink=blinking(lt))
        wv = dict(ra=150 + 20 * math.sin(lt * 18), rfa=20) if lt > 0.9 else wk
        guy(d, lerp(840, 500, k), 900 + bobv(lt, 1), MAX, **wv)
        label(d, lerp(-120, 220, k), 560, "SAM", bg=(40, 110, 70)); label(d, lerp(840, 500, k), 560, "MAX", bg=(200, 100, 30))
        return im, 1.08 - 0.05 * lt, 360, 560, 0
    if s < 6.3:                                                    # 2 birthday at 20 + "all the time in the world"
        lt = s - 1.6; im = BGS["room"].copy(); d = ImageDraw.Draw(im)
        for k in range(10):                                        # confetti
            ph = (lt * 0.4 + k / 10) % 1; d.rectangle([S(60 + k * 66), S(150 + ph * 600), S(70 + k * 66), S(162 + ph * 600)], fill=[(230, 70, 120), (90, 160, 240), (250, 200, 40)][k % 3])
        clock_k = ease((lt - 2.0) / 0.6)
        if clock_k > 0:
            r = 150 * back(clock_k); cx, cy = 360, 330
            d.ellipse([S(cx - r), S(cy - r), S(cx + r), S(cy + r)], fill=(255, 255, 255), outline=INK, width=S(6))
            for h_ in range(12):
                an = h_ * math.pi / 6; d.line([(S(cx + math.cos(an) * r * 0.82), S(cy + math.sin(an) * r * 0.82)), (S(cx + math.cos(an) * r * 0.92), S(cy + math.sin(an) * r * 0.92))], fill=INK, width=S(4))
            a1 = lt * 7; a2 = lt * 0.9
            d.line([(S(cx), S(cy)), (S(cx + math.cos(a1) * r * 0.75), S(cy + math.sin(a1) * r * 0.75))], fill=(220, 60, 60), width=S(6))
            d.line([(S(cx), S(cy)), (S(cx + math.cos(a2) * r * 0.5), S(cy + math.sin(a2) * r * 0.5))], fill=INK, width=S(8))
        cake(d, 360, 760, 20, lit=True, t=lt)
        shrug = ease((lt - 2.4) / 0.4)
        guy(d, 170, 900 + bobv(lt), SAM, hat=True, la=10 + 60 * shrug, lfa=-90 * shrug, ra=10 + 60 * shrug, rfa=-90 * shrug, mood="laugh" if lt < 2.0 else "smile", blink=blinking(lt))
        guy(d, 550, 900 + bobv(lt, 1), MAX, hat=True, la=10 + 60 * shrug, lfa=-90 * shrug, ra=10 + 60 * shrug, rfa=-90 * shrug, mood="laugh" if lt < 2.0 else "smile", blink=blinking(lt, 1))
        if lt < 2.0: calendar(d, 360, 220, 20, eout(lt / 0.4))
        return im, 1.0 + 0.06 * ease(lt / 4.7), 360, 560, 0
    if s < 10.1:                                                   # 3 Sam saves every month (bedroom, close)
        lt = s - 6.3; im = BGS["bedroom"].copy(); d = ImageDraw.Draw(im)
        d.rounded_rectangle([S(80), S(640), S(660), S(670)], radius=S(6), fill=(150, 104, 70), outline=INK, width=S(3))
        d.rectangle([S(110), S(670), S(130), S(900)], fill=(150, 104, 70)); d.rectangle([S(610), S(670), S(630), S(900)], fill=(150, 104, 70))
        page = int(lt * 2.4); months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT"]
        d.rounded_rectangle([S(120), S(200), S(300), S(380)], radius=S(10), fill=(255, 255, 255), outline=INK, width=S(4))
        d.rounded_rectangle([S(120), S(200), S(300), S(250)], radius=S(10), fill=(225, 60, 60))
        f = font(FB, S(52)); w = d.textlength(months[page % 10], font=f); d.text((S(210) - w / 2, S(270)), months[page % 10], font=f, fill=INK)
        fph = (lt * 2.4) % 1                                       # page flying off
        if fph < 0.6:
            d.polygon([(S(120 + fph * 300), S(250 - fph * 200)), (S(300 + fph * 340), S(250 - fph * 240)), (S(300 + fph * 340), S(380 - fph * 180)), (S(120 + fph * 300), S(380 - fph * 150))], fill=(255, 255, 255), outline=INK)
        drop = (lt * 2.4) % 1; sq = max(0, 1 - abs(drop - 0.55) * 8)
        piggy(d, 470, 640, 1.3, sq)
        if drop < 0.5: bill(d, 470, 380 + drop * 360, rot=drop * 2, sc=1.3)
        guy(d, 240, 900 + bobv(lt), SAM, ra=60 + 30 * math.sin(lt * 2.4 * 2 * math.pi), rfa=-40, look=4, blink=blinking(lt))
        return im, 1.18 + 0.05 * math.sin(lt), 380, 560, 0
    if s < 14.0:                                                   # 4 Max at the beach: "I'll start later"
        lt = s - 10.1; im = BGS["beach"].copy(); d = ImageDraw.Draw(im)
        d.polygon([(S(160), S(880)), (S(420), S(880)), (S(470), S(740)), (S(220), S(760))], fill=(230, 80, 80), outline=INK)
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        guy(dl, 330, 900, MAX, mood="laugh", sunglasses=True, ra=120 + 30 * math.sin(lt * 9), rfa=-30, la=60, lfa=-120)
        lay = lay.rotate(58, center=(S(330), S(900)), resample=Image.BICUBIC); im.paste(lay, (S(-10), S(-60)), lay)
        for i in range(4):                                         # cash blowing away in the wind
            ph = (lt * 0.7 + i / 4) % 1; bill(d, 330 + ph * 420, 560 - ph * 260 + 30 * math.sin(ph * 12 + i), rot=ph * 8, sc=1.1)
        bubble(d, 470, 330, "EH, I'M YOUNG" if s < 12.8 else "I'LL START LATER", (lt - 0.2) / 0.3 if s < 12.8 else (s - 12.8) / 0.3)
        return im, 1.05 + 0.08 * ease(lt / 3.9), 330, 560, 0
    if s < 17.2:                                                   # 5 Sam turns 30 and stops
        lt = s - 14.0; im = BGS["room"].copy(); d = ImageDraw.Draw(im)
        blown = lt > 1.0
        cake(d, 460, 780, 30, lit=not blown, t=lt)
        if 0.6 < lt < 1.2:
            for k in range(5): d.line([(S(360 + k * 6), S(560 + k * 10)), (S(410 + k * 14), S(640 + k * 6))], fill=(180, 200, 230), width=S(4))
        guy(d, 210, 900 + bobv(lt), SAM, mood="blow" if 0.5 < lt < 1.2 else "smile", blink=blinking(lt))
        calendar(d, 140, 230, 30, eout(lt / 0.4))
        piggy(d, 560, 520, 1.1, 0, lock=lt > 1.6)
        if lt > 1.6:
            k = (lt - 1.6) / 0.25; sc_ = 2.4 - 1.4 * eout(k)
            if k > 0: popbox(im, 560, 360, "STOPPED", min(1, k * 3), int(46 * sc_ / 1.0) if sc_ < 2 else 70, fg=(255, 255, 255), bg=(210, 50, 50))
        return im, 1.0 + 0.1 * ease(lt / 3.2), 380, 560, 2 if 1.6 < lt < 1.9 else 0
    if s < 20.6:                                                   # 6 $24,000: coin rain + counter
        lt = s - 17.2; im = BGS["park"].copy(); d = ImageDraw.Draw(im)
        for k in range(26):
            cx_ = 40 + (k * 97) % 650; ph = (lt * 0.9 + k * 0.13) % 1.0; coin(d, cx_, 120 + ph * 760, 18)
        tower(d, 470, 880, 60 + 240 * ease(lt / 2.6))
        guy(d, 220, 900 + bobv(lt) - 30 * abs(math.sin(lt * 5)) * (lt < 1.6), SAM, mood="laugh", ra=150, rfa=10, la=150, lfa=-10, blink=blinking(lt))
        v = 24000 * ease((lt - 0.2) / 2.2)
        popbox(im, 360, 260, money_txt(v), (lt - 0.1) / 0.3, 70, fg=(40, 140, 70))
        popbox(im, 360, 380, "$200 x 12 x 10", (lt - 0.6) / 0.3, 34)
        return im, 1.05, 360, 560, 0
    if s < 24.2:                                                   # 7 Max decides: lightbulb, jumps up, grabs a piggy bank
        lt = s - 20.6
        if lt < 1.6:
            im = BGS["beach"].copy(); d = ImageDraw.Draw(im)
            up = ease((lt - 0.6) / 0.5)
            d.polygon([(S(160), S(880)), (S(420), S(880)), (S(470), S(740)), (S(220), S(760))], fill=(230, 80, 80), outline=INK)
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
            guy(dl, 330, 900 - 120 * math.sin(math.pi * up), MAX, mood="shock" if lt < 0.6 else "smile", sunglasses=lt < 0.6, ra=150 if up > 0.3 else 60, rfa=0)
            lay = lay.rotate(58 * (1 - up), center=(S(330), S(900)), resample=Image.BICUBIC); im.paste(lay, (0, 0), lay)
            bulb(d, 340 + 60 * up, 300, (lt - 0.1) / 0.3)
            return im, 1.1, 340, 560, 0
        lt2 = lt - 1.6; im = BGS["bedroom"].copy(); d = ImageDraw.Draw(im)
        piggy(d, 470, 760, 1.3, 0)
        x = lerp(-80, 260, eout(lt2 / 0.7))
        guy(d, x, 900 + bobv(lt2), MAX, **(walk(lt2, 2.4, 26) if lt2 < 0.7 else dict(ra=70, rfa=-50)), blink=blinking(lt2))
        label(d, 360, 220, "MAX STARTS (AGE 30)", bg=(200, 100, 30), sz=30)
        return im, 1.1, 360, 560, 0
    if s < 30.1:                                                   # 8+9 35 years time-lapse, then $84,000
        lt = s - 24.2; prog = ease(lt / 3.6); age = int(30 + 35 * prog)
        cyc = (lt * 1.4) % 1.0; day = 0.5 + 0.5 * math.cos(cyc * 2 * math.pi)
        im = grad(mix((24, 30, 70), (150, 210, 250), day), mix((60, 60, 100), (252, 243, 226), day)); d = ImageDraw.Draw(im)
        an = cyc * 2 * math.pi
        sx_, sy_ = 360 + math.sin(an) * 300, 520 - math.cos(an) * 360
        if sy_ < 600: d.ellipse([S(sx_ - 40), S(sy_ - 40), S(sx_ + 40), S(sy_ + 40)], fill=(255, 220, 90))
        mx_, my_ = 360 - math.sin(an) * 300, 520 + math.cos(an) * 360
        if my_ < 600: d.ellipse([S(mx_ - 32), S(my_ - 32), S(mx_ + 32), S(my_ + 32)], fill=(235, 235, 245))
        hills(d, 760, mix((50, 80, 60), (150, 196, 110), day), mix((40, 70, 50), (124, 178, 92), day)); bar(im)
        calendar(d, 360, 240, age)
        for i in range(3):
            ph = (lt * 2.2 + i / 3) % 1; d.polygon([(S(300 + ph * 300), S(180 - ph * 120)), (S(420 + ph * 330), S(180 - ph * 150)), (S(420 + ph * 330), S(300 - ph * 120)), (S(300 + ph * 300), S(300 - ph * 100))], fill=(255, 255, 255), outline=INK)
        piggy(d, 520, 900, 1.2 + 0.5 * prog, 0)
        guy(d, 250, 900 + bobv(lt), MAX, old=age >= 52, ra=60 + 30 * math.sin(lt * 10), rfa=-40, blink=blinking(lt))
        if lt > 3.8:
            v = 84000 * ease((lt - 3.8) / 1.4)
            popbox(im, 360, 420, money_txt(v), (lt - 3.8) / 0.3, 66, fg=(200, 100, 30))
            popbox(im, 360, 530, "$200 x 12 x 35", (lt - 4.2) / 0.3, 32)
        return im, 1.0 + 0.04 * math.sin(lt * 0.8), 360, 560, 0
    if s < 35.7:                                                   # 10+11 old Max with his tower, "NOT BAD"
        lt = s - 30.1; im = BGS["park"].copy(); d = ImageDraw.Draw(im)
        h = 330 * ease((lt - 0.3) / 3.0); tower(d, 480, 890, h, 110)
        if h > 20: label(d, 480, 870 - h, money_txt(459000 * h / 330), bg=(200, 100, 30), sz=30)
        thumbs = lt > 4.5
        guy(d, 230, 900 + bobv(lt), MAX, old=True, ra=150 if thumbs else 20, rfa=-40 if thumbs else 0, la=-10, lfa=0, blink=blinking(lt))
        d.line([(S(150), S(720)), (S(140), S(900))], fill=(130, 84, 50), width=S(10))           # cane
        calendar(d, 140, 240, 65, eout(lt / 0.4))
        if thumbs: popbox(im, 300, 420, "NOT BAD", (lt - 4.5) / 0.25, 46, bg=(255, 230, 120))
        return im, 1.02 + 0.06 * ease(lt / 5.6), 360, 520, 0
    if s < 39.2:                                                   # 12 spotlight on Sam in a rocking chair
        lt = s - 35.7; im = BGS["stage"].copy(); d = ImageDraw.Draw(im)
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).polygon([(S(300), 0), (S(420), 0), (S(620), S(900)), (S(100), S(900))], fill=(255, 245, 210, 70))
        im.paste(lay, (0, 0), lay); d.ellipse([S(110), S(860), S(610), S(930)], fill=(110, 96, 80))
        ang = 0.08 * math.sin(lt * 3)
        rocker(d, 360, 890, ang)
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); guy(ImageDraw.Draw(lay), 380, 860, SAM, old=True, ll=-70, rl=-70, la=20, ra=20, blink=blinking(lt))
        lay = lay.rotate(-math.degrees(ang), center=(S(360), S(890)), resample=Image.BICUBIC); im.paste(lay, (0, 0), lay)
        f = font(FB, S(110))
        for i, (qx, qy) in enumerate(((180, 380), (540, 330), (380, 220))):
            k = back((lt - 0.4 - i * 0.3) / 0.3)
            if k > 0:
                d.text((S(qx), S(qy - 12 * math.sin(lt * 5 + i))), "?", font=font(FB, S(110 * k)), fill=YEL)
        return im, 1.0 + 0.2 * ease(lt / 3.5), 360, 600, 0
    if s < 42.0:                                                   # 13 Sam's tower shoots up, camera tilts up
        lt = s - 39.2; im = BGS["park"].copy(); d = ImageDraw.Draw(im)
        h = 600 * eout((lt - 0.2) / 1.8); tower(d, 470, 890, h, 120)
        guy(d, 220, 900 + bobv(lt), SAM, old=True, mood="laugh", ra=150, rfa=0, blink=blinking(lt))
        v = 596000 * min(1, h / 600)
        if h > 20: popbox(im, 470, max(170, 850 - h), money_txt(v), 1, 52, fg=(255, 255, 255), bg=(40, 110, 70))
        return im, 1.25 - 0.2 * ease(lt / 1.8), 400, 640 - 200 * ease(lt / 2.0), 0
    if s < 43.0:                                                   # 14 Oops: Max close-up, jaw drop, shake
        lt = s - 42.0; im = BGS["park"].copy(); d = ImageDraw.Draw(im)
        guy(d, 360, 1150, MAX, old=True, mood="shock", sc=1.9)
        popbox(im, 360, 230, "OOPS.", (lt - 0.15) / 0.25, 80, bg=(255, 230, 120))
        return im, 1.0, 360, 520, 6 if lt < 0.5 else 0
    if s < 46.6:                                                   # 15 bar charts
        lt = s - 43.0; im = BGS["chart"].copy(); d = ImageDraw.Draw(im)
        def barpair(y0, title, a, b, amax, ka, labels):
            f = font(FB, S(28)); d.text((S(70), S(y0 - 46)), title, font=f, fill=INK)
            for j, (v, col, nm) in enumerate(((a, (70, 160, 100), "SAM"), (b, (236, 132, 52), "MAX"))):
                w = 470 * v / amax * eout(ka - j * 0.2)
                d.rounded_rectangle([S(150), S(y0 + j * 56), S(150 + max(10, w)), S(y0 + j * 56 + 44)], radius=S(10), fill=col, outline=INK, width=S(3))
                d.text((S(70), S(y0 + j * 56 + 6)), nm, font=font(FB, S(24)), fill=INK)
                if ka > 0.6: d.text((S(160 + w), S(y0 + j * 56 + 6)), labels[j], font=font(FB, S(24)), fill=INK)
        barpair(240, "MONEY PUT IN", 24, 84, 90, (lt - 0.1) / 0.6, ("$24K", "$84K"))
        barpair(480, "YEARS IT GREW", 45, 35, 50, (lt - 1.2) / 0.6, ("45 yrs", "35 yrs"))
        barpair(720, "ENDED WITH", 596, 459, 640, (lt - 2.3) / 0.6, ("$596K", "$459K"))
        return im, 1.0, 360, 560, 0
    lt = s - 46.6; im = BGS["park"].copy(); d = ImageDraw.Draw(im)   # 16 start today: young Sam sprints at the camera, page tears
    sc_ = 0.8 + 1.0 * ease(lt / 2.2)
    guy(d, 360, 900 + 160 * ease(lt / 2.2), SAM, **walk(lt, 3.2, 34), sc=sc_)
    tear = ease((lt - 0.8) / 0.4)
    d.rounded_rectangle([S(230), S(120), S(490), S(330)], radius=S(14), fill=(255, 255, 255), outline=INK, width=S(4))
    d.rounded_rectangle([S(230), S(120), S(490), S(176)], radius=S(14), fill=(225, 60, 60))
    f = font(FB, S(64)); w = d.textlength("TODAY", font=f); d.text((S(360) - w / 2, S(205)), "TODAY", font=f, fill=(40, 140, 70))
    if tear < 1:
        ox, oy, rt = tear * 400, tear * 260, tear
        d.polygon([(S(230 + ox), S(176 + oy)), (S(490 + ox), S(176 + oy - 40 * rt)), (S(490 + ox), S(330 + oy)), (S(230 + ox), S(330 + oy + 30 * rt))], fill=(250, 250, 250), outline=INK)
        f2 = font(FB, S(54)); w2 = d.textlength("LATER", font=f2); d.text((S(360 + ox) - w2 / 2, S(215 + oy)), "LATER", font=f2, fill=(200, 60, 60))
    return im, 1.0, 360, 540, 0

CUTS = [1.6, 6.3, 10.1, 14.0, 17.2, 20.6, 24.2, 30.1, 35.7, 39.2, 42.0, 43.0, 46.6]
def render_pic(s):
    im, z, cx, cy, shake = scene_img(s)
    if shake: cx += shake * math.sin(s * 90); cy += shake * math.cos(s * 77)
    w, h = S(VW) / z, S(TOP) / z
    l = min(max(S(cx) - w / 2, 0), S(VW) - w); tp = min(max(S(cy) - h / 2, 0), S(TOP) - h)
    top = im.crop((int(l), int(tp), int(l + w), int(tp + h))).resize((S(VW), S(TOP)), Image.BICUBIC)
    im.paste(top, (0, 0)); return im
def frame(s):
    im = render_pic(s)
    for c in CUTS:                                                  # whip transition: quick slide + blur
        if c - 0.12 <= s < c + 0.12:
            k = (s - (c - 0.12)) / 0.24
            a = np.asarray(im.crop((0, 0, S(VW), S(TOP))), np.float32)
            off = int((k - 0.5) * S(VW) * 0.5)
            a = np.roll(a, off, axis=1); acc = sum(np.roll(a, int(S(12) * j), axis=1) for j in range(6)) / 6
            im.paste(Image.fromarray(acc.astype(np.uint8)), (0, 0)); break
    badge(im); caption(im, s)
    return im.resize((VW, VH), Image.LANCZOS)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        ts = [float(a) for a in sys.argv[2:]]; ims = [frame(t).resize((180, 320)) for t in ts]
        sh = Image.new("RGB", (180 * len(ims), 320))
        for i, im_ in enumerate(ims): sh.paste(im_, (180 * i, 0))
        sh.save("m2chk.png"); sys.exit()
    os.makedirs("framesMoney2", exist_ok=True); t0 = time.time(); done = 0
    for i in range(int(DUR * FPS)):
        fn = f"framesMoney2/{i:04d}.jpg"
        if os.path.exists(fn): continue
        if time.time() - t0 > 235: break
        frame(i / FPS).save(fn, quality=92); done += 1
    print("rendered", done, "total", len(os.listdir("framesMoney2")), "of", int(DUR * FPS))
