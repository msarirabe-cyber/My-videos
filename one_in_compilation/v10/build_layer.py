import numpy as np
from PIL import Image, ImageDraw, ImageFont
W_, H_ = 1080, 1920
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; F = ImageFont.truetype(SANS, 52)
def layer(lines):                       # the Shorts' own subtitle look (hazel/ring subtitles.py)
    k = 2; lo = Image.new('RGBA', (270 * k, 480 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(lo)
    for ln in lines: assert d.textlength(ln, font=F) <= 250 * k, ('subtitle line too wide', ln)
    y = (352 - 15 * (len(lines) - 1)) * k
    for ln in lines:
        w = d.textlength(ln, font=F); x = int(135 * k - w / 2)
        d.text((x + 3 * k, y + 3 * k), ln, font=F, fill=(200, 20, 20, 255))
        for dx in range(-k, k + 1):
            for dy in range(-k, k + 1):
                if dx or dy: d.text((x + dx, y + dy), ln, font=F, fill=(0, 0, 0, 255))
        d.text((x, y), ln, font=F, fill=(255, 255, 255, 255)); y += 30 * k
    return np.asarray(lo.resize((W_, H_), Image.LANCZOS), np.float32)
