import sys, math, os, time
sys.argv = ['x']
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import vf
W, H, SS = vf.W, vf.H, vf.SS
OW, OH = W * 2, H * 2                      # shots now come out at 2560x1440 so the vertical crop stays sharp
def cam2(im, zm, cx, cy):
    w, h = W * SS / zm, H * SS / zm
    l = min(max(cx * SS - w / 2, 0), W * SS - w); tp = min(max(cy * SS - h / 2, 0), H * SS - h)
    return im.crop((int(l), int(tp), int(l + w), int(tp + h))).resize((OW, OH), Image.BICUBIC)
vf.cam = cam2
def shot_ab2(t):
    Z, ce, ci = vf.camera_ab(t); room = vf.interior(t); K = OW / W
    if Z < vf.ZW * 1.02:
        vw, vh = W / Z, H / Z; l, tp = ce[0] - vw / 2, ce[1] - vh / 2
        ext = vf.BGBAR.copy(); vf.neon(ext, t)
        beat = max(0, math.cos(t * 2 * math.pi * 2)) ** 6
        vf.put(ext, vf.glow(240, vf.DCOL[int(t * 2) % 5], 0.16 + 0.14 * beat), (vf.WX0 + vf.WW / 2, 640))
        out = ext.crop((int(l * SS), int(tp * SS), int((l + vw) * SS), int((tp + vh) * SS))).resize((OW, OH), Image.BICUBIC)
        sx0 = (vf.WX0 - l) * Z * K; sy0 = (vf.WY0 - tp) * Z * K; sw, sh = vf.WW * Z * K, vf.WH * Z * K
        pane = room.resize((max(2, int(sw)), max(2, int(sh))), Image.BILINEAR)
        ga = 0.32 * (1 - vf.ease((Z - vf.ZW * 0.55) / (vf.ZW * 0.45)))
        if ga > 0.01:
            pane = Image.blend(pane, Image.new("RGB", pane.size, (90, 110, 150)), ga)
            m = vf.STREAK.resize(pane.size, Image.BILINEAR).point(lambda v: int(v * ga * 0.8)); pane.paste((255, 255, 255), (0, 0), m)
        out.paste(pane, (int(round(sx0)), int(round(sy0))))
        return out
    Zi = Z / vf.ZW; vw, vh = W / Zi, H / Zi
    l = min(max(ci[0] - vw / 2, 0), W - vw); tp = min(max(ci[1] - vh / 2, 0), H - vh)
    return room.crop((int(l * SS), int(tp * SS), int((l + vw) * SS), int((tp + vh) * SS))).resize((OW, OH), Image.BICUBIC)
def shot_at(t):
    for a, b, f in vf.SHOTS:
        if a <= t < b or (b == 104 and t >= a):
            if f is None: return shot_ab2(t)
            if f == "black": return Image.new("RGB", (OW, OH))
            return f(t)
    return Image.new("RGB", (OW, OH))

# ---------- where to aim the vertical crop (in 2560-wide shot pixels) ----------
def crop_cx(t):
    if 20 <= t < 24.5:                     # walk: follow him along the road
        lt = t - 20; x = 420 + 300 * (lt / 4.5); zm = 1.05 + 0.1 * vf.ease(lt / 4.5)
        return 1280 + (x - 620) * zm * 2
    if 24.5 <= t < 36: return 940          # phone in bed: face + phone sit left of centre
    if 36 <= t < 38.6: return 1080         # waking up
    if 60 <= t < 62: return 405 + (1280 - 405) * vf.ease((t - 60.5) / 1.2)   # start on the 6:00 clock, then pan to him
    if 62 <= t < 64.2:                     # running to the door
        lt = t - 62; x = 680 + 450 * vf.ease((lt - 0.3) / 1.9); cxc = 600 + 360 * vf.ease((lt - 0.4) / 1.8)
        return 1280 + (x - cxc) * 1.2 * 2
    return 1280

# ---------- short timeline: (short start, short end, source start) ----------
SEG = [(0.0, 2.4, 54.6), (2.4, 10.4, 0.6), (10.4, 15.4, 9.0), (15.4, 18.4, 20.6), (18.4, 22.9, 26.0),
       (22.9, 27.4, 36.3), (27.4, 31.4, 40.4), (31.4, 36.2, 46.4), (36.2, 39.4, 54.2), (39.4, 41.6, None),
       (41.6, 45.2, 60.0), (45.2, 47.2, 64.2), (47.2, 51.2, 69.5), (51.2, 55.2, 77.6), (55.2, 60.8, 85.4), (60.8, 70.2, 91.2)]
SDUR = 70.2
VW, VH = 720, 1280
def vframe_src(t):
    img = shot_at(t); cx = int(min(max(crop_cx(t), 405), OW - 405))
    return img.crop((cx - 405, 0, cx + 405, OH)).resize((VW, VH), Image.LANCZOS)
def picture(s):
    for i, (a, b, src) in enumerate(SEG):
        if a <= s < b or (i == len(SEG) - 1 and s >= a):
            if src is None: return Image.new("RGB", (VW, VH))
            img = vframe_src(src + (s - a))
            nxt = SEG[i + 1] if i + 1 < len(SEG) else None
            if nxt and nxt[2] is not None and src is not None and s > b - 0.25 and i != 0:   # quick dissolve
                k = (s - (b - 0.25)) / 0.25
                img = Image.blend(img, vframe_src(nxt[2] + (s - b + 0.25) - 0.25), 0.5 * k)
            if s > SDUR - 1.0: img = Image.blend(img, Image.new("RGB", (VW, VH)), vf.ease((s - (SDUR - 1.0)) / 1.0))
            return img
    return Image.new("RGB", (VW, VH))

# ---------- vertical text ----------
F = ImageFont.truetype("/usr/share/fonts/truetype/crosextra/Caladea-Regular.ttf", 52)
FB = ImageFont.truetype("/usr/share/fonts/truetype/crosextra/Caladea-Bold.ttf", 78)
BIG = {"I DISAPPEARED.", "ALONE.", "THE REAL ME."}
L, R, C = 34, 686, 360
LINES = [(3.0, 1, "Thursday night \u2014", L, 170, "l"), (4.6, 1, "a party.", R, 1010, "r"),
         (10.6, 2, "I wanted to be noticed.", C, 170, "c"), (12.0, 2, "But I felt", L, 940, "l"), (12.9, 2, "I wasn't enough.", L, 1010, "l"),
         (13.9, 3, "I was weak.", R, 200, "r"),
         (15.6, 4, "I went home.", L, 190, "l"),
         (18.6, 5, "And\u2026", L, 170, "l"), (19.8, 5, "I did a bad habit", C, 960, "c"), (20.9, 5, "before bed.", C, 1030, "c"),
         (23.2, 6, "I woke up,", L, 170, "l"), (24.8, 6, "and I felt terrible,", R, 970, "r"),
         (27.6, 7, "ashamed,", L, 900, "l"), (29.2, 7, "ALONE.", C, 990, "c"),
         (31.6, 8, "I thought to myself\u2026", C, 170, "c"), (33.6, 8, "I cannot go on.", C, 1000, "c"),
         (36.4, 15, "So\u2026", L, 170, "l"),
         (38.4, 0, "I DISAPPEARED.", C, 600, "c"),
         (41.9, 9, "I disappeared", L, 160, "l"), (43.0, 9, "from my bed", L, 230, "l"), (45.4, 9, "at 6 AM.", R, 1010, "r"),
         (47.5, 10, "I disappeared", R, 160, "r"), (48.5, 10, "from those parties", R, 230, "r"), (49.6, 10, "late at night.", C, 1040, "c"),
         (51.5, 11, "I disappeared", L, 160, "l"), (52.5, 11, "from my phone", L, 230, "l"), (53.6, 11, "before bed.", R, 1010, "r"),
         (55.4, 12, "Where did I go,", L, 170, "l"), (56.4, 12, "you ask?", L, 240, "l"), (57.8, 12, "I went to myself.", C, 1000, "c"),
         (61.0, 13, "'Cause I don't know", C, 170, "c"), (62.4, 13, "who the other guy was,", C, 240, "c"), (64.4, 13, "but THIS is me.", C, 1000, "c"),
         (67.2, 14, "THE REAL ME.", C, 1000, "c")]
GEND = {1: 10.0, 2: 14.0, 3: 15.2, 4: 18.1, 5: 22.6, 6: 27.1, 7: 31.1, 8: 35.9, 15: 38.2, 0: 41.3,
        9: 46.9, 10: 50.9, 11: 54.9, 12: 60.5, 13: 66.8, 14: 69.6}
_lc = {}
def lay(i):
    if i in _lc: return _lc[i]
    txt = LINES[i][2]; f = FB if txt in BIG else F
    w = int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(txt, font=f))
    im = Image.new("L", (w + 60, int(f.size * 1.5)), 0); ImageDraw.Draw(im).text((30, 10), txt, font=f, fill=255)
    _lc[i] = im; return im
yy, xx = np.mgrid[0:VH, 0:VW]
VIG = np.clip(1 - (((xx - VW / 2) / (VW * 0.8)) ** 2 + ((yy - VH * 0.45) / (VH * 0.7)) ** 2) * 0.6, 0.3, 1)[..., None].astype(np.float32)
GRAIN = [np.random.normal(0, 3.0, (VH, VW, 1)).astype(np.float32) for _ in range(6)]
FT = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf", 15)
FD = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Black.otf", 34)
FTAG = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Black.otf", 22)
T0, T1 = 2.4, 38.4                                                   # countdown runs to the moment the beat starts
def overlay(img, s):
    a = np.asarray(img, np.float32) * VIG
    txt = Image.new("L", (VW, VH), 0); shd = Image.new("L", (VW, VH), 0)
    for i, (st, g, t_, x, y, al) in enumerate(LINES):
        if s < st or s > GEND[g] + 1.0: continue
        k = vf.eout((s - st) / 1.4); out = vf.eout((s - GEND[g]) / 0.7) if s > GEND[g] else 0
        alpha = k * (1 - out)
        later = [s0 for s0, gg, *_ in LINES if gg == g and s0 > st and s > s0]
        if later: alpha *= 1 - 0.4 * vf.eout((s - later[0]) / 0.8)
        if alpha < 0.01: continue
        l_ = lay(i); bl = 8 * (1 - k) + 5 * out
        if bl > 0.3: l_ = l_.filter(ImageFilter.GaussianBlur(bl))
        l_ = l_.point(lambda v: int(v * alpha))
        px = x - 30 if al == "l" else (x - l_.width + 30 if al == "r" else x - l_.width // 2)
        px = max(0, min(VW - l_.width, px)); py = int(y + 12 * (1 - k) - 6 * out)
        for tgt, src in ((txt, l_), (shd, l_.filter(ImageFilter.GaussianBlur(8)))):
            box = tgt.crop((px, py, px + l_.width, py + l_.height))
            tgt.paste(Image.fromarray(np.maximum(np.asarray(box), np.asarray(src))), (px, py))
    sm = np.asarray(shd, np.float32)[..., None] / 255; m = np.asarray(txt, np.float32)[..., None] / 255
    a = a * (1 - 0.75 * sm); a = a * (1 - m) + np.array([236, 230, 222]) * m
    a += GRAIN[int(s * 30) % 6]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    lyr = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lyr)
    if s < 2.4:                                                      # small discretion tag instead of a full screen
        fa = min(1, (2.4 - s) / 0.3)
        d.rounded_rectangle([20, 24, 352, 62], radius=10, fill=(0, 0, 0, int(160 * fa)))
        d.text((34, 30), "VIEWER DISCRETION ADVISED", font=FTAG, fill=(235, 30, 35, int(255 * fa)))
    if T0 <= s <= T1 + 0.5:                                          # countdown
        fade = min(1, (s - T0) / 0.4) if s <= T1 else max(0, 1 - (s - T1) / 0.5)
        rem = max(0.0, T1 - s); secs = math.ceil(rem - 1e-6); txt_ = f"0:{secs:02d}"
        urgent = secs <= 10
        d.rounded_rectangle([268, 40, 452, 104], radius=16, fill=(0, 0, 0, int(150 * fade)), outline=(255, 255, 255, int(60 * fade)), width=2)
        lw = d.textlength("TRANSFORMATION IN", font=FT); d.text((360 - lw / 2, 46), "TRANSFORMATION IN", font=FT, fill=(235, 235, 235, int(255 * fade)))
        tw = d.textlength(txt_, font=FD); d.text((360 - tw / 2, 63), txt_, font=FD, fill=((235, 40, 45) if urgent else (255, 255, 255)) + (int(255 * fade),))
        if T1 <= s <= T1 + 0.15: d.rounded_rectangle([268, 40, 452, 104], radius=16, fill=(255, 255, 255, 120))
    return Image.alpha_composite(im, lyr).convert("RGB")

def vframe(s): return overlay(picture(s), s)
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        pass
