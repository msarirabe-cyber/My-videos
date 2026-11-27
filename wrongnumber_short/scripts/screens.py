"""phone screen pictures (no letters, no numbers): chat background, sent/received bubbles. plain python3 + PIL"""
from PIL import Image, ImageDraw, ImageFilter
import os
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tex')
W, H = 640, 1333            # 0.065 x 0.143 m screen ratio

def rr(d, box, r, fill):
    d.rounded_rectangle(box, r, fill=fill)

def chat_bg(name, keyboard=True):
    im = Image.new('RGB', (W, H), (246, 246, 248)); d = ImageDraw.Draw(im)
    # status bar dots (no numbers) + top bar with a round contact picture, no name
    d.rectangle([0, 0, W, 170], fill=(236, 236, 240)); d.line([0, 170, W, 170], fill=(210, 210, 214), width=2)
    d.ellipse([W / 2 - 42, 50, W / 2 + 42, 134], fill=(150, 156, 168))
    d.ellipse([W / 2 - 16, 64, W / 2 + 16, 96], fill=(220, 222, 228)); d.chord([W / 2 - 30, 96, W / 2 + 30, 150], 180, 360, fill=(220, 222, 228))
    d.polygon([(40, 92), (60, 72), (60, 112)], fill=(40, 120, 240))       # back arrow
    if keyboard:
        top = H - 520
        d.rectangle([0, top, W, H], fill=(212, 214, 220))
        rr(d, [24, top - 86, W - 110, top - 20], 33, (255, 255, 255))      # text field (empty)
        d.ellipse([W - 92, top - 88, W - 24, top - 20], fill=(52, 199, 89))  # send button
        d.polygon([(W - 70, top - 54), (W - 46, top - 72), (W - 46, top - 36)], fill=(255, 255, 255))
        rows = [10, 9, 7]
        kw = (W - 40) / 10
        for r, n in enumerate(rows):
            x0 = (W - n * kw) / 2
            for k in range(n):
                rr(d, [x0 + k * kw + 5, top + 30 + r * 108, x0 + (k + 1) * kw - 5, top + 118 + r * 108], 10, (252, 252, 252))
        rr(d, [W * 0.25, top + 354, W * 0.75, top + 442], 10, (252, 252, 252))   # space bar
    im.save(os.path.join(T, name))

def bubble(name, color, lines=2, w=420):
    """speech bubble with soft 'text-like' bars? NO - plain bubble only (no letters)"""
    h = 70 + 0 * lines
    im = Image.new('RGBA', (w + 30, h + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rr(d, [0, 0, w, h], 34, color)
    im.save(os.path.join(T, name))

def icon_send(name):
    im = Image.new('RGBA', (200, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, 200, 200], fill=(52, 199, 89, 255))
    d.polygon([(55, 100), (150, 45), (150, 155)], fill=(255, 255, 255, 255))
    im.save(os.path.join(T, name))

if __name__ == '__main__':
    chat_bg('screen_chat.png')
    bubble('bubble_green.png', (52, 199, 89, 255), w=380)
    bubble('bubble_grey.png', (205, 206, 212, 255), w=300)
    print('ok')
