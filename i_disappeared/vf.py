import math, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import char

W, H, FPS, DUR, SS = 1280, 720, 30, 104.0, 2
N = int(FPS * DUR)
random.seed(9)
def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def eout(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def add(p, v): return (p[0] + v[0], p[1] + v[1])
def S(p): return (p[0] * SS, p[1] * SS)
def mix(a, b, k): return tuple(int(x + (y - x) * k) for x, y in zip(a, b))
def cap(d, p1, p2, w, col):
    d.line([S(p1), S(p2)], fill=col, width=int(w * SS)); r = w * SS / 2
    for p in (p1, p2): x, y = S(p); d.ellipse([x - r, y - r, x + r, y + r], fill=col)
def circ(d, c, r, col): x, y = S(c); r *= SS; d.ellipse([x - r, y - r, x + r, y + r], fill=col)
def rect(d, b, col=None, outline=None, w=0, rad=0):
    bb = [v * SS for v in b]
    if rad: d.rounded_rectangle(bb, radius=rad * SS, fill=col, outline=outline, width=int(w * SS))
    else: d.rectangle(bb, fill=col, outline=outline, width=int(w * SS))
def vgrad(top, bot, w=W, h=H):
    t = np.linspace(0, 1, h * SS)[:, None, None]
    return Image.fromarray(np.repeat((np.array(top) * (1 - t) + np.array(bot) * t).astype(np.uint8), w * SS, axis=1))
def glow(r, col, strength):
    n = int(r * 2 * SS); y, x = np.mgrid[0:n, 0:n]; c = n / 2
    a = np.clip(1 - np.sqrt((x - c) ** 2 + (y - c) ** 2) / c, 0, 1) ** 2 * 255 * strength
    im = np.zeros((n, n, 4), np.uint8); im[..., :3] = col; im[..., 3] = a.astype(np.uint8); return Image.fromarray(im, "RGBA")
def put(im, sp, c): im.paste(sp, (int(c[0] * SS - sp.width / 2), int(c[1] * SS - sp.height / 2)), sp)

# (crowd no longer used)
# --- shadowy crowd: faceless dark silhouettes (simple capsule bodies) ---
SIL = (10, 6, 12)
def silhouette(d, hip, lean, ra, la, rl, ll, s=1.0):
    def v(a, l): r = math.radians(a); return (math.sin(r) * l, math.cos(r) * l)
    neck = add(hip, v(180 + lean, 100 * s)); head = add(neck, v(180 + lean, 34 * s))
    for a in (ll, rl): kn = add(hip, v(a, 64 * s)); cap(d, hip, kn, 24 * s, SIL); cap(d, kn, add(kn, v(a * 0.4, 64 * s)), 21 * s, SIL)
    cap(d, hip, neck, 46 * s, SIL)
    for a in (la, ra): el = add(neck, v(a, 52 * s)); cap(d, neck, el, 18 * s, SIL); cap(d, el, add(el, v(a * 1.1, 48 * s)), 16 * s, SIL)
    circ(d, head, 28 * s, SIL)

# --- character placement (rebuilt user character) ---
FEET_C = 1222 * 2; TOP_C = 228 * 2; CX_C = 320 * 2           # canvas coords (SS=2 canvas)
_pc = {}
def place(im, cimg, feet_x, feet_y, height, mult, hunch=0.0, hip_c=700 * 2, rim=None):
    sc = height * SS / (FEET_C - TOP_C)
    hunch = round(hunch / 0.006) * 0.006; mult = tuple(round(m / 0.03) * 0.03 for m in mult)
    key = (id(cimg), hunch, mult, rim, round(sc, 4), hip_c)
    if key not in _pc:
        if len(_pc) > 400: _pc.clear()
        _pc[key] = _make_sprite(cimg, sc, mult, hunch, hip_c, rim)
    c = _pc[key]
    im.paste(c, (int(feet_x * SS - CX_C * sc), int(feet_y * SS - FEET_C * sc)), c)

def _make_sprite(cimg, sc, mult, hunch, hip_c, rim):
    a = np.asarray(cimg).astype(np.float32)
    if hunch:   # lean the upper body forward from the hips: head stays with the torso
        Hc = a.shape[0]; out = np.zeros_like(a)
        for y in range(0, hip_c, 4):
            sh = int(hunch * (hip_c - y)); blk = slice(y, min(y + 4, hip_c))
            if sh > 0: out[blk, sh:] = a[blk, :-sh]
            else: out[blk] = a[blk]
        out[hip_c:] = a[hip_c:]; a = out
    a[..., :3] *= np.array(mult, np.float32)
    if rim is not None:   # coloured edge light on the back of the figure
        al = a[..., 3] > 0; edge = al & ~np.roll(al, -10, axis=1)
        a[edge, :3] = a[edge, :3] * 0.4 + np.array(rim, np.float32) * 0.6
    c = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    return c.resize((int(c.width * sc), int(c.height * sc)), Image.LANCZOS)




# ======================================================================
#  SHARED
# ======================================================================
DCOL = [(255, 40, 120), (60, 120, 255), (170, 60, 255), (255, 80, 40), (40, 220, 200)]
def char_sprite(view, h, mult, rim=None, hunch=0.0, hip_c=1400, **pose):
    return char.render(view, **pose), h, mult, rim, hunch, hip_c
def put_char(im, spec, fx, fy):
    cimg, h, mult, rim, hunch, hip_c = spec
    place(im, cimg, fx, fy, h, mult, hunch=hunch, hip_c=hip_c, rim=rim)
DROPS = [(random.uniform(-200, W + 200), random.uniform(0, H), random.uniform(900, 1300), random.uniform(18, 34), random.random()) for _ in range(260)]
def rain(d, t, slant=-0.15, dens=1.0, col=(120, 140, 175), box=(0, 0, W, H)):
    for x, y, sp, ln_, b in DROPS:
        if b > dens: continue
        yy = (y + sp * t) % (H + 80) - 40; xx = x + slant * yy
        if box[0] <= xx <= box[2] and box[1] <= yy <= box[3]:
            d.line([S((xx, yy)), S((xx + slant * ln_, yy + ln_))], fill=mix(col, (230, 235, 245), b * 0.4), width=SS)

# ======================================================================
#  A + B : roadside bar -> one continuous zoom -> disco room
# ======================================================================
def bg_room():
    im = vgrad((12, 6, 18), (20, 10, 24)); d = ImageDraw.Draw(im)
    rect(d, (0, 600, W, H), (10, 6, 12)); rect(d, (0, 596, W, 602), (34, 20, 36))
    for i in range(2):
        x = 1040 + i * 120; rect(d, (x, 420, x + 100, 600), (16, 14, 18), rad=6)
        for cy, r in ((470, 26), (548, 34)): circ(d, (x + 50, cy), r, (30, 26, 34)); circ(d, (x + 50, cy), r * 0.45, (12, 10, 14))
    d.line([S((700, 0)), S((700, 64))], fill=(60, 56, 64), width=2 * SS)
    return im
BGR = bg_room()
rndp = random.Random(12)
SPOTS = [(rndp.uniform(0, 1), rndp.uniform(20, 590), rndp.choice(DCOL), rndp.uniform(3, 7)) for _ in range(70)]
def disco(t, power):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    rot = t * 0.35
    for k in range(6):
        a = rot * 2 * math.pi + k * math.pi / 3; c = DCOL[k % 5]; sp = 0.05
        d.polygon([(700, 90), (700 + math.cos(a - sp) * 1400, 190 + abs(math.sin(a - sp)) * 900),
                   (700 + math.cos(a + sp) * 1400, 190 + abs(math.sin(a + sp)) * 900)], fill=c + (int(34 * power),))
    for k, c in enumerate(((255, 30, 90), (90, 60, 255))):
        a = math.sin(t * 0.9 + k * 2.1) * 0.6; x0 = 40 if k == 0 else 1240; tx = 640 + math.sin(a) * 600
        d.polygon([(x0, 0), (tx - 120, 600), (tx + 120, 600)], fill=c + (int(26 * power),))
        d.ellipse([tx - 150, 580, tx + 150, 620], fill=c + (int(60 * power),))
    for u, y, c, r in SPOTS:
        x = ((u + t * 0.06) % 1.0) * (W + 100) - 50; tw = 0.6 + 0.4 * math.sin(t * 7 + u * 40)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (int(170 * power * tw),))
    return lay.filter(ImageFilter.GaussianBlur(1.2))
def ball(d, t, power):
    cx, cy, r = 700, 90, 30
    circ(d, (cx, cy), r, (110, 110, 120))
    for i in range(-3, 4):
        for j in range(-3, 4):
            x = cx + (i + (t * 2.0) % 1) * 8.5; y = cy + j * 8.5
            if (x - cx) ** 2 + (y - cy) ** 2 < (r - 4) ** 2:
                v = 140 + int(110 * (0.5 + 0.5 * math.sin(t * 6 + i * 1.7 + j)))
                rect(d, (x - 3.2, y - 3.2, x + 3.2, y + 3.2), (v, v, min(255, v + 20)))
    for k in range(3):
        a = t * 3 + k * 2.1; sx, sy = cx + math.cos(a) * 18, cy + math.sin(a * 1.3) * 18; s = 6 + 4 * math.sin(t * 9 + k)
        d.line([S((sx - s, sy)), S((sx + s, sy))], fill=(255, 255, 255), width=SS); d.line([S((sx, sy - s)), S((sx, sy + s))], fill=(255, 255, 255), width=SS)

def dancers_layer(t, power):
    """a few dancers behind him, each with their OWN moves and speed"""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    global SS
    old = SS; SS = 1
    # 1: arms up, swaying side to side
    p = t * 2.1; silhouette(d, (230 + 6 * math.sin(p * 0.5), 455 + 5 * abs(math.sin(p))), 5 * math.sin(p * 0.5), 150 + 25 * math.sin(p), -150 - 25 * math.sin(p + 1.4), 4 * math.sin(p), -4 * math.sin(p), 1.15)
    # 2: side-steps with bent arms
    p = t * 1.4; x = 370 + 32 * math.sin(p); silhouette(d, (x, 450 + 4 * abs(math.sin(p * 2))), 7 * math.sin(p), 55 + 30 * math.sin(p * 2), -55 + 30 * math.sin(p * 2), 14 * math.sin(p), -14 * math.sin(p), 1.2)
    # 3: jumping, one fist pumping
    p = t * 3.2; silhouette(d, (930, 448 - 16 * abs(math.sin(p))), 0, 168 + 14 * math.sin(p * 2), -25, 10 * abs(math.sin(p)), -10 * abs(math.sin(p)), 1.18)
    # 4: slow, loose sway
    p = t * 1.0; silhouette(d, (1080 + 10 * math.sin(p), 462), 11 * math.sin(p), 25 + 15 * math.sin(p + 1), -30 + 15 * math.sin(p), 3, -3, 1.05)
    SS = old
    lay = lay.filter(ImageFilter.GaussianBlur(1.6))
    a = np.asarray(lay).copy(); a[..., 3] = (a[..., 3] * (0.35 + 0.65 * power)).astype(np.uint8)
    return Image.fromarray(a).resize((W * SS, H * SS), Image.BILINEAR)

FACE = (430, 300)
def interior(t):
    im = BGR.copy()
    dull = ease((t - 12.0) / 5.0); power = 1.0 - 0.75 * dull
    beat = max(0, math.cos(t * 2 * math.pi * 2)) ** 6
    lay = disco(t * (1 - 0.6 * dull), power * (0.75 + 0.25 * beat)).resize((W * SS, H * SS), Image.BILINEAR)
    im.paste(lay, (0, 0), lay)
    dl = dancers_layer(t * (1 - 0.5 * dull), power); im.paste(dl, (0, 0), dl)
    d = ImageDraw.Draw(im); ball(d, t, power)
    slide = ease((t - 12.3) / 2.0)
    mood = "longing" if t < 12.2 else "sad"; look = 5 if t < 12.2 else 0
    cimg = char.render("front", ra=8, rfa=-24, la=6, lfa=-4, cup=t < 12.2, mood=mood, look=look)
    breath = math.sin(t * 2 * math.pi / 3.6)
    mult = (0.86 - 0.22 * dull, 0.74 - 0.2 * dull, 0.9 - 0.16 * dull)
    place(im, cimg, 420, 1060 + 200 * slide + 4 * breath, 860, mult, hunch=0.06 * slide, hip_c=1300, rim=DCOL[int(t * 2) % 5])
    return im

WX0, WY0, WW, WH = 520, 330, 288, 162
def bg_bar():
    im = vgrad((8, 12, 34), (40, 46, 78)); d = ImageDraw.Draw(im)
    rnd = random.Random(4)
    for _ in range(80): x, y = rnd.uniform(0, W), rnd.uniform(0, 260); circ(d, (x, y), rnd.uniform(0.6, 1.5), (190, 195, 220))
    put(im, glow(150, (200, 210, 255), 0.35), (1120, 100)); circ(d, (1120, 100), 34, (236, 238, 230)); circ(d, (1110, 92), 6, (214, 216, 208))
    d.polygon([S((0, 430)), S((160, 360)), S((330, 410)), S((520, 340)), S((760, 400)), S((980, 350)), S((1280, 420)), S((1280, 470)), S((0, 470))], fill=(24, 28, 46))   # hills
    rect(d, (0, 460, W, H), (30, 30, 34))                                                           # fields/ground
    for x in (60, 1210):                                                                             # telephone poles
        rect(d, (x - 5, 230, x + 5, 600), (40, 32, 28)); rect(d, (x - 36, 250, x + 36, 258), (40, 32, 28))
    for yo in (252, 256): d.line([S((60, yo)), S((640, yo + 60)), S((1210, yo))], fill=(20, 20, 24), width=2 * SS)
    # the bar: long wooden building, moonlit
    rect(d, (300, 270, 1010, 620), (92, 66, 52))
    for x in range(300, 1010, 22): rect(d, (x, 270, x + 2, 620), (78, 56, 44))
    rect(d, (285, 256, 1025, 274), (60, 44, 38)); rect(d, (285, 254, 1025, 258), (140, 120, 110))
    # roof sign on posts
    rect(d, (520, 160, 528, 256), (50, 44, 40)); rect(d, (800, 160, 808, 256), (50, 44, 40))
    rect(d, (480, 120, 850, 196), (24, 20, 22), rad=8); rect(d, (480, 120, 850, 196), outline=(70, 60, 60), w=3, rad=8)
    # small dark window, door with warm light, porch lamp
    rect(d, (340, 340, 450, 440), (16, 14, 22)); rect(d, (336, 336, 454, 444), outline=(200, 190, 175), w=5)
    rect(d, (860, 420, 950, 620), (60, 36, 30)); rect(d, (856, 416, 954, 620), outline=(200, 190, 175), w=5)
    rect(d, (868, 428, 942, 470), (230, 170, 90)); circ(d, (935, 530), 5, (230, 200, 110))
    put(im, glow(80, (255, 190, 110), 0.6), (980, 400)); circ(d, (980, 400), 7, (255, 220, 150))
    # parking lot, truck, lamp post
    rect(d, (0, 620, W, H), (52, 48, 46))
    rnd = random.Random(8)
    for _ in range(260): x, y = rnd.uniform(0, W), rnd.uniform(625, H); circ(d, (x, y), rnd.uniform(0.8, 1.8), (70, 66, 62))
    d.polygon([S((60, 640)), S((90, 600)), S((170, 596)), S((190, 620)), S((260, 622)), S((262, 660)), S((60, 662))], fill=(26, 30, 40))   # pickup
    rect(d, (100, 604, 160, 620), (60, 70, 96)); circ(d, (100, 664), 18, (14, 14, 16)); circ(d, (225, 664), 18, (14, 14, 16))
    rect(d, (1100, 380, 1108, 640), (50, 50, 56)); rect(d, (1080, 376, 1128, 386), (50, 50, 56))
    put(im, glow(160, (255, 200, 120), 0.28), (1104, 520)); circ(d, (1104, 392), 6, (255, 225, 160))
    rect(d, (WX0 - 10, WY0 - 10, WX0 + WW + 10, WY0 + WH + 10), (200, 190, 175))
    rect(d, (WX0 - 18, WY0 + WH + 10, WX0 + WW + 18, WY0 + WH + 20), (170, 160, 150))
    return im
BGBAR = bg_bar()
NEON_F = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf", 46 * SS)
def neon(im, t):
    flick = 0.25 if (int(t * 9) % 23 == 0 or int(t * 9) % 31 == 0) else 1.0
    lay = Image.new("RGBA", (380 * SS, 90 * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    tw = d.textlength("THE LAST EXIT", font=NEON_F)
    d.text(((380 * SS - tw) / 2, 14 * SS), "THE LAST EXIT", font=NEON_F, fill=(255, 60, 90, int(255 * flick)))
    g = lay.filter(ImageFilter.GaussianBlur(8 * SS)); im.paste(g, (475 * SS, 113 * SS), g); im.paste(g, (475 * SS, 113 * SS), g)
    im.paste(lay, (475 * SS, 113 * SS), lay)

HOUSE_C = (660, 400); ZW = W / WW; LMAX = math.log(ZW * 1.75)
def camera_ab(t):
    u = min(1, t / 9.0); L = LMAX * (u * u * (3 - 2 * u)) + 0.02 * max(0, t - 9.0); Z = math.exp(L)
    g = ease(L / (math.log(ZW) * 0.85))
    hfrac = ease((L - math.log(ZW) * 0.55) / (LMAX - math.log(ZW) * 0.55))
    sl = ease((t - 12.3) / 2.0)
    ci = (640 + (FACE[0] - 640) * hfrac, 360 + (FACE[1] + 190 * sl - 360) * hfrac)
    ce = (WX0 + ci[0] / ZW, WY0 + ci[1] / ZW)
    ce = (HOUSE_C[0] + (ce[0] - HOUSE_C[0]) * g, HOUSE_C[1] + (ce[1] - HOUSE_C[1]) * g)
    return Z, ce, ci
_yy, _xx = np.mgrid[0:144, 0:256]
STREAK = Image.fromarray(((np.abs(((_xx + _yy * 0.8) / 256) % 1.0 - 0.35) < 0.06) * 90).astype(np.uint8))
def shot_ab(t):
    Z, ce, ci = camera_ab(t); room = interior(t)
    if Z < ZW * 1.02:
        vw, vh = W / Z, H / Z; l, tp = ce[0] - vw / 2, ce[1] - vh / 2
        ext = BGBAR.copy(); neon(ext, t)
        beat = max(0, math.cos(t * 2 * math.pi * 2)) ** 6
        put(ext, glow(240, DCOL[int(t * 2) % 5], 0.16 + 0.14 * beat), (WX0 + WW / 2, 640))
        out = ext.crop((int(l * SS), int(tp * SS), int((l + vw) * SS), int((tp + vh) * SS))).resize((W, H), Image.BICUBIC)
        sx0 = (WX0 - l) * Z; sy0 = (WY0 - tp) * Z; sw, sh = WW * Z, WH * Z
        pane = room.resize((max(2, int(sw)), max(2, int(sh))), Image.BILINEAR)
        ga = 0.32 * (1 - ease((Z - ZW * 0.55) / (ZW * 0.45)))
        if ga > 0.01:
            pane = Image.blend(pane, Image.new("RGB", pane.size, (90, 110, 150)), ga)
            m = STREAK.resize(pane.size, Image.BILINEAR).point(lambda v: int(v * ga * 0.8)); pane.paste((255, 255, 255), (0, 0), m)
        out.paste(pane, (int(round(sx0)), int(round(sy0))))
        return out, Z
    Zi = Z / ZW; vw, vh = W / Zi, H / Zi
    l = min(max(ci[0] - vw / 2, 0), W - vw); tp = min(max(ci[1] - vh / 2, 0), H - vh)
    return room.crop((int(l * SS), int(tp * SS), int((l + vw) * SS), int((tp + vh) * SS))).resize((W, H), Image.BICUBIC), Z

# ======================================================================
#  generic crop helper for the other scenes
# ======================================================================
def cam(im, zm, cx, cy):
    w, h = W * SS / zm, H * SS / zm
    l = min(max(cx * SS - w / 2, 0), W * SS - w); tp = min(max(cy * SS - h / 2, 0), H * SS - h)
    return im.crop((int(l), int(tp), int(l + w), int(tp + h))).resize((W, H), Image.BICUBIC)

# ======================================================================
#  C : walking home in the rain (20-28)   |   H : running at dawn (64-69)
# ======================================================================
def street_bg(sky_top, sky_bot, bld, road):
    im = vgrad(sky_top, sky_bot); return im
CITY = Image.new("RGBA", (W * 2 * SS, 360 * SS), (0, 0, 0, 0)); dc = ImageDraw.Draw(CITY)
rnd = random.Random(11)
for i in range(30):
    bx = i * 86; bh = 120 + rnd.random() * 230
    rect(dc, (bx, 360 - bh, bx + 80, 360), (255, 255, 255))
CITYM = CITY.split()[3]
WINS = [(i * 86 + 12 + (j % 3) * 22, 360 - 40 - (j // 3) * 30) for i in range(30) for j in range(12) if rnd.random() < 0.18]
def street(t, sky, bcol, lampc, speed, dens, ground):
    im = vgrad(*sky)
    off = int((t * speed * 0.25) % W) * SS
    lay = Image.new("RGB", (W * SS, 360 * SS), bcol); m = CITYM.crop((off, 0, off + W * SS, 360 * SS))
    im.paste(lay, (0, 260 * SS), m); d = ImageDraw.Draw(im)
    for x, y in WINS:
        xx = x - (t * speed * 0.25) % W
        if 0 <= xx < W: rect(d, (xx, 260 + y, xx + 8, 270 + y), (210, 170, 100))
    rect(d, (0, 600, W, H), ground); rect(d, (0, 596, W, 604), mix(ground, (255, 255, 255), 0.15))
    for i in range(3):
        x = (i * 470 + 900 - speed * t) % 1410 - 200
        put(im, glow(150, lampc, 0.35), (x + 46, 400))
        rect(d, (x - 4, 330, x + 4, 600), (60, 62, 70)); rect(d, (x - 4, 326, x + 50, 334), (60, 62, 70)); circ(d, (x + 46, 340), 7, lampc)
        for j in range(8): rect(d, (x + 40 - j, 612 + j * 13, x + 52 + j, 618 + j * 13), mix(ground, lampc, 0.45 - j * 0.05))
    return im, d

def shot_c(t):     # walk home, night rain
    lt = t - 20
    im, d = street(lt, ((6, 8, 18), (16, 20, 34)), (12, 14, 22), (255, 190, 110), 150, 1.0, (16, 18, 24))
    p = lt * 2 * math.pi * 0.85; sw = int(round(20 * math.sin(p) / 4)) * 4
    cimg = char.render("side", outfit="hoodie", swing=sw, eyes="open")
    place(im, cimg, 520, 600 + 2 * abs(math.sin(p)), 330, (0.5, 0.52, 0.62), hunch=0.03, hip_c=1400, rim=(255, 190, 120))
    rain(d, lt * 1.1, slant=-0.12, dens=1.0)
    return cam(im, 1.12 + 0.08 * ease(lt / 8), 560, 470)

def shot_h(t):     # running at dawn in the rain, hood up
    lt = t - 64
    im, d = street(lt, ((52, 66, 100), (150, 140, 150)), (36, 42, 60), (255, 220, 170), 520, 0.8, (40, 44, 54))
    p = lt * 2 * math.pi * 1.5; sw = int(round(34 * math.sin(p) / 4)) * 4
    cimg = char.render("side", outfit="hoodie", hood=True, swing=sw, arms=(-sw, sw), fore=(-sw + 80, sw + 80))
    place(im, cimg, 560, 600 - 8 * abs(math.sin(p)), 330, (0.75, 0.75, 0.85), hunch=0.05, hip_c=1400)
    rain(d, lt * 1.3, slant=-0.3, dens=0.8, col=(170, 180, 200))
    return cam(im, 1.15 + 0.03 * math.sin(lt * 9), 580 + 4 * math.sin(lt * 13), 470)

# ======================================================================
#  D : the habit (28-36)  black + orange       J : sleeping (77-85)
# ======================================================================
def bg_bed(col_wall, col_bed, col_floor):
    im = vgrad(col_wall, mix(col_wall, (0, 0, 0), 0.3)); d = ImageDraw.Draw(im)
    rect(d, (0, 610, W, H), col_floor)
    rect(d, (240, 440, 300, 610), mix(col_bed, (0, 0, 0), 0.4), rad=6)
    rect(d, (280, 520, 760, 572), col_bed, rad=14); rect(d, (300, 500, 400, 526), mix(col_bed, (255, 255, 255), 0.25), rad=12)
    rect(d, (280, 572, 760, 586), mix(col_bed, (0, 0, 0), 0.5)); rect(d, (290, 586, 310, 610), mix(col_bed, (0, 0, 0), 0.5)); rect(d, (730, 586, 750, 610), mix(col_bed, (0, 0, 0), 0.5))
    return im
BG_D = bg_bed((8, 6, 6), (26, 18, 14), (6, 5, 5))
ORANGE = glow(260, (255, 120, 30), 0.55)
PHONE_F = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf", 30 * SS)
def shot_d(t):
    lt = t - 28
    im = BG_D.copy(); d = ImageDraw.Draw(im)
    flick = 0.85 + 0.15 * math.sin(lt * 11) * math.sin(lt * 4.3)
    put(im, ORANGE, (690, 400))
    cimg = char.render("side", outfit="hoodie", sit=True, arms=(20, 24), fore=(165, 168), phone=False)
    place(im, cimg, 560, 734, 300, (0.5 * flick + 0.25, 0.3 * flick + 0.12, 0.18), hunch=0.12, hip_c=1400, rim=(255, 130, 40))
    # the phone (black + orange screen with an X), held up near his face
    px, py = 664, 438
    rect(d, (px - 13, py - 22, px + 13, py + 22), (10, 10, 12), rad=4); rect(d, (px - 10, py - 18, px + 10, py + 18), (255, 110, 25), rad=2)
    d.line([S((px - 7, py - 12)), S((px + 7, py + 12))], fill=(10, 10, 12), width=3 * SS); d.line([S((px + 7, py - 12)), S((px - 7, py + 12))], fill=(10, 10, 12), width=3 * SS)
    z = 1.05 + 2.4 * ease((lt - 2.5) / 5.0)
    return cam(im, z, 560 + (px - 560) * ease((lt - 2.0) / 4.0), 460 + (py - 460) * ease((lt - 2.0) / 4.0))

BG_J = bg_bed((14, 20, 40), (40, 52, 90), (10, 12, 22))
def bg_j_extra(im):
    d = ImageDraw.Draw(im)
    rect(d, (900, 480, 1080, 610), (26, 30, 50), rad=4); rect(d, (900, 476, 1080, 486), (34, 40, 64))   # dresser
    rect(d, (970, 462, 1010, 476), (12, 12, 16), rad=3)                                                 # phone, face down
    rect(d, (520, 120, 720, 330), (20, 30, 64)); rect(d, (516, 116, 724, 334), outline=(60, 70, 100), w=6)  # window
    put(im, glow(200, (110, 140, 220), 0.2), (620, 230)); circ(d, (680, 170), 14, (220, 225, 235))
BG_J2 = BG_J.copy(); bg_j_extra(BG_J2)
_lying = {}
def lying_sprite():
    if "s" not in _lying:
        c = char.render("side", outfit="hoodie", eyes="closed").rotate(90, expand=True)
        a = np.asarray(c).astype(np.float32); a[..., :3] *= np.array((0.55, 0.6, 0.8)); c = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
        c = c.crop(c.getbbox())
        sc = 430 * SS / c.width; _lying["s"] = c.resize((int(c.width * sc), int(c.height * sc)), Image.LANCZOS)
    return _lying["s"]
def shot_j(t):
    lt = t - 77
    im = BG_J2.copy(); d = ImageDraw.Draw(im)
    sp = lying_sprite(); br = math.sin(lt * 2 * math.pi / 4.2)
    im.paste(sp, (310 * SS, int((522 - sp.height / SS * 0.8 + 1.5 * br) * SS)), sp)
    rect(d, (430, 500 + 1.5 * br, 762, 560), (52, 66, 112), rad=18)                                 # blanket over him
    d.line([S((440, 506 + 1.5 * br)), S((752, 506 + 1.5 * br))], fill=(70, 86, 140), width=2 * SS)
    for k in range(3):                                                                               # little z's
        ph = (lt * 0.5 + k / 3) % 1.0; zx, zy = 380 + 30 * ph + k * 6, 470 - 90 * ph
        f = ImageFont.truetype("/usr/share/fonts/truetype/crosextra/Caladea-Regular.ttf", int((14 + 10 * ph) * SS))
        d.text(S((zx, zy)), "z", font=f, fill=(150, 170, 220))
    return cam(im, 1.15 + 0.12 * ease(lt / 8), 560, 460)

# ======================================================================
#  E/F : bathroom mirror, grey morning (36-57.4)   K : warm (85-104)
# ======================================================================
def bg_bath(wall, light):
    im = vgrad(wall, mix(wall, (0, 0, 0), 0.35)); d = ImageDraw.Draw(im)
    for x in range(0, W, 60): d.line([S((x, 0)), S((x, 600))], fill=mix(wall, (0, 0, 0), 0.18), width=SS)
    for y in range(0, 600, 60): d.line([S((0, y)), S((W, y))], fill=mix(wall, (0, 0, 0), 0.18), width=SS)
    rect(d, (360, 40, 920, 610), (30, 30, 34))                       # mirror frame
    return im
def mirror_inner(light):
    m = vgrad(mix(light, (0, 0, 0), 0.55), mix(light, (0, 0, 0), 0.75), 540, 560)
    d = ImageDraw.Draw(m)
    for x in range(0, 540, 60): d.line([(x * SS, 0), (x * SS, 560 * SS)], fill=mix(light, (0, 0, 0), 0.62), width=SS)
    return m
def bath_front(wall):
    im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rect(d, (300, 600, 980, 640), mix(wall, (255, 255, 255), 0.35), rad=6)          # counter
    rect(d, (320, 640, 960, H), mix(wall, (0, 0, 0), 0.25))
    d.ellipse([S((560, 606))[0], S((560, 606))[1], S((720, 626))[0], S((720, 626))[1]], fill=mix(wall, (0, 0, 0), 0.5))
    rect(d, (632, 572, 648, 610), (180, 182, 188), rad=4); rect(d, (632, 572, 676, 584), (180, 182, 188), rad=4)   # tap
    return im
GREY_W, WARM_W = (78, 84, 94), (120, 96, 72)
BATH = {"grey": (bg_bath(GREY_W, None), mirror_inner((150, 160, 175)), bath_front(GREY_W)),
        "warm": (bg_bath(WARM_W, None), mirror_inner((255, 200, 140)), bath_front(WARM_W))}
def mirror_shot(kind, lt, sprites, mult, warmglow=0.0, nod=0.0, dark=0.0, zoom=(1.0, 1.3), dur=18.0):
    bg, inner, front = BATH[kind]
    im = bg.copy(); inn = inner.copy()
    br = math.sin(lt * 2 * math.pi / 3.8)
    for cimg, alpha in sprites:
        if alpha <= 0.01: continue
        layer = Image.new("RGBA", inn.size, (0, 0, 0, 0))
        place(layer, cimg, 270, 980 + 3 * br + nod, 900, mult, hip_c=1300)
        if alpha < 0.99: a = np.asarray(layer).copy(); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8); layer = Image.fromarray(a)
        inn.paste(layer, (0, 0), layer)
    if warmglow > 0: g = glow(330, (255, 190, 110), 0.5 * warmglow); inn.paste(g, (int(270 * SS - g.width / 2), int(260 * SS - g.height / 2)), g)
    im.paste(inn, (370 * SS, 50 * SS)); im.paste(front, (0, 0), front)
    d = ImageDraw.Draw(im); rect(d, (370, 50, 910, 600), outline=(200, 205, 212), w=3)
    if dark > 0: im = Image.blend(im, Image.new("RGB", im.size, (0, 0, 0)), dark)
    z = zoom[0] + (zoom[1] - zoom[0]) * ease(lt / dur)
    return cam(im, z, 640, 300)

def shot_ef(t):
    lt = t - 36
    nod = 0
    if 13.5 < lt < 14.7: nod = 9 * math.sin((lt - 13.5) / 1.2 * 2 * math.pi) ** 2      # slow nod (49.5-50.7)
    hk = ease((lt - 19.0) / 0.6)                                                         # hood up at 55.0
    down = char.render("front", outfit="hoodie", mood="sad")
    up = char.render("front", outfit="hoodie", hood=True, mood="sad")
    return mirror_shot("grey", lt, [(down, 1 - hk), (up, hk)], (0.78, 0.8, 0.86), nod=nod, dark=0.25 * ease((lt - 19.5) / 1.8), zoom=(1.0, 1.4), dur=21.4)

def shot_k(t):
    lt = t - 85
    hk = 1 - ease((lt - 12.0) / 0.6)                                                     # hood comes down at 97.0
    up = char.render("front", outfit="hoodie", hood=True, mood="sad")
    me = char.render("front", outfit="hoodie", mood="smile")
    warm = 0.4 + 0.6 * ease((lt - 11.5) / 2.0)
    return mirror_shot("warm", lt, [(up, hk), (me, 1 - hk)], (0.95, 0.9, 0.82), warmglow=warm, zoom=(1.0, 1.45), dur=19.0)

# ======================================================================
#  G : 6 AM (60-64)        I : outdoor gym at night (69-77)
# ======================================================================
BG_G = bg_bed((40, 50, 78), (60, 70, 100), (24, 28, 40))
CLOCK_F = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf", 34 * SS)
def shot_g(t):
    lt = t - 60
    im = BG_G.copy(); d = ImageDraw.Draw(im)
    rect(d, (820, 500, 920, 610), (34, 38, 56), rad=4); rect(d, (830, 470, 910, 500), (14, 14, 18), rad=6)   # nightstand + clock
    txt = "5:59" if lt < 1.0 else "6:00"; tw = d.textlength(txt, font=CLOCK_F)
    d.text((870 * SS - tw / 2, 468 * SS), txt, font=CLOCK_F, fill=(255, 50, 50)); put(im, glow(50, (255, 40, 40), 0.35), (870, 486))
    stand = ease((lt - 2.6) / 0.4)
    sit = char.render("side", outfit="hoodie", hood=True, sit=True, arms=(26, 34))
    st = char.render("side", outfit="hoodie", hood=True)
    for cimg, a, fy in ((sit, 1 - stand, 734), (st, stand, 610)):
        if a > 0.01:
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); place(lay, cimg, 560 if cimg is sit else 690, fy, 300, (0.6, 0.65, 0.8), hip_c=1400)
            if a < 0.99: arr = np.asarray(lay).copy(); arr[..., 3] = (arr[..., 3] * a).astype(np.uint8); lay = Image.fromarray(arr)
            im.paste(lay, (0, 0), lay)
    k = ease((lt - 1.2) / 1.6)
    return cam(im, 2.4 - 1.25 * k, 870 + (640 - 870) * k, 486 + (430 - 486) * k)

def bg_gym():
    im = vgrad((4, 5, 10), (10, 12, 18)); d = ImageDraw.Draw(im)
    rect(d, (0, 600, W, H), (20, 20, 22))
    for x in range(0, W, 26):                                     # chain-link fence
        d.line([S((x, 250)), S((x + 26, 600))], fill=(36, 38, 44), width=SS); d.line([S((x + 26, 250)), S((x, 600))], fill=(36, 38, 44), width=SS)
    rect(d, (0, 246, W, 252), (50, 52, 58))
    rect(d, (880, 240, 892, 600), (70, 72, 80)); rect(d, (1100, 240, 1112, 600), (70, 72, 80)); rect(d, (880, 240, 1112, 252), (90, 92, 100))  # pull-up bar
    rect(d, (180, 470, 400, 600), (30, 30, 34)); 
    for k in range(4): circ(d, (210 + k * 55, 540), 24, (44, 44, 50)); circ(d, (210 + k * 55, 540), 8, (20, 20, 24))   # plates
    rect(d, (600, 80, 610, 600), (40, 40, 46)); rect(d, (560, 70, 650, 90), (60, 60, 66))           # flood light pole
    cone = Image.new("RGBA", im.size, (0, 0, 0, 0)); cd = ImageDraw.Draw(cone)
    cd.polygon([S((575, 90)), S((640, 90)), S((900, 610)), S((340, 610))], fill=(220, 225, 240, 34))
    im.paste(cone.filter(ImageFilter.GaussianBlur(12)), (0, 0), cone.filter(ImageFilter.GaussianBlur(12)))
    put(im, glow(60, (240, 245, 255), 0.8), (606, 86)); put(im, glow(280, (180, 190, 220), 0.18), (620, 600))
    return im
BG_I = bg_gym()
def shot_i(t):
    lt = t - 69
    im = BG_I.copy()
    c = 0.5 - 0.5 * math.cos(lt * 2 * math.pi / 1.6); fa = int(round((10 + 140 * c) / 10)) * 10
    cimg = char.render("side", outfit="hoodie", hood=True, arms=(0, 4), fore=(fa, fa), dumbbell=True)
    place(im, cimg, 620, 606, 330, (0.72, 0.74, 0.82), hunch=0.01, hip_c=1400, rim=(220, 230, 255))
    return cam(im, 1.2 + 0.25 * ease(lt / 8), 640, 430)

# ======================================================================
#  timeline
# ======================================================================
SHOTS = [(0, 20, None), (20, 28, shot_c), (28, 36, shot_d), (36, 57.4, shot_ef), (57.4, 60, "black"),
         (60, 64, shot_g), (64, 69, shot_h), (69, 77, shot_i), (77, 85, shot_j), (85, 104, shot_k)]
_lastZ = [99.0]
def raw_shot(t):
    for a, b, f in SHOTS:
        if a <= t < b or (b == 104 and t >= a):
            if f is None: img, Z = shot_ab(t); _lastZ[0] = Z; return img
            _lastZ[0] = 99.0
            if f == "black": return Image.new("RGB", (W, H), (0, 0, 0))
            return f(t)
    return Image.new("RGB", (W, H), (0, 0, 0))
def scene(t):
    for cut in (20, 28, 36, 60, 64, 69, 77, 85):          # soft dissolves (57.4 stays a hard cut)
        if cut - 0.35 <= t < cut + 0.35:
            k = ease((t - (cut - 0.35)) / 0.7)
            a = raw_shot(min(t, cut - 0.01)); b = raw_shot(max(t, cut)); z = _lastZ[0]
            if cut == 20: b = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), b, 1.0)
            return Image.blend(a, b, k)
    img = raw_shot(t)
    if t > 102.3: img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), ease((t - 102.3) / 1.6))
    return img

# ---------------- text ----------------
F = ImageFont.truetype("/usr/share/fonts/truetype/crosextra/Caladea-Regular.ttf", 66)
FB = ImageFont.truetype("/usr/share/fonts/truetype/crosextra/Caladea-Bold.ttf", 100)
BIG = {"ALONE.", "I DISAPPEARED.", "THE REAL ME.", "Depressed."}
# start, group, text, x, y, align
LINES = [(0.8, 0, "Thursday night \u2014", 36, 175, "l"), (2.9, 0, "a party.", 1210, 590, "r"),
         (6.8, 1, "I wanted to be noticed.", 1210, 90, "r"), (9.3, 1, "But I felt\nI wasn't enough.", 1210, 330, "r"),
         (12.3, 2, "I was weak.", 70, 330, "l"),
         (15.8, 3, "I was ashamed\nof myself.", 70, 80, "l"), (18.0, 3, "Depressed.", 1210, 540, "r"),
         (21.0, 4, "I went home.", 1210, 80, "r"),
         (28.8, 5, "And\u2026", 70, 80, "l"), (30.6, 5, "I did a bad habit\nbefore bed.", 70, 500, "l"),
         (36.8, 6, "I woke up,", 70, 70, "l"), (38.8, 6, "and I felt terrible,", 1210, 200, "r"), (40.6, 6, "ashamed,", 70, 400, "l"), (42.2, 6, "ALONE.", 1210, 520, "r"),
         (46.0, 7, "I thought\nto myself\u2026", 70, 120, "l"), (49.0, 7, "I cannot go on.", 1210, 470, "r"),
         (54.2, 8, "So\u2026", 70, 120, "l"), (56.0, 8, "I DISAPPEARED.", 640, 300, "c"),
         (60.6, 9, "I disappeared\nfrom my bed at 6 AM.", 70, 60, "l"),
         (69.6, 10, "I disappeared from those\nparties late at night.", 70, 60, "l"),
         (77.6, 11, "I disappeared from my\nphone before bed.", 1210, 60, "r"),
         (85.6, 12, "Where did I go,\nyou ask?", 70, 80, "l"), (88.6, 12, "I went to myself.", 1210, 450, "r"),
         (91.4, 13, "'Cause I don't know\nwho the other guy was,", 70, 70, "l"), (95.0, 13, "but THIS is me.", 1210, 470, "r"),
         (97.6, 14, "THE REAL ME.", 640, 560, "c")]
GEND = {0: 5.3, 1: 12.0, 2: 15.0, 3: 19.6, 4: 27.6, 5: 35.6, 6: 45.4, 7: 53.6, 8: 59.7, 9: 68.6, 10: 76.6, 11: 84.6, 12: 90.8, 13: 97.2, 14: 102.6}
def tl(txt):
    f = FB if txt in BIG else F
    lines = txt.split("\n"); d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    wmax = int(max(d0.textlength(l, font=f) for l in lines)); lh = int(f.size * 1.18)
    im = Image.new("L", (wmax + 80, lh * len(lines) + 50), 0); d = ImageDraw.Draw(im)
    return im, lines, f, lh
_lay_cache = {}
def layer_for(i, al):
    if i in _lay_cache: return _lay_cache[i]
    txt = LINES[i][2]; im, lines, f, lh = tl(txt); d = ImageDraw.Draw(im)
    for k, l in enumerate(lines):
        w = d.textlength(l, font=f); x = 40 if al == "l" else (im.width - 40 - w if al == "r" else (im.width - w) / 2)
        d.text((x, 20 + k * lh), l, font=f, fill=255)
    _lay_cache[i] = im; return im
yy, xx = np.mgrid[0:H, 0:W]
VIG = np.clip(1 - (((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2) * 0.6, 0.25, 1)[..., None].astype(np.float32)
VIGF = np.clip(1 - (((xx - 560) / (W * 0.55)) ** 2 + ((yy - 330) / (H * 0.75)) ** 2) * 0.8, 0.14, 1)[..., None].astype(np.float32)
GRAIN = [np.random.normal(0, 3.0, (H, W, 1)).astype(np.float32) for _ in range(8)]
def texts(img, t):
    if t < 20: kv = ease((_lastZ[0] - ZW * 0.7) / (ZW * 0.6)); v = VIG * (1 - kv) + VIGF * kv
    else: v = VIG
    a = np.asarray(img, np.float32) * v
    txt = Image.new("L", (W, H), 0); shd = Image.new("L", (W, H), 0)
    for i, (st, g, s, x, y, al) in enumerate(LINES):
        if t < st or t > GEND[g] + 1.0: continue
        k = eout((t - st) / 1.8); out = eout((t - GEND[g]) / 0.9) if t > GEND[g] else 0
        alpha = k * (1 - out)
        later = [s0 for s0, gg, *_ in LINES if gg == g and s0 > st and t > s0]
        if later: alpha *= 1 - 0.45 * eout((t - later[0]) / 1.0)
        if alpha < 0.01: continue
        lay = layer_for(i, al); bl = 10 * (1 - k) + 6 * out
        if bl > 0.3: lay = lay.filter(ImageFilter.GaussianBlur(bl))
        lay = lay.point(lambda v_: int(v_ * alpha))
        px = x - 40 if al == "l" else (x - lay.width + 40 if al == "r" else x - lay.width // 2)
        py = int(y + 14 * (1 - k) - 8 * out - 20)
        px = max(0, min(W - lay.width, px)); py = max(0, min(H - lay.height, py))
        for tgt, src in ((txt, lay), (shd, lay.filter(ImageFilter.GaussianBlur(10)))):
            box = tgt.crop((px, py, px + lay.width, py + lay.height))
            tgt.paste(Image.fromarray(np.maximum(np.asarray(box), np.asarray(src))), (px, py))
    sm = np.asarray(shd, np.float32)[..., None] / 255; m = np.asarray(txt, np.float32)[..., None] / 255
    a = a * (1 - 0.75 * sm); a = a * (1 - m) + np.array([236, 230, 222]) * m
    a = 0.88 * a + 0.12 * a.mean(2, keepdims=True)
    a += GRAIN[int(t * FPS) % 8]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ======================================================================
#  OVERRIDES v3
# ======================================================================
# ---------- lying-in-bed sprite with a known head / hand position ----------
_ly = {}
def lying(key_pose, mult, head_d=92):
    key = (tuple(sorted(key_pose.items())), mult, head_d)
    if key in _ly: return _ly[key]
    c = char.render("side", outfit="hoodie", **key_pose)
    W0 = c.width
    def rot_pt(p): return (p[1], W0 - p[0])                       # 90deg CCW, expand
    r = c.rotate(90, expand=True); bb = r.getbbox(); r = r.crop(bb)
    a = np.asarray(r).astype(np.float32); a[..., :3] *= np.array(mult, np.float32)
    r = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    sc = head_d * SS / (124 * 2)                                  # head diameter 124 rig px * SS2
    r = r.resize((int(r.width * sc), int(r.height * sc)), Image.LANCZOS)
    head = rot_pt(((270 + 60) * 2, 290 * 2)); hand = rot_pt(((447 + 60) * 2, 166 * 2))
    f = lambda p: ((p[0] - bb[0]) * sc, (p[1] - bb[1]) * sc)
    _ly[key] = (r, f(head), f(hand)); return _ly[key]

def bed_close(t, mode):
    """modes: 'phone' (old self, black+orange), 'sleep' (new self, calm), 'oversleep' (old self, 6AM)"""
    if mode == "phone": wall, bedc, sheet = (6, 4, 4), (30, 20, 16), (46, 34, 28)
    elif mode == "sleep": wall, bedc, sheet = (16, 24, 48), (40, 54, 96), (190, 196, 214)
    else: wall, bedc, sheet = (22, 22, 30), (44, 44, 58), (120, 120, 130)
    im = vgrad(wall, mix(wall, (0, 0, 0), 0.35)); d = ImageDraw.Draw(im)
    if mode == "sleep":
        rect(d, (900, 70, 1150, 300), (22, 34, 70)); rect(d, (894, 64, 1156, 306), outline=(70, 80, 112), w=8)
        circ(d, (1080, 130), 18, (220, 225, 235)); put(im, glow(260, (110, 140, 220), 0.22), (1020, 200))
        rect(d, (10, 470, 120, 640), (30, 36, 60), rad=4); rect(d, (40, 458, 82, 470), (12, 12, 16), rad=3)       # nightstand + phone face-down
    if mode == "oversleep":
        rect(d, (10, 470, 120, 640), (30, 30, 40), rad=4); rect(d, (22, 430, 108, 466), (10, 10, 12), rad=6)
        on = int(t * 2.5) % 2 == 0
        tw = d.textlength("6:00", font=CLOCK_F); d.text((65 * SS - tw / 2, 430 * SS), "6:00", font=CLOCK_F, fill=(255, 50, 50) if on else (90, 20, 20))
        if on: put(im, glow(60, (255, 40, 40), 0.4), (65, 448))
    rect(d, (120, 330, 170, 660), mix(bedc, (0, 0, 0), 0.4), rad=10)                           # headboard
    rect(d, (160, 540, W + 20, 640), bedc); rect(d, (160, 530, W + 20, 546), sheet)              # mattress + sheet
    rect(d, (176, 474, 430, 548), mix(sheet, (255, 255, 255), 0.2), rad=30)                       # pillow
    br = math.sin(t * 2 * math.pi / (4.4 if mode == "sleep" else 3.4))
    if mode == "phone":
        sp, head, hand = lying(dict(arms=(10, 118), fore=(10, 170), phone=True), (0.85, 0.55, 0.32))
        put(im, glow(240, (255, 120, 30), 0.55 * (0.85 + 0.15 * math.sin(t * 9) * math.sin(t * 3.7))), (300 + (hand[0] - head[0]) / SS, 470 + (hand[1] - head[1]) / SS))
    elif mode == "sleep": sp, head, hand = lying(dict(eyes="closed"), (0.62, 0.68, 0.9))
    else: sp, head, hand = lying(dict(eyes="closed"), (0.45, 0.45, 0.5))
    hx, hy = 300, 476 + 1.2 * br
    im.paste(sp, (int(hx * SS - head[0]), int(hy * SS - head[1])), sp)
    top = 436 if mode != "phone" else 446                                                        # blanket with folds
    bl = mix(bedc, (255, 255, 255), 0.12)
    bx0 = 430 if mode != 'phone' else 476
    d.rounded_rectangle([S((bx0, top + 1.2 * br))[0], S((bx0, top + 1.2 * br))[1], (W + 40) * SS, 650 * SS], radius=30 * SS, fill=bl)
    for k in range(4):
        x = 560 + k * 170; d.arc([S((x, top + 10))[0], S((x, top + 10))[1], S((x + 150, top + 70))[0], S((x + 150, top + 70))[1]], 200, 330, fill=mix(bl, (0, 0, 0), 0.25), width=2 * SS)
    d.line([S((428, top + 16 + 1.2 * br)), S((W + 40, top + 16 + 1.2 * br))], fill=mix(bl, (255, 255, 255), 0.18), width=3 * SS)
    if mode == "sleep":
        for k in range(3):
            ph = (t * 0.45 + k / 3) % 1.0; zx, zy = 330 + 40 * ph + k * 4, 400 - 100 * ph
            f = ImageFont.truetype("/usr/share/fonts/truetype/crosextra/Caladea-Regular.ttf", int((16 + 12 * ph) * SS))
            d.text(S((zx, zy)), "z", font=f, fill=(170, 185, 230))
    return im

def shot_d(t):          # the habit: in bed, phone held up, close on him
    lt = t - 24.5
    im = bed_close(t, "phone")
    return cam(im, 1.55 + 0.6 * ease(lt / 11.5), 360 + 40 * ease(lt / 11.5), 450)

def shot_j(t): return cam(bed_close(t, "sleep"), 1.35, 420, 470)

# ---------- walking home: quiet winding country road, one streetlight, head down ----------
def bg_road():
    im = vgrad((4, 6, 16), (16, 20, 38)); d = ImageDraw.Draw(im)
    rnd = random.Random(21)
    for _ in range(60): x, y = rnd.uniform(0, W), rnd.uniform(0, 300); circ(d, (x, y), rnd.uniform(0.5, 1.3), (160, 165, 190))
    pts = [(0, 400)]
    for x in range(0, W + 40, 40): pts.append((x, 372 - 24 * abs(math.sin(x * 0.013)) - 14 * abs(math.sin(x * 0.041))))
    pts += [(W, 400), (W, 420), (0, 420)]
    d.polygon([S(p) for p in pts], fill=(8, 12, 14))                                               # tree line
    rect(d, (0, 400, W, H), (12, 14, 16))                                                          # dark fields
    # winding road: from the foreground, curling away into the distance
    path = [(1280, 640), (1100, 600), (980, 548), (1010, 500), (1090, 466), (1040, 436), (930, 418), (860, 408)]
    for i in range(len(path) - 1):
        w0 = 130 * (1 - i / len(path)) + 6; w1 = 130 * (1 - (i + 1) / len(path)) + 6
        (x0, y0), (x1, y1) = path[i], path[i + 1]
        d.polygon([S((x0, y0 - w0 * 0.35)), S((x1, y1 - w1 * 0.35)), S((x1, y1 + w1 * 0.35)), S((x0, y0 + w0 * 0.35))], fill=(30, 30, 36))
        circ(d, (x1, y1), w1 * 0.35, (30, 30, 36))
    rect(d, (0, 612, W, 700), (30, 30, 36))                                                        # the stretch he walks on
    for x in range(10, W, 90): rect(d, (x, 654, x + 44, 658), (110, 100, 60))                      # faded centre line
    rect(d, (0, 612, W, 615), (60, 60, 66))
    # one streetlight (wooden pole)
    rect(d, (790, 260, 800, 620), (44, 34, 28)); rect(d, (716, 262, 800, 270), (44, 34, 28)); rect(d, (704, 268, 736, 280), (60, 58, 56), rad=4)
    cone = Image.new("RGBA", im.size, (0, 0, 0, 0)); cd = ImageDraw.Draw(cone)
    cd.polygon([S((708, 280)), S((732, 280)), S((880, 690)), S((560, 690))], fill=(255, 200, 120, 40))
    cone = cone.filter(ImageFilter.GaussianBlur(14)); im.paste(cone, (0, 0), cone)
    put(im, glow(200, (255, 190, 110), 0.3), (720, 660)); put(im, glow(40, (255, 225, 170), 0.9), (720, 282))
    return im
BG_ROAD = bg_road()
def shot_c(t):
    lt = t - 20
    im = BG_ROAD.copy(); d = ImageDraw.Draw(im)
    x = 420 + 300 * (lt / 4.5)
    p = lt * 2 * math.pi * 0.75; sw = int(round(16 * math.sin(p) / 4)) * 4
    lit = max(0, 1 - abs(x - 720) / 260)
    cimg = char.render("side", outfit="hoodie", swing=sw, eyes="down")
    place(im, cimg, x, 668 + 2 * abs(math.sin(p)), 300, (0.32 + 0.55 * lit, 0.32 + 0.45 * lit, 0.42 + 0.3 * lit), hunch=0.10, hip_c=1400, rim=(255, 190, 120))
    rain(d, lt, slant=-0.08, dens=0.35, col=(70, 80, 100))
    rain(d, lt + 3.1, slant=-0.08, dens=1.0, col=(255, 210, 150), box=(560, 280, 880, 690))       # rain shows in the lamp light
    return cam(im, 1.05 + 0.1 * ease(lt / 4.5), 620, 470)

# ---------- mirror: he pulls the hood up with his hands ----------
def shot_ef(t):
    lt = t - 36
    nod = 9 * math.sin((lt - 13.5) / 1.2 * 2 * math.pi) ** 2 if 13.5 < lt < 14.7 else 0
    up_k = ease((lt - 18.6) / 0.6) * (1 - ease((lt - 19.6) / 0.6))       # arms rise -> at head -> come down
    a = int(round((6 + 134 * up_k) / 10)) * 10; fa = int(round((-4 + 119 * min(1, up_k * 1.5)) / 10)) * 10
    hk = ease((lt - 19.15) / 0.3)
    down = char.render("front", outfit="hoodie", mood="sad", la=a, lfa=fa, ra=a, rfa=fa)
    up = char.render("front", outfit="hoodie", hood=True, mood="sad", la=a, lfa=fa, ra=a, rfa=fa)
    return mirror_shot("grey", lt, [(down, 1 - hk), (up, hk)], (0.78, 0.8, 0.86), nod=nod, dark=0.25 * ease((lt - 19.8) / 1.5), zoom=(1.0, 1.4), dur=21.4)

# ---------- split screens: what he does now | what he doesn't do anymore ----------
def old_look(img):
    a = np.asarray(img, np.float32); g = a.mean(2, keepdims=True)
    a = (0.35 * a + 0.65 * g) * 0.62 * np.array([1.08, 0.92, 0.9]); return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
def split(old_img, new_img, t0, t):
    k = eout((t - t0) / 0.8)                                          # the divider slides open
    out = new_img.crop((320, 0, 960, H)).copy()
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    canvas.paste(old_look(old_img).crop((320, 0, 960, H)), (int(-640 * (1 - k)), 0))
    canvas.paste(out, (640 + int(640 * (1 - k)) if k < 1 else 640, 0))
    d = ImageDraw.Draw(canvas); x = 640 + int(640 * (1 - k)) if k < 1 else 640
    d.rectangle([x - 2, 0, x + 2, H], fill=(235, 230, 220))
    return canvas
def old_party(t):
    room = interior(17.5 + (t % 2.0))                                 # him slumped at the party
    return cam(room, 1.5, 430, 470)
def shot_split1(t): return split(cam(bed_close(t, "oversleep"), 1.4, 330, 470), shot_h(t), 64, t)
def shot_split2(t): return split(old_party(t), shot_i(t), 69, t)
def shot_split3(t): return split(cam(bed_close(t, "phone"), 1.7, 380, 450), shot_j(t), 77, t)

SHOTS = [(0, 20, None), (20, 24.5, shot_c), (24.5, 36, shot_d), (36, 57.4, shot_ef), (57.4, 60, "black"),
         (60, 64, shot_g), (64, 69, shot_split1), (69, 77, shot_split2), (77, 85, shot_split3), (85, 104, shot_k)]
def scene(t):
    for cut in (20, 24.5, 36, 60, 85):
        if cut - 0.35 <= t < cut + 0.35:
            k = ease((t - (cut - 0.35)) / 0.7)
            return Image.blend(raw_shot(min(t, cut - 0.01)), raw_shot(max(t, cut)), k)
    img = raw_shot(t)
    if t > 102.3: img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), ease((t - 102.3) / 1.6))
    return img

# ---------- text: max 4-5 words per line ----------
LINES = [(0.8, 0, "Thursday night \u2014", 36, 175, "l"), (2.9, 0, "a party.", 1210, 590, "r"),
         (6.8, 1, "I wanted to be noticed.", 1210, 90, "r"), (9.0, 1, "But I felt", 1210, 300, "r"), (10.2, 1, "I wasn't enough.", 1210, 380, "r"),
         (12.3, 2, "I was weak.", 70, 330, "l"),
         (15.6, 3, "I was ashamed", 70, 80, "l"), (16.6, 3, "of myself.", 70, 160, "l"), (18.0, 3, "Depressed.", 1210, 540, "r"),
         (20.6, 4, "I went home.", 70, 80, "l"),
         (25.4, 5, "And\u2026", 70, 80, "l"), (27.4, 5, "I did a bad habit", 1210, 520, "r"), (29.4, 5, "before bed.", 1210, 600, "r"),
         (36.8, 6, "I woke up,", 70, 70, "l"), (38.8, 6, "and I felt terrible,", 1210, 200, "r"), (40.6, 6, "ashamed,", 70, 400, "l"), (42.2, 6, "ALONE.", 1210, 520, "r"),
         (46.0, 7, "I thought to myself\u2026", 70, 120, "l"), (49.0, 7, "I cannot go on.", 1210, 470, "r"),
         (54.2, 8, "So\u2026", 70, 120, "l"), (56.2, 8, "I DISAPPEARED.", 640, 300, "c"),
         (60.6, 9, "I disappeared", 640, 30, "c"), (62.0, 9, "from my bed", 70, 610, "l"), (63.4, 9, "at 6 AM.", 1210, 610, "r"),
         (69.6, 10, "I disappeared", 640, 30, "c"), (70.8, 10, "from those parties", 70, 610, "l"), (72.2, 10, "late at night.", 1210, 610, "r"),
         (77.6, 11, "I disappeared", 640, 30, "c"), (78.8, 11, "from my phone", 70, 610, "l"), (80.2, 11, "before bed.", 1210, 610, "r"),
         (85.6, 12, "Where did I go,", 70, 80, "l"), (87.0, 12, "you ask?", 70, 160, "l"),
         (89.0, 13, "I went to myself.", 1210, 450, "r"),
         (91.4, 14, "'Cause I don't know", 70, 70, "l"), (93.0, 14, "who the other guy was,", 70, 150, "l"), (95.0, 14, "but THIS is me.", 1210, 470, "r"),
         (97.6, 15, "THE REAL ME.", 640, 560, "c")]
GEND = {0: 5.3, 1: 12.0, 2: 15.0, 3: 19.6, 4: 24.0, 5: 35.4, 6: 45.4, 7: 53.6, 8: 59.7, 9: 68.6, 10: 76.6, 11: 84.6, 12: 88.4, 13: 90.9, 14: 97.2, 15: 102.6}
_lay_cache.clear()


# ======================================================================
#  OVERRIDES v4
# ======================================================================
def q(v, step): return int(round(v / step)) * step
def front_hood(k, **pose):
    """hood state 0..1 (quantised) -> right sprite"""
    k = round(k * 10) / 10
    if k <= 0: return char.render("front", outfit="hoodie", **pose)
    if k >= 1: return char.render("front", outfit="hoodie", hood=True, **pose)
    return char.render("front", outfit="hoodie", hood_k=k, **pose)

# allow sideways sway (negative shear) in sprites
def _make_sprite(cimg, sc, mult, hunch, hip_c, rim):
    a = np.asarray(cimg).astype(np.float32)
    if hunch:
        out = np.zeros_like(a)
        for y in range(0, hip_c, 4):
            sh = int(hunch * (hip_c - y)); blk = slice(y, min(y + 4, hip_c))
            if sh > 0: out[blk, sh:] = a[blk, :-sh]
            elif sh < 0: out[blk, :sh] = a[blk, -sh:]
            else: out[blk] = a[blk]
        out[hip_c:] = a[hip_c:]; a = out
    a[..., :3] *= np.array(mult, np.float32)
    if rim is not None:
        al = a[..., 3] > 0; edge = al & ~np.roll(al, -10, axis=1)
        a[edge, :3] = a[edge, :3] * 0.4 + np.array(rim, np.float32) * 0.6
    c = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    return c.resize((int(c.width * sc), int(c.height * sc)), Image.LANCZOS)

# ---------- party: more life in him (looks around, sips, sways), optional "him not there" ----------
def interior(t, him=True):
    im = BGR.copy()
    dull = ease((t - 12.0) / 5.0); power = 1.0 - 0.75 * dull
    beat = max(0, math.cos(t * 2 * math.pi * 2)) ** 6
    lay = disco(t * (1 - 0.6 * dull), power * (0.75 + 0.25 * beat)).resize((W * SS, H * SS), Image.BILINEAR)
    im.paste(lay, (0, 0), lay)
    dl = dancers_layer(t * (1 - 0.5 * dull), power); im.paste(dl, (0, 0), dl)
    d = ImageDraw.Draw(im); ball(d, t, power)
    if not him: return im
    slide = ease((t - 12.3) / 2.0)
    mood = "longing" if t < 12.2 else "sad"
    look = (5 if math.sin(t * 0.9) > -0.2 else -4) if t < 8.4 else 0              # glances around the room, then down
    sip = ease((t - 9.3) / 0.45) * (1 - ease((t - 10.2) / 0.45))                     # lifts the cup to drink
    sag = ease((t - 10.6) / 1.2)                                                     # shoulders drop
    cimg = char.render("front", ra=q(8 + 16 * sip, 4), rfa=q(-24 - 128 * sip, 8), la=q(6 - 2 * sag, 2), lfa=-4,
                       cup=t < 12.2, mood=mood, look=look)
    breath = math.sin(t * 2 * math.pi / 3.6)
    sway = 0.014 * math.sin(t * 1.4) * (1 - slide)
    mult = (0.86 - 0.22 * dull, 0.74 - 0.2 * dull, 0.9 - 0.16 * dull)
    place(im, cimg, 640 + 6 * math.sin(t * 0.7) * (1 - slide), 1060 + 200 * slide + 4 * breath + 10 * sag, 860, mult,
          hunch=0.06 * slide + sway, hip_c=1300, rim=DCOL[int(t * 2) % 5])
    return im

# ---------- bed scenes: wake-up sits up, and empty versions for the split screens ----------
def bed_close(t, mode, who=True, sit_up=0.0, eyes="closed"):
    if mode == "phone": wall, bedc, sheet = (6, 4, 4), (30, 20, 16), (46, 34, 28)
    elif mode == "sleep": wall, bedc, sheet = (16, 24, 48), (40, 54, 96), (190, 196, 214)
    elif mode == "wake": wall, bedc, sheet = (62, 66, 76), (70, 74, 90), (168, 170, 178)
    else: wall, bedc, sheet = (22, 22, 30), (44, 44, 58), (120, 120, 130)
    im = vgrad(wall, mix(wall, (0, 0, 0), 0.35)); d = ImageDraw.Draw(im)
    if mode in ("sleep", "wake"):
        sky = (22, 34, 70) if mode == "sleep" else (150, 156, 170)
        rect(d, (900, 70, 1150, 300), sky); rect(d, (894, 64, 1156, 306), outline=(70, 80, 112) if mode == "sleep" else (200, 202, 208), w=8)
        if mode == "sleep": circ(d, (1080, 130), 18, (220, 225, 235)); put(im, glow(260, (110, 140, 220), 0.22), (1020, 200))
        else: put(im, glow(330, (210, 215, 225), 0.25), (1020, 220))
        rect(d, (10, 470, 120, 640), mix(wall, (0, 0, 0), 0.3), rad=4)
        if mode == "sleep": rect(d, (40, 458, 82, 470), (12, 12, 16), rad=3)
    if mode == "oversleep":
        rect(d, (10, 470, 120, 640), (30, 30, 40), rad=4); rect(d, (22, 430, 108, 466), (10, 10, 12), rad=6)
        on = int(t * 2.5) % 2 == 0
        tw = d.textlength("6:00", font=CLOCK_F); d.text((65 * SS - tw / 2, 430 * SS), "6:00", font=CLOCK_F, fill=(255, 50, 50) if on else (90, 20, 20))
        if on: put(im, glow(60, (255, 40, 40), 0.4), (65, 448))
    rect(d, (120, 330, 170, 660), mix(bedc, (0, 0, 0), 0.4), rad=10)
    rect(d, (160, 540, W + 20, 640), bedc); rect(d, (160, 530, W + 20, 546), sheet)
    rect(d, (176, 474, 430, 548), mix(sheet, (255, 255, 255), 0.2), rad=30)
    br = math.sin(t * 2 * math.pi / (4.4 if mode == "sleep" else 3.4))
    if who:
        if mode == "phone":
            sp, head, hand = lying(dict(arms=(10, q(112 + 10 * math.sin(t * 0.8), 4)), fore=(10, 170), phone=True), (0.85, 0.55, 0.32))
            put(im, glow(240, (255, 120, 30), 0.55 * (0.85 + 0.15 * math.sin(t * 9) * math.sin(t * 3.7))), (300 + (hand[0] - head[0]) / SS, 470 + (hand[1] - head[1]) / SS))
        elif mode == "sleep": sp, head, hand = lying(dict(eyes="closed"), (0.62, 0.68, 0.9))
        elif mode == "wake": sp, head, hand = lying(dict(eyes=eyes), (0.8, 0.82, 0.88))
        else: sp, head, hand = lying(dict(eyes="closed"), (0.45, 0.45, 0.5))
        hx, hy = 300, 476 + 1.2 * br
        if sit_up > 0:                                                    # torso rotates up around the hips, legs stay under the blanket
            scl = 92 / 124
            big = Image.new("RGBA", (sp.width + 800, sp.height + 800), (0, 0, 0, 0)); big.paste(sp, (400, 400), sp)
            hipx = 400 + head[0] + 820 * scl; hipy = 400 + head[1] + 24 * scl
            arr = np.asarray(big).copy(); arr[:, int(hipx + 40 * SS):, 3] = 0; big = Image.fromarray(arr)
            big = big.rotate(-40 * sit_up, center=(hipx, hipy), resample=Image.BICUBIC)
            im.paste(big, (int(hx * SS - head[0] - 400), int(hy * SS - head[1] - 400)), big)
        else:
            im.paste(sp, (int(hx * SS - head[0]), int(hy * SS - head[1])), sp)
    elif mode == "phone":                                                 # nobody: the phone lies on the pillow, glowing
        px, py = 330, 486
        put(im, glow(200, (255, 120, 30), 0.5 * (0.85 + 0.15 * math.sin(t * 9))), (px, py))
        rect(d, (px - 34, py - 14, px + 34, py + 14), (10, 10, 12), rad=5); rect(d, (px - 28, py - 10, px + 28, py + 10), (255, 110, 25), rad=3)
        d.line([S((px - 9, py - 7)), S((px + 9, py + 7))], fill=(10, 10, 12), width=3 * SS); d.line([S((px + 9, py - 7)), S((px - 9, py + 7))], fill=(10, 10, 12), width=3 * SS)
    top = (436 if mode != "phone" else 446) if who else 500
    bl = mix(bedc, (255, 255, 255), 0.12); bx0 = 430 if (mode != "phone" or not who) else 476
    if mode == "wake" and sit_up > 0: top += 40 * sit_up
    d.rounded_rectangle([S((bx0, top + 1.2 * br))[0], S((bx0, top + 1.2 * br))[1], (W + 40) * SS, 650 * SS], radius=30 * SS, fill=bl)
    for k in range(4):
        x = 560 + k * 170; d.arc([S((x, top + 10))[0], S((x, top + 10))[1], S((x + 150, top + 70))[0], S((x + 150, top + 70))[1]], 200, 330, fill=mix(bl, (0, 0, 0), 0.25), width=2 * SS)
    d.line([S((bx0 + 8, top + 16 + 1.2 * br)), S((W + 40, top + 16 + 1.2 * br))], fill=mix(bl, (255, 255, 255), 0.18), width=3 * SS)
    if mode == "sleep" and who:
        for k in range(3):
            ph = (t * 0.45 + k / 3) % 1.0; zx, zy = 330 + 40 * ph + k * 4, 400 - 100 * ph
            f = ImageFont.truetype("/usr/share/fonts/truetype/crosextra/Caladea-Regular.ttf", int((16 + 12 * ph) * SS))
            d.text(S((zx, zy)), "z", font=f, fill=(170, 185, 230))
    return im

def shot_d(t):
    lt = t - 24.5; im = bed_close(t, "phone")
    return cam(im, 1.55 + 0.6 * ease(lt / 11.5), 360 + 40 * ease(lt / 11.5), 450)

def shot_wake(t):       # "I woke up," : back in the bedroom, eyes open, sits up
    lt = t - 36
    eyes = "closed" if lt < 0.7 else "open"
    su = ease((lt - 1.0) / 1.1)
    im = bed_close(t, "wake", sit_up=su, eyes=eyes)
    return cam(im, 1.5 - 0.15 * ease(lt / 2.6), 380, 440 - 30 * su)

# ---------- mirror: more movement + slow, visible hood pull ----------
def shot_ef(t):
    lt = t - 36
    nod = 9 * math.sin((lt - 13.5) / 1.2 * 2 * math.pi) ** 2 if 13.5 < lt < 14.7 else 0
    arms = ease((lt - 18.3) / 0.6) * (1 - ease((lt - 20.1) / 0.5))
    a = q(6 + 134 * arms, 10); fa = q(-4 + 119 * min(1, arms * 1.5), 10)
    hk = ease((lt - 18.9) / 1.2)
    sway = 0.012 * math.sin(lt * 1.1)
    cimg = front_hood(hk, mood="sad", la=a, lfa=fa, ra=a, rfa=fa)
    bg, inner, front = BATH["grey"]
    im = bg.copy(); inn = inner.copy()
    br = math.sin(lt * 2 * math.pi / 3.8)
    slump = 8 * ease((lt - 6.2) / 1.0)                                             # sinks a little on "ALONE."
    place(inn, cimg, 270 + 5 * math.sin(lt * 0.6), 980 + 3 * br + nod + slump, 900, (0.78, 0.8, 0.86), hunch=sway, hip_c=1300)
    im.paste(inn, (370 * SS, 50 * SS)); im.paste(front, (0, 0), front)
    d = ImageDraw.Draw(im); rect(d, (370, 50, 910, 600), outline=(200, 205, 212), w=3)
    dk = 0.25 * ease((lt - 20.2) / 1.2)
    if dk > 0: im = Image.blend(im, Image.new("RGB", im.size, (0, 0, 0)), dk)
    return cam(im, 1.0 + 0.4 * ease((lt - 2.6) / 18.8), 640, 300)

def shot_k(t):
    lt = t - 85
    arms = ease((lt - 11.0) / 0.5) * (1 - ease((lt - 12.6) / 0.5))
    a = q(6 + 134 * arms, 10); fa = q(-4 + 119 * min(1, arms * 1.5), 10)
    hk = 1 - ease((lt - 11.5) / 1.1)
    mood = "sad" if hk > 0.5 else "smile"
    cimg = front_hood(hk, mood=mood, la=a, lfa=fa, ra=a, rfa=fa)
    bg, inner, front = BATH["warm"]
    im = bg.copy(); inn = inner.copy()
    br = math.sin(lt * 2 * math.pi / 3.8); tall = 10 * ease((lt - 12.4) / 1.0)
    warm = 0.4 + 0.6 * ease((lt - 11.5) / 2.0)
    g = glow(330, (255, 190, 110), 0.5 * warm); inn.paste(g, (int(270 * SS - g.width / 2), int(260 * SS - g.height / 2)), g)
    place(inn, cimg, 270 + 5 * math.sin(lt * 0.7), 980 + 3 * br - tall, 900, (0.95, 0.9, 0.82), hunch=0.01 * math.sin(lt * 1.2), hip_c=1300)
    im.paste(inn, (370 * SS, 50 * SS)); im.paste(front, (0, 0), front)
    d = ImageDraw.Draw(im); rect(d, (370, 50, 910, 600), outline=(200, 205, 212), w=3)
    return cam(im, 1.0 + 0.45 * ease(lt / 19.0), 640, 300)

# ---------- gym with more movement: curls, then a squat-like dip ----------
def shot_i(t):
    lt = t - 69
    im = BG_I.copy()
    c = 0.5 - 0.5 * math.cos(lt * 2 * math.pi / 1.4); fa = q(10 + 140 * c, 10)
    cimg = char.render("side", outfit="hoodie", hood=True, arms=(0, 4), fore=(fa, fa), dumbbell=True)
    place(im, cimg, 620 + 3 * math.sin(lt * 4.5), 606, 330, (0.72, 0.74, 0.82), hunch=0.01 + 0.02 * c, hip_c=1400, rim=(220, 230, 255))
    return cam(im, 1.2 + 0.25 * ease(lt / 8), 640, 430)

# ---------- split screens 75 / 25 : the 25% shows the scene WITHOUT him ----------
def old_look(img):
    a = np.asarray(img, np.float32); g = a.mean(2, keepdims=True)
    a = (0.35 * a + 0.65 * g) * 0.7 * np.array([1.06, 0.95, 0.92]); return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
def split(empty_img, new_img, t0, t, empty_cx=640, new_cx=640):
    k = eout((t - t0) / 0.9)
    canvas = new_img.copy() if new_cx == 640 else new_img.crop((new_cx - 640, 0, new_cx + 640, H))
    canvas = canvas.crop((160, 0, 1120, H)).resize((960, H)) if False else canvas
    right = new_img.crop((max(0, new_cx - 480), 0, max(0, new_cx - 480) + 960, H))
    out = Image.new("RGB", (W, H), (0, 0, 0)); out.paste(new_img, (0, 0)); out.paste(right, (320, 0))
    left = old_look(empty_img.crop((empty_cx - 160, 0, empty_cx + 160, H)))
    x = int(-320 * (1 - k)); out.paste(left, (x, 0))
    d = ImageDraw.Draw(out); d.rectangle([x + 318, 0, x + 322, H], fill=(235, 230, 220))
    return out
def shot_split1(t): return split(cam(bed_close(t, "oversleep", who=False), 1.3, 300, 470), shot_h(t), 64, t, empty_cx=200)
def shot_split2(t): return split(cam(interior(t, him=False), 1.25, 760, 330), shot_i(t), 69, t)
def shot_split3(t): return split(cam(bed_close(t, "phone", who=False), 1.6, 330, 470), shot_j(t), 77, t)

SHOTS = [(0, 20, None), (20, 24.5, shot_c), (24.5, 36, shot_d), (36, 38.6, shot_wake), (38.6, 57.4, shot_ef), (57.4, 60, "black"),
         (60, 64, shot_g), (64, 69, shot_split1), (69, 77, shot_split2), (77, 85, shot_split3), (85, 104, shot_k)]
def scene(t):
    for cut in (20, 24.5, 36, 38.6, 60, 85):
        if cut - 0.35 <= t < cut + 0.35:
            k = ease((t - (cut - 0.35)) / 0.7)
            return Image.blend(raw_shot(min(t, cut - 0.01)), raw_shot(max(t, cut)), k)
    img = raw_shot(t)
    if t > 102.3: img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), ease((t - 102.3) / 1.6))
    return img

# ---------- text ----------
FS = ImageFont.truetype("/usr/share/fonts/truetype/crosextra/Caladea-Regular.ttf", 44)
LINES = [l for l in LINES if l[1] not in (6, 8, 9, 10, 11)]
LINES += [(36.4, 6, "I woke up,", 70, 70, "l"), (38.9, 6, "and I felt terrible,", 1210, 200, "r"), (40.6, 6, "ashamed,", 70, 400, "l"), (42.2, 6, "ALONE.", 1210, 520, "r"),
          (54.0, 8, "So\u2026", 70, 120, "l"), (56.4, 8, "I DISAPPEARED.", 640, 300, "c"),
          (64.5, 9, "I disappeared", 160, 90, "c"), (65.6, 9, "from my bed", 160, 300, "c"), (66.8, 9, "at 6 AM.", 160, 500, "c"),
          (69.7, 10, "I disappeared", 160, 90, "c"), (70.9, 10, "from those\nparties", 160, 280, "c"), (72.3, 10, "late at night.", 160, 520, "c"),
          (77.7, 11, "I disappeared", 160, 90, "c"), (78.9, 11, "from my\nphone", 160, 280, "c"), (80.3, 11, "before bed.", 160, 520, "c")]
LINES.sort(key=lambda l: l[0])
GEND.update({6: 45.4, 8: 59.7, 9: 68.6, 10: 76.6, 11: 84.6})
_lay_cache.clear()
def layer_for(i, al):
    if i in _lay_cache: return _lay_cache[i]
    st, g, txt = LINES[i][0], LINES[i][1], LINES[i][2]
    f = FS if g in (9, 10, 11) else (FB if txt in BIG else F)
    lines = txt.split("\n"); d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    wmax = int(max(d0.textlength(l, font=f) for l in lines)); lh = int(f.size * 1.18)
    im = Image.new("L", (wmax + 80, lh * len(lines) + 50), 0); d = ImageDraw.Draw(im)
    for k, l in enumerate(lines):
        w = d.textlength(l, font=f); x = 40 if al == "l" else (im.width - 40 - w if al == "r" else (im.width - w) / 2)
        d.text((x, 20 + k * lh), l, font=f, fill=255)
    _lay_cache[i] = im; return im


# ======================================================================
#  OVERRIDES v5
# ======================================================================
# 1) hood goes on (and off) by itself - hands stay down
_shot_ef_v4, _shot_k_v4 = shot_ef, shot_k
def shot_ef(t):
    lt = t - 36
    nod = 9 * math.sin((lt - 13.5) / 1.2 * 2 * math.pi) ** 2 if 13.5 < lt < 14.7 else 0
    hk = ease((lt - 18.9) / 1.3)
    cimg = front_hood(hk, mood="sad")
    bg, inner, front = BATH["grey"]
    im = bg.copy(); inn = inner.copy()
    br = math.sin(lt * 2 * math.pi / 3.8); slump = 8 * ease((lt - 6.2) / 1.0)
    place(inn, cimg, 270 + 5 * math.sin(lt * 0.6), 980 + 3 * br + nod + slump, 900, (0.78, 0.8, 0.86), hunch=0.012 * math.sin(lt * 1.1), hip_c=1300)
    im.paste(inn, (370 * SS, 50 * SS)); im.paste(front, (0, 0), front)
    d = ImageDraw.Draw(im); rect(d, (370, 50, 910, 600), outline=(200, 205, 212), w=3)
    dk = 0.25 * ease((lt - 20.2) / 1.2)
    if dk > 0: im = Image.blend(im, Image.new("RGB", im.size, (0, 0, 0)), dk)
    return cam(im, 1.0 + 0.4 * ease((lt - 2.6) / 18.8), 640, 300)
def shot_k(t):
    lt = t - 85
    hk = 1 - ease((lt - 11.5) / 1.2)
    cimg = front_hood(hk, mood="sad" if hk > 0.5 else "smile")
    bg, inner, front = BATH["warm"]
    im = bg.copy(); inn = inner.copy()
    br = math.sin(lt * 2 * math.pi / 3.8); tall = 10 * ease((lt - 12.4) / 1.0)
    warm = 0.4 + 0.6 * ease((lt - 11.5) / 2.0)
    g = glow(330, (255, 190, 110), 0.5 * warm); inn.paste(g, (int(270 * SS - g.width / 2), int(260 * SS - g.height / 2)), g)
    place(inn, cimg, 270 + 5 * math.sin(lt * 0.7), 980 + 3 * br - tall, 900, (0.95, 0.9, 0.82), hunch=0.01 * math.sin(lt * 1.2), hip_c=1300)
    im.paste(inn, (370 * SS, 50 * SS)); im.paste(front, (0, 0), front)
    d = ImageDraw.Draw(im); rect(d, (370, 50, 910, 600), outline=(200, 205, 212), w=3)
    return cam(im, 1.0 + 0.45 * ease(lt / 19.0), 640, 300)

def faded(cimg_place_args, alpha, im):
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); place(lay, *cimg_place_args)
    if alpha < 0.99: a = np.asarray(lay).copy(); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8); lay = Image.fromarray(a)
    im.paste(lay, (0, 0), lay)

# 2a) 6 AM: alarm, wakes up, sits up ...
def shot_wake6(t):
    lt = t - 60
    im = bed_close(t, "wake", sit_up=ease((lt - 0.9) / 0.9), eyes="closed" if lt < 0.6 else "open")
    d = ImageDraw.Draw(im)
    rect(d, (22, 430, 108, 466), (10, 10, 12), rad=6)
    txt = "5:59" if lt < 0.45 else "6:00"; on = lt < 0.45 or int(lt * 3) % 2 == 0
    tw = d.textlength(txt, font=CLOCK_F); d.text((65 * SS - tw / 2, 430 * SS), txt, font=CLOCK_F, fill=(255, 50, 50) if on else (110, 25, 25))
    if on: put(im, glow(60, (255, 40, 40), 0.45), (65, 448))
    k = ease((lt - 0.5) / 1.0)
    return cam(im, 2.2 - 0.85 * k, 120 + 250 * k, 450 - 10 * k)

# ... gets up and runs out the door
def bg_door():
    im = bg_bed((40, 50, 78), (60, 70, 100), (24, 28, 40)); d = ImageDraw.Draw(im)
    rect(d, (1060, 340, 1180, 610), (24, 26, 38)); rect(d, (1054, 334, 1186, 610), outline=(150, 154, 170), w=6)
    return im
BG_DOOR = bg_door()
def shot_door(t):
    lt = t - 62
    im = BG_DOOR.copy(); d = ImageDraw.Draw(im)
    op = ease((lt - 0.9) / 0.4)                                                  # door swings open: dawn light
    if op > 0:
        rect(d, (1060, 340, 1060 + 120 * op, 610), (170, 180, 205)); put(im, glow(160, (200, 210, 235), 0.3 * op), (1120, 480))
        rect(d, (1060 + 120 * op - 10, 340, 1060 + 120 * op + 8, 610), (70, 52, 44))
    up = ease(lt / 0.35)
    sit = char.render("side", outfit="hoodie", hood=True, sit=True, arms=(26, 34))
    if up < 1: faded((sit, 560, 734, 300, (0.62, 0.66, 0.8), 0.0, 1400), 1 - up, im)
    x = 650 + 470 * ease((lt - 0.3) / 1.9)
    p = (lt - 0.3) * 2 * math.pi * 1.7; sw = q(32 * math.sin(p), 4) if lt > 0.3 else 0
    run = char.render("side", outfit="hoodie", hood=True, swing=sw, arms=(-sw, sw), fore=(-sw + 80, sw + 80))
    al = up * (1 - ease((x - 1090) / 50))
    if al > 0.01: faded((run, x, 610 - 6 * abs(math.sin(p)) * (lt > 0.3), 300, (0.66, 0.7, 0.84), 0.05 * (lt > 0.3), 1400), al, im)
    return cam(im, 1.25, 560 + 360 * ease((lt - 0.4) / 1.8), 440)

# 2b) parties -> frontal, lifting weights
def shot_gymfront(t):
    lt = t - 69
    im = BG_I.copy()
    c = 0.5 - 0.5 * math.cos(lt * 2 * math.pi / 1.5)
    fa = q(-10 - 140 * c, 10); a = q(6 + 8 * c, 2)
    cimg = front_hood(1.0, mood="sad", la=a, lfa=fa, ra=a, rfa=fa, dumbbells=True)
    br = math.sin(lt * 2 * math.pi / 1.5)
    place(im, cimg, 640, 640 + 3 * br, 430, (0.82, 0.84, 0.92), hunch=0.006 * math.sin(lt * 0.9), hip_c=1300, rim=(220, 230, 255))
    return cam(im, 1.15 + 0.25 * ease(lt / 8), 640, 400)

# 2c) puts the phone down next to his bed, then sleeps
BG_NIGHT = bg_bed((16, 24, 48), (40, 54, 96), (10, 12, 22))
def bg_night_extra():
    im = BG_NIGHT.copy(); d = ImageDraw.Draw(im)
    rect(d, (520, 120, 720, 330), (20, 30, 64)); rect(d, (516, 116, 724, 334), outline=(60, 70, 100), w=6)
    put(im, glow(200, (110, 140, 220), 0.2), (620, 230)); circ(d, (680, 170), 14, (220, 225, 235))
    rect(d, (770, 500, 880, 610), (30, 36, 60), rad=4); rect(d, (766, 494, 884, 504), (40, 46, 74))
    return im
BG_NIGHT2 = bg_night_extra()
def shot_phone_down(t):
    lt = t - 77
    im = BG_NIGHT2.copy(); d = ImageDraw.Draw(im)
    reach = ease((lt - 1.5) / 1.1); back = ease((lt - 2.7) / 0.8)
    holding = lt < 2.6
    fa_arm = q(24 + 56 * reach - 56 * back * (not holding), 4); fore = q(168 - 98 * reach - 40 * back * (not holding), 4)
    if not holding: fa_arm = q(80 - 60 * back, 4); fore = q(70 - 40 * back, 4)
    cimg = char.render("side", outfit="hoodie", sit=True, arms=(20, fa_arm), fore=(20, fore), phone=holding, eyes="down" if lt < 1.6 else "open")
    if holding: put(im, glow(160, (255, 120, 30), 0.4 * (1 - reach)), (720, 440))
    else: rect(d, (780, 488, 808, 495), (12, 12, 16), rad=2)                    # phone face-down on the nightstand
    place(im, cimg, 680, 734 + 2 * math.sin(lt * 1.7), 300, (0.6, 0.66, 0.86), hunch=0.05 * (1 - reach) + 0.01, hip_c=1400, rim=(120, 150, 230))
    return cam(im, 1.5 + 0.1 * ease(lt / 4.6), 690, 470)

SHOTS = [(0, 20, None), (20, 24.5, shot_c), (24.5, 36, shot_d), (36, 38.6, shot_wake), (38.6, 57.4, shot_ef), (57.4, 60, "black"),
         (60, 62, shot_wake6), (62, 64.2, shot_door), (64.2, 69, shot_h), (69, 77, shot_gymfront), (77, 81.6, shot_phone_down),
         (81.6, 85, shot_j), (85, 104, shot_k)]
def scene(t):
    for cut in (20, 24.5, 36, 38.6, 60, 62, 64.2, 69, 77, 81.6, 85):
        if cut - 0.3 <= t < cut + 0.3:
            k = ease((t - (cut - 0.3)) / 0.6)
            return Image.blend(raw_shot(min(t, cut - 0.01)), raw_shot(max(t, cut)), k)
    img = raw_shot(t)
    if t > 102.3: img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), ease((t - 102.3) / 1.6))
    return img

LINES = [l for l in LINES if l[1] not in (9, 10, 11)]
LINES += [(60.5, 9, "I disappeared", 1210, 60, "r"), (61.6, 9, "from my bed", 1210, 140, "r"), (62.8, 9, "at 6 AM.", 70, 560, "l"),
          (69.6, 10, "I disappeared", 70, 60, "l"), (70.8, 10, "from those parties", 1210, 80, "r"), (72.2, 10, "late at night.", 70, 600, "l"),
          (77.6, 11, "I disappeared", 70, 60, "l"), (78.8, 11, "from my phone", 70, 140, "l"), (80.2, 11, "before bed.", 1210, 600, "r")]
LINES.sort(key=lambda l: l[0])
_lay_cache.clear()
_layer_v4 = layer_for
def layer_for(i, al):
    if i in _lay_cache: return _lay_cache[i]
    txt = LINES[i][2]; f = FB if txt in BIG else F
    lines = txt.split("\n"); d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    wmax = int(max(d0.textlength(l, font=f) for l in lines)); lh = int(f.size * 1.18)
    im = Image.new("L", (wmax + 80, lh * len(lines) + 50), 0); d = ImageDraw.Draw(im)
    for k, l in enumerate(lines):
        w = d.textlength(l, font=f); x = 40 if al == "l" else (im.width - 40 - w if al == "r" else (im.width - w) / 2)
        d.text((x, 20 + k * lh), l, font=f, fill=255)
    _lay_cache[i] = im; return im


# ======================================================================
#  OVERRIDES v6
# ======================================================================
def shot_k(t):            # hood stays ON for "THE REAL ME" - warm light, stands taller
    lt = t - 85
    cimg = front_hood(1.0, mood="sad")
    bg, inner, front = BATH["warm"]
    im = bg.copy(); inn = inner.copy()
    br = math.sin(lt * 2 * math.pi / 3.8); tall = 12 * ease((lt - 12.0) / 1.2)
    warm = 0.4 + 0.6 * ease((lt - 11.5) / 2.0)
    g = glow(330, (255, 190, 110), 0.5 * warm); inn.paste(g, (int(270 * SS - g.width / 2), int(260 * SS - g.height / 2)), g)
    place(inn, cimg, 270 + 5 * math.sin(lt * 0.7), 980 + 3 * br - tall, 900, (0.95, 0.9, 0.82), hunch=0.01 * math.sin(lt * 1.2), hip_c=1300, rim=(255, 210, 150) if warm > 0.8 else None)
    im.paste(inn, (370 * SS, 50 * SS)); im.paste(front, (0, 0), front)
    d = ImageDraw.Draw(im); rect(d, (370, 50, 910, 600), outline=(200, 205, 212), w=3)
    return cam(im, 1.0 + 0.45 * ease(lt / 19.0), 640, 300)

# lying close-ups: bigger head/body relative to the bed
_lying_v5 = lying
def lying(key_pose, mult, head_d=106): return _lying_v5(key_pose, mult, head_d)

# rooms with a bed: shorter bed, taller door, him at 380px
def bg_bed2(col_wall, col_bed, col_floor):
    im = vgrad(col_wall, mix(col_wall, (0, 0, 0), 0.3)); d = ImageDraw.Draw(im)
    rect(d, (0, 610, W, H), col_floor)
    rect(d, (300, 410, 350, 610), mix(col_bed, (0, 0, 0), 0.4), rad=6)
    rect(d, (330, 516, 690, 570), col_bed, rad=14); rect(d, (350, 494, 450, 522), mix(col_bed, (255, 255, 255), 0.25), rad=12)
    rect(d, (330, 570, 690, 584), mix(col_bed, (0, 0, 0), 0.5)); rect(d, (340, 584, 358, 610), mix(col_bed, (0, 0, 0), 0.5)); rect(d, (664, 584, 682, 610), mix(col_bed, (0, 0, 0), 0.5))
    return im
def bg_door():
    im = bg_bed2((40, 50, 78), (60, 70, 100), (24, 28, 40)); d = ImageDraw.Draw(im)
    rect(d, (1050, 180, 1200, 610), (24, 26, 38)); rect(d, (1044, 174, 1206, 610), outline=(150, 154, 170), w=6)
    return im
BG_DOOR = bg_door()
def shot_door(t):
    lt = t - 62
    im = BG_DOOR.copy(); d = ImageDraw.Draw(im)
    op = ease((lt - 0.9) / 0.4)
    if op > 0:
        rect(d, (1050, 180, 1050 + 150 * op, 610), (170, 180, 205)); put(im, glow(180, (200, 210, 235), 0.3 * op), (1125, 420))
        rect(d, (1050 + 150 * op - 10, 180, 1050 + 150 * op + 8, 610), (70, 52, 44))
    up = ease(lt / 0.35)
    sit = char.render("side", outfit="hoodie", hood=True, sit=True, arms=(26, 34))
    if up < 1: faded((sit, 600, 725, 380, (0.62, 0.66, 0.8), 0.0, 1400), 1 - up, im)
    x = 680 + 450 * ease((lt - 0.3) / 1.9)
    p = (lt - 0.3) * 2 * math.pi * 1.7; sw = q(32 * math.sin(p), 4) if lt > 0.3 else 0
    run = char.render("side", outfit="hoodie", hood=True, swing=sw, arms=(-sw, sw), fore=(-sw + 80, sw + 80))
    al = up * (1 - ease((x - 1095) / 50))
    if al > 0.01: faded((run, x, 610 - 7 * abs(math.sin(p)) * (lt > 0.3), 380, (0.66, 0.7, 0.84), 0.05 * (lt > 0.3), 1400), al, im)
    return cam(im, 1.2, 600 + 360 * ease((lt - 0.4) / 1.8), 400)

def bg_night_extra():
    im = bg_bed2((16, 24, 48), (40, 54, 96), (10, 12, 22)); d = ImageDraw.Draw(im)
    rect(d, (480, 110, 680, 320), (20, 30, 64)); rect(d, (476, 106, 684, 324), outline=(60, 70, 100), w=6)
    put(im, glow(200, (110, 140, 220), 0.2), (580, 220)); circ(d, (640, 160), 14, (220, 225, 235))
    rect(d, (770, 486, 880, 610), (30, 36, 60), rad=4); rect(d, (766, 480, 884, 490), (40, 46, 74))
    return im
BG_NIGHT2 = bg_night_extra()
def shot_phone_down(t):
    lt = t - 77
    im = BG_NIGHT2.copy(); d = ImageDraw.Draw(im)
    reach = ease((lt - 1.5) / 1.1); back = ease((lt - 2.7) / 0.8)
    holding = lt < 2.6
    if holding: fa_arm = q(24 + 56 * reach, 4); fore = q(168 - 98 * reach, 4)
    else: fa_arm = q(80 - 60 * back, 4); fore = q(70 - 40 * back, 4)
    cimg = char.render("side", outfit="hoodie", sit=True, arms=(20, fa_arm), fore=(20, fore), phone=holding, eyes="down" if lt < 1.6 else "open")
    if holding: put(im, glow(180, (255, 120, 30), 0.4 * (1 - reach)), (720, 420))
    else: rect(d, (790, 473, 822, 481), (12, 12, 16), rad=2)
    place(im, cimg, 640, 725 + 2 * math.sin(lt * 1.7), 380, (0.6, 0.66, 0.86), hunch=0.05 * (1 - reach) + 0.01, hip_c=1400, rim=(120, 150, 230))
    return cam(im, 1.35 + 0.1 * ease(lt / 4.6), 680, 430)

LINES = [(72.2, 10, "late at night.", 640, 600, "c") if l[2] == "late at night." else l for l in LINES]
_lay_cache.clear()


SHOTS = [(0, 20, None), (20, 24.5, shot_c), (24.5, 36, shot_d), (36, 38.6, shot_wake), (38.6, 57.4, shot_ef), (57.4, 60, "black"),
         (60, 62, shot_wake6), (62, 64.2, shot_door), (64.2, 69, shot_h), (69, 77, shot_gymfront), (77, 81.6, shot_phone_down),
         (81.6, 85, shot_j), (85, 104, shot_k)]


# ---- straight zoom: he stands in the middle of the window, camera never jumps ----
FACE = (640, 300)
def camera_ab(t):
    u = min(1, t / 9.0); L = LMAX * (u * u * (3 - 2 * u)) + 0.02 * max(0, t - 9.0); Z = math.exp(L)
    g = ease(L / (math.log(ZW) * 0.6))
    sl = ease((t - 12.3) / 2.0)
    ci = (FACE[0], 360 + (FACE[1] + 190 * sl - 360) * ease((L - math.log(ZW) * 0.7) / (LMAX - math.log(ZW) * 0.7)))
    Zi = max(Z / ZW, 1.0); hv = H / (2 * Zi)
    ci = (ci[0], min(max(ci[1], hv), H - hv))                     # same limits as inside -> no jump at the glass
    ce = (WX0 + ci[0] / ZW, WY0 + ci[1] / ZW)
    ce = (HOUSE_C[0] + (ce[0] - HOUSE_C[0]) * g, HOUSE_C[1] + (ce[1] - HOUSE_C[1]) * g)
    return Z, ce, ci

def frame(t): return texts(scene(t), t)
if __name__ == "__main__" and len(sys.argv) > 1:
    ts = [float(x) for x in sys.argv[1:]]
    fr = [frame(x) for x in ts]
    s = Image.new("RGB", (W // 2 * 2, H // 2 * ((len(fr) + 1) // 2)))
    for i, f in enumerate(fr): s.paste(f.resize((W // 2, H // 2)), ((i % 2) * W // 2, (i // 2) * H // 2))
    s.save("chkf.png")
