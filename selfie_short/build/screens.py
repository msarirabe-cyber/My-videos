"""screen images (PIL). NO words anywhere except 'WANTED' on the poster. No real logos."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math, os

D = '/home/user/My-videos/selfie_short/build/screens/'
FB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
W, H = 1920, 1080      # 16:9 monitor
BLUE = (59, 89, 152); BG = (233, 235, 240); GREY = (206, 210, 218); DARK = (150, 156, 168)


def rr(d, box, r, fill, outline=None, width=0):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)


def bars(d, x, y, w, n=3, h=16, gap=14, col=GREY):
    """grey 'text lines' (no words)"""
    for i in range(n):
        ww = int(w * (1.0 if i < n - 1 else 0.6))
        rr(d, (x, y + i * (h + gap), x + ww, y + i * (h + gap) + h), h // 2, col)


def badge(size, col=(255, 255, 255), ring=BLUE):
    """generic police badge emblem: star in a circle (no text)"""
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, size - 1, size - 1), fill=ring)
    m = size * 0.08
    d.ellipse((m, m, size - m, size - m), fill=(214, 170, 60))
    c = size / 2; pts = []
    for i in range(12):
        a = -math.pi / 2 + i * math.pi / 6
        r = size * (0.36 if i % 2 == 0 else 0.19)
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts, fill=(250, 226, 140), outline=(150, 110, 30))
    d.ellipse((c - size * 0.08, c - size * 0.08, c + size * 0.08, c + size * 0.08), fill=(214, 170, 60))
    return im


def circle_crop(im, size):
    im = im.convert('RGB').resize((size, size)); m = Image.new('L', (size, size), 0)
    ImageDraw.Draw(m).ellipse((0, 0, size, size), fill=255)
    out = Image.new('RGBA', (size, size)); out.paste(im, (0, 0), m); return out


def cover(im, w, h, ytop=0.0):
    """resize+crop to fill w x h"""
    s = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * s + 1), int(im.height * s + 1)), Image.LANCZOS)
    x = (im.width - w) // 2; y = int((im.height - h) * ytop)
    return im.crop((x, y, x + w, y + h))


def wanted_poster(mug, out=D + 'wanted.png', w=900, h=1200):
    im = Image.new('RGB', (w, h), (244, 236, 214)); d = ImageDraw.Draw(im)
    bw = 34
    d.rectangle((0, 0, w - 1, h - 1), outline=(200, 20, 25), width=bw)
    f = ImageFont.truetype(FB, 168)
    tw = d.textlength('WANTED', font=f)
    d.text(((w - tw) / 2, 62), 'WANTED', font=f, fill=(20, 18, 18))
    ph = Image.open(mug).convert('RGB')
    pw, phh = w - 2 * bw - 110, int((w - 2 * bw - 110) * 1.15)
    ph = cover(ph, pw, phh, 0.25)
    px, py = (w - pw) // 2, 290
    d.rectangle((px - 8, py - 8, px + pw + 8, py + phh + 8), fill=(30, 30, 30))
    im.paste(ph, (px, py))
    b = badge(210)
    b = b.rotate(-14, resample=Image.BICUBIC, expand=True)
    im.paste(b, (w - bw - b.width + 25, h - bw - b.height + 10), b)
    im.save(out)
    return out


def chrome(d, img):
    """generic social page frame: blue top bar with a round badge app mark, white columns"""
    d.rectangle((0, 0, W, H), fill=BG)
    d.rectangle((0, 0, W, 86), fill=BLUE)
    rr(d, (24, 16, 78, 70), 14, (255, 255, 255))
    d.ellipse((36, 28, 66, 58), fill=BLUE)
    rr(d, (110, 22, 560, 64), 21, (90, 117, 175))                 # search pill (empty)
    for i in range(3):
        d.ellipse((1640 + i * 80, 20, 1686 + i * 80, 66), fill=(90, 117, 175))
    # left column grey shortcuts
    for i in range(7):
        d.ellipse((40, 140 + i * 80, 88, 188 + i * 80), fill=GREY)
        bars(d, 104, 156 + i * 80, 200, 1, 16)


def police_page(poster, out=D + 'police_page.png', post_img=None):
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im); chrome(d, im)
    # cover banner + round badge profile picture
    cx0, cx1 = 420, 1500
    ban = Image.new('RGB', (cx1 - cx0, 244), (40, 62, 110)); bd = ImageDraw.Draw(ban)
    for i in range(0, 1400, 60):
        bd.line((i, 0, i - 240, 244), fill=(48, 72, 122), width=24)
    im.paste(ban, (cx0, 86))
    b = badge(200)
    d.ellipse((cx0 + 40 - 8, 230 - 8, cx0 + 240 + 8, 430 + 8), fill=(255, 255, 255))
    im.paste(b, (cx0 + 40, 230), b)
    bars(d, cx0 + 270, 350, 360, 1, 26, col=(70, 76, 90))
    bars(d, cx0 + 270, 392, 240, 1, 16)
    # the post
    px0, py0 = 520, 450
    rr(d, (px0, py0, 1400, 1080 + 40), 18, (255, 255, 255))
    pb = badge(70); im.paste(pb, (px0 + 24, py0 + 22), pb)
    bars(d, px0 + 110, py0 + 34, 220, 1, 18, col=(70, 76, 90)); bars(d, px0 + 110, py0 + 64, 120, 1, 12)
    p = Image.open(poster if post_img is None else post_img).convert('RGB')
    ph = 1080 - (py0 + 100)
    pw = int(ph * p.width / p.height)
    im.paste(p.resize((pw, ph), Image.LANCZOS), ((px0 + 1400 - pw) // 2, py0 + 100))
    # right column grey boxes
    for i in range(3):
        rr(d, (1420, 120 + i * 200, 1880, 290 + i * 200), 14, (255, 255, 255))
        bars(d, 1450, 150 + i * 200, 380, 3, 16)
    im.save(out)
    return out


def video_page(out=D + 'video_page.png'):
    """generic video site: player, red subscribe button (no words)"""
    im = Image.new('RGB', (W, H), (249, 249, 249)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 80), fill=(255, 255, 255))
    d.ellipse((34, 18, 78, 62), fill=(90, 96, 110)); d.ellipse((48, 32, 64, 48), fill=(255, 255, 255))
    rr(d, (560, 18, 1300, 62), 22, (240, 240, 240), outline=(210, 210, 210), width=2)
    # player
    px0, py0, px1, py1 = 60, 110, 1300, 808
    d.rectangle((px0, py0, px1, py1), fill=(20, 22, 30))
    # a thumbnail-ish scene in the player: a sunny street
    d.rectangle((px0, py0, px1, py0 + 420), fill=(120, 170, 220))
    d.rectangle((px0, py0 + 420, px1, py1), fill=(80, 120, 70))
    d.polygon([(400, py0 + 420), (780, py0 + 200), (1160, py0 + 420)], fill=(150, 70, 50))
    d.rectangle((480, py0 + 420, 1080, py0 + 640), fill=(220, 210, 190))
    d.rectangle((px0, py1 - 10, px1, py1), fill=(90, 90, 90)); d.rectangle((px0, py1 - 10, px0 + 500, py1), fill=(230, 33, 23))
    # channel row under the player
    d.ellipse((60, 860, 140, 940), fill=(120, 130, 150))
    bars(d, 160, 872, 260, 2, 18, gap=16, col=(120, 124, 132))
    sub = (520, 868, 760, 932)
    rr(d, sub, 32, (230, 33, 23))
    rr(d, (800, 868, 1040, 932), 32, (229, 229, 229))
    bars(d, 60, 975, 1200, 2, 16, col=(215, 215, 215))
    # suggestions column
    for i in range(5):
        y = 110 + i * 190
        d.rectangle((1350, y, 1600, y + 150), fill=(200 - i * 12, 205 - i * 8, 215))
        bars(d, 1620, y + 10, 260, 3, 14)
    im.save(out)
    return out, sub


def chat_page(selfie, out=D + 'chat_send.png'):
    """generic page message window with the selfie attached (no words)"""
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im); chrome(d, im)
    x0, y0, x1, y1 = 1180, 200, 1880, 1080
    rr(d, (x0, y0, x1, y1 + 20), 16, (255, 255, 255), outline=(200, 204, 212), width=2)
    d.rectangle((x0, y0, x1, y0 + 80), fill=BLUE)
    b = badge(56); im.paste(b, (x0 + 16, y0 + 12), b)
    bars(d, x0 + 90, y0 + 30, 180, 1, 18, col=(200, 215, 240))
    return im


def chat_with(selfie, out, sent=False):
    im = chat_page(selfie); d = ImageDraw.Draw(im)
    x0, x1 = 1180, 1880
    s = Image.open(selfie).convert('RGB'); s = cover(s, 380, 460, 0.15)
    if not sent:   # attachment in the input box + round send button
        rr(d, (x0 + 20, 520, x1 - 20, 1040), 18, (240, 242, 245))
        im.paste(s, (x0 + 40, 540))
    rr(d, (x1 - 120, 960, x1 - 40, 1040), 40, (24, 119, 242))
    d.polygon([(x1 - 100, 980), (x1 - 100, 1020), (x1 - 58, 1000)], fill=(255, 255, 255))
    im.save(out)
    return out


def cop_page(selfie, mug, out=D + 'cop_page.png'):
    """police page post: ugly mugshot and the nice selfie side by side (no words)"""
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im); chrome(d, im)
    px0, py0 = 360, 120
    rr(d, (px0, py0, 1560, 1080 + 40), 18, (255, 255, 255))
    pb = badge(70); im.paste(pb, (px0 + 24, py0 + 22), pb)
    bars(d, px0 + 110, py0 + 34, 220, 1, 18, col=(70, 76, 90))
    a = cover(Image.open(mug).convert('RGB'), 540, 760, 0.1)
    b = cover(Image.open(selfie).convert('RGB'), 540, 760, 0.1)
    im.paste(a, (px0 + 40, py0 + 130)); im.paste(b, (px0 + 620, py0 + 130))
    im.save(out)
    return out


def cursor(size=48):
    """standard white arrow pointer with black outline"""
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    s = size / 24
    pts = [(1, 1), (1, 19), (5.5, 15), (9, 22.5), (12, 21), (8.5, 14), (15, 14)]
    pts = [(x * s, y * s) for x, y in pts]
    d.polygon(pts, fill=(255, 255, 255), outline=(0, 0, 0))
    d.line(pts + [pts[0]], fill=(0, 0, 0), width=max(2, int(s * 1.2)))
    return im


def with_cursor(base, pos, out):
    im = Image.open(base).convert('RGB'); c = cursor(56)
    im.paste(c, (int(pos[0]), int(pos[1])), c); im.save(out); return out


def wallpaper(out=D + 'desktop.png'):
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line((0, y, W, y), fill=(int(30 + 40 * t), int(60 + 50 * t), int(110 + 40 * t)))
    im.save(out); return out


def build_all():
    os.makedirs(D, exist_ok=True)
    wp = wanted_poster(D + 'mug_donald.png')
    police_page(wp)
    video_page()
    chat_with(D + 'selfie.png', D + 'chat_send.png')
    cop_page(D + 'selfie.png', D + 'mug_donald.png')
    wallpaper()


if __name__ == '__main__':
    build_all()
