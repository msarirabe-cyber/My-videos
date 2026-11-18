"""2D textures for the Sued Short (PIL): height chart, placard, lawsuit, state emblem, check, signs, stamp, thought bubble."""
import math, os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
FBK = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
FR = '/usr/share/fonts/opentype/inter/Inter-Medium.otf'
FS = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
FSR = '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
FH = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf'
for f in ('FB', 'FBK', 'FR'):
    if not os.path.exists(globals()[f]): globals()[f] = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def font(p, s): return ImageFont.truetype(p, s)


def height_chart(path, w_m=3.2, h_m=3.0, px_per_m=420):
    """mugshot backdrop: light grey wall with height lines every 2 inches, thick every 6, numbered feet"""
    W, H = int(w_m * px_per_m), int(h_m * px_per_m)
    im = Image.new('RGB', (W, H), (186, 188, 186)); d = ImageDraw.Draw(im)
    rng = random.Random(3)
    for _ in range(5000):                                  # painted block-wall texture speckle
        x, y = rng.randrange(W), rng.randrange(H); c = rng.randrange(172, 200); d.point((x, y), (c, c, c - 2))
    for k in range(1, 6):                                  # faint block joints
        d.line([(0, k * H // 6), (W, k * H // 6)], fill=(170, 172, 170), width=3)
    inch = 0.0254
    for i in range(36, 86, 2):                             # 3'0" .. 7'0"
        z = i * inch; y = H - int(z * px_per_m)
        major = i % 12 == 0; mid = i % 6 == 0
        wdt = 7 if major else (4 if mid else 2)
        x0 = 60 if (major or mid) else 140
        d.line([(x0, y), (W - x0, y)], fill=(25, 25, 28), width=wdt)
        if major or mid:
            lab = f"{i // 12}'{i % 12}\"" if i % 12 else f"{i // 12}'"
            f = font(FB, 64 if major else 40)
            d.text((W - 300 + (0 if major else 40), y - (70 if major else 45)), lab, font=f, fill=(20, 20, 24))
            d.text((150 + (0 if major else 20), y - (70 if major else 45)), lab, font=f, fill=(20, 20, 24))
    im.filter(ImageFilter.GaussianBlur(0.6)).save(path, quality=92)


def placard(path):
    W, H = 1000, 520
    im = Image.new('RGB', (W, H), (14, 14, 16)); d = ImageDraw.Draw(im)
    d.rectangle([12, 12, W - 13, H - 13], outline=(200, 200, 200), width=6)
    f1 = font(FBK, 150); f2 = font(FB, 92); f3 = font(FR, 56)
    for txt, f, y in (('VIRGINIA', f1, 40), ('1993', f2, 215), ('No. 0419-93   DEPT. OF CORR.', f3, 370)):
        tw = d.textlength(txt, font=f); d.text(((W - tw) / 2, y), txt, font=f, fill=(238, 238, 236))
    im.save(path, quality=93)


def scrawl(d, xy, txt, size, fill, rng, slant=0.0, jitter=3):
    """'handwritten' text: oblique font, per-letter jitter in size / baseline / rotation"""
    x, y = xy
    for ch in txt:
        s = int(size * rng.uniform(0.9, 1.1)); f = font(FH, s)
        tile = Image.new('RGBA', (int(s * 1.5), int(s * 1.6)), (0, 0, 0, 0)); td = ImageDraw.Draw(tile)
        td.text((s * 0.2, s * 0.1), ch, font=f, fill=fill)
        tile = tile.rotate(rng.uniform(-6, 6) + slant, resample=Image.BICUBIC, expand=False)
        d._image.alpha_composite(tile, (int(x), int(y + rng.uniform(-jitter, jitter))))
        x += d.textlength(ch, font=f) * rng.uniform(0.95, 1.08) + 1
    return x


def lawsuit(path, written=1.0, stamped=False):
    """the handwritten lawsuit on lined paper. written: 0..1 fraction of the text present"""
    W, H = 1100, 1420
    im = Image.new('RGBA', (W, H), (246, 244, 232, 255)); d = ImageDraw.Draw(im)
    for k in range(8, 40):
        y = 60 + k * 34; d.line([(40, y), (W - 40, y)], fill=(150, 185, 215, 255), width=2)
    d.line([(150, 0), (150, H)], fill=(220, 120, 120, 255), width=3)
    for yy in (180, 700, 1220): d.ellipse([40, yy, 80, yy + 40], fill=(225, 222, 210, 255))
    rng = random.Random(7)
    ink = (28, 30, 40, 255)
    lines = [('IN THE COURT OF VIRGINIA', 44), ('', 0), ('ROBERT vs. ROBERT', 86), ('', 0), ('$5,000,000', 96), ('', 0),
             ('I violated my own civil rights', 38), ('by getting drunk, which is', 38), ('against my religious beliefs.', 38), ('', 0),
             ('I have no money so the', 38), ('STATE should pay me.', 38), ('', 0), ('signed: Robert', 40)]
    total = sum(len(t) for t, _ in lines); budget = int(total * written)
    y = 240
    for t, s in lines:
        if not t: y += 34; continue
        show = t[:max(0, budget)]; budget -= len(t)
        if show:
            f = font(FH, s); tw = d.textlength(t, font=f) if s > 60 else 0
            x0 = (W - tw) / 2 if s > 60 else 180
            scrawl(d, (x0, y - s * 0.75), show, s, ink, rng, jitter=2 if s < 60 else 4)
        y += max(68, int(s * 1.35)) if s > 60 else 68
    if written >= 1.0:                                       # underline the title
        d.line([(260, 445), (840, 438)], fill=ink, width=5)
    if stamped:
        stamp_on(im, 'FILED', (W * 0.62, H * 0.78), 230, -14, (190, 20, 20))
    im.convert('RGB').save(path, quality=93)


def stamp_on(im, txt, c, size, ang, col):
    f = font(FBK, size); tmp = Image.new('RGBA', (int(size * len(txt) * 0.9), int(size * 1.6)), (0, 0, 0, 0)); d = ImageDraw.Draw(tmp)
    tw = d.textlength(txt, font=f); W_, H_ = tmp.size
    d.rounded_rectangle([10, 10, W_ - 10, H_ - 10], radius=30, outline=col + (235,), width=max(6, size // 14))
    d.text(((W_ - tw) / 2, (H_ - size * 1.2) / 2), txt, font=f, fill=col + (235,))
    rng = random.Random(5); px = tmp.load()
    for _ in range(int(W_ * H_ * 0.08)):                     # ink texture: knock out speckles
        x, y = rng.randrange(W_), rng.randrange(H_); r, g, b, a = px[x, y]; px[x, y] = (r, g, b, int(a * rng.uniform(0.2, 0.8)))
    tmp = tmp.rotate(ang, resample=Image.BICUBIC, expand=True)
    im.alpha_composite(tmp, (int(c[0] - tmp.size[0] / 2), int(c[1] - tmp.size[1] / 2)))


def emblem(path, S=1024):
    """generic state-seal-style emblem (NOT the real seal): blue disc, gold rings, scales of justice, stars"""
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = S / 2
    gold = (205, 165, 70, 255); navy = (22, 40, 92, 255)
    d.ellipse([8, 8, S - 8, S - 8], fill=gold); d.ellipse([40, 40, S - 40, S - 40], fill=navy)
    d.ellipse([150, 150, S - 150, S - 150], fill=gold); d.ellipse([170, 170, S - 170, S - 170], fill=(236, 230, 210, 255))
    f = font(FS, 66); txt = 'THE STATE  *  TREASURY  *  '
    n = len(txt)
    for i, ch in enumerate(txt):
        a = -math.pi / 2 + 2 * math.pi * i / n; r = (S / 2 - 95)
        tile = Image.new('RGBA', (90, 90), (0, 0, 0, 0)); ImageDraw.Draw(tile).text((20, 5), ch, font=f, fill=gold)
        tile = tile.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC)
        im.alpha_composite(tile, (int(c + r * math.cos(a) - 45), int(c + r * math.sin(a) - 45)))
    # scales of justice
    ink = navy; d.line([(c, 300), (c, 700)], fill=ink, width=18); d.line([(c - 220, 380), (c + 220, 380)], fill=ink, width=16)
    d.polygon([(c - 90, 720), (c + 90, 720), (c + 40, 690), (c - 40, 690)], fill=ink)
    for sx in (-1, 1):
        px_ = c + sx * 220; d.line([(px_, 380), (px_ - 70, 540)], fill=ink, width=6); d.line([(px_, 380), (px_ + 70, 540)], fill=ink, width=6)
        d.chord([px_ - 95, 470, px_ + 95, 600], 0, 180, fill=ink)
    d.ellipse([c - 30, 270, c + 30, 330], fill=ink)
    for k in range(5):
        a = math.pi * (0.2 + 0.15 * k); r = 300
        star(d, (c + r * math.cos(a + math.pi) * 0.9, c + 0.62 * r), 24, gold) if False else None
    im.save(path)


def star(d, c, r, fill):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5; rr = r if k % 2 == 0 else r * 0.45
        pts.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def check(path):
    W, H = 1600, 700
    im = Image.new('RGBA', (W, H), (214, 232, 214, 255)); d = ImageDraw.Draw(im)
    for k in range(0, W, 8): d.line([(k, 0), (k - 300, H)], fill=(205, 225, 205, 255), width=2)
    d.rectangle([10, 10, W - 11, H - 11], outline=(60, 110, 70, 255), width=8)
    fb = font(FB, 60); fr = font(FR, 44); fs = font(FS, 54)
    d.text((60, 50), 'THE STATE TREASURY', font=fs, fill=(30, 60, 40, 255))
    d.text((W - 380, 60), 'No. 000001', font=fr, fill=(30, 60, 40, 255))
    d.text((60, 210), 'PAY TO:', font=fb, fill=(30, 50, 40, 255))
    rng = random.Random(4)
    scrawl(d, (340, 175), 'ROBERT', 96, (20, 25, 60, 255), rng)
    d.line([(330, 290), (W - 520, 290)], fill=(30, 50, 40, 255), width=4)
    d.rounded_rectangle([W - 480, 190, W - 60, 300], radius=12, outline=(30, 60, 40, 255), width=5, fill=(240, 248, 240, 255))
    d.text((W - 460, 205), '$5,000,000', font=font(FBK, 74), fill=(20, 60, 30, 255))
    d.text((60, 360), 'FIVE MILLION AND 00/100 DOLLARS', font=fr, fill=(30, 50, 40, 255))
    d.line([(60, 420), (W - 60, 420)], fill=(30, 50, 40, 255), width=3)
    d.text((60, 520), 'FROM:', font=fb, fill=(30, 50, 40, 255)); d.text((280, 520), 'THE STATE', font=font(FBK, 70), fill=(150, 20, 20, 255))
    scrawl(d, (W - 560, 520), 'Robert', 80, (20, 25, 60, 255), rng)
    d.line([(W - 600, 610), (W - 80, 610)], fill=(30, 50, 40, 255), width=3)
    im.save(path)


def sign(path, txt, bg, fg, W=1400, H=420, radius=90, size=210, sub=None):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=radius, fill=bg)
    f = font(FBK, size); tw = d.textlength(txt, font=f)
    d.text(((W - tw) / 2, (H - size * 1.18) / 2), txt, font=f, fill=fg)
    im.save(path)


def nameplate(path, txt='JUDGE'):
    W, H = 900, 220
    im = Image.new('RGB', (W, H), (40, 26, 14)); d = ImageDraw.Draw(im)
    d.rectangle([14, 14, W - 15, H - 15], fill=(200, 165, 80)); f = font(FS, 120); tw = d.textlength(txt, font=f)
    d.text(((W - tw) / 2, 30), txt, font=f, fill=(30, 20, 10)); im.save(path, quality=93)


def bubble_wanted(path, face=None, morph=0.0):
    """WANTED poster for the thought bubble: blurry silhouette -> Robert's face (face: RGBA portrait, morph 0..1)"""
    W, H = 900, 1100
    im = Image.new('RGBA', (W, H), (232, 214, 170, 255)); d = ImageDraw.Draw(im)
    d.rectangle([10, 10, W - 11, H - 11], outline=(90, 60, 30, 255), width=10)
    f1 = font(FS, 150); f2 = font(FB, 64)
    tw = d.textlength('WANTED', font=f1); d.text(((W - tw) / 2, 40), 'WANTED', font=f1, fill=(70, 35, 15, 255))
    for i, t in enumerate(('WHO DID THIS', 'TO ME?')):
        tw = d.textlength(t, font=f2); d.text(((W - tw) / 2, 850 + i * 80), t, font=f2, fill=(70, 35, 15, 255))
    sil = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sil)
    sd.ellipse([330, 260, 570, 540], fill=(40, 30, 25, 255)); sd.ellipse([230, 520, 670, 900], fill=(40, 30, 25, 255))
    sil = sil.filter(ImageFilter.GaussianBlur(22))
    d.rectangle([180, 230, 720, 810], fill=(215, 195, 150, 255))
    win = Image.new('RGBA', (W, H), (0, 0, 0, 0)); win.alpha_composite(sil)
    if face is not None and morph > 0:
        fc = face.resize((540, 580), Image.LANCZOS)
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); layer.paste(fc, (180, 230))
        a = layer.split()[3].point(lambda v: int(v * morph)); layer.putalpha(a)
        win = Image.blend(win, Image.new('RGBA', (W, H), (0, 0, 0, 0)), morph) if morph >= 1 else win
        if morph < 1:
            s2 = sil.copy(); s2.putalpha(s2.split()[3].point(lambda v: int(v * (1 - morph)))); win = Image.new('RGBA', (W, H), (0, 0, 0, 0)); win.alpha_composite(s2)
        win.alpha_composite(layer)
    crop = Image.new('RGBA', (W, H), (0, 0, 0, 0)); crop.paste(win.crop((180, 230, 720, 810)), (180, 230))
    im.alpha_composite(crop)
    return im
