"""Remove real text/logos/brands from asset textures (car markings, movie posters, TV UI).
Run with system python3 (PIL). Writes cleaned copies to weed_short/tex/."""
import os, zipfile, io, random, math
from PIL import Image, ImageDraw, ImageFilter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(os.path.dirname(R), 'assets')
OUT = os.path.join(R, 'tex'); os.makedirs(OUT, exist_ok=True)

def zread(z, name):
    with zipfile.ZipFile(z) as f: return Image.open(io.BytesIO(f.read(name))).convert('RGB')

# --- police car: paint out "POLICE", "507", "911" (rects measured on the 2048 map) ---
car = zread(os.path.join(A, 'vehicles/police_car_modern/Police_car.usdz'), '0/body_baseColor.jpg')
d = ImageDraw.Draw(car); k = 2048 / 1932
def R_(x0, y0, x1, y1): return [int(x0 * k), int(y0 * k), int(x1 * k), int(y1 * k)]
for r in [(375, 375, 1025, 525), (1145, 270, 1445, 425), (545, 995, 915, 1135), (1035, 1205, 1270, 1345)]:
    d.rectangle(R_(*r), fill=(250, 250, 250))          # black letters on white door/roof panels
for r in [(1630, 50, 1790, 100), (1470, 585, 1690, 640), (670, 830, 775, 890), (1430, 1145, 1510, 1195),
          (25, 1555, 505, 1860)]:
    d.rectangle(R_(*r), fill=(6, 6, 6))                 # white letters / numbers on black paint
car.save(os.path.join(OUT, 'car_body_baseColor.jpg'), quality=95)

# --- living room: generic painted art instead of movie posters, TV switched off ---
def art(w, h, seed):
    rnd = random.Random(seed)
    im = Image.new('RGB', (w, h)); dr = ImageDraw.Draw(im)
    top = [rnd.randint(120, 220) for _ in range(3)]; bot = [rnd.randint(40, 140) for _ in range(3)]
    for y in range(h):
        t = y / h; dr.line([(0, y), (w, y)], fill=tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)))
    for j in range(3):                                   # soft hills / shapes
        c = tuple(rnd.randint(30, 200) for _ in range(3)); base = h * (0.45 + 0.15 * j)
        fr, ph = rnd.uniform(3, 7), rnd.random() * 6
        pts = [(x, base + math.sin(x / w * fr + ph) * h * 0.06) for x in range(0, w + 8, 8)]
        dr.polygon(pts + [(w, h), (0, h)], fill=c)
    dr.ellipse([w * 0.6, h * 0.12, w * 0.8, h * 0.12 + w * 0.2], fill=(240, 225, 190))
    return im.filter(ImageFilter.GaussianBlur(2))

lr = os.path.join(A, 'buildings/living_room/Living_Room.usdz')
for n, name in enumerate(['lambert27SG_baseColor_scale1.jpg', 'lambert28SG_baseColor_scale2.jpg', 'lambert29SG_baseColor_scale3.jpg',
                          'lambert30SG_baseColor_scale0.jpg', 'lambert31SG_baseColor_scale4.jpg']):
    im = zread(lr, '0/' + name); W, H = im.size
    g = im.convert('L').point(lambda v: 255 if v > 45 else 0)
    left = g.crop((0, 0, int(W * 0.75), H)); bb = left.getbbox()
    if bb:
        x0, y0, x1, y1 = bb; im.paste(art(x1 - x0, y1 - y0, n + 3), (x0, y0))
    im.save(os.path.join(OUT, name), quality=95)
# the big wall triptych is film-poster art too -> three generic paintings (keep the black frame)
tri = zread(lr, '0/lambert18SG_baseColor_scale0.jpg'); W, H = tri.size
g = tri.convert('L').point(lambda v: 255 if v > 40 else 0); bb = g.getbbox()
if bb:
    x0, y0, x1, y1 = bb; w = (x1 - x0) // 4
    for i in range(4):
        tri.paste(art(w, y1 - y0, 20 + i), (x0 + i * w, y0))
tri.save(os.path.join(OUT, 'lambert18SG_baseColor_scale0.jpg'), quality=95)
tv = zread(lr, '0/lambert12SG_baseColor.jpg'); Image.new('RGB', tv.size, (8, 9, 10)).save(os.path.join(OUT, 'lambert12SG_baseColor.jpg'))
# game console logo
cs = zread(lr, '0/lambert13SG_baseColor.jpg'); W, H = cs.size
ImageDraw.Draw(cs).rectangle([int(W * 0.44), int(H * 0.88), int(W * 0.60), int(H * 0.99)], fill=(12, 12, 12))
cs.save(os.path.join(OUT, 'lambert13SG_baseColor.jpg'), quality=95)
print('done')

# --- phone screen: a plain dial pad (circles only, no digits, no brand) ---
W, H = 330, 710
ph = Image.new('RGB', (W, H), (14, 16, 20)); d = ImageDraw.Draw(ph)
d.rounded_rectangle([40, 90, W - 40, 150], 18, fill=(30, 34, 40))          # empty number field
for r in range(4):
    for c in range(3):
        cx, cy = 75 + c * 90, 250 + r * 92
        d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=(52, 56, 64))
d.ellipse([W // 2 - 38, 630 - 38, W // 2 + 38, 630 + 38], fill=(40, 190, 80))   # green call button
ph.save(os.path.join(OUT, 'phone_dialpad.png'))
print('dialpad done')

# --- shabby house: "FOR SALE" sign + printed notice -> blank sign / blank paper ---
with zipfile.ZipFile(os.path.join(A, 'buildings/suburban_shabby_house/Suburban_shabby_house.usdz')) as f:
    dec = Image.open(io.BytesIO(f.read('0/Decals_baseColor.png'))).convert('RGBA')
d = ImageDraw.Draw(dec)
d.rectangle([1024, 404, 1128, 482], fill=(150, 22, 26, 255))        # inside of the sign's white border
d.rectangle([1600, 588, 1700, 656], fill=(205, 192, 150, 255))      # blank old paper
dec.save(os.path.join(OUT, 'Decals_baseColor.png'))
print('house decals done')
