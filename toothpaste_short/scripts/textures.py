"""Generate all 2D textures with PIL (made-up SMILEX brand)."""
import os, sys, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
FB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
FBI = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
TEAL = (0, 158, 153); DTEAL = (0, 96, 100); WHITE = (250, 252, 252)
def F(s, f=FB): return ImageFont.truetype(f, s)
def ctext(d, xy, t, font, fill, anchor='mm', stroke=0, sf=None):
    d.text(xy, t, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)

def logo(d, cx, cy, size, fill=TEAL, sub=True):
    ctext(d, (cx, cy), 'SMILEX', F(size), fill)
    if sub:
        # smile swoosh under the word
        w = size * 2.6
        d.arc((cx - w/2, cy - size*0.9, cx + w/2, cy + size*0.95), 25, 155, fill=fill, width=max(3, size//10))

# box: 2048x1024 atlas - we use one face image for the long sides and one for ends
im = Image.new('RGB', (1024, 320), WHITE); d = ImageDraw.Draw(im)
d.rectangle((0, 220, 1024, 320), fill=TEAL)
d.polygon([(0, 220), (1024, 170), (1024, 220)], fill=TEAL)
logo(d, 400, 110, 120)
ctext(d, (820, 270), 'FRESH MINT', F(40), WHITE)
d.ellipse((800, 40, 940, 180), fill=TEAL); ctext(d, (870, 110), '100ml', F(34), WHITE)
im.save(f'{OUT}/box_side.png')
im = Image.new('RGB', (320, 320), WHITE); d = ImageDraw.Draw(im)
d.rectangle((0, 220, 320, 320), fill=TEAL); ctext(d, (160, 120), 'S', F(170), TEAL)
im.save(f'{OUT}/box_end.png')
# tube
im = Image.new('RGB', (512, 256), WHITE); d = ImageDraw.Draw(im)
d.rectangle((0, 0, 512, 60), fill=TEAL); d.rectangle((0, 196, 512, 256), fill=TEAL)
logo(d, 256, 128, 70, sub=False)
im.save(f'{OUT}/tube.png')
# factory sign
im = Image.new('RGB', (2048, 512), TEAL); d = ImageDraw.Draw(im)
logo(d, 1024, 230, 300, fill=WHITE)
ctext(d, (1024, 455), 'TOOTHPASTE FACTORY', F(70), WHITE)
im.save(f'{OUT}/sign.png')
# wall banner
im = Image.new('RGB', (1024, 512), WHITE); d = ImageDraw.Draw(im)
d.rectangle((0, 0, 1024, 512), outline=TEAL, width=30); logo(d, 512, 220, 170)
ctext(d, (512, 420), 'SMILE MORE.', F(60), DTEAL)
im.save(f'{OUT}/banner.png')

def screen(name, lines, bg=(8, 20, 30), col=(0, 230, 200), w=1024, h=640, graph=True, big=None, bigcol=None):
    im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im)
    for x in range(0, w, 64): d.line((x, 0, x, h), fill=(16, 40, 55))
    for y in range(0, h, 64): d.line((0, y, w, y), fill=(16, 40, 55))
    y = 50
    for t, s in lines:
        d.text((40, y), t, font=F(s), fill=col); y += s + 22
    if graph:
        pts = [(40 + i * 18, h - 80 - 120 * abs(math.sin(i * 0.37)) - 30 * math.sin(i * 1.3)) for i in range(52)]
        d.line(pts, fill=(255, 200, 40), width=5)
    if big:
        ctext(d, (w // 2, h // 2 + 40), big, F(330), bigcol or col)
    im.save(f'{OUT}/{name}.png')

screen('scr_weight', [('WEIGHT SENSOR', 54), ('112.4 g   OK', 80)])
screen('scr_scan', [('LASER SCAN', 54), ('BOX #48213', 60), ('STATUS: FULL', 60)], graph=False)
screen('scr_alarm', [('!! EMPTY BOX !!', 90)], bg=(90, 0, 0), col=(255, 230, 230), graph=False, big='0 g', bigcol=(255, 255, 255))
screen('scr_stats', [('ACCURACY 99.99%', 60), ('UPTIME 100%', 60)])
# laptop dashboard
def dash(name, value):
    w, h = 1280, 800
    im = Image.new('RGB', (w, h), (245, 248, 250)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 90), fill=TEAL); d.text((30, 18), 'SMILEX  |  Quality Dashboard', font=F(46), fill=WHITE)
    d.rounded_rectangle((60, 140, w - 60, 520), 30, fill=WHITE, outline=(210, 220, 225), width=4)
    ctext(d, (w // 2, 215), 'EMPTY BOXES CAUGHT:', F(78), (30, 40, 50))
    if value is not None:
        ctext(d, (w // 2, 395), value, F(210), (220, 30, 30))
    for i, (t, v) in enumerate((('Boxes shipped', '1,204,551'), ('Scale status', 'ONLINE'), ('Alarms', '0'))):
        x = 60 + i * 400
        d.rounded_rectangle((x, 560, x + 360, 740), 24, fill=WHITE, outline=(210, 220, 225), width=4)
        d.text((x + 24, 580), t, font=F(36), fill=(110, 120, 130)); d.text((x + 24, 640), v, font=F(60), fill=(30, 40, 50))
    im.save(f'{OUT}/{name}.png')
dash('dash_blank', None); dash('dash_zero', '0')
# blueprint
im = Image.new('RGB', (1024, 768), (18, 60, 140)); d = ImageDraw.Draw(im)
for x in range(0, 1024, 32): d.line((x, 0, x, 768), fill=(40, 90, 170))
for y in range(0, 768, 32): d.line((0, y, 1024, y), fill=(40, 90, 170))
d.rectangle((200, 250, 820, 560), outline=WHITE, width=6); d.rectangle((150, 520, 870, 600), outline=WHITE, width=6)
d.arc((300, 100, 720, 420), 180, 360, fill=WHITE, width=6); d.line((510, 100, 510, 40), fill=WHITE, width=6)
d.text((40, 30), 'HIGH-TECH SCALE  MK-8', font=F(48), fill=WHITE); d.text((40, 690), '$8,000,000', font=F(48), fill=WHITE)
im.save(f'{OUT}/blueprint.png')
# money bill
im = Image.new('RGB', (512, 220), (196, 222, 186)); d = ImageDraw.Draw(im)
d.rectangle((8, 8, 504, 212), outline=(40, 100, 60), width=8); d.ellipse((196, 40, 316, 180), outline=(40, 100, 60), width=6)
ctext(d, (256, 110), '$', F(90), (40, 100, 60)); ctext(d, (70, 50), '100', F(40), (40, 100, 60)); ctext(d, (440, 170), '100', F(40), (40, 100, 60))
im.save(f'{OUT}/bill.png')
# letter
im = Image.new('RGB', (400, 520), (250, 248, 240)); d = ImageDraw.Draw(im)
d.text((30, 30), 'Dear SMILEX,', font=F(34), fill=(20, 20, 20))
d.text((30, 90), 'MY BOX WAS', font=F(44), fill=(200, 20, 20)); d.text((30, 145), 'EMPTY!!!', font=F(60), fill=(200, 20, 20))
for y in range(240, 500, 34): d.line((30, y, 370 - random.randint(0, 120), y), fill=(90, 90, 90), width=5)
im.save(f'{OUT}/letter.png')
# city skyline backdrop
w, h = 2048, 1024
im = Image.new('RGB', (w, h)); d = ImageDraw.Draw(im)
for y in range(h):
    t = y / h; d.line((0, y, w, y), fill=(int(120 + 100 * t), int(170 + 60 * t), int(230 + 15 * t)))
random.seed(3)
for layer, col in ((0, (150, 175, 200)), (1, (95, 120, 150)), (2, (60, 80, 105))):
    x = 0
    while x < w:
        bw = random.randint(60, 180); bh = random.randint(200, 650) - layer * 80
        d.rectangle((x, h - bh, x + bw, h), fill=col)
        for wy in range(h - bh + 20, h - 10, 34):
            for wx in range(x + 10, x + bw - 14, 26):
                if random.random() < 0.5: d.rectangle((wx, wy, wx + 12, wy + 18), fill=(min(255, col[0] + 60), min(255, col[1] + 60), min(255, col[2] + 50)))
        x += bw + random.randint(0, 20)
im.save(f'{OUT}/skyline.png')
# tiles
im = Image.new('RGB', (512, 512), (235, 240, 242)); d = ImageDraw.Draw(im)
for i in range(0, 512, 128): d.line((i, 0, i, 512), fill=(190, 200, 205), width=5); d.line((0, i, 512, i), fill=(190, 200, 205), width=5)
im.save(f'{OUT}/tiles.png')
# hazard stripes
im = Image.new('RGB', (512, 64), (250, 200, 0)); d = ImageDraw.Draw(im)
for x in range(-64, 576, 64): d.polygon([(x, 64), (x + 32, 64), (x + 64, 0), (x + 32, 0)], fill=(20, 20, 20))
im.save(f'{OUT}/hazard.png')
# belt surface
im = Image.new('RGB', (256, 256), (38, 40, 44)); d = ImageDraw.Draw(im)
for y in range(0, 256, 32): d.rectangle((0, y, 256, y + 6), fill=(25, 26, 30))
im = im.filter(ImageFilter.GaussianBlur(1)); im.save(f'{OUT}/belt.png')
# concrete floor
random.seed(1)
im = Image.new('L', (1024, 1024), 160)
px = im.load()
for _ in range(60000):
    x, y = random.randrange(1024), random.randrange(1024); px[x, y] = random.randint(120, 200)
im = im.filter(ImageFilter.GaussianBlur(2)).convert('RGB')
d = ImageDraw.Draw(im)
for i in range(0, 1024, 256): d.line((i, 0, i, 1024), fill=(130, 130, 130), width=3); d.line((0, i, 1024, i), fill=(130, 130, 130), width=3)
im.save(f'{OUT}/concrete.png')
im = Image.new('RGB', (256, 256), (215, 15, 15)); d = ImageDraw.Draw(im)
d.ellipse((6, 6, 250, 250), outline=WHITE, width=10)
ctext(d, (128, 92), 'SUBSCRIBER', F(30), WHITE); ctext(d, (128, 160), '#1', F(90), WHITE)
im.save(f'{OUT}/badge.png')
print('ok')
