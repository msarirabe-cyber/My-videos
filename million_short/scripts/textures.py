"""PIL-generated textures: fake bill, sign, product labels, phone book, screens."""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from common import ROOT
OUT = os.path.join(ROOT, "build", "tex"); os.makedirs(OUT, exist_ok=True)
B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SB = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
def F(p, s): return ImageFont.truetype(p, s)

def ctext(d, xy, t, f, fill, anchor="mm", **k): d.text(xy, t, font=f, fill=fill, anchor=anchor, **k)

def bill():
    W, H = 2048, 872
    im = Image.new("RGB", (W, H), (150, 200, 140)); d = ImageDraw.Draw(im)
    # guilloche-ish background waves (not a copy of real money: cartoon, bright, no portrait oval/seal)
    for i in range(0, H, 14):
        d.line([(x, i + 6 * math.sin(x / 40 + i)) for x in range(0, W, 8)], fill=(120, 180, 115), width=3)
    d.rectangle([20, 20, W - 20, H - 20], outline=(30, 90, 40), width=18)
    d.rectangle([60, 60, W - 60, H - 60], outline=(40, 110, 50), width=6)
    for (x, y, a) in ((70, 70, "la"), (W - 70, 70, "ra"), (70, H - 70, "ld"), (W - 70, H - 70, "rd")):
        ctext(d, (x, y), "$1,000,000", F(B, 84), (20, 70, 30), anchor=a)
    ctext(d, (W / 2, 225), "THE TOTALLY REAL BANK OF MONEY", F(SB, 46), (25, 75, 35))
    ctext(d, (W / 2, H - 205), "ONE MILLION DOLLARS  (TRUST ME)", F(SB, 46), (25, 75, 35))
    # goofy cartoon face in the middle
    cx, cy, r = W / 2, H / 2 + 5, 170
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 225, 80), outline=(30, 80, 35), width=10)
    for ex, s in ((-75, 48), (70, 34)):     # googly eyes, mismatched
        d.ellipse([cx + ex - s, cy - 75 - s, cx + ex + s, cy - 75 + s], fill="white", outline="black", width=6)
        d.ellipse([cx + ex - 14 + (8 if ex < 0 else -6), cy - 75 - 6, cx + ex + 14 + (8 if ex < 0 else -6), cy - 75 + 22], fill="black")
    d.chord([cx - 120, cy - 40, cx + 120, cy + 140], 10, 170, fill=(120, 20, 30), outline="black", width=6)
    d.rectangle([cx - 60, cy + 40, cx - 15, cy + 75], fill="white"); d.rectangle([cx + 10, cy + 40, cx + 50, cy + 70], fill="white")
    d.ellipse([cx + 10, cy + 85, cx + 80, cy + 160], fill=(240, 100, 120), outline="black", width=5)  # tongue
    d.line([(cx - 120, cy - 150), (cx - 30, cy - 135)], fill="black", width=10)
    d.line([(cx + 30, cy - 120), (cx + 110, cy - 150)], fill="black", width=10)
    for k, side in enumerate((-1, 1)):
        ctext(d, (cx + side * 560, cy), "1M", F(B, 220), (30, 95, 40))
    im = im.filter(ImageFilter.SMOOTH)
    p = os.path.join(OUT, "bill.png"); im.save(p); return p

def megamart_sign():
    W, H = 2400, 520
    im = Image.new("RGB", (W, H), (0, 83, 170)); d = ImageDraw.Draw(im)
    ctext(d, (W / 2 - 150, H / 2), "MEGAMART", F(B, 340), (255, 200, 20))
    # generic star burst logo
    cx, cy = W - 260, H / 2
    pts = []
    for i in range(16):
        a = i * math.pi / 8; rr = 190 if i % 2 == 0 else 80
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=(255, 200, 20))
    p = os.path.join(OUT, "megamart.png"); im.save(p); return p

def checkout_sign():
    W, H = 1600, 360
    im = Image.new("RGB", (W, H), (0, 83, 170)); d = ImageDraw.Draw(im)
    d.rectangle([10, 10, W - 10, H - 10], outline=(255, 200, 20), width=16)
    ctext(d, (W / 2, H / 2), "CHECKOUT", F(B, 230), (255, 255, 255))
    p = os.path.join(OUT, "checkout.png"); im.save(p); return p

def text_tex(name, text, W, H, bg, fg, size, font=B, border=None):
    im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im)
    if border: d.rectangle([4, 4, W - 5, H - 5], outline=border, width=max(4, H // 16))
    lines = text.split("\n"); n = len(lines)
    for i, l in enumerate(lines):
        ctext(d, (W / 2, H * (i + 0.5) / n), l, F(font, size), fg)
    p = os.path.join(OUT, name + ".png"); im.save(p); return p

PRODUCT_BRANDS = ["CRUNCHOS", "SUDZ", "FIZZ", "OATY", "ZAPP", "NOMS", "MEGA", "PUFF", "GLEEM", "TANGO", "BOLT", "YUM"]

def product_label(i, rnd):
    hue = [(200, 40, 40), (240, 170, 30), (40, 120, 200), (60, 160, 70), (230, 230, 230), (140, 60, 160),
           (250, 120, 30), (30, 50, 120), (220, 80, 130), (90, 200, 200), (180, 30, 30), (250, 220, 90)][i % 12]
    W, H = 256, 384
    im = Image.new("RGB", (W, H), hue); d = ImageDraw.Draw(im)
    acc = tuple(255 - v for v in hue)
    d.rectangle([0, H * 0.62, W, H * 0.78], fill=acc)
    ctext(d, (W / 2, H * 0.3), PRODUCT_BRANDS[i % 12], F(B, 44), (255, 255, 255) if sum(hue) < 450 else (30, 30, 30))
    d.ellipse([W * 0.3, H * 0.4, W * 0.7, H * 0.6], fill=(255, 255, 255))
    p = os.path.join(OUT, "label%02d.png" % i); im.save(p); return p

def tv_box():
    W, H = 1600, 1000
    im = Image.new("RGB", (W, H), (20, 20, 25)); d = ImageDraw.Draw(im)
    # picture of a TV showing a beach
    d.rectangle([120, 160, 1100, 760], fill=(10, 10, 10))
    for y in range(180, 740):
        t = (y - 180) / 560
        c = (int(60 + 120 * t), int(150 + 60 * t), int(240 - 60 * t)) if y < 520 else (230, 200, 140)
        d.line([(140, y), (1080, y)], fill=c)
    d.ellipse([800, 230, 920, 350], fill=(255, 240, 150))
    ctext(d, (1340, 300), "65\"", F(B, 200), (255, 255, 255))
    ctext(d, (1340, 520), "4K ULTRA HD", F(B, 76), (255, 200, 20))
    ctext(d, (1340, 640), "SMART TV", F(B, 76), (255, 255, 255))
    ctext(d, (600, 880), "VIZIONX", F(B, 110), (255, 255, 255))
    p = os.path.join(OUT, "tvbox.png"); im.save(p); return p

def tp_label():
    W, H = 800, 300
    im = Image.new("RGB", (W, H), (245, 245, 250)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 90], fill=(40, 90, 200))
    ctext(d, (W / 2, 45), "FLUFFY  MEGA 24", F(B, 64), (255, 255, 255))
    ctext(d, (W / 2, 190), "= 96 REGULAR ROLLS", F(B, 50), (40, 90, 200))
    p = os.path.join(OUT, "tp.png"); im.save(p); return p

def register_screen(text_lines, name, hl=None):
    W, H = 800, 520
    im = Image.new("RGB", (W, H), (10, 30, 60)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 70], fill=(0, 83, 170)); ctext(d, (W / 2, 35), "MEGAMART  LANE 4", F(B, 40), (255, 200, 20))
    y = 120
    for t, sz, col in text_lines:
        d.text((40, y), t, font=F(B, sz), fill=col); y += sz + 22
    p = os.path.join(OUT, name + ".png"); im.save(p); return p

def phone_book():
    W, H = 1400, 1000
    im = Image.new("RGB", (W, H), (250, 236, 120)); d = ImageDraw.Draw(im)
    d.line([(W / 2, 0), (W / 2, H)], fill=(150, 130, 60), width=8)
    ctext(d, (W * 0.25, 50), "LAWYERS", F(B, 64), (20, 20, 20)); ctext(d, (W * 0.75, 50), "LAWYERS", F(B, 64), (20, 20, 20))
    ads = ["SUE-ME SAMMY\nATTORNEY AT LAW\n1-800-NOT-GUILTY", "BARGAIN LEGAL\nWE TAKE CASH*\n*real cash only",
           "DEWEY CHEATEM\n& HOWE", "GOT ARRESTED?\nCALL BOB!\n555-0199", "FAKE MONEY\nDEFENSE\nSPECIALISTS", "LAW DAWG\nLEGAL\n555-0123"]
    cols = [(255, 255, 255), (240, 80, 60), (60, 120, 220), (255, 255, 255), (40, 160, 80), (255, 255, 255)]
    for i, a in enumerate(ads):
        page, k = divmod(i, 3)
        x = 40 + page * 700 + (k % 2) * 320; y = 120 + (k // 2) * 430
        if k == 2: x = 40 + page * 700 + 160
        w, h = 300, 400
        d.rectangle([x, y, x + w, y + h], fill=cols[i], outline=(0, 0, 0), width=6)
        dark = not (cols[i][0] > 200 and cols[i][1] > 200)
        for j, l in enumerate(a.split("\n")):
            ctext(d, (x + w / 2, y + 90 + j * 80), l, F(B, 30 if len(l) < 15 else 25), (255, 255, 255) if dark else (0, 0, 0))
    p = os.path.join(OUT, "phonebook.png"); im.save(p); return p

def aisle_sign(n, t):
    return text_tex("aisle%d" % n, "%d\n%s" % (n, t), 400, 400, (0, 83, 170), (255, 255, 255), 70, border=(255, 200, 20))

def all_textures():
    d = dict(bill=bill(), sign=megamart_sign(), checkout=checkout_sign(), tvbox=tv_box(), tp=tp_label(), phonebook=phone_book())
    rnd = random.Random(1)
    d["labels"] = [product_label(i, rnd) for i in range(12)]
    return d
