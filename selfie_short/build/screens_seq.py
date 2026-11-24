"""per-frame images for Donald's monitor (frames 1..546) - no words except WANTED, no real logos"""
from PIL import Image, ImageDraw
import os, sys, math
sys.path.insert(0, '/home/user/My-videos/selfie_short/build')
import screens as S

D = S.D
OUT = '/home/user/My-videos/selfie_short/build/screen_room/'
W, H = S.W, S.H


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def lerp(a, b, u): return a + (b - a) * u


def chat_frame(selfie, send_f, f, attach=True):
    """chat window; photo attached until send_f, then it flies up out of the window"""
    im = S.chat_page(selfie); d = ImageDraw.Draw(im)
    x0, x1, y0 = 1180, 1880, 200
    s = S.cover(Image.open(selfie).convert('RGB'), 380, 460, 0.15)
    send = (x1 - 120, 960, x1 - 40, 1040)
    if f < send_f:
        S.rr(d, (x0 + 20, 520, x1 - 20, 1040), 18, (240, 242, 245))
        im.paste(s, (x0 + 40, 540))
    else:
        u = ease((f - send_f) / 14.0)
        # photo flies up and shrinks, clipped to the chat window
        sc = lerp(1.0, 0.45, u)
        sw, sh = int(380 * sc), int(460 * sc)
        px = int(lerp(x0 + 40, x1 - 40 - sw, u)); py = int(lerp(540, -sh - 20, u))
        win = im.crop((x0, y0 + 80, x1, 1080))
        layer = Image.new('RGB', win.size, (255, 255, 255))
        layer.paste(s.resize((sw, sh)), (px - x0, py - (y0 + 80)))
        mask = Image.new('L', win.size, 0)
        ImageDraw.Draw(mask).rectangle((px - x0, py - (y0 + 80), px - x0 + sw, py - (y0 + 80) + sh), fill=255)
        win.paste(layer, (0, 0), mask)
        im.paste(win, (x0, y0 + 80))
        d = ImageDraw.Draw(im)
        if u >= 1:     # a small sent-bubble tick
            S.rr(d, (x1 - 200, 300, x1 - 40, 360), 30, (24, 119, 242))
    S.rr(d, send, 40, (24, 119, 242) if f < send_f else (20, 95, 200))
    d.polygon([(send[0] + 20, 980), (send[0] + 20, 1020), (send[0] + 62, 1000)], fill=(255, 255, 255))
    return im, ((send[0] + send[2]) / 2, (send[1] + send[3]) / 2)


def photo_view(selfie):
    im = Image.new('RGB', (W, H), (18, 18, 22))
    s = S.cover(Image.open(selfie).convert('RGB'), 760, 950, 0.1)
    im.paste(s, ((W - 760) // 2, (H - 950) // 2))
    return im


def webcam_app(selfie, f, flash_f):
    im = Image.new('RGB', (W, H), (12, 12, 14)); d = ImageDraw.Draw(im)
    s = S.cover(Image.open(selfie).convert('RGB'), 1300, 975, 0.2)
    im.paste(s, ((W - 1300) // 2, 30))
    d.ellipse((W // 2 - 45, 1015 - 45 + 10, W // 2 + 45, 1015 + 45 - 10), fill=(240, 240, 240))
    if flash_f <= f < flash_f + 3:
        im = Image.new('RGB', (W, H), (255, 255, 255))
    return im


def cursor_on(im, pos):
    c = S.cursor(56); im.paste(c, (int(pos[0]), int(pos[1])), c); return im


def build(selfie=D + 'selfie.png'):
    os.makedirs(OUT, exist_ok=True)
    video, sub = S.video_page()
    pol = Image.open(D + 'police_page.png').convert('RGB')
    vid = Image.open(video).convert('RGB')
    desk = Image.open(D + 'desktop.png').convert('RGB')
    pv = photo_view(selfie)
    for f in range(1, 547):
        if f <= 50:                       # shots 1-2: about to send the selfie, click at f35
            im, sb = chat_frame(selfie, 35, f)
            im = cursor_on(im, (sb[0] - 10 - max(0, 20 - f) * 4, sb[1] - 8))
        elif f <= 105:                    # shot 3: the selfie
            im = pv.copy()
        elif f <= 198:                    # shot 4-5: video site
            im = vid.copy(); im = cursor_on(im, (1150, 600))
        elif f <= 246:                    # shot 6: arrow slides right past the red button
            u = ease((f - 205) / 36.0)
            x = lerp(200, 1250, u); y = lerp(930, 880, u)
            im = vid.copy(); im = cursor_on(im, (x, y))
        elif f <= 368:                    # shots 7-9: police page with the WANTED poster
            im = pol.copy(); im = cursor_on(im, (1480, 760))
        elif f <= 468:
            im = pol.copy()
        elif f <= 504:                    # shot 12: webcam app, shutter at f491
            im = webcam_app(selfie, f, 491)
        else:                             # shot 13: send, click at f517
            im, sb = chat_frame(selfie, 517, f)
            im = cursor_on(im, (sb[0] - 10 + max(0, 512 - f) * 6, sb[1] - 8 + max(0, 512 - f) * 3))
        im.save(OUT + f'{f:04d}.jpg', quality=90)


if __name__ == '__main__':
    build()
