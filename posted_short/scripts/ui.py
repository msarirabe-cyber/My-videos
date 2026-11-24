"""generic video-app screens: NO words, NO real logos. Plain feed, heart icon, plain red rounded button."""
from PIL import Image, ImageDraw
import sys, math
def heart(d, cx, cy, s, fill):
    pts = []
    for i in range(100):
        t = i / 100 * 2 * math.pi
        x = 16 * math.sin(t) ** 3; y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 16, cy - y * s / 16))
    d.polygon(pts, fill=fill)
def screen(video=None, W=1280, H=720, liked=False, subscribed=False, out='screen.png', phone=False):
    if phone: W, H = 720, 1500
    im = Image.new('RGB', (W, H), (18, 18, 20)); d = ImageDraw.Draw(im)
    if phone:
        vx, vy, vw, vh = 0, 160, W, int(W * 16 / 9 * 0.62)
    else:
        vx, vy, vw, vh = 40, 40, int((H - 220) * 16 / 9), H - 220
    if video:
        v = Image.open(video).convert('RGB'); v = v.resize((vw, vh)); im.paste(v, (vx, vy))
    else:
        d.rectangle([vx, vy, vx + vw, vy + vh], fill=(60, 64, 70))
        d.polygon([(vx + vw / 2 - 40, vy + vh / 2 - 50), (vx + vw / 2 - 40, vy + vh / 2 + 50), (vx + vw / 2 + 55, vy + vh / 2)], fill=(230, 230, 230))
    # progress bar
    d.rectangle([vx, vy + vh - 8, vx + vw, vy + vh], fill=(90, 90, 95)); d.rectangle([vx, vy + vh - 8, vx + int(vw * 0.35), vy + vh], fill=(220, 40, 40))
    by = vy + vh + 30
    # channel avatar circle + grey bars (no words)
    d.ellipse([vx, by, vx + 70, by + 70], fill=(120, 130, 150))
    d.rounded_rectangle([vx + 90, by + 8, vx + 90 + 300, by + 28], 10, fill=(150, 150, 155))
    d.rounded_rectangle([vx + 90, by + 42, vx + 90 + 180, by + 58], 8, fill=(95, 95, 100))
    # heart (like)
    hx = vx + vw - 330 if not phone else vx + 90; hy = by + 35 if not phone else by + 140
    d.ellipse([hx - 42, hy - 42, hx + 42, hy + 42], fill=(45, 45, 50))
    heart(d, hx, hy + 2, 26, (235, 50, 70) if liked else (200, 200, 205))
    # subscribe button (plain red rounded, no text) / grey when subscribed
    sx = vx + vw - 230 if not phone else vx + 200; sy = by + 8 if not phone else by + 112
    d.rounded_rectangle([sx, sy, sx + 210, sy + 58], 29, fill=(70, 70, 75) if subscribed else (215, 30, 35))
    if phone:
        # post button (plain rounded) at bottom
        d.rounded_rectangle([W / 2 - 160, H - 190, W / 2 + 160, H - 100], 45, fill=(215, 30, 35))
        d.polygon([(W / 2 - 20, H - 128), (W / 2 + 20, H - 128), (W / 2, H - 162)], fill=(255, 255, 255))
    else:
        # side column: more plain thumbnails
        for k in range(4):
            yy = 40 + k * 150; xx = vx + vw + 30
            d.rounded_rectangle([xx, yy, W - 40, yy + 120], 10, fill=(50 + 8 * k, 55 + 5 * k, 62))
    im.save(out)
if __name__ == '__main__':
    screen(out='screen_feed.png'); screen(out='screen_liked.png', liked=True); screen(out='screen_sub.png', liked=True, subscribed=True)
    screen(phone=True, out='phone_post.png')
