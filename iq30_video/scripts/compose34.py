"""side-by-side RAW | PS1 LOOK PASS sheets with a header (same layout as scene 2's stills)."""
import sys
from PIL import Image, ImageDraw, ImageFont
def font(sz, bold=True):
    try: return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if bold else ''), sz)
    except Exception: return ImageFont.load_default()
def pair(raw, ps1, title, out):
    a, b = Image.open(raw).convert('RGB').resize((960, 540)), Image.open(ps1).convert('RGB').resize((960, 540))
    W = Image.new('RGB', (1920, 600), (24, 24, 24)); W.paste(a, (0, 60)); W.paste(b, (960, 60)); d = ImageDraw.Draw(W)
    d.text((14, 14), 'RAW', fill='white', font=font(28)); d.text((110, 19), title, fill=(200, 200, 200), font=font(21))
    d.text((974, 14), 'PS1 LOOK PASS', fill=(255, 210, 90), font=font(28)); W.save(out, quality=88)
def stack(paths, out, title=None):
    ims = [Image.open(p).convert('RGB') for p in paths]; w = max(i.width for i in ims)
    top = 50 if title else 0
    W = Image.new('RGB', (w, top + sum(i.height for i in ims)), (24, 24, 24)); y = top
    if title: ImageDraw.Draw(W).text((14, 12), title, fill='white', font=font(26))
    for i in ims: W.paste(i, (0, y)); y += i.height
    W.save(out, quality=88)
if __name__ == '__main__':
    pair(*sys.argv[1:5])
