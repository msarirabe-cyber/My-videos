"""screen image for the monitor: a generic dark video page with a vertical reel
(cartoon phone charging in a microwave, full green battery) + the reel caption."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1920, 1080
OUT = '/home/user/My-videos/microwave_short/build/reel_screen.png'
im = Image.new('RGB', (W, H), (18, 20, 26))
d = ImageDraw.Draw(im)
# generic page chrome: top bar + faint side thumbnails (no logos, no words)
d.rectangle([0, 0, W, 64], fill=(30, 33, 40))
d.rounded_rectangle([660, 16, 1260, 48], 16, fill=(44, 48, 58))
for i in range(5):
    y = 120 + i * 180
    d.rounded_rectangle([1340, y, 1640, y + 150], 14, fill=(34, 38, 47))
    d.rounded_rectangle([1660, y + 20, 1860, y + 40], 8, fill=(44, 48, 58))
    d.rounded_rectangle([1660, y + 60, 1800, y + 76], 8, fill=(38, 42, 52))
    d.rounded_rectangle([80, y, 380, y + 150], 14, fill=(34, 38, 47))
# the vertical reel (9:16) in the middle
rx0, ry0, rw, rh = 690, 84, 540, 960
reel = Image.new('RGB', (rw, rh), (0, 0, 0))
r = ImageDraw.Draw(reel)
# background: warm kitchen gradient
for y in range(rh):
    t = y / rh
    r.line([(0, y), (rw, y)], fill=(int(250 - 60 * t), int(205 - 70 * t), int(140 - 60 * t)))
# counter
r.rectangle([0, 700, rw, rh], fill=(120, 80, 55))
r.rectangle([0, 690, rw, 712], fill=(90, 58, 40))
# cartoon microwave
mx, my, mw, mh = 50, 450, 440, 245
r.rounded_rectangle([mx, my, mx + mw, my + mh], 26, fill=(210, 214, 220), outline=(40, 40, 46), width=8)
r.rounded_rectangle([mx + 26, my + 28, mx + 300, my + mh - 28], 16, fill=(255, 226, 120), outline=(40, 40, 46), width=7)
for i in range(3):
    for j in range(3):
        r.rounded_rectangle([mx + 330 + j * 32, my + 90 + i * 34, mx + 352 + j * 32, my + 112 + i * 34], 6, fill=(120, 124, 132), outline=(40, 40, 46), width=3)
r.rounded_rectangle([mx + 330, my + 40, mx + 410, my + 72], 8, fill=(40, 60, 50), outline=(40, 40, 46), width=3)
r.rounded_rectangle([mx + 336, my + 200, mx + 408, my + 236], 10, fill=(70, 200, 90), outline=(40, 40, 46), width=4)
# cartoon phone inside + full green battery
px, py = mx + 110, my + 70
r.rounded_rectangle([px, py, px + 100, py + 150], 16, fill=(40, 44, 56), outline=(20, 20, 24), width=6)
r.rounded_rectangle([px + 12, py + 14, px + 88, py + 136], 8, fill=(80, 170, 240))
# battery (big, above the microwave, with a full green fill + zap)
bx, by = 170, 285
r.rounded_rectangle([bx, by, bx + 200, by + 110], 18, fill=(255, 255, 255), outline=(30, 30, 30), width=9)
r.rounded_rectangle([bx + 200, by + 32, bx + 222, by + 78], 6, fill=(30, 30, 30))
r.rounded_rectangle([bx + 16, by + 16, bx + 184, by + 94], 10, fill=(60, 210, 80))
r.polygon([(bx + 112, by + 22), (bx + 76, by + 60), (bx + 100, by + 60), (bx + 86, by + 90), (bx + 126, by + 48), (bx + 102, by + 48)], fill=(255, 245, 120), outline=(30, 30, 30))
# sparkle lines around the battery
for (x0, y0, x1, y1) in [(140, 305, 110, 290), (140, 375, 105, 390), (400, 305, 430, 290), (400, 375, 435, 393)]:
    r.line([(x0, y0), (x1, y1)], fill=(255, 255, 255), width=8)
# caption (white bold, black outline) at the top
f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', 62)
lines = ['MICROWAVE', 'CHARGE YOUR', 'BIGASS PHONE']
y = 22
for ln in lines:
    w = r.textlength(ln, font=f)
    r.text(((rw - w) / 2, y), ln, font=f, fill=(255, 255, 255), stroke_width=7, stroke_fill=(0, 0, 0))
    y += 66
# player progress bar + generic round icons (no app logo)
r.rectangle([0, rh - 8, rw, rh], fill=(70, 70, 70)); r.rectangle([0, rh - 8, int(rw * 0.35), rh], fill=(255, 255, 255))
for i in range(3):
    cy = 760 + i * 70
    r.ellipse([rw - 70, cy, rw - 22, cy + 48], fill=(255, 255, 255))
r.ellipse([20, rh - 90, 74, rh - 36], fill=(230, 230, 230))
r.rounded_rectangle([86, rh - 76, 260, rh - 52], 10, fill=(235, 235, 235))
mask = Image.new('L', (rw, rh), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, rw, rh], 24, fill=255)
im.paste(reel, (rx0, ry0), mask)
im.save(OUT)
print(OUT)
