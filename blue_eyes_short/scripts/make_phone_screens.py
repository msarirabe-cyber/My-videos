"""The subscribe guy's phone screen: Solo's Slimey Films channel page (dark mode like Solo's YouTube app), their logo
(overlay/slimey_films_logo.jpg, sent by Solo Dec 16) as the banner and the round channel picture, and the big red
subscribe button (no other words), grey after the tap.  usage: python3 make_phone_screens.py -> textures/be_phone_{red,grey}.png"""
import os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'textures')
W, H = 720, 1500
logo = Image.open(os.path.join(HERE, '..', 'overlay', 'slimey_films_logo.jpg')).convert('RGB')
# the words sit in the middle of the black picture: crop to them
g = logo.convert('L').point(lambda v: 255 if v > 60 else 0); bb = g.getbbox()
words = logo.crop((bb[0] - 20, bb[1] - 20, bb[2] + 20, bb[3] + 20))


def avatar(sz):
    im = Image.new('RGB', (sz, sz), (0, 0, 0)); w = int(sz * 0.86); h = int(words.height * w / words.width)
    im.paste(words.resize((w, h), Image.LANCZOS), ((sz - w) // 2, (sz - h) // 2))
    m = Image.new('L', (sz, sz), 0); ImageDraw.Draw(m).ellipse((0, 0, sz - 1, sz - 1), fill=255)
    out = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); out.paste(im, (0, 0), m); return out


def screen(button):
    im = Image.new('RGB', (W, H), (15, 15, 15)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 300), fill=(0, 0, 0))                                   # banner: the logo
    bw = 270; bh = int(words.height * bw / words.width)
    im.paste(words.resize((bw, bh), Image.LANCZOS), ((W - bw) // 2, (222 - bh) // 2))
    d.rectangle((0, 300, W, 304), fill=(40, 40, 40))
    av = avatar(300); ring = Image.new('RGBA', (316, 316), (0, 0, 0, 0)); ImageDraw.Draw(ring).ellipse((0, 0, 315, 315), fill=(15, 15, 15, 255))
    im.paste(ring, ((W - 316) // 2, 222), ring); im.paste(av, ((W - 300) // 2, 230), av)
    for y, w in ((590, 0.52), (640, 0.36)):                                       # grey bars (no other words)
        d.rounded_rectangle(((W - W * w) / 2, y, (W + W * w) / 2, y + 22), radius=11, fill=(70, 70, 70))
    col = (230, 33, 23) if button == 'red' else (85, 85, 85)
    d.rounded_rectangle((90, 720, W - 90, 880), radius=80, fill=col)             # the big subscribe button
    if button == 'grey':                                                          # a tick once subscribed
        d.line([(W / 2 - 40, 800), (W / 2 - 8, 832), (W / 2 + 46, 770)], fill=(235, 235, 235), width=16, joint='curve')
    for i in range(3):                                                            # videos below
        y = 950 + i * 175
        d.rounded_rectangle((36, y, 316, y + 155), radius=18, fill=(60, 60, 60))
        th = avatar(120).convert('RGBA'); im.paste(th, (36 + 80, y + 18), th)
        d.rounded_rectangle((340, y + 26, W - 50, y + 50), radius=12, fill=(80, 80, 80))
        d.rounded_rectangle((340, y + 76, W - 190, y + 98), radius=11, fill=(62, 62, 62))
    return im.filter(ImageFilter.SMOOTH)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for b in ('red', 'grey'): screen(b).save(os.path.join(OUT, f'be_phone_{b}.png'))
    print('ok', bb)
