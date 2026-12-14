"""The phone screen pictures (no words anywhere: owner rule): a green slime channel picture and a big red button
(before the tap) / the same button grey (after). Run once; the PNGs are committed.
usage: python3 om_phone_screens.py"""
import math, random
from PIL import Image, ImageDraw, ImageFilter
OUT = '/home/user/My-videos/one_in_a_million_short/textures/'
W, H = 720, 1500


def slime_avatar(sz=420, seed=4):
    rnd = random.Random(seed)
    im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, sz - 1, sz - 1), fill=(24, 30, 26, 255))                    # dark round frame
    c = sz / 2; r = sz * 0.34
    pts = []
    for i in range(64):                                                       # wobbly slime blob
        a = 2 * math.pi * i / 64; k = 1 + 0.07 * math.sin(5 * a + 1) + 0.05 * math.sin(9 * a)
        pts.append((c + r * k * math.cos(a), c * 0.92 + r * k * 0.86 * math.sin(a)))
    d.polygon(pts, fill=(80, 205, 40, 255))
    for i in range(6):                                                        # drips
        x = c + rnd.uniform(-0.75, 0.75) * r; L = rnd.uniform(0.25, 0.6) * r; w = rnd.uniform(0.07, 0.12) * r
        d.rounded_rectangle((x - w, c * 0.92, x + w, c * 0.92 + r * 0.7 + L), radius=int(w), fill=(80, 205, 40, 255))
        d.ellipse((x - w * 1.25, c * 0.92 + r * 0.7 + L - w, x + w * 1.25, c * 0.92 + r * 0.7 + L + w * 1.5), fill=(80, 205, 40, 255))
    d.ellipse((c - r * 0.55, c * 0.92 - r * 0.55, c - r * 0.15, c * 0.92 - r * 0.25), fill=(185, 255, 140, 255))   # shine
    for ex in (-0.32, 0.32):                                                  # two eyes: it reads as a slime character
        d.ellipse((c + ex * r - r * 0.13, c * 0.85 - r * 0.15, c + ex * r + r * 0.13, c * 0.85 + r * 0.15), fill=(255, 255, 255, 255))
        d.ellipse((c + ex * r - r * 0.06, c * 0.85 - r * 0.05, c + ex * r + r * 0.06, c * 0.85 + r * 0.11), fill=(10, 20, 10, 255))
    mask = Image.new('L', (sz, sz), 0); ImageDraw.Draw(mask).ellipse((0, 0, sz - 1, sz - 1), fill=255)
    im.putalpha(Image.composite(im.split()[3], Image.new('L', (sz, sz), 0), mask))
    return im


def screen(button):
    im = Image.new('RGB', (W, H), (246, 246, 246)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 330), fill=(52, 160, 44))                          # banner: green slime colour
    for i in range(14):
        x = 30 + i * 52; d.rounded_rectangle((x, 250, x + 26, 330 + (i * 37) % 60), radius=13, fill=(52, 160, 44))
    av = slime_avatar(); im.paste(av, ((W - av.width) // 2, 240), av)
    for y, w in ((720, 0.62), (775, 0.44)):                                   # grey bars where a name would be (no words)
        d.rounded_rectangle(((W - W * w) / 2, y, (W + W * w) / 2, y + 26), radius=13, fill=(205, 205, 205))
    col = (230, 33, 23) if button == 'red' else (150, 150, 150)
    d.rounded_rectangle((110, 860, W - 110, 1010), radius=75, fill=col)       # the big button (no words)
    for i in range(3):                                                        # video thumbnails below
        y = 1080 + i * 150; d.rounded_rectangle((40, y, 300, y + 130), radius=16, fill=(120, 190, 100) if i != 1 else (90, 150, 210))
        d.rounded_rectangle((330, y + 20, W - 60, y + 46), radius=13, fill=(215, 215, 215))
        d.rounded_rectangle((330, y + 66, W - 200, y + 92), radius=13, fill=(225, 225, 225))
    return im.filter(ImageFilter.SMOOTH)


if __name__ == '__main__':
    for b in ('red', 'grey'): screen(b).save(f'{OUT}phone_screen_{b}.png')
    print('ok')
