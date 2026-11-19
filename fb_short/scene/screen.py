"""Generate the monitor images: a generic blue social site (not Facebook branding).
Run with plain python3 (PIL). Usage: screen.py portrait.png outdir"""
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'


def font(sz, bold=True):
    return ImageFont.truetype(FB if bold else FR, sz)


W, HV = 1024, 794          # visible screen (4:3-ish, matches 0.40 x 0.31 m)
BLUE = (59, 89, 152)
BLUE2 = (45, 70, 125)
BG = (233, 235, 240)


def topbar(d, w=W):
    d.rectangle([0, 0, w, 64], fill=BLUE)
    d.text((24, 12), 'friendspace', font=font(34), fill='white')
    d.rounded_rectangle([290, 14, 640, 50], 6, fill=(255, 255, 255))
    d.text((302, 20), 'Search', font=font(20, False), fill=(150, 150, 150))
    d.text((700, 20), 'Home   Profile   Friends', font=font(20), fill='white')


def avatar_initials(sz, letters, color):
    im = Image.new('RGB', (sz, sz), color)
    d = ImageDraw.Draw(im)
    f = font(int(sz * 0.42))
    bb = d.textbbox((0, 0), letters, font=f)
    d.text(((sz - bb[2]) / 2 - bb[0] / 2, (sz - bb[3]) / 2 - bb[1]), letters, font=f, fill='white')
    return im


FRIENDS = [('Bobby R.', 'BR', (180, 70, 60)), ('Tina M.', 'TM', (70, 140, 90)), ('Dale K.', 'DK', (90, 90, 160)),
           ('Crystal P.', 'CP', (170, 120, 40)), ('Hank W.', 'HW', (60, 130, 150)), ('Shawna L.', 'SL', (150, 70, 140)),
           ('Earl J.', 'EJ', (110, 110, 110)), ('Misty D.', 'MD', (190, 90, 120)), ('Cody B.', 'CB', (80, 120, 60))]


def profile(portrait_path, out):
    """Tall profile page (scrolls). Returns layout boxes used for pop-up targets."""
    Ht = 2200
    im = Image.new('RGB', (W, Ht), BG)
    d = ImageDraw.Draw(im)
    topbar(d)
    # cover
    d.rectangle([0, 64, W, 250], fill=(120, 150, 200))
    for i in range(0, W, 40):
        d.line([i, 64, i + 120, 250], fill=(130, 160, 210), width=12)
    # profile photo
    pp = Image.open(portrait_path).convert('RGB').resize((210, 210))
    d.rectangle([28, 160, 28 + 220, 160 + 220], fill='white')
    im.paste(pp, (33, 165))
    boxes = {'photo': (28, 160, 248, 380)}
    # name
    d.text((270, 262), 'JONATHAN PARKER', font=font(46), fill=(20, 20, 30))
    boxes['name'] = (262, 255, 262 + d.textlength('JONATHAN PARKER', font=font(46)) + 16, 322)
    d.text((272, 330), 'Lives in West Virginia  ·  Works at: being a genius', font=font(20, False), fill=(90, 90, 100))
    # buttons
    d.rounded_rectangle([W - 200, 190, W - 24, 232], 6, fill=(225, 228, 235), outline=(190, 190, 200))
    d.text((W - 180, 198), 'Edit Profile', font=font(22), fill=(50, 50, 60))
    # left column: friends list
    y0 = 410
    d.rounded_rectangle([20, y0, 360, y0 + 470], 8, fill='white', outline=(210, 210, 220))
    d.text((40, y0 + 16), 'Friends', font=font(28), fill=(20, 20, 30))
    d.text((40, y0 + 52), '312 friends', font=font(18, False), fill=(120, 120, 130))
    for i, (n, ini, c) in enumerate(FRIENDS):
        x = 40 + (i % 3) * 104
        y = y0 + 90 + (i // 3) * 124
        im.paste(avatar_initials(92, ini, c), (x, y))
        d.text((x, y + 96), n, font=font(15, False), fill=(40, 40, 60))
    boxes['friends'] = (20, y0, 360, y0 + 470)
    # posts column
    posts = [('Jonathan Parker', 'just got some new bling 😎' if False else 'just got some new bling B)', 'meme'),
             ('Jonathan Parker', 'who wants to hang out tonight?? ;)', None),
             ('Jonathan Parker', 'Feeling: GENIUS', None),
             ('Jonathan Parker', 'lol check this out', 'meme2')]
    y = 410
    for i, (who, txt, img) in enumerate(posts):
        h = 370 if img else 170
        d.rounded_rectangle([380, y, W - 20, y + h], 8, fill='white', outline=(210, 210, 220))
        im.paste(pp.resize((56, 56)), (400, y + 18))
        d.text((470, y + 20), who, font=font(22), fill=BLUE2)
        d.text((470, y + 48), '%d hours ago' % (i + 1), font=font(15, False), fill=(140, 140, 150))
        d.text((400, y + 90), txt, font=font(24, False), fill=(30, 30, 40))
        if img:
            mx0, my0 = 400, y + 130
            d.rectangle([mx0, my0, W - 40, my0 + 180], fill=(30, 30, 30))
            if img == 'meme':
                d.text((mx0 + 20, my0 + 20), 'ME: *does crime*', font=font(28), fill='white')
                d.text((mx0 + 20, my0 + 70), 'ALSO ME:', font=font(28), fill='white')
                d.text((mx0 + 20, my0 + 120), '*posts about it*', font=font(28), fill=(255, 220, 80))
                boxes['meme'] = (mx0, my0, W - 40, my0 + 180)
            else:
                d.text((mx0 + 20, my0 + 40), 'NOBODY:', font=font(30), fill='white')
                d.text((mx0 + 20, my0 + 100), 'ME: logging in anywhere', font=font(28), fill=(150, 220, 255))
        d.text((400, y + h - 36), 'Like  ·  Comment  ·  Share', font=font(18), fill=(120, 120, 130))
        y += h + 20
    # LOG OUT in the top-right corner (glow added via separate map in Blender)
    im.save(os.path.join(out, 'profile.png'))
    return boxes


def logout_overlay(out):
    """Top bar with a LOG OUT button (drawn over the scrolling page as a fixed header)."""
    im = Image.new('RGBA', (W, 64), BLUE + (255,))
    d = ImageDraw.Draw(im)
    topbar(d)
    d.rectangle([600, 0, W, 64], fill=BLUE)
    d.text((620, 20), 'Home  Profile', font=font(20), fill='white')
    d.rounded_rectangle([W - 170, 12, W - 14, 52], 6, fill=(255, 255, 255))
    d.text((W - 150, 18), 'LOG OUT', font=font(24), fill=(200, 30, 30))
    im.save(os.path.join(out, 'header.png'))
    return (W - 170, 12, W - 14, 52)


def login(out, user, pw, name):
    im = Image.new('RGB', (W, HV), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 64], fill=BLUE)
    d.text((24, 12), 'friendspace', font=font(34), fill='white')
    d.text((80, 140), 'friendspace', font=font(70), fill=BLUE)
    d.text((80, 240), 'Connect with friends and the', font=font(26, False), fill=(60, 60, 70))
    d.text((80, 276), 'world around you.', font=font(26, False), fill=(60, 60, 70))
    d.rounded_rectangle([560, 130, 960, 560], 10, fill='white', outline=(200, 200, 210))
    d.text((590, 150), 'Log In', font=font(32), fill=(30, 30, 40))
    for i, (lab, val) in enumerate((('Email', user), ('Password', '•' * len(pw)))):
        y = 220 + i * 110
        d.text((590, y), lab, font=font(20, False), fill=(90, 90, 100))
        d.rounded_rectangle([590, y + 30, 930, y + 80], 6, fill=(250, 250, 252), outline=(160, 170, 200), width=2)
        d.text((604, y + 40), val, font=font(26, False), fill=(20, 20, 30))
    d.rounded_rectangle([590, 460, 930, 520], 8, fill=BLUE)
    d.text((705, 474), 'Log In', font=font(28), fill='white')
    im.save(os.path.join(out, name))


if __name__ == '__main__':
    portrait, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    boxes = profile(portrait, out)
    boxes['logout'] = logout_overlay(out)
    full_user = 'jparker_wv'
    full_pw = 'genius2009'
    login(out, '', '', 'login_0.png')
    for k in range(1, 6):
        u = full_user[:round(len(full_user) * min(1, k / 3))]
        p = full_pw[:max(0, round(len(full_pw) * (k - 3) / 2))] if k > 3 else ''
        login(out, u, p, 'login_%d.png' % k)
    import json
    json.dump(boxes, open(os.path.join(out, 'boxes.json'), 'w'))
    print(boxes)
