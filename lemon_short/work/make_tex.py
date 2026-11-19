"""generate 2D textures used on 3D surfaces"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random, math
B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def F(sz, b=True): return ImageFont.truetype(B if b else R, sz)
O = "tex/"
# height chart: 1024 x 2048 covers 0..2.4 m
W, H = 1024, 2048; im = Image.new("RGB", (W, H), (205, 208, 200)); d = ImageDraw.Draw(im)
for i in range(0, 97):
    inch = 36 + i; z = inch * 0.0254
    if z > 2.4: break
    y = H - int(z / 2.4 * H)
    big = inch % 6 == 0
    d.line((0, y, W if big else W * 0.25, y), fill=(30, 30, 35), width=5 if big else 2)
    if big: d.text((W * 0.3, y - 60), f"{inch // 12}'{inch % 12}\"", font=F(56), fill=(25, 25, 30))
im.save(O + "height_chart.png")
# mugshot board text
im = Image.new("RGB", (1024, 640), (18, 18, 20)); d = ImageDraw.Draw(im)
d.rectangle((14, 14, 1010, 626), outline=(230, 230, 230), width=8)
d.text((512, 120), "PITTSBURGH POLICE", font=F(84), fill=(240, 240, 240), anchor="mm")
d.text((512, 290), "1995", font=F(150), fill=(240, 240, 240), anchor="mm")
d.text((512, 480), "No. 0419-95-0071", font=F(66), fill=(240, 240, 240), anchor="mm")
d.text((512, 580), "WHEELER, M.", font=F(50), fill=(240, 240, 240), anchor="mm")
im.save(O + "mugboard.png")
# brick
im = Image.new("RGB", (1024, 1024), (120, 120, 118)); d = ImageDraw.Draw(im); rnd = random.Random(3)
bh, bw = 32, 96
for r in range(1024 // bh + 1):
    off = (r % 2) * bw // 2
    for c in range(-1, 1024 // bw + 1):
        x = c * bw + off; y = r * bh; k = rnd.uniform(0.75, 1.1)
        d.rectangle((x + 3, y + 3, x + bw - 3, y + bh - 3), fill=(int(140 * k), int(58 * k), int(42 * k)))
im.save(O + "brick.png")
# building windows (downtown)
for name, base in (("bldg_a", (150, 150, 155)), ("bldg_b", (105, 120, 140)), ("bldg_c", (175, 160, 135))):
    im = Image.new("RGB", (512, 1024), base); d = ImageDraw.Draw(im); rnd = random.Random(hash(name) % 99)
    for r in range(1024 // 32):
        for c in range(512 // 32):
            k = rnd.uniform(0.6, 1.0)
            d.rectangle((c * 32 + 6, r * 32 + 6, c * 32 + 26, r * 32 + 24), fill=(int(50 * k), int(70 * k), int(95 * k)))
    im.save(O + name + ".png")
# newspaper
im = Image.new("RGB", (1024, 1400), (232, 226, 210)); d = ImageDraw.Draw(im)
d.text((512, 70), "PITTSBURGH POST-GAZETTE", font=F(58), fill=(20, 20, 20), anchor="mm")
d.line((30, 115, 994, 115), fill=(20, 20, 20), width=4); d.text((40, 125), "APRIL 20, 1995", font=F(28, False), fill=(30, 30, 30))
d.text((512, 250), "\"BUT I WORE", font=F(118), fill=(10, 10, 10), anchor="mm")
d.text((512, 390), "THE JUICE\"", font=F(118), fill=(10, 10, 10), anchor="mm")
d.rectangle((60, 480, 560, 900), fill=(120, 120, 115))
d.text((310, 690), "PHOTO", font=F(60), fill=(200, 200, 195), anchor="mm")
rnd = random.Random(5)
for col, x0 in ((0, 590), (1, 60)):
    y0 = 490 if col == 0 else 930
    for i in range(40 if col == 0 else 14):
        w_ = rnd.randint(250, 400) if col == 0 else rnd.randint(700, 900)
        d.rectangle((x0, y0 + i * 24, x0 + min(w_, 400 if col == 0 else 900), y0 + i * 24 + 10), fill=(90, 90, 90))
im.save(O + "newspaper.png")
# phone screens (portrait 360x720)
def phone(name, subbed):
    im = Image.new("RGB", (360, 720), (15, 15, 15)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 360, 230), fill=(60, 60, 70)); d.polygon([(150, 80), (150, 150), (210, 115)], fill=(240, 240, 240))
    d.ellipse((16, 250, 76, 310), fill=(240, 200, 40))
    d.text((90, 258), "Daily Idiot Facts", font=F(22), fill=(240, 240, 240)); d.text((90, 286), "1.2M subscribers", font=F(17, False), fill=(170, 170, 170))
    if subbed:
        d.rounded_rectangle((40, 340, 320, 410), 30, fill=(70, 70, 70)); d.text((180, 375), "SUBSCRIBED", font=F(28), fill=(220, 220, 220), anchor="mm")
    else:
        d.rounded_rectangle((40, 340, 320, 410), 30, fill=(230, 20, 20)); d.text((180, 375), "SUBSCRIBE", font=F(30), fill=(255, 255, 255), anchor="mm")
    for i in range(5):
        d.rectangle((16, 440 + i * 56, 120, 486 + i * 56), fill=(80, 80, 90)); d.rectangle((130, 448 + i * 56, 330, 460 + i * 56), fill=(120, 120, 120))
    im.save(O + name + ".png")
phone("phone_sub", False); phone("phone_subbed", True)
# bank signs
for name, txt, bg, fg in (("bank1_sign", "THREE RIVERS SAVINGS", (20, 50, 90), (235, 200, 90)), ("bank2_sign", "STEEL CITY BANK", (95, 20, 25), (240, 240, 240))):
    im = Image.new("RGB", (1600, 240), bg); d = ImageDraw.Draw(im); d.text((800, 120), txt, font=F(120), fill=fg, anchor="mm"); im.save(O + name + ".png")
# lab poster / periodic table-ish
im = Image.new("RGB", (900, 600), (240, 240, 235)); d = ImageDraw.Draw(im); rnd = random.Random(2)
for r in range(7):
    for c in range(18):
        if r == 0 and 0 < c < 17: continue
        d.rectangle((c * 50 + 2, r * 80 + 30, c * 50 + 48, r * 80 + 106), fill=tuple(rnd.randint(120, 230) for _ in range(3)))
im.save(O + "periodic.png")
# cheap wood
im = Image.new("RGB", (1024, 1024)); px = im.load()
for y in range(1024):
    for x in range(0, 1024, 1):
        v = 0.5 + 0.5 * math.sin(x * 0.05 + 6 * math.sin(y * 0.004 + x * 0.002))
        px[x, y] = (int(110 + 40 * v), int(70 + 25 * v), int(40 + 12 * v))
im.save(O + "wood.png")
print("ok")
