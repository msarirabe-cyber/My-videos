"""Stills checkpoint: for each scene, the 3 original stills (top) above 3 new frames (bottom)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from render import render
from PIL import Image, ImageDraw
TIMES = {'s01': (0.1, 1.3, 3.05), 's02': (0.1, 1.45, 3.0), 's03': (0.1, 0.95, 2.6), 's04': (0.1, 1.3, 3.3),
         's05': (0.3, 0.95, 2.4), 's06': (0.1, 1.0, 3.9), 's07': (0.3, 1.4, 2.8), 's08': (0.3, 0.85, 2.0),
         's09': (0.3, 0.85, 2.5), 's10': (0.3, 1.0, 1.6), 's11': (0.2, 1.18, 2.4), 's12': (0.3, 1.25, 4.0),
         's13': (0.5, 2.3, 4.6)}
root = os.path.join(os.path.dirname(__file__), '..')
for sc in sys.argv[1:]:
    n = int(sc[1:])
    w, h = 300, 533
    out = Image.new('RGB', (w * 3 + 40, h * 2 + 70), (255, 255, 255))
    d = ImageDraw.Draw(out)
    for i in range(3):
        o = Image.open(f'{root}/stills/scene{n:02d}_{i}.png').convert('RGB').resize((w, h))
        out.paste(o, (10 + i * (w + 10), 30))
        a = render(0, sc, TIMES[sc][i])
        out.paste(Image.fromarray(a).resize((w, h), Image.LANCZOS), (10 + i * (w + 10), h + 60))
    d.text((10, 8), f'Scene {n} - ORIGINAL (kind)', fill=(0, 0, 0))
    d.text((10, h + 38), f'Scene {n} - NEW (mean)', fill=(0, 0, 0))
    out.save(f'{root}/checkpoint_stills/scene{n:02d}_compare.png')
    print(sc, 'ok')
