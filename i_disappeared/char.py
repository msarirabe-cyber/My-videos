import math, numpy as np
from PIL import Image, ImageDraw, ImageFont
SS = 2; PW, PH = 520, 1300
LINE = (34, 34, 40); SKIN = (251, 249, 245); SKIN_B = (236, 233, 228); HAIR = (28, 25, 25)
TEE = (88, 136, 184); TEE_B = (72, 116, 162); JEAN = (50, 86, 136); JEAN_B = (40, 70, 114); JEAN_L = (66, 104, 156)
SHOE = (100, 62, 44); SHOE_B = (80, 50, 36); BROW = (95, 92, 95); IRIS = (72, 68, 66)
LW = 3
HOODIE = False; HOOD_UP = False
TEE_T, TEE_BT = (88, 136, 184), (72, 116, 162)
HOOD_C, HOOD_CB = (54, 56, 66), (42, 44, 52)
img = None; D = None; K = 2.2
OX = 0
def P(p): return ((p[0] + OX) * SS, p[1] * SS)
def shape(pts, fill, lw=LW): D.polygon([P(p) for p in pts], fill=fill, outline=LINE if lw else None, width=int(lw * SS * K))
def ell(c, rx, ry, fill, lw=LW): x, y = P(c); D.ellipse([x - rx * SS, y - ry * SS, x + rx * SS, y + ry * SS], fill=fill, outline=LINE if lw else None, width=int(lw * SS * K))
def ln(pts, w=2, col=LINE): D.line([P(p) for p in pts], fill=col, width=max(1, int(w * SS * K)), joint="curve")
def arc(c, rx, ry, a0, a1, w=2, col=LINE): x, y = P(c); D.arc([x - rx * SS, y - ry * SS, x + rx * SS, y + ry * SS], a0, a1, fill=col, width=int(w * SS * K))
def add(a, b): return (a[0] + b[0], a[1] + b[1])
def dirv(s, a): r = math.radians(a); return (s * math.sin(r), math.cos(r))   # a: 0=down, +=outward for side s
def mul(v, k): return (v[0] * k, v[1] * k)
def tube(pts, widths, fill):
    L, R = [], []
    for i, p in enumerate(pts):
        a = pts[min(i + 1, len(pts) - 1)]; b = pts[max(i - 1, 0)]
        dx, dy = a[0] - b[0], a[1] - b[1]; n = math.hypot(dx, dy) or 1; nx, ny = -dy / n, dx / n
        L.append((p[0] + nx * widths[i] / 2, p[1] + ny * widths[i] / 2)); R.append((p[0] - nx * widths[i] / 2, p[1] - ny * widths[i] / 2))
    shape(L + R[::-1], fill)
def sleeve(sh, v, fill, length=96, w0=58, w1=62):
    n = (-v[1], v[0]); e = add(sh, mul(v, length))
    shape([add(sh, mul(n, w0 / 2)), add(e, mul(n, w1 / 2)), add(e, mul(n, -w1 / 2)), add(sh, mul(n, -w0 / 2))], fill)

def hair_and_head(hc, hr, profile=False):
    W, H = img.size
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = P(hc); r = hr * SS
    face = ((xx - cx) / r) ** 2 + ((yy - cy) / (r * 1.1)) ** 2 <= 1
    blobs = np.zeros_like(face)
    if not profile:
        parts = [(0, -0.42, 1.08, 0.78), (-0.5, -0.86, 0.5, 0.42), (0.05, -1.0, 0.56, 0.42), (0.58, -0.86, 0.5, 0.4),
                 (-0.95, -0.25, 0.22, 0.42), (0.95, -0.25, 0.22, 0.42), (0.8, -0.62, 0.36, 0.3)]
    else:
        parts = [(-0.1, -0.4, 1.06, 0.78), (-0.45, -0.85, 0.5, 0.42), (0.1, -0.98, 0.52, 0.4), (0.6, -0.8, 0.42, 0.34),
                 (-0.75, -0.05, 0.4, 0.55), (-0.5, 0.25, 0.42, 0.4)]
    for dx, dy, rx, ry in parts:
        blobs |= ((xx - (cx + dx * r)) / (rx * r)) ** 2 + ((yy - (cy + dy * r)) / (ry * r)) ** 2 <= 1
    u = (xx - cx) / r
    if not profile:
        hairline = cy + r * (-0.42 + 0.07 * np.sin(u * 4.2 + 0.6) + 0.35 * u ** 4)
        skin_area = face & (yy > hairline)
    else:
        hairline = cy + r * (-0.45 + 0.06 * np.sin(u * 4) )
        v = (yy - cy) / r
        skin_area = face & (yy > hairline) & (xx > cx + r * (-0.05 - 0.35 * np.clip(v + 0.3, 0, 1)) ) | (face & (yy > cy + 0.42 * r))
    hair = blobs & ~skin_area
    # ears behind
    if not profile:
        for sx in (-1, 1):
            ell((hc[0] + sx * hr * 0.98, hc[1] + 8), 12, 20, SKIN, 2)
            arc((hc[0] + sx * hr * 0.98, hc[1] + 8), 5, 10, 90 if sx > 0 else 270, 270 if sx > 0 else 450, 1.5)
    x, y = P(hc); D.ellipse([x - r, y - r * 1.1, x + r, y + r * 1.1], fill=SKIN, outline=LINE, width=int(LW * SS * K))
    if profile:   # jaw + nose silhouette
        shape([(hc[0] + hr * 0.92, hc[1] - 6), (hc[0] + hr * 1.22, hc[1] + 20), (hc[0] + hr * 0.95, hc[1] + 26)], SKIN, 0)
        ln([(hc[0] + hr * 0.93, hc[1] - 8), (hc[0] + hr * 1.22, hc[1] + 20), (hc[0] + hr * 0.96, hc[1] + 27)], 2.6)
    a = np.asarray(img).copy(); a[hair] = tuple(HAIR) + (255,)
    img.paste(Image.fromarray(a)); 
    if profile:
        ell((hc[0] - hr * 0.22, hc[1] + 14), 10, 17, SKIN, 2); arc((hc[0] - hr * 0.22, hc[1] + 14), 4, 8, 270, 450, 1.5)

def face_front(hc, hr, mood='smile', look=0):
    for sx in (-1, 1):
        ex = hc[0] + sx * hr * 0.4; ey = hc[1] + 10
        if mood == 'smile':
            arc((ex, ey + 3), 12, 7, 200, 340, 2.2)
            ln([(ex - 14, ey - 15), (ex, ey - 19), (ex + 13, ey - 17)], 3.4, BROW)
        else:
            ln([(ex - 12, ey - 1), (ex, ey - 3), (ex + 12, ey - 1)], 2.4)            # heavy upper lid
            ln([(ex + sx * 14, ey - 14), (ex - sx * 12, ey - 23)], 3.4, BROW)         # inner brow raised = sad/longing
        ell((ex + look, ey + 3), 4.8, 4.2, IRIS, 0); ell((ex + look + 1.5, ey + 1.5), 1.3, 1.3, (255, 255, 255), 0)
    ln([(hc[0] + 3, hc[1] + 8), (hc[0] - 3, hc[1] + 34), (hc[0] + 7, hc[1] + 36)], 2.2)
    if mood == 'smile': arc((hc[0], hc[1] + 36), 17, 12, 30, 150, 2.6)
    elif mood == 'longing': ln([(hc[0] - 10, hc[1] + 44), (hc[0] + 10, hc[1] + 44)], 2.4)
    else: arc((hc[0], hc[1] + 52), 13, 9, 215, 325, 2.6)
    ln([(hc[0] - 6, hc[1] + 56), (hc[0] + 6, hc[1] + 56)], 1.8)
def face_side(hc, hr):
    ex = hc[0] + hr * 0.62; ey = hc[1] + 10
    arc((ex, ey + 3), 8, 6, 200, 330, 2.2); ell((ex + 2, ey + 2), 4, 4.5, IRIS, 0)
    ln([(ex - 10, ey - 16), (ex + 10, ey - 18)], 3.4, BROW)
    arc((hc[0] + hr * 0.78, hc[1] + 42), 10, 6, 10, 110, 2.2)

def shoe_front(x, sx):
    ell((x + sx * 6, 1196), 46, 24, SHOE); ln([(x - 40 + sx * 6, 1208), (x + 52 + sx * 6, 1206)], 2)
    arc((x + sx * 4, 1180), 24, 10, 180, 360, 2)
    for k in range(3): ln([(x - 9 + k * 7 + sx * 4, 1182 + k * 4), (x + 7 + k * 7 + sx * 4, 1180 + k * 4)], 1.6)

def hood_ring(hc, hr, k):
    """hood coming forward over the head: a ring whose opening shrinks and darkens"""
    cx, cy = P(hc); r = hr * SS; cy0 = cy - 4 * SS
    x0, x1, y0, y1 = int(cx - 1.5 * r), int(cx + 1.5 * r), int(cy - 1.6 * r), int(cy + 1.6 * r)
    sub = np.asarray(img)[y0:y1, x0:x1].copy().astype(np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    def el(rx, ry, ccy): return ((xx - cx) / rx) ** 2 + ((yy - ccy) / ry) ** 2
    outer = el(1.32 * r, 1.42 * r, cy0)
    irx = 1.27 * r + (0.86 * r - 1.27 * r) * k; iry = 1.37 * r + (1.02 * r - 1.37 * r) * k; icy = cy0 + 14 * SS * k
    inner = el(irx, iry, icy)
    lw = LW * SS * K
    ring = (outer <= 1) & (inner > 1)
    edge = ring & ((outer > (1 - lw / (1.32 * r)) ** 2) | (inner < (1 + lw / irx) ** 2))
    sub[ring] = list(TEE) + [255]; sub[edge] = list(LINE) + [255]
    ins = (inner <= 1) & (sub[..., 3] > 0)
    sub[ins, :3] = sub[ins, :3] * (1 - 0.95 * k) + np.array([8, 8, 11]) * 0.95 * k
    img.paste(Image.fromarray(sub.astype(np.uint8), "RGBA"), (x0, y0))

def front(cx=260, la=6, lfa=-4, ra=6, rfa=-4, cup=False, mood='smile', look=0, dumbbells=False, hood_k=None):
    hands = {}; raised = []
    hc = (cx, 290); hr = 62
    # jeans
    shape([(cx - 96, 640), (cx + 96, 640), (cx + 100, 760), (cx + 86, 1150), (cx + 10, 1150), (cx + 3, 812), (cx - 3, 812), (cx - 10, 1150), (cx - 86, 1150), (cx - 100, 760)], JEAN)
    ln([(cx - 97, 662), (cx + 97, 662)], 2)
    for bx in (-72, -20, 26, 72): ln([(cx + bx, 641), (cx + bx, 664)], 2)
    ell((cx + 6, 652), 5, 5, (205, 205, 210), 2); ln([(cx + 4, 664), (cx + 10, 740), (cx + 2, 790)], 2)
    arc((cx - 98, 662), 44, 52, 0, 90); arc((cx + 98, 662), 44, 52, 90, 180)
    ln([(cx - 90, 670), (cx - 72, 670), (cx - 72, 694), (cx - 90, 694)], 1.6)
    for sx in (-1, 1):
        for (y0, dx) in ((850, 60), (990, 50), (1100, 30)): ln([(cx + sx * dx, y0), (cx + sx * (dx + 12), y0 + 10)], 1.6, JEAN_B)
        ln([(cx + sx * 70, 760), (cx + sx * 64, 1140)], 1.2, JEAN_L)
    for sx in (-1, 1):
        x = cx + sx * 46
        shape([(x - 18, 1148), (x + 18, 1148), (x + 18, 1176), (x - 18, 1176)], SKIN, 2)
        shoe_front(x, sx)
    # arms (behind tee), then sleeves
    sleeves = []
    for s, a, fa in ((-1, la, lfa), (1, ra, rfa)):
        sh = (cx + s * 96, 440); v1 = dirv(s, a); el = add(sh, mul(v1, 185)); v2 = dirv(s, a + fa); wr = add(el, mul(v2, 160))
        tube([sh, el, wr], [48, 42, 36] if HOODIE else [44, 37, 31], TEE if HOODIE else SKIN)
        if HOODIE: tube([add(wr, mul(v2, -14)), wr], [38, 38], TEE_B)
        hd = add(wr, mul(v2, 22)); ell(hd, 19, 27, SKIN); hands[s] = hd
        if a > 100 or fa < -90: raised.append((el, wr, hd))
        ln([add(hd, (-s * 9, 0)), add(hd, (-s * 11, 18))], 1.5)
        ln([add(el, (-s * 6, -8)), add(el, (-s * 3, 10))], 1.4)
        sleeves.append((add(sh, (0, -6)), v1))
    for sh, v in sleeves: sleeve(sh, v, TEE)
    if HOODIE and not HOOD_UP and not hood_k: ell((cx, 400), 66, 30, TEE_B)
    shape([(cx - 98, 410), (cx - 38, 392), (cx + 38, 392), (cx + 98, 410), (cx + 104, 470), (cx + 96, 550), (cx + 96, 652), (cx - 96, 652), (cx - 96, 550), (cx - 104, 470)], TEE)
    ln([(cx - 72, 432), (cx - 78, 470)], 1.6); ln([(cx + 72, 432), (cx + 78, 470)], 1.6)
    ln([(cx - 94, 560), (cx - 92, 640)], 1.4, TEE_B)
    shape([(cx - 24, 340), (cx + 24, 340), (cx + 28, 404), (cx - 28, 404)], SKIN, 2)
    if not HOODIE: arc((cx, 392), 38, 18, 0, 180, 3); arc((cx, 396), 43, 24, 0, 180, 2)
    else:
        shape([(cx - 58, 560), (cx + 58, 560), (cx + 70, 640), (cx - 70, 640)], TEE_B)
        ln([(cx - 14, 410), (cx - 16, 480)], 2.5, (220, 220, 225)); ln([(cx + 14, 410), (cx + 16, 480)], 2.5, (220, 220, 225))
    if hood_k is not None and 0 < hood_k < 1:
        k1 = min(1, hood_k / 0.5)
        if hood_k >= 0.5: shape([(cx - 70, 330), (cx + 70, 330), (cx + 96, 420), (cx - 96, 420)], TEE)
        ell((hc[0], hc[1] - 4 + 130 * (1 - k1)), hr * 1.32, hr * 1.42, TEE)
    hair_and_head(hc, hr); face_front(hc, hr, mood, look)
    if hood_k is not None and 0.5 <= hood_k < 1: hood_ring(hc, hr, (hood_k - 0.5) / 0.5)
    if HOOD_UP:
        shape([(cx - 70, 330), (cx + 70, 330), (cx + 96, 420), (cx - 96, 420)], TEE)
        ell((hc[0], hc[1] - 4), hr * 1.32, hr * 1.42, TEE)
        ell((hc[0], hc[1] + 10), hr * 0.86, hr * 1.02, (8, 8, 11), 0)
    for el, wr, hd in raised:      # raised forearms + hands come in front of the head (pulling the hood)
        tube([el, wr], [42, 36] if HOODIE else [37, 31], TEE if HOODIE else SKIN); ell(hd, 19, 27, SKIN)
    if dumbbells:
        for s2, h in hands.items():
            shape([(h[0] - 62, h[1] - 7), (h[0] + 62, h[1] - 7), (h[0] + 62, h[1] + 7), (h[0] - 62, h[1] + 7)], (170, 172, 180))
            for dx in (-56, 56):
                for j, (w2, h2) in enumerate(((16, 92), (14, 76))):
                    ox = dx + (j * 18 if dx > 0 else -j * 18)
                    shape([(h[0] + ox - w2 / 2, h[1] - h2 / 2), (h[0] + ox + w2 / 2, h[1] - h2 / 2), (h[0] + ox + w2 / 2, h[1] + h2 / 2), (h[0] + ox - w2 / 2, h[1] + h2 / 2)], (120, 122, 132) if j == 0 else (95, 97, 106))
            ell(h, 19, 27, SKIN)
    if cup:
        h = hands[1]; shape([(h[0] - 22, h[1] - 52), (h[0] + 22, h[1] - 52), (h[0] + 16, h[1] + 14), (h[0] - 16, h[1] + 14)], (170, 34, 40)); ell(h, 19, 22, SKIN)

def side(cx=260, swing=0, x0=0, sit=False, arms=None, cup=False, phone=False, eyes='open', fore=None, dumbbell=False):
    hc = (cx + 10, 290); hr = 62
    s = swing
    def arm(sw, col, ccol, fa=None):
        sh = (cx - 4, 436); v1 = (math.sin(math.radians(sw)), math.cos(math.radians(sw)))
        f2 = sw + 14 if fa is None else fa
        el = add(sh, mul(v1, 185)); v2 = (math.sin(math.radians(f2)), math.cos(math.radians(f2))); wr = add(el, mul(v2, 158))
        tube([sh, el, wr], [46, 40, 34] if HOODIE else [42, 36, 30], col if HOODIE else ccol); hp = add(wr, mul(v2, 22)); ell(hp, 17, 26, ccol)
        if dumbbell:
            ln([add(hp, (0, -30)), add(hp, (0, 30))], 6); ell(add(hp, (0, -32)), 20, 9, (60, 60, 66)); ell(add(hp, (0, 32)), 20, 9, (60, 60, 66))
        if phone and col == TEE: shape([(hp[0] - 6, hp[1] - 44), (hp[0] + 16, hp[1] - 44), (hp[0] + 16, hp[1] + 4), (hp[0] - 6, hp[1] + 4)], (12, 12, 14)); shape([(hp[0] - 2, hp[1] - 40), (hp[0] + 12, hp[1] - 40), (hp[0] + 12, hp[1]), (hp[0] - 2, hp[1])], (255, 120, 30), 0); ell(hp, 15, 20, ccol)
        if cup and col == TEE: shape([(hp[0] - 20, hp[1] - 50), (hp[0] + 20, hp[1] - 50), (hp[0] + 15, hp[1] + 12), (hp[0] - 15, hp[1] + 12)], (170, 34, 40)); ell(hp, 16, 20, ccol)
        sleeve(add(sh, (0, -8)), v1, col, 92, 62, 58)
    arm(arms[0] if arms else -s, TEE_B, SKIN_B, fore[0] if fore else None)
    for k, (col, a) in enumerate(((JEAN_B, s * 0.75), (JEAN, -s * 0.75))):
        hip = (cx - 2, 700); kn = add(hip, (math.sin(math.radians(-a)) * 230, math.cos(math.radians(a)) * 230))
        an = add(kn, (math.sin(math.radians(-a * 0.5)) * 215, math.cos(math.radians(a * 0.5)) * 215))
        if sit: kn = add(hip, (222, 14 - k * 4)); an = add(kn, (8 - k * 10, 212))
        tube([hip, kn, an], [96, 70, 56], col)
        ft = add(an, (4, 22)); sc = SHOE if k else SHOE_B
        shape([add(ft, (-32, -26)), add(ft, (16, -26)), add(ft, (48, -8)), add(ft, (58, 10)), add(ft, (56, 22)), add(ft, (-34, 22))], sc)
        ln([add(ft, (-34, 12)), add(ft, (57, 12))], 2)
    shape([(cx - 54, 640), (cx + 56, 640), (cx + 58, 742), (cx - 52, 742)], JEAN)
    ln([(cx - 54, 662), (cx + 56, 662)], 2); ln([(cx + 4, 641), (cx + 4, 664)], 2); arc((cx + 56, 666), 34, 40, 90, 180)
    shape([(cx - 52, 410), (cx + 18, 394), (cx + 54, 416), (cx + 62, 500), (cx + 56, 652), (cx - 56, 654), (cx - 58, 520), (cx - 62, 440)], TEE)
    shape([(cx - 2, 340), (cx + 34, 340), (cx + 36, 402), (cx - 6, 404)], SKIN, 2)
    arc((cx + 20, 400), 28, 10, 180, 360, 2)
    if HOODIE and not HOOD_UP: ell((cx - 30, 404), 40, 30, TEE_B)
    hair_and_head(hc, hr, profile=True)
    if eyes == 'open': face_side(hc, hr)
    elif eyes == 'down':
        ex = hc[0] + hr * 0.62; ey = hc[1] + 10
        ell((ex + 1, ey + 5), 3.6, 3.2, IRIS, 0); ln([(ex - 9, ey + 1), (ex + 9, ey + 2)], 2.6)
        ln([(ex - 10, ey - 14), (ex + 10, ey - 15)], 3.4, BROW); arc((hc[0] + hr * 0.78, hc[1] + 44), 9, 5, 200, 330, 2.2)
    else:
        ln([(hc[0] + hr * 0.5, hc[1] + 12), (hc[0] + hr * 0.75, hc[1] + 12)], 2.4); ln([(hc[0] + hr * 0.5, hc[1] - 6), (hc[0] + hr * 0.78, hc[1] - 8)], 3.4, BROW)
    if HOOD_UP:
        ell((hc[0] - 10, hc[1] - 4), hr * 1.3, hr * 1.38, TEE)
        ell((hc[0] + hr * 0.45, hc[1] + 12), hr * 0.62, hr * 0.95, (8, 8, 11), 0)
    arm(arms[1] if arms else s, TEE, SKIN, fore[1] if fore else None)


_cache = {}
def render(view, outfit="tee", hood=False, **pose):
    global img, D, OX, HOODIE, HOOD_UP, TEE, TEE_B
    HOODIE = outfit == "hoodie"; HOOD_UP = hood
    TEE, TEE_B = (HOOD_C, HOOD_CB) if HOODIE else (TEE_T, TEE_BT)
    key = (view, outfit, hood, tuple(sorted(pose.items())))
    if key in _cache: return _cache[key]
    img = Image.new("RGBA", ((PW + 240) * SS, PH * SS), (0, 0, 0, 0)); D = ImageDraw.Draw(img); OX = 60
    (front if view == "front" else side)(**pose)
    _cache[key] = img; return img
